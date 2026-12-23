"""Second kit for the hotel's hallways: dividing arches, screens, columns and what fills a sitting room.

    blender --background --factory-startup --threads 4 --python blender/hall_parts.py

STATE: finished. Names, sizes and origins are those of the first version (SPEC below holds the agreed box of every part).
`divider` and `divider_b` may be stretched in x from 0.85 to 1.35; `screen` is the same on both faces, so half a turn puts it at the other wall;
the runners continue without a seam when they are laid 3.25 m apart along z. The bodies in `inspect` print footprints for collisions.

Writes src/assets/rooms/parts.glb, checks it, builds three sample rooms in scenes/hall-parts.blend and takes the pictures.
SHOTS=dividers,bear picks pictures (names in SHOTS_, SHOTS=none for none). Original designs, the same joiner as hall_kit.py.

All coordinates are GAME axes: x right, y up, z toward the viewer (`Kit` turns them into Blender's).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hall_kit as hk
import library
from hall_kit import *

GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'parts.glb')
MARBLE, VEIN, LEATHER, IVORY, EBONY = rgb('#25312c'), rgb('#8d9484'), rgb('#27463a'), rgb('#cbbd9a'), rgb('#211915')
CLOTH, INK, RUST, MOSS, FUR = rgb('#1f5a3c'), rgb('#1b2c38'), rgb('#7c3a1e'), rgb('#213a2c'), rgb('#4b3222')
AMBER, SEA = rgb('#b5762c'), rgb('#2b5a5c')
HIGH = 4.8
DADO = [(.030, 1.19), (.044, 1.196, .7), (.048, 1.208, 1.4), (.044, 1.252, .8), (.080, 1.270, 1.2), (.090, 1.286, 1.4), (.090, 1.302, 1.4), (.080, 1.313, 1.6), (0, 1.32, 1.3)]
SKIRT = [(.066, 0), (.066, .135), (.046, .165, 1.5), (.030, .198, 1.0)]
BASE = [(0, 0), (-.012, .020, 1.6), (-.042, .014, 1.1), (-.062, .003, .6)]
BOLD = BASE + [(-.112, .016, 1.35)]


# ---------------------------------------------------------------- helpers
def shifted(profile, dz, scale=1.0): return [(dz + z * scale, *rest) for z, *rest in profile]


def panel(p, w, h, x, y, F, tone=WOOD, line=None, s=1.0, cap=1.1, form=BASE, grown=4):
    """A raised and fielded panel on the plane z = F. The field is one board: growth rings along its long side."""
    seed = round(x * 7 + y * 3 + F * 5)
    arched = line is not None and form is BASE and len(line) > 4  # as `arch` gives it: two corners below, then the curve from right to left
    plain_ = not Kit.figured or form is not BASE or (line is not None and not arched)
    with p.of(seed): p.sweep(line or rect(w, h, x, y), [(o * s, F + z, *t) for o, z, *t in form], tone, cap=cap if plain_ else False)
    if plain_: return
    a, b, z = w / 2 + form[-1][0] * s, h / 2 + form[-1][0] * s, F + form[-1][1]
    if arched:
        ring = inset(line, form[-1][0] * s); foot, bend = ring[0][1], ring[2:][::-1]
        over = lambda u: float(np.interp(u, [q[0] for q in bend], [q[1] for q in bend]))
        grown_ = rings(bend[0][0], bend[-1][0], 6, seed); tone_at = lambda u: float(np.interp(u, [g[0] for g in grown_], [g[1] for g in grown_]))
        grown_ = sorted(grown_ + [(q[0], tone_at(q[0])) for q in bend[1:-1] if min(abs(q[0] - g[0]) for g in grown_) > .002])
        veneer(p, [(u, foot) for u, _ in grown_], [(u, over(u)) for u, _ in grown_], z, tone * cap, [m for _, m in grown_], seed)
    elif w < 1.6 * h: lumber(p, rings(x - a, x + a, grown, seed), (y - b, y + b), z, tone * cap, seed)
    else: lumber(p, (x - a, x + a), rings(y - b, y + b, grown, seed), z, tone * cap, seed)


def rosette(p, x, y, z, r, tone=EDGE, n=8):
    line = [(x + r * (1 if k % 2 else .62) * math.cos(a), y + r * (1 if k % 2 else .62) * math.sin(a)) for k, a in ((k, k / (2 * n) * math.tau) for k in range(2 * n))]
    p.sweep(line, [(0, z), (-.2 * r, z + .30 * r, 1.5)], tone, cap=1.15)


def lathe_(p, profile, tone, sides=16, half=False, x=0, z=0):
    """Turned on a standing axis, for whole and half columns; `tone` may be a function of (angle, height)."""
    a0, a1 = (-PI / 2, PI / 2) if half else (-PI, PI)
    n = sides // 2 if half else sides
    turn = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    shade = tone if callable(tone) else lambda a, y: tone
    p.grid([[(x + r * math.sin(a), y, z + r * math.cos(a)) for a in turn] for r, y, *_ in profile], lambda i, j: shade(turn[j], profile[i][1]) * (profile[i][2] if len(profile[i]) > 2 else 1))


def carved(p, pts, z, high, tone, cap=1.1, slope=.006):
    """A cut-out in low relief; takes its outline in either direction."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0: pts = pts[::-1]
    p.sweep(pts, [(0, z), (-slope, z + high, 1.4)], tone, cap=cap)


def leaf2(p, pts, tone):
    """A leaf seen from both sides."""
    p.face(pts, tone); p.face(pts[::-1], [t * .7 for t in tone[::-1]] if isinstance(tone, list) else tone * .7)


def fluted(p, x, F, lo=1.43, hi=3.72, w=.34, d=.08):
    """Flat pilaster on the plane z = F, the kit's own order at a smaller depth."""
    p.wrap([(.03, 0), (.03, .20), (0, .235, 1.5)], w, d, DARK * 1.2, x, F)
    p.wrap([(0, .23), (0, 1.19), (.030, 1.27, 1.3), (.030, 1.305, 1.4), (-.02, 1.33, 1.5)], w, d, WOOD, x, F)
    panel(p, .24, .74, x, .72, F + d, WOOD, s=.6)
    p.wrap([(.02, 1.32), (.02, 1.37), (0, 1.40, 1.5)], w - .04, d - .015, EDGE, x, F)
    q, e = w / 2 - .02, F + d - .015
    cut = [(-q, F, 1), (-q, e, 1.1)]
    for u in (-.112, .022): cut += [(u, e, 1.3), (u + .018, e - .024, .5), (u + .072, e - .024, .5), (u + .090, e, 1.3)]
    cut += [(q, e, 1.1), (q, F, 1)]
    for a, b in zip(cut, cut[1:]): p.face([(x + a[0], lo - .03, a[1]), (x + b[0], lo - .03, b[1]), (x + b[0], hi, b[1]), (x + a[0], hi, a[1])], [WOOD * 1.12 * t for t in (a[2], b[2], b[2], a[2])])
    p.wrap([(0, hi, .7), (.016, hi + .02, 1.6), (0, hi + .045, .8), (.030, hi + .34, 1.2), (.030, hi + .39, 1.5)], w - .04, d - .015, DARK * 1.2, x, F)
    shell(p, x, hi + .06, F + d - .012, .24, EDGE * 1.1, 5, 74, .22)
    for s in (-1, 1): p.stud(x + s * .115, hi + .315, F + d - .005, .050, EDGE * 1.2, .6)


def crown(p, x0, x1, F, ends='', step=.70):
    """The hall's cornice, drawn flatter."""
    p.run(shifted([(0, 4.30), (.022, 4.30, .7), (.032, 4.32, 1.5), (.018, 4.335, .7), (.018, 4.52, .9), (.045, 4.62, .6), (.075, 4.64, 1.5), (.090, 4.70, .9), (.130, 4.765, 1.3), (.130, 4.80, 1.3)], F), x0, x1, WOOD, ends)
    n = round((x1 - x0) / step)
    for k in range(n):
        x = x0 + (k + .5) * (x1 - x0) / n
        p.block(.20, .07, .05, x, 4.578, F + .062, EDGE * (.95 + .1 * (k % 2)), 'BT')


def cartouche(p, x, y, z, s=1.0):
    """Carved in the middle of a tall panel: a mirror-black oval in a rim, a shell above, a drop below."""
    p.sweep(oval(.44 * s, .60 * s, 8, x, y), [(0, z), (-.020 * s, z + .034 * s, 1.6), (-.055 * s, z + .008 * s, .7)], EDGE, cap=.42)
    shell(p, x, y + .30 * s, z, .20 * s, EDGE * 1.1, 5, 80, .8); p.stud(x, y - .40 * s, z, .05 * s, EDGE, .5, .10 * s)


def crest(p, x, y, z, s=1.0, tone=GOLD * .9):
    keep = p.mat; p.mat = 'brass'; keyhole(p, x, y, z, s, tone); p.mat = keep


# ---------------------------------------------------------------- dividing walls
def divider():
    p = Kit('divider', 101)
    A, SP, R, F, X, n = 2.3, 2.75, 1.0, .22, 5.25, 12
    top = [(A * math.cos(a), SP + R * math.sin(a)) for a in (k / n * PI for k in range(n + 1))]
    edge = [(A, 0)] + top + [(-A, 0)]
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            for s in (-1, 1):
                x0, x1 = sorted((s * A, s * X))
                p.grid([[(x0 + (x1 - x0) * i / 2, y, F) for i in range(3)] for y in (0, 1.25, SP, 4.31)], lambda j, i: WOOD * 1.15)
                fluted(p, s * 2.80, F)
                x0, x1 = sorted((s * 3.01, s * X))
                p.run(shifted(SKIRT, F - .03), x0, x1, DARK * 1.2); p.run(shifted(DADO[:1] + DADO[3:5] + DADO[6:], F - .03), x0, x1, WOOD * 1.1)
                for c in (3.62, 4.70):
                    panel(p, .94, .80, s * c, .70, F); p.sweep(oval(.17, .26, 6, s * c, .70), [(0, F + .003), (-.016, F + .016, 1.6)], DARK, cap=.9)
                panel(p, 2.0, 2.50, s * 4.16, 2.78, F, WOOD, arch(2.0, 2.50, s * 4.16, 1.53, 4, .42))
                cartouche(p, s * 4.16, 2.88, F + .003, 1.25)
                p.mat = 'brass'
                for k in range(6): p.stud(s * (3.18 + k * .36), 1.232, F + .014, .020, GOLD, .9, .015)
                p.mat = 'walnut'
            for (a, b), (c, d) in zip(top, top[1:]): p.face([(a, b, F), (a, 4.31, F), (c, 4.31, F), (c, d, F)], WOOD * 1.25)
            p.sweep(edge, [(.19, F), (.185, F + .045, 1.4), (.060, F + .030, 1.0), (.045, F + .052, 1.4), (0, F + .040, 1.2), (0, F - .02, .8)], WOOD * 1.1, False)
            crown(p, -X, X, F)
            # The head over the arch: a keystone that carries the crest, scrolls running out along the curve.
            p.sweep([(-.13, 3.76), (.13, 3.76), (.20, 4.27), (-.20, 4.27)], [(0, F), (0, F + .060), (-.018, F + .080, 1.5)], EDGE, cap=1.1)
            crest(p, 0, 4.03, F + .078, .95)
            for s in (-1, 1):
                p.pipe(spiral(s * .42, 4.08, .115, s, 1, 1.1, 6, F + .02, [(.20, -.03), (.55, -.17), (.95, -.42)]), fat(.036, .2), EDGE * 1.1, 3)
                shell(p, s * 1.93, 3.80, F, .26, EDGE, 6, 80, .7)
    # Jambs and the plain underside.
    for s in (-1, 1):
        with p.moved((s * A, 0, 0), (0, -90 * s, 0)):
            quad(p, -F, F, 0, SP, 0, WOOD * .9)
            for y, h in ((.72, .84), (2.02, 1.30)): p.sweep(rect(.30, h, 0, y), [(0, 0), (-.012, .012, 1.6), (-.030, .002, .6)], WOOD, cap=1.0)
    for (a, b), (c, d) in zip(top, top[1:]): p.face([(a, b, F), (c, d, F), (c, d, -F), (a, b, -F)], WOOD * .7)
    return p.done(.45)


def divider_b():
    p = Kit('divider_b', 102)
    X, F, M, R, SP, lin = 5.25, .20, 1.73, .76, 3.42, 3.42
    n = 12
    top = [(M * math.cos(a), SP + R * math.sin(a)) for a in (k / n * PI for k in range(n + 1))]
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            for s in (-1, 1):
                x0, x1 = sorted((s * 3.74, s * X))
                p.grid([[(x0 + (x1 - x0) * i / 2, y, F) for i in range(3)] for y in (0, 1.25, lin, 4.31)], lambda j, i: WOOD * 1.15)
                x0, x1 = sorted((s * M, s * 3.74)); quad(p, x0, x1, lin, 4.31, F, WOOD * 1.25)
                a, b = sorted((s * 3.74, s * X))
                p.run(shifted(SKIRT, F - .03), a, b, DARK * 1.2); p.run(shifted(DADO[:1] + DADO[3:5] + DADO[6:], F - .03), a, b, WOOD * 1.1)
                panel(p, 1.06, .80, s * 4.56, .70, F); panel(p, 1.06, 1.80, s * 4.56, 2.40, F, WOOD, arch(1.06, 1.80, s * 4.56, 1.48, 4, .30))
                p.sweep(oval(.17, .26, 6, s * 4.56, .70), [(0, F + .003), (-.016, F + .016, 1.6)], DARK, cap=.9)
                cartouche(p, s * 4.56, 2.44, F + .003, .92)
                # entablature over the side openings, and a carved wheel above it
                a, b = sorted((s * (M + .02), s * X))
                p.run(shifted([(0, lin), (.030, lin + .01, .8), (.030, lin + .10, 1.1), (.070, lin + .16, 1.4), (0, lin + .18, 1.3)], F), a, b, WOOD * 1.1, 'L' if s > 0 else 'R')
                p.sweep(oval(.52, .52, 10, s * 2.95, 3.96), [(0, F), (-.03, F + .035, 1.6), (-.06, F + .008, .6)], EDGE, cap=.55)
                p.stud(s * 2.95, 3.96, F + .008, .15, EDGE * 1.1, .4)
                p.sweep(rect(.90, .50, s * 4.56, 3.96), [(0, F), (-.014, F + .020, 1.6), (-.05, F + .006, .7)], WOOD, cap=1.1)
            for (a, b), (c, d) in zip(top, top[1:]): p.face([(a, b, F), (a, 4.31, F), (c, 4.31, F), (c, d, F)], WOOD * 1.25)
            p.sweep(top, [(.15, F), (.140, F + .045, 1.4), (.040, F + .026, 1.0), (0, F + .040, 1.4), (0, F, .6)], WOOD * 1.1, False)
            p.sweep([(-.10, SP + R + .01), (.10, SP + R + .01), (.15, 4.42), (-.15, 4.42)], [(0, F), (0, F + .10), (-.018, F + .12, 1.5)], EDGE, cap=1.1)
            crest(p, 0, 4.30, F + .118, .55)
            crown(p, -X, X, F)
            for s in (-1, 1): shell(p, s * 1.52, 4.02, F, .22, EDGE, 5, 80, .7)
    for (a, b), (c, d) in zip(top, top[1:]): p.face([(a, b, F), (c, d, F), (c, d, -F), (a, b, -F)], WOOD * .7)
    for s in (-1, 1):
        a, b = sorted((s * M, s * 3.74))
        p.face([(a, lin, -F), (b, lin, -F), (b, lin, F), (a, lin, F)], WOOD * .6)
        with p.moved((s * 3.74, 0, 0), (0, -90 * s, 0)):
            quad(p, -F, F, 0, lin, 0, WOOD * .85)
            p.sweep(rect(.26, 1.84, 0, 2.34), [(0, 0), (-.012, .012, 1.6), (-.030, .002, .6)], WOOD, cap=1.0)
        # a slim column on its pedestal
        c = s * 1.90
        with p.stand(c, 0, 0):
            p.sweep(rect(.30, .30), [(.02, 0), (.02, .14), (0, .16, 1.5), (0, .86), (.02, .89, 1.4), (.02, .94, 1.5), (-.03, .95, 1.4)], WOOD * 1.1, cap=1.2)
            p.sweep(rect(.24, .24), [(-.02, 3.24), (.03, 3.32, 1.4), (.03, lin, 1.2)], WOOD * 1.1)
        spindle(p, c, .95, 0, [(.12, 0), (.125, .03, 1.4), (.088, .08, .8), (.092, .55, 1.1), (.070, 2.08, 1.0), (.118, 2.29, 1.4)], EDGE * .85, 9)
        p.mat = 'brass'
        for y, r in ((1.50, .104), (2.98, .092)): spindle(p, c, y, 0, [(r - .015, -.02), (r + .008, 0, 1.5), (r - .015, .02, 1.1)], GOLD, 9)
        p.mat = 'walnut'
        # the balustrade
        a, b = sorted((s * 2.06, s * 3.74))
        for turn in (0, 180):
            with p.moved(rot=(0, turn, 0)):
                u, v = (a, b) if not turn else (-b, -a)
                p.run([(.10, 0), (.10, .12, 1.0), (0, .17, 1.5)], u, v, DARK * 1.3)
                p.run([(0, .84, .6), (.05, .845, .7), (.075, .88, 1.3), (.05, .94, 1.6), (0, .945, 1.4)], u, v, EDGE * .95)
        for k in range(5): spindle(p, s * (2.06 + (k + .5) * 1.68 / 5), .165, 0, [(.050, 0), (.034, .08, .8), (.078, .24, 1.3), (.032, .50, .9), (.052, .68, 1.2)], WOOD * 1.15, 4)
    return p.done(.45)


# ---------------------------------------------------------------- the screen
def screen():
    p = Kit('screen', 103)
    D = .08
    def T(x):  # height of the top rail: a swan's neck from the wall down to the post
        t = min(1, max(0, (x - .34) / 2.6)); return 4.52 - 1.94 * (t * t * (3 - 2 * t))
    bays = [(.34, 1.13), (1.25, 2.04), (2.16, 2.88)]
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            g = -1 if turn else 1
            seg = lambda a, b: sorted((g * a, g * b))
            x0, x1 = seg(.30, 2.88)
            quad(p, x0, x1, .15, 1.25, D, WOOD)
            p.run(shifted([(.08, 0), (.08, .135), (.050, .160, 1.5), (0, .19, 1.1)], D), x0, x1, DARK * 1.2)
            p.run(shifted(DADO, D - .03), x0, x1, WOOD * 1.1)
            for a, b in bays:
                c = g * (a + b) / 2
                panel(p, b - a - .06, .82, c, .69, D); p.sweep(oval(.15, .24, 8, c, .69), [(0, D + .016), (-.016, D + .026, 1.6)], DARK, cap=.9)
            p.mat = 'brass'
            for k in range(10): p.stud(g * (.42 + k * .265), 1.232, D + .014, .018, GOLD, .9, .014)
            p.mat = 'walnut'
            # top rail, both its lips
            xs = [.30 + 2.72 * k / 13 for k in range(14)]
            for a, b in zip(xs, xs[1:]):
                a, b = seg(a, b); ya, yb = T(abs(a)), T(abs(b))
                for (l0, z0, t0), (l1, z1, t1) in zip(((-.16, .05, .7), (-.10, .09, 1), (.02, .10, 1), (.06, .05, 1)), ((-.10, .09, 1.4), (.02, .10, 1.0), (.06, .05, 1.6), (.06, 0, 1.3))):
                    p.face([(a, ya + l0, z0), (b, yb + l0, z0), (b, yb + l1, z1), (a, ya + l1, z1)], WOOD * 1.15 * t1)
            # carved scrolls ride on the rail
            p.pipe(spiral(g * .56, 4.60, .125, g, 1, 1.2, 8, .03, [(.18, -.10), (.44, -.36)]), fat(.040, .3), EDGE * 1.1, 4)
    for a, b in bays:
        for x in (a - .06, b + .06):
            if .4 < x < 2.8 and abs(x - a) < .1: p.block(.12, T(x) - 1.42, .14, x, (T(x) + 1.22) / 2, 0, WOOD * 1.1, 'TD')
        tracery(p, a, b, 1.32, T)
    # against the wall
    p.block(.34, HIGH, .28, .17, HIGH / 2, 0, WOOD, 'LTD')
    for turn in (0, 180):
        with p.moved((.17, 0, 0), (0, turn, 0)):
            p.sweep(rect(.20, .74, 0, .72), [(0, .14), (-.012, .156, 1.6), (-.03, .142, .6)], WOOD, cap=1.1); p.sweep(rect(.20, 2.5, 0, 2.78), [(0, .14), (-.012, .156, 1.6), (-.03, .142, .6)], WOOD, cap=1.1)
    with p.stand(.17, 0, 0): p.sweep(rect(.34, .28), [(.0, 0), (.05, 0), (.05, .18), (0, .21, 1.5)], DARK * 1.2); p.sweep(rect(.34, .28), [(0, 4.34), (.05, 4.40, 1.4), (.05, 4.46, 1.2), (0, 4.50, 1.5)], WOOD * 1.1)
    # the post
    c = 3.075
    with p.stand(c, 0, 0):
        p.sweep(rect(.38, .38), [(.035, 0), (.035, .17), (.01, .20, 1.5), (0, .21), (0, 1.18), (.03, 1.22, 1.4), (.03, 1.29, 1.3), (-.02, 1.32, 1.5)], WOOD * 1.1, cap=1.2)
        p.turn([(.15, 1.32), (.16, 1.36, 1.4), (.10, 1.41, .8), (.125, 1.60, 1.3), (.135, 1.72, 1.4), (.085, 2.02, .9), (.095, 2.30, 1.1), (.085, 2.34, .7), (.14, 2.42, 1.4), (.14, 2.47, 1.5), (.09, 2.50)], EDGE * .9, 10)
        p.sweep(rect(.26, .26), [(-.03, 2.48), (0, 2.51, 1.4), (0, 2.60, 1.2), (.025, 2.63, 1.5), (-.04, 2.66, 1.4)], WOOD * 1.1, cap=1.2)
        p.mat = 'brass'
        p.turn([(.06, 2.655), (.065, 2.68, 1.4), (.030, 2.70, .8), (.085, 2.755, 1.2), (.095, 2.80, 1.5), (.070, 2.86, 1.3), (.020, 2.89, .9), (.026, 2.91, 1.5), (0, 2.96, 1.5)], GOLD, 10)
        for z in (1.41, 2.32): p.turn([(.09, z - .02), (.116, z, 1.5), (.09, z + .02, 1.1)], GOLD, 10)
        p.mat = 'walnut'
    for turn in (0, 90, 180):
        with p.moved((c, 0, 0), (0, turn, 0)): p.sweep(rect(.25, .78, 0, .70), [(0, .19), (-.012, .206, 1.6), (-.03, .192, .6)], WOOD, cap=1.1)
    return p.done(.4)


def tracery(p, x0, x1, y0, T, rise=.58):
    """Leaded lights: a diamond lattice under the curved rail, some of its panes still holding coloured glass."""
    m = 2; step = (x1 - x0) / m
    roof = lambda x: T(x) - .10
    def clip(f, t0, t1):
        pts = [f(t0 + (t1 - t0) * k / 60) for k in range(61)]
        inside = [q for q in pts if x0 - 1e-6 <= q[0] <= x1 + 1e-6 and y0 <= q[1] <= roof(q[0])]
        return (inside[0], inside[-1]) if len(inside) > 1 else None
    tall = max(roof(x0), roof(x1)) - y0
    for k in range(-int(tall / rise) - 1, m + int(tall / rise) + 1):
        for lean in (1, -1):
            got = clip(lambda y: (x0 + step * (k + lean * (y - y0) / rise), y), y0, y0 + tall)
            if not got: continue
            (ax, ay), (bx, by) = got
            u = Vector((bx - ax, by - ay)).normalized() * .013
            q = [(ax + u.y, ay - u.x), (bx + u.y, by - u.x), (bx - u.y, by + u.x), (ax - u.y, ay + u.x)]
            for z, way in ((.016, 1), (-.016, -1)): p.face([(x, y, z) for x, y in q][::way], EDGE * .9)
    p.mat = 'brass'
    for i in range(2 * m + 1):
        for j in range(1, int(2 * tall / rise) + 1):
            if (i + j) % 2 == 0: continue
            cx, cy = x0 + step * i / 2, y0 + rise * j / 2
            pts = [(cx, cy - rise / 2), (cx + step / 2, cy), (cx, cy + rise / 2), (cx - step / 2, cy)]
            if any(x < x0 - 1e-6 or x > x1 + 1e-6 or y < y0 - 1e-6 or y > roof(min(x1, max(x0, x))) for x, y in pts) or rng.random() < .16: continue
            tone = (WINE * 1.9, AMBER, ENAMEL * 1.8, SEA * 1.2, WINE * 1.9)[(i * 3 + j * 2) % 5]
            for z, way in ((.004, 1), (-.004, -1)): p.face([(x, y, z) for x, y in pts][::way], [tone * .7, tone * 1.1, tone * 1.5, tone * .9][::way])
    p.mat = 'walnut'


# ---------------------------------------------------------------- columns
def order(name, seed, half):
    """A polished marble column; the half one is the same cut through its axis."""
    p = Kit(name, seed)
    plan_ = (lambda w: rect(w, w)) if not half else (lambda w: rect(w, w / 2, 0, -w / 4))
    n = 14
    stone = lambda a, y: MARBLE * (1.15 + .9 * fuzz(2.2 * math.sin(a), 2.2 * math.cos(a) + y * .9, 3.0))
    with p.stand(): p.sweep(plan_(.94), [(0, 0), (0, .15), (-.02, .175, 1.6)], IRON * 1.1, cap=1.3)
    lathe_(p, [(.43, .17), (.455, .23, 1.5), (.40, .285, 1.0), (.345, .32, .7), (.375, .38, 1.5), (.31, .43, 1.0)], IRON * 1.6, n, half)
    p.mat = 'brass'
    lathe_(p, [(.30, .425), (.332, .46, 1.5), (.28, .50, .9)], GOLD, n, half)
    lathe_(p, [(.277, .49), (.281, 1.05), (.281, 1.65), (.278, 2.25), (.270, 2.85), (.258, 3.45), (.250, 3.80)], stone, n, half)
    # veins that wander round the shaft and branch
    girth = lambda y: float(np.interp(y, (.49, 1.05, 1.65, 2.25, 2.85, 3.45, 3.80), (.277, .281, .281, .278, .270, .258, .250)))
    def at_(a, y):  # on the flat faces between the edges, a hair proud of them
        k = 2 * PI / n; m = (math.floor(a / k) + .5) * k; r = girth(y) * math.cos(k / 2) / math.cos(a - m) + .0022
        return (r * math.sin(a), y, r * math.cos(a))
    k = 2 * PI / n
    for v in range(3 if half else 6):
        a, y, way = (rng.randint(-3, 0) * k if half else (v * 2.33 % n - n / 2) // 1 * k), rng.uniform(.6, 2.5), 1 if v % 3 else -1
        if half and way < 0: a = 2 * k
        w = [.002, .010, .021, .012, .016, .002]
        line = [(a, y)]
        for q in range(5): a += way * k * (.5 if q in (1, 2) else 1); y += rng.uniform(.10, .36); line.append((a, y))  # corners fall on the edges of the shaft or the middle of a face
        for (a0, y0), (a1, y1), w0, w1 in zip(line, line[1:], w, w[1:]):
            q = [at_(a0 + way * 1e-4, y0 - w0), at_(a1 - way * 1e-4, y1 - w1), at_(a1 - way * 1e-4, y1 + w1), at_(a0 + way * 1e-4, y0 + w0)]
            if max(abs(a0), abs(a1)) < PI / 2 + .01 or not half: p.face(q[::way], VEIN * .75, False)
    lathe_(p, [(.245, 3.79), (.284, 3.825, 1.5), (.24, 3.87, .9)], GOLD, n, half)
    p.mat = 'walnut'
    lathe_(p, [(.235, 3.86), (.255, 4.12, .8), (.37, 4.37, 1.2)], DARK * 1.1, n, half)
    for k_ in range(8):
        a = k_ * 45
        if half and 90 < a < 270: continue
        with p.moved((0, 3.88, 0), (0, a, 0)), p.moved((0, 0, .235), (14, 0, 0)): shell(p, 0, 0, 0, .27, EDGE * 1.15, 4, 58, 1.4)
    for a in (45, 135, 225, 315):  # volutes under the corners
        if half and 90 < a < 270: continue
        with p.moved(rot=(0, a, 0)), p.moved(rot=(0, -90, 0)): p.pipe(spiral(.435, 4.255, .095, 1, -1, 1.1, 6, 0, [(-.10, .035)]), fat(.046, .7), EDGE * 1.2, 3)
    with p.stand():
        p.sweep(plan_(.84), [(-.12, 4.36, .6), (0, 4.375, .7), (.04, 4.46, 1.4), (-.03, 4.50, 1.4)], WOOD * 1.1)
        p.sweep(plan_(.74), [(0, 4.49), (0, 4.8)], WOOD)
    return p.done(.4)


def column(): return order('column', 104, False)
def half_column(): return order('half_column', 105, True)


# ---------------------------------------------------------------- the fireplace
def fireplace():
    p = Kit('fireplace', 106)
    stone, B = rgb('#33433d'), .36
    p.block(3.0, .05, .75, 0, .025, .375, stone * 1.1, 'BD')
    mouth = arch(1.36, 1.02, 0, .05, 8, .30)
    right = [(.68, .05), (1.36, .05), (1.36, 1.40), (0, 1.40)] + mouth[2:7][::-1]
    p.face([(x, y, B) for x, y in right], stone); p.face([(-x, y, B) for x, y in right[::-1]], stone)
    p.sweep(mouth, [(.13, B), (.13, B + .035, 1.2), (.10, B + .055, 1.6), (.03, B + .045, 1.2), (0, B + .015, 1.5), (0, .06, .4)], stone * 1.2)
    quad(p, -.70, .70, .05, 1.1, .062, IRON * .6)
    for s in (-1, 1):
        p.face([(s * 1.36, .05, B), (s * 1.36, .05, 0), (s * 1.36, 1.40, 0), (s * 1.36, 1.40, B)][::s], stone * .8)
        p.wrap([(.02, .05), (.02, .22), (0, .25, 1.6), (0, .27)], .30, .28, stone * 1.2, s * 1.17, B, top=1.3)
        spindle(p, s * 1.17, .27, B + .15, [(.12, 0), (.125, .03, 1.5), (.085, .07, .8), (.095, .14, 1.2), (.090, .55), (.075, .88), (.10, .92, 1.5), (.075, .95, .8), (.14, 1.08, 1.4)], stone * 1.5, 10)
    p.wrap([(-.04, 1.33, .5), (0, 1.34, .6), (.02, 1.40, 1.3), (.02, 1.44, 1.0), (.07, 1.48, 1.3), (.09, 1.53, 1.6), (.075, 1.56, 1.7)], 2.80, .655, stone * 1.1, top=1.5)
    p.face([(-1.36, 1.335, 0), (1.36, 1.335, 0), (1.36, 1.335, .66), (-1.36, 1.335, .66)], stone * .5)
    crest(p, 0, 1.22, B + .02, .9)
    for s in (-1, 1): p.pipe(spiral(s * .24, 1.20, .055, s, 1, 1.1, 7, B + .01, [(.10, .02), (.28, .06), (.48, -.02)]), fat(.018), stone * 2.2, 3)
    # overmantel
    C = .26
    quad(p, -1.25, 1.25, 1.55, 4.42, C, WOOD)
    for s in (-1, 1):
        p.face([(s * 1.25, 1.55, C), (s * 1.25, 1.55, 0), (s * 1.25, 4.42, 0), (s * 1.25, 4.42, C)][::s], WOOD * .8)
        p.wrap([(.025, 1.56), (.025, 1.70), (0, 1.73, 1.5), (0, 3.52), (.02, 3.54, 1.5), (.02, 3.58, 1.3), (0, 3.60, .8), (.02, 3.74, 1.2), (.04, 3.78, 1.5), (-.02, 3.80, 1.3)], .20, .10, WOOD * 1.1, s * 1.08, C)
        p.sweep(rect(.12, 1.62, s * 1.08, 2.62), [(0, C + .10), (-.010, C + .114, 1.6), (-.026, C + .100, .6)], WOOD, cap=1.1)
        shell(p, s * 1.08, 3.62, C + .10, .13, EDGE * 1.1, 5, 74, .8)
    p.sweep(rect(1.84, 1.50, 0, 2.66), [(0, C), (0, C + .05, .8), (-.015, C + .075, 1.6), (-.05, C + .070, 1.4), (-.07, C + .040, .7), (-.09, C + .045, 1.4), (-.10, C + .012, .5)], WOOD * 1.15)
    hunt(p, 2.66, C + .012)
    p.wrap([(0, 3.80, .7), (.03, 3.82, 1.5), (.03, 3.88, 1.1), (.05, 3.91, 1.5), (-.05, 3.93, 1.3)], 2.42, C + .08, WOOD * 1.1)
    for s in (-1, 1): p.pipe(spiral(s * .36, 4.10, .10, s, 1, 1.2, 9, C + .03, [(.18, .02), (.42, -.06), (.74, -.10)]), fat(.034, .2), EDGE * 1.1, 4)
    shell(p, 0, 3.97, C + .01, .30, EDGE * 1.1, 8, 84, .8)
    p.wrap([(0, 4.38, .7), (.03, 4.40, 1.5), (.02, 4.43, .7), (.02, 4.53, .9), (.06, 4.56, 1.4), (.06, 4.62, .5), (.12, 4.64, 1.4), (.15, 4.70, 1.0), (.21, 4.765, 1.3), (.21, 4.80, 1.4)], 2.50, C, WOOD)
    for k in range(13): p.block(.09, .06, .05, -1.14 + k * .19, 4.59, C + .085, EDGE * (.95 + .1 * (k % 2)), 'BT')
    # the basket and what is left of the fire
    p.mat = 'brass'
    for s in (-1, 1):
        spindle(p, s * .44, .05, .34, [(.06, 0), (.030, .04, 1.2), (.024, .22), (.034, .26, 1.4), (.050, .31, 1.5), (0, .37, 1.4)], GOLD * .9, 7)
        spindle(p, s * .44, .05, .13, [(.03, 0), (.024, .22), (0, .30, 1.4)], IRON * 1.5, 5)
    p.mat = 'walnut'
    for y in (.13, .24): p.pipe([(-.44, y, .13), (-.44, y, .34), (.44, y, .34), (.44, y, .13)], .012, IRON * 1.7, 4)
    for k in range(7): p.pipe([(-.33 + k * .11, .10, .30), (-.33 + k * .11, .27, .355)], .009, IRON * 1.7, 3)
    p.face([(-.42, .125, .34), (.42, .125, .34), (.42, .125, .12), (-.42, .125, .12)], BLACK * 2)
    for k in range(14):
        x, z, r = -.36 + .72 * ((k * .618) % 1), rng.uniform(.17, .29), rng.uniform(.042, .066)
        p.mat = 'glow-fire' if k % 3 else 'walnut'
        with p.moved((x, .165 + .045 * (k % 2), z), (rng.uniform(0, 90), rng.uniform(0, 90), 0)): p.globe(0, 0, 0, r, BLACK * 2, 5, 3, .8)
    p.mat = 'walnut'
    with p.moved((-.02, .275, .23), (0, 12, 8)), p.moved(rot=(0, 90, 0)): p.turn([(0, -.36, 1.5), (.045, -.35, 1.3), (.055, -.10), (.048, .30, .8), (0, .34, .5)], rgb('#1c1411'), 7)
    return p.done(.4, .22, [((0, .30, .42), np.array([1.6, .55, .18]), 1.5, 1.1)])


def hunt(p, y, z):
    """The carving over the fire: a stag on its hind legs takes aim, and the hunter runs."""
    with p.moved((0, y, z)):
        W_, H_ = .82, .65
        sheet(p, -W_, W_, -H_, H_, 0, 8, 6, lambda u, v: DARK * (.55 + .5 * v + .25 * fuzz(u * 4, v * 4, 2)))
        carved(p, [(-W_, -H_), (W_, -H_), (W_, -.30), (.55, -.24), (.20, -.33), (-.20, -.30), (-.55, -.36), (-W_, -.28)], 0, .018, WOOD * .8, 1.0)
        carved(p, [(-W_, -H_), (W_, -H_), (W_, -.44), (.40, -.42), (-.10, -.47), (-.50, -.42), (-W_, -.45)], .018, .018, WOOD, 1.1)
        for x, s, b in ((-.70, 1.0, -.36), (.74, 1.12, -.34), (-.16, .72, -.31), (.10, .6, -.31)):  # firs
            for k in range(3): carved(p, [(x - (.13 - .03 * k) * s, b + (.10 + .20 * k) * s), (x + (.13 - .03 * k) * s, b + (.10 + .20 * k) * s), (x, b + (.42 + .20 * k) * s)], .004 + .006 * k, .012, WOOD * .75, 1.0)
        q = .036; t = EDGE * 1.05
        p.at, home = p.at @ Matrix.Translation((.47, -.45, 0)) @ Matrix.Diagonal((.90, .90, 1, 1)) @ Matrix.Translation((-.47, .45, 0)), p.at
        stag = [(.32, -.45), (.40, -.45), (.42, -.20), (.47, -.12), (.52, -.24), (.54, -.45), (.62, -.45), (.62, -.18), (.63, .02), (.59, .18), (.52, .29), (.48, .37), (.39, .37), (.37, .24), (.35, .08), (.345, -.04), (.355, -.18)]
        carved(p, stag, q - .02, .050, t, 1.0, .014)
        carved(p, [(.48, .35), (.51, .45), (.47, .52), (.39, .515), (.26, .445), (.235, .405), (.27, .38), (.38, .37)], q - .01, .055, t * 1.1, 1.05, .012)
        carved(p, [(.49, .47), (.59, .52), (.52, .43)], q - .01, .050, t, 1.0, .008)
        p.stud(.415, .468, q + .044, .011, BLACK, .8)
        for s in (0, 1):
            o = q + .02 + .018 * s; dx = .035 * s
            p.pipe([(.43 + dx, .50, o), (.50 + dx * 2.6, .60, o), (.45 + dx * 3.2, .73, o)], lambda t_: .015 - .008 * t_, t * 1.3, 3)
            p.pipe([(.465 + dx * 1.8, .55, o), (.37 + dx * 1.6, .66, o)], lambda t_: .012 - .006 * t_, t * 1.3, 3)
        p.pipe([(.54, .205, q + .052), (.40, .235, q + .058), (-.02, .275, q + .046)], lambda t_: .018 - .010 * min(1, t_ * 1.4), IRON * 2.2, 4)
        p.pipe([(.53, .22, q + .030), (.44, .10, q + .062), (.34, .215, q + .066)], .024, t * 1.15, 4)
        p.pipe([(.42, .24, q + .036), (.28, .13, q + .056), (.18, .235, q + .062)], .022, t, 4)
        p.at = home
        # the hunter, his hat already gone
        c = EDGE * .9
        carved(p, [(-.51, .05), (-.44, .10), (-.36, .09), (-.32, -.02), (-.30, -.15), (-.18, -.17), (-.25, -.22), (-.44, -.23), (-.53, -.08)], q - .02, .048, c, 1.05, .014)
        carved(p, [(-.455, .06), (-.385, .06), (-.385, .13), (-.455, .13)], q - .02, .040, t, 1.0)
        p.sweep(oval(.120, .145, 8, -.410, .185), [(0, q - .01), (-.018, q + .040, 1.3)], t * 1.15, cap=1.1)
        p.stud(-.375, .195, q + .036, .010, BLACK, .6); p.stud(-.362, .158, q + .034, .012, BLACK, .6, .018)
        for line, r in (([(-.41, -.19), (-.55, -.23), (-.59, -.38), (-.67, -.39)], .034), ([(-.33, -.19), (-.21, -.29), (-.07, -.24), (-.05, -.17)], .034), ([(-.48, .05), (-.60, .10), (-.68, .04)], .026), ([(-.37, .06), (-.26, .00), (-.20, .11)], .026)):
            p.pipe([(a, b, q + .018) for a, b in line], r, c * 1.1, 4)
        carved(p, [(-.29, .30), (-.13, .34), (-.15, .37), (-.18, .365), (-.20, .43), (-.27, .41), (-.26, .345), (-.30, .33)], q - .02, .030, c, 1.1)


# ---------------------------------------------------------------- the billiard room
def billiard():
    p = Kit('billiard', 107)
    w, l, top = 1.8, 3.2, .88
    with p.stand():
        o = lambda d: rect(w - 2 * d, l - 2 * d)
        p.sweep(rect(w, l), [(-.17, .56, .5), (-.13, .565, .6), (-.12, .60, 1.3), (-.12, .70, 1.0), (-.06, .74, 1.4), (-.01, .77, 1.2), (0, .79, 1.4), (0, .86, 1.0), (-.012, .88, 1.6), (-.115, .88, 1.3)], WOOD * 1.05)
        p.sweep(o(.115), [(0, .88, 1), (-.045, .872, 1.5), (-.060, .835, .6)], CLOTH * 1.1)
        iw, il = w - .35, l - .35
        sheet(p, -iw / 2, iw / 2, -il / 2, il / 2, .835, 8, 14, lambda u, v: CLOTH * (1.25 + .5 * fuzz(u * 4, v * 7, 1.0)) * (1 - .45 * max(abs(2 * u - 1) ** 6, abs(2 * v - 1) ** 10)))
        p.face([(x, y, .56) for x, y in o(.17)[::-1]], DARK * .4)
        # pockets: a black throat in a brass collar, a net below
        spots = [(sx * (w / 2 - .125), sy * (l / 2 - .125)) for sx in (-1, 1) for sy in (-1, 1)] + [(-(w / 2 - .095), 0), (w / 2 - .095, 0)]
        for x, y in spots:
            p.face([(x + .068 * math.cos(a), y + .068 * math.sin(a), .8835) for a in (k / 10 * math.tau for k in range(10))], BLACK * .4, False)
            p.mat = 'brass'
            with p.moved((x, y, 0)): p.turn([(.082, .878), (.084, .892, 1.3), (.072, .894, 1.5), (.064, .882, .8)], GOLD, 9)
            p.mat = 'walnut'
        for sx in (-1, 1):
            for k in (-3, -2, -1, 1, 2, 3):
                with p.moved((sx * (w / 2 - .055), k * l / 8, .8805)): p.face([(.010, 0, 0), (0, .018, 0), (-.010, 0, 0), (0, -.018, 0)], IVORY, False)
    for sx in (-1, 1):
        for sz in (-1, 0, 1):
            x, z = sx * .66, sz * 1.30
            spindle(p, x, 0, z, [(.055, 0, .8), (.075, .03, 1.4), (.055, .07, .8), (.060, .10, 1.2), (.105, .22, 1.4), (.115, .30, 1.3), (.070, .42, .9), (.090, .46, 1.5), (.090, .57, 1.1)], WOOD * 1.1, 7)
        for z in (-1.04, -.35, .35, 1.04):
            with p.moved((sx * (w / 2 - .12), .65, z), (0, 90 * sx, 0)): p.sweep(rect(.52, .075), [(0, 0), (-.008, .012, 1.6), (-.02, .002, .6)], WOOD, cap=1.0)
    for s in (1, -1):
        with p.moved((0, .65, s * (l / 2 - .12)), (0, 0 if s > 0 else 180, 0)): p.sweep(rect(1.10, .075), [(0, 0), (-.008, .012, 1.6), (-.02, .002, .6)], WOOD, cap=1.0); crest(p, 0, 0, .002, .40)
    # a game somebody left; the cue ball has a keyhole in it
    p.mat = 'brass'
    r = .034
    for x, z, tone in ((-.05, .99, IVORY), (-.30, -.42, WINE * 1.5), (-.16, -.55, AMBER), (.05, -.38, INK * 1.6), (.34, -.80, RUST * 1.3), (-.44, -.95, BLACK * 1.5), (.08, -.70, ENAMEL * 1.6), (.46, .15, WINE * 1.5), (-.52, .30, IVORY * .95)):
        p.globe(x, .835 + r, z, r, tone, 7, 4)
    with p.moved((-.05, .835 + r, .99), (-40, 14, 0)): p.face([(a * .5, b * .5, r + .0012) for a, b in ((-.018, -.034), (.018, -.034), (.007, .004), (.020, .018), (0, .036), (-.020, .018), (-.007, .004))], BLACK, False)
    p.mat = 'walnut'
    a, b = Vector((.80, .905, .98)), Vector((-.46, .872, .36))
    p.pipe([a, a.lerp(b, .3), a.lerp(b, .32), a.lerp(b, .96)], lambda t: .016 - .009 * t, EDGE * 1.1, 6); p.pipe([a.lerp(b, .02), a.lerp(b, .28)], .0172, EBONY, 6); p.pipe([a.lerp(b, .955), b], .0074, IVORY, 6)
    # chalk: the cube on the rail, scuffs and a tally on the cloth
    p.block(.035, .030, .035, .845, .895, .52, rgb('#3f6f8a'), 'D')
    for x, z, long, turn in ((.12, .74, .16, 80), (.16, .70, .09, 60), (.02, .10, .30, 72), (-.20, -.10, .20, 40), (.40, -.30, .14, -30)):
        with p.moved((x, .8365, z), (0, turn, 0)): p.face([(-long / 2, 0, .003), (long / 2, 0, .001), (long / 2, 0, -.001), (-long / 2, 0, -.003)], IVORY * .55, False)
    for k in range(6):
        with p.moved((-.56 + k * .035, .8365, 1.10), (0, 84 if k != 5 else 20, 0)): p.face([(-.045 if k != 5 else -.12, 0, .003), (.045 if k != 5 else .12, 0, .003), (.045 if k != 5 else .12, 0, -.003), (-.045 if k != 5 else -.12, 0, -.003)], IVORY * .8, False)
    return p.done(.4, .25)


def billiard_lamp():
    p = Kit('billiard_lamp', 108)
    p.mat = 'brass'
    for s in (-1, 1):
        spindle(p, 0, 4.8, s * .55, [(.012, -.20), (.050, -.10, .9), (.090, -.03, 1.4), (.095, 0, 1.2)], GOLD, 10)
        p.pipe([(0, 4.70, s * .55), (0, 3.92, s * .55)], .011, GOLD, 5)
        p.pipe(curve([(0, 3.90, s * .55), (0, 4.02, s * .36), (0, 3.94, s * .20), (0, 3.98, s * .10)], 3), .010, GOLD, 4)
        spindle(p, 0, 3.86, s * .55, [(.018, -.03), (.040, .0, 1.4), (.040, .05, 1.3), (.014, .09)], GOLD, 7)
        spindle(p, 0, 3.86, s * .98, [(0, -.02), (.036, 0, 1.4), (.0, .05, 1.5)], GOLD, 6)
    p.pipe([(0, 3.87, -.97), (0, 3.87, .97)], .020, GOLD, 6)
    for z in (-.78, 0, .78):
        spindle(p, 0, 3.64, z, [(.018, .20), (.018, .08), (.055, .055, 1.4), (.060, .02, 1.2)][::-1], GOLD, 8)
        p.mat = 'walnut'
        spindle(p, 0, 3.45, z, [(.262, 0, 1.0), (.270, .012, 1.8), (.225, .085, 1.35), (.130, .185, 1.1), (.050, .225, .9)], rgb('#1f6a44'), 12)
        spindle(p, 0, 3.45, z, [(.045, .218, 1.0), (.125, .178, 1.0), (.219, .080, .95), (.262, .002, .8)], CREAM * 1.5, 12)
        p.mat = 'glow-lamp'; p.globe(0, 3.555, z, .062, PAGE, 7, 4); p.mat = 'brass'
    return p.done(.25, .35, [((0, 3.56, z), WARM, 1.0, .5) for z in (-.78, 0, .78)], .4)


# ---------------------------------------------------------------- the piano
def piano():
    p = Kit('piano', 109)
    E = EBONY * 1.15
    body = [(-.74, -.16), (.74, -.16), (.74, .28), (.69, .44), (.55, .57), (.36, .67), (.22, .80), (.08, .95), (-.12, 1.03), (-.36, 1.05), (-.58, .99), (-.70, .84), (-.74, .62)]
    with p.stand():  # third axis up, second away from the player
        p.sweep(body, [(-.05, .55, .5), (0, .58, 1.0), (0, .86, 1.25), (-.012, .88, 2.6), (-.045, .88, 1.8), (-.050, .77, .5)], E)
        p.face([(x * .935, .03 + y * .945, .775) for x, y in body], GOLD * .5); p.face([(x * .95, y, .555) for x, y in body[::-1]], E * .5)
        for k in range(14):  # strings
            x = -.60 + k * .088; far = .20 + .72 * ((13 - k) / 13) ** .8
            p.face([(x, -.08, .792), (x + .008, -.08, .792), (x + .008 - .10 * far, far, .792), (x - .10 * far, far, .792)], IVORY * .9, False)
        p.mat = 'brass'
        p.pipe([(-.66, -.02, .80), (-.10, .16, .815), (.60, .08, .80)], .024, GOLD, 4); p.pipe([(-.10, .16, .815), (-.36, .90, .80)], .022, GOLD, 4)
        p.pipe([(.60, .10, .87), (.30, .16, 1.70)], .012, GOLD, 5)  # the prop
        p.mat = 'walnut'
        with p.moved((-.74, 0, .868), (0, -41, 0)):
            lid = [(x + .74, y) for x, y in body[2:]] + [(0, -.12), (1.48, -.12)]
            p.plate(lid, .028, E * 1.3, False)
            shine = lambda x, y: E * (1.5 + 11 * math.exp(-((x * .8 + y * .6 - .85) / .13) ** 2) + 5 * math.exp(-((x * .8 + y * .6 - .45) / .07) ** 2) + 1.4 * fuzz(x * 3, y * 3, 5))  # inside it the lamp is mirrored, slantwise
            edge = lambda y: max([q[0] for q in ((np.interp(y, [.28, .44, .57, .67, .80, .95, 1.03, 1.05], [1.48, 1.43, 1.29, 1.10, .96, .82, .62, .38]), 0),)])
            ys = (-.12, .10, .28, .44, .57, .67, .80, .95, 1.03)
            p.grid([[(edge(y) * i / 5 if y > .28 else 1.48 * i / 5, y, 0) for i in range(6)] for y in ys], lambda j, i: shine(edge(ys[j]) * i / 5, ys[j]), True, True)
        # keyboard
        p.box((1.48, .30, .09), (0, -.31, .60), E, 'B')
        for s in (-1, 1): p.sweep(rect(.075, .30, s * .7025, -.31), [(0, .64), (0, .80, 1.1), (-.012, .82, 1.8)], E, cap=1.5)
        p.face([(-.665, -.24, .675), (.665, -.24, .675), (.665, -.19, .82), (-.665, -.19, .82)], E * 1.7)
        p.box((1.48, .08, .10), (0, -.16, .83), E * 1.2, 'BD')
        sheet(p, -.665, .665, -.445, -.24, .672, 1, 1, lambda u, v: IVORY)
        for k in range(1, 28): p.face([(x - .0012 + .0024 * a, b, .6732) for x in (-.665 + k * .0475,) for a, b in ((0, -.445), (1, -.445), (1, -.24), (0, -.24))], BLACK * 2, False)
        for k in range(27):
            if k % 7 not in (2, 6): p.box((.024, .125, .016), (-.665 + (k + 1) * .0475, -.302, .680), BLACK * 1.5, 'BD', False)
        p.box((1.40, .02, .035), (0, -.452, .645), E * 1.5, 'B')
        # the music, two blank leaves curling
        with p.moved((-.02, -.09, .885), (74, 0, 0)):
            p.plate([(-.34, 0), (.34, 0), (.34, .18), (.22, .25), (0, .28), (-.22, .25), (-.34, .18)], .016, E * 1.5, True)
            for s in (-1, 1): p.face([(0, .012, .020), (s * .19, .012, .028), (s * .20, .24, .040), (0, .24, .022)][::s], [PAGE * .6, PAGE * 1.2, PAGE * 1.3, PAGE * .6], False)
            for k in range(5): p.face([(-.16, .05 + k * .036, .0275), (-.03, .05 + k * .036, .0235), (-.03, .054 + k * .036, .0235), (-.16, .054 + k * .036, .0275)], IRON, False)
        for x, y in ((-.62, -.30), (.62, -.30), (-.34, .86)):
            with p.moved((x, y, 0)): p.turn([(.030, 0, 1.6), (.036, .05, 1.4), (.045, .07), (.040, .14, .9), (.075, .42, 1.2), (.090, .50, 1.5), (.055, .56)], E * 1.1, 8)
        for s in (-1, 1): p.pipe([(s * .05, -.05, .56), (s * .09, -.05, .28), (s * .045, -.05, .10)], .013, E * 1.4, 4)
        p.box((.22, .09, .045), (0, -.05, .10), E, 'D')
        p.mat = 'brass'
        for x in (-.05, .05): p.box((.035, .13, .012), (x, -.15, .075), GOLD, 'B')
        p.mat = 'walnut'
        p.mat = 'brass'
        for s in (-1, 1):  # brackets that swing out beside the music; the candles burnt down to different ends
            p.pipe([(s * .40, -.115, .90), (s * .47, -.17, .905), (s * .52, -.20, .935)], .0075, GOLD, 4)
            with p.moved((s * .52, -.20, .935)): p.turn([(.012, 0), (.042, .010, 1.2), (.044, .016, 1.6), (.016, .014, .7), (.017, .040, 1.3)], GOLD, 8)
        p.mat = 'walnut'
        for s, tall in ((-1, .11), (1, .035)):
            with p.moved((s * .52, -.20, .965)): p.turn([(.013, 0, .9), (.0125, tall * .8, 1.1), (.015, tall, 1.4), (0, tall - .004, .8)], CREAM * 1.1, 6)
            p.pipe([(s * .52, -.20, .965 + tall - .004), (s * .52 + .003, -.20, .965 + tall + .012)], .0018, BLACK, 3)
        for k in (5, 16): p.face([(-.665 + (k + a) * .0475 + (.003 if a == 0 else -.003), b, .6735) for a, b in ((0, -.443), (1, -.443), (1, -.372), (0, -.372))], rgb('#8a6a34'), False)  # two keys have lost their ivory
        # white gloves, still on the keys
        for s in (-1, 1):
            with p.moved((s * .17 - .05, -.40, .700), (0, 0, -s * 9)):
                p.pipe([(0, -.075, .012), (0, -.03, .022), (0, .03, .020)], lambda t: .034 + .010 * math.sin(PI * t), LINEN * 1.4, 6)
                p.face([(.0335 * math.cos(a), -.068, .012 + .0335 * math.sin(a)) for a in (k / 6 * math.tau for k in range(6))], BLACK * .7, False)
                for k in range(4): x = (k - 1.5) * .020; p.pipe([(x, .02, .022), (x * 1.5, .070, .030), (x * 1.9, .118 - .010 * abs(k - 1.4), .006)], lambda t: .0115 - .003 * t, LINEN * 1.5, 4)
                p.pipe([(-s * .03, -.02, .016), (-s * .055, .02, .012), (-s * .058, .045, .002)], lambda t: .011 - .003 * t, LINEN * 1.4, 4)
    # the stool, pushed back in a hurry
    with p.stand(.13, 0, .80, (0, 24, 0)):
        for x in (-.21, .21):
            for y in (-.11, .11):
                with p.moved((x, y, 0)): p.turn([(.018, 0), (.028, .07, 1.3), (.017, .15), (.030, .36, 1.2)], E * 1.2, 5)
        p.sweep(rect(.54, .34), [(-.03, .34, .6), (0, .36), (0, .40, 1.5), (-.014, .415, 1.2)], E * 1.3); p.sweep(rect(.51, .31), [(0, .412), (.006, .435, 1.1), (0, .4475, 1.2)], WINE * 1.1)
        tufted(p, lambda u, v, up: (-.254 + .508 * u, -.154 + .308 * v, .42 + up), 6, 4, .055, WINE * 1.1, False, .5)
    return p.done(.35, .28)


# ---------------------------------------------------------------- the sitting corner
def hide(x, y, z, T=LEATHER, sun=0.0):
    """Old green leather: rubbed brown where arms and heads have lain, dark in the folds."""
    rub = max(0, min(1, .9 * sun + .8 * fuzz(x * 5, z * 5 + y * 3, 4) * sun))
    c = T * (1 + .55 * fuzz(x * 7 + 3, z * 7 + y * 6, 9))
    return blend(c, rgb('#7a6238') * .8, rub * .75)


def club(p, dent=False):
    """A club chair, 0.96 wide: front at +z, standing in the frame it is called in."""
    T = LEATHER
    with p.stand():
        for x in (-.36, .36):
            for y in (-.34, .34):
                with p.moved((x, y, 0)): p.turn([(.026, 0, .8), (.044, .022, 1.5), (.050, .07, 1.3), (.030, .11)], DARK * 1.4, 5)
        p.sweep(rect(.80, .82), [(-.02, .10, .5), (0, .11, .8), (0, .30, 1.0), (-.02, .33, 1.2)], T)
    with p.moved((0, .115, .412)): p.pipe([(-.41, 0, 0), (.41, 0, 0)], .010, GOLD * .5, 4)  # the braid along the foot
    side = [(.27, .20), (.27, .48), (.285, .56), (.33, .615), (.395, .625), (.455, .59), (.475, .52), (.455, .45), (.43, .40), (.42, .11)]
    glow = (.6, .75, 1.0, 1.35, 1.5, 1.35, 1.0, .7, .7, .6)
    for s in (-1, 1):
        zs = (-.36, -.12, .06, .24, .40)
        def arm(i, j):
            x, y = side[j]; z = zs[i]; roll = 1 if 2 <= j <= 7 else 0
            sunk = .016 * math.exp(-((z - .16) / .13) ** 2) * (1 if 2 <= j <= 5 else 0) + .007 * roll * (1 if i % 2 else -1)  # where a hand lay, and creases that cross the roll
            return (s * x * (1 if z > -.3 else .985), y - sunk + (.05 if z < -.3 else .02 if z < -.1 else 0), z)
        p.grid([[arm(i, j) for j in range(10)] for i in range(5)], lambda i, j: hide(side[j][0], side[j][1], zs[i], T, .85 * math.exp(-((zs[i] - .24) / .16) ** 2) if 2 <= j <= 6 else 0) * glow[j] * (.82 if i % 2 == 0 else 1.1), flip=s > 0)
        p.face([arm(0, j) for j in (0, 2, 3, 4, 5, 6, 9)][::s], T * .6)  # closed at the back too: you can walk round these chairs
        front = [(s * x, y) for x, y in side] + [(s * .27, .11)]
        if s < 0: front = front[::-1]
        p.sweep(front[::-1], [(.004, .398), (-.010, .420, 1.9), (-.028, .425, .7)], T, cap=1.0)
        p.mat = 'brass'
        for k, (x, y) in enumerate(side[1:-1:1]):
            if k % 2 == 0 and (s, k) != (1, 4): p.stud(s * (.36 + (x - .36) * .74), .11 + (y - .11) * .955, .425, .013, GOLD, .7)
        p.mat = 'walnut'
    # a loose cushion with a welt round it; one of the two still has somebody's weight on it
    n, m = 8, 6
    def seat(i, j):
        u, v = 2 * i / n - 1, 2 * j / m - 1
        rise = .125 * (max(0, 1 - abs(u) ** 5) * max(0, 1 - abs(v) ** 5)) ** .5
        if dent: rise -= .085 * (math.exp(-((u - .34) ** 2 / .10 + (v + .05) ** 2 / .5)) + math.exp(-((u + .34) ** 2 / .10 + (v + .05) ** 2 / .5)))
        else: rise -= .020 * math.exp(-(u * u / .3 + v * v / .3))
        rise += .006 * math.sin(9 * u + 5 * v) * (1 - abs(v)) * (1.6 if dent else 1)
        return (u * .272, .335 + rise, .440 - (v + 1) / 2 * .675)
    p.grid([[seat(i, j) for i in range(n + 1)] for j in range(m + 1)], lambda j, i: hide(i / n, 0, j / m, T, .75 * math.exp(-((i / n - .5) / .28) ** 2 - ((j / m - .40) / .30) ** 2)) * (1.35 if 0 < i < n and 0 < j < m else .6) * (.88 if (i + 2 * j) % 3 == 0 else 1.06))
    p.pipe([(-.268, .335, .20), (-.262, .338, .437), (0, .342, .446), (.262, .338, .437), (.268, .335, .20)], .0095, T * 1.9, 4)
    p.grid([[(x, y, z) for x in (-.262, 0, .262)] for y, z in ((.262, .428), (.30, .446), (.335, .440))], lambda j, i: hide(i, j, 1, T, .35) * (.55, 1.0, .8)[j])
    if dent:  # the seam has gone at one corner, and the horsehair looks out
        for k in range(5): a = k * .9; p.face([(.16 + k * .013, .322, .447), (.166 + k * .013, .322, .448), (.150 + k * .020 + .01 * math.sin(a * 3), .280 - .012 * (k % 2), .462)], CREAM * (.5 + .2 * (k % 2)), False)
        p.face([(.150, .326, .4475), (.185, .316, .4485), (.232, .327, .4475), (.19, .331, .4465)], BLACK, False)
    quad(p, -.30, .30, .28, .84, -.285, T * .4)
    # back
    line = lambda u: .90 - .085 * abs(2 * u - 1) ** 3
    head = lambda u, v: .9 * math.exp(-((u - .5) / .25) ** 2 - ((v - .72) / .2) ** 2)  # a head has leaned here for forty years
    keep = len(p.tones)
    tufted(p, lambda u, v, up: ((-.30 + .60 * u) * (1 + .12 * v), .36 + (line(u) - .36) * v, -.17 - .10 * v + up), 8, 4, .060, T * 1.1, True)
    for q in range(keep, len(p.tones)):
        local = p.at.inverted() @ p.points[q]; u, v = local.x / .66 + .5, (local.y - .36) / .52
        if p.mats and p.tones[q].max() < .5: p.tones[q] = blend(p.tones[q], rgb('#7a6238') * p.tones[q].max() / T.max() * .8, .75 * head(u, v))
    n = 8; w = .36
    p.grid([[((2 * i / n - 1) * a, (line(i / n) + b if j else .42), z) for i in range(n + 1)] for j, (a, b, z) in enumerate(((.30, 0, -.15), (.336, 0, -.27 + .0168), (.342, .030, -.31), (.346, .010, -.385), (.350, -.10, -.42), (.360, -.60, -.41)))][1:], lambda j, i: hide(i / n, j, .3, T, .7 if j == 1 and 2 < i < 6 else 0) * (1.1, 1.6, 1.2, .8, .7)[j])
    for s in (-1, 1): p.face([(s * .336, line(0), -.2532), (s * .30, .42, -.17), (s * .36, .30, -.41), (s * .346, line(0) + .01, -.385), (s * .342, line(0) + .030, -.31)][::s], T * .8)


def throw(p):
    """A plaid somebody left over the arm of a chair; one end has slid to the floor."""
    plaid = (rgb('#6d2420'), rgb('#2c3a3a'), rgb('#8a7444'))
    path = [(.262, .30, 0), (.258, .47, 0), (.275, .575, .0), (.33, .640, 0), (.40, .650, 0), (.468, .610, 0), (.492, .52, .0), (.496, .36, .008), (.500, .18, .02), (.515, .05, .03), (.555, .012, .05)]
    n, rows = 6, []
    for j, (x, y, drift) in enumerate(path):
        t = j / (len(path) - 1); wide = .30 + .06 * t
        rows.append([(x + (.010 + .016 * t) * math.sin(i * 2.4 + j * .35), y + .004 * (i % 2) + .010 * math.sin(i * 1.3) * (j > 7), -.02 + drift + (i / n - .5) * wide) for i in range(n + 1)])
    tone = lambda j, i: (plaid[2] * 1.2 if i in (2, 4) or j % 4 == 2 else plaid[0] * (1.5 if (i + j) % 2 else .95) if i not in (0, n) else plaid[1] * 1.6) * (1.25 if j in (3, 4) else .8 + .1 * (i % 2))
    p.grid(rows, tone, True, False)
    for i in range(n): a, b, c = rows[-1][i]; p.face([(a, b, c), (a + .055, .004, c + .012), (a, b, c + .016)], plaid[2] * 1.1, False)


def sofa_group():
    p = Kit('sofa_group', 110)
    with p.moved((-1.03, 0, .60), (0, 24, 0)): club(p)
    with p.moved((1.03, 0, .60), (0, -24, 0)): club(p, True); throw(p)
    c = .98
    with p.stand(0, 0, c):  # table on a tripod
        p.turn([(.05, .10, .6), (.075, .13, 1.2), (.045, .18, .8), (.050, .30, 1.2), (.080, .38, 1.4), (.050, .46)], WOOD, 8)
        p.turn([(.10, .455, .5), (.36, .465, .6), (.385, .475, 1.3), (.39, .495, 1.5), (.375, .505, 1.7)], WOOD * 1.05, 18)
        r = .375 * math.cos(PI / 18)
        inside = rings(-.34, .34, 5, 21)
        cutsx = sorted([(-.375, .9), (.375, .8)] + inside + [(.375 * math.cos(k / 18 * math.tau), float(np.interp(.375 * math.cos(k / 18 * math.tau), [q[0] for q in inside], [q[1] for q in inside]))) for k in range(1, 9)])
        rimx = sorted((.375 * math.cos(k / 18 * math.tau), abs(.375 * math.sin(k / 18 * math.tau))) for k in range(10)); high = lambda x: float(np.interp(x, [q[0] for q in rimx], [q[1] for q in rimx]))
        veneer(p, [(x, -high(x)) for x, _ in cutsx], [(x, high(x)) for x, _ in cutsx], .5052, WOOD * 1.25, [m for _, m in cutsx], 22)
        for x, y, q in ((-.19, -.17, .040),):
            for k in range(10):
                if (k * 7) % 10 < 8: a, b = k / 10 * math.tau, (k + 1) / 10 * math.tau; p.face([(x + q * math.cos(a), y + q * math.sin(a), .5062), (x + (q + .005) * math.cos(a), y + (q + .005) * math.sin(a), .5062), (x + (q + .005) * math.cos(b), y + (q + .005) * math.sin(b), .5062), (x + q * math.cos(b), y + q * math.sin(b), .5062)], DARK * .5, False)
    for k in range(3):
        a = k * math.tau / 3 + PI / 6; u, v = math.cos(a), math.sin(a)
        p.pipe([(u * .04, .20, c + v * .04), (u * .13, .19, c + v * .13), (u * .24, .06, c + v * .24), (u * .31, .025, c + v * .31)], lambda t: .034 - .010 * t, WOOD, 5)
    p.mat = 'brass'
    spindle(p, .13, .505, c + .13, [(.060, 0, .8), (.078, .022, 1.3), (.074, .030, 1.6), (.050, .012, .6), (0, .010, .4)], GOLD, 10)
    p.mat = 'walnut'
    p.pipe([(.115, .520, c + .125), (.200, .545, c + .165)], .009, rgb('#4a2e1c'), 5); p.stud(.112, .519, c + .124, .010, STONE * 1.4, .6)
    # newspaper, folded over the edge
    with p.moved((-.10, .508, c + .02), (0, 28, 0)):
        p.grid([[(-.16, .003, z), (-.02, .016, z), (.10, .010, z), (.17, .003, z)] for z in (.16, -.16)], lambda j, i: PAGE * (1.0, 1.35, 1.2, .9)[i])
        for k in range(6): p.face([(-.13, .0095 + .001, .11 - k * .045), (-.015, .0205, .11 - k * .045), (-.015, .0205, .095 - k * .045), (-.13, .0105, .095 - k * .045)], IRON * 1.6, False)
        p.face([(.01, .0185, .12), (.09, .0145, .12), (.09, .0145, .0), (.01, .0185, .0)], IRON * 1.4, False)
        p.face([(.02, .0195, .10), (.08, .0165, .10), (.08, .0165, .02), (.02, .0195, .02)], STONE, False)
        for k in range(3): p.face([(.01, .0185, -.03 - k * .035), (.10, .0135, -.03 - k * .035), (.10, .0135, -.042 - k * .035), (.01, .0185, -.042 - k * .035)], IRON * 1.6, False)
    return p.done(.35, .25)


# ---------------------------------------------------------------- things that stand
def globe():
    p = Kit('globe', 111)
    noise.seed_set(111)
    R, cy = .335, .80
    sea = rgb('#1d4650')
    n, m = 16, 9
    with p.stand(0, cy, 0, (0, 0, -23)):
        p.turn([(R * math.sin(PI * j / m), -R * math.cos(PI * j / m), 1.0 + .25 * (j % 2)) if 0 < j < m else (0, R * (1 if j else -1)) for j in range(m + 1)], sea, n)
        # Coasts nobody has charted: each land is a shield of two rings laid on the sphere.
        for lat, lon, wide, tone in ((35, -20, .62, '#b08a4a'), (-25, 25, .46, '#a5743a'), (15, 95, .66, '#8f7a3c'), (-40, 130, .36, '#b5945a'), (40, 185, .56, '#a5743a'), (-18, 215, .50, '#b08a4a'), (5, 285, .40, '#8f7a3c'), (84, 0, .34, '#c9bd98'), (-84, 0, .40, '#c9bd98')):
            la, lo = math.radians(lat), math.radians(lon + 190); o = Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))); e = o.orthogonal().normalized(); f = o.cross(e)
            rim = [wide * (.66 + .75 * noise.noise(Vector((math.cos(k / 10 * math.tau) * 1.7, math.sin(k / 10 * math.tau) * 1.7, lat + lon * .1)))) for k in range(10)]
            spot = lambda r, k: (o * math.cos(r) + (e * math.cos(k / 10 * math.tau) + f * math.sin(k / 10 * math.tau)) * math.sin(r)) * (R + .011)
            c = p.add([o * (R + .015)], [rgb(tone) * 1.25]); a = p.add([spot(rim[k] * .55, k) for k in range(10)], [rgb(tone) * rng.uniform(.9, 1.25) for k in range(10)]); b = p.add([spot(rim[k], k) for k in range(10)], [rgb(tone) * .55] * 10)
            for k in range(10): j = (k + 1) % 10; p.tie((c, a + k, a + j)); p.tie((a + k, b + k, b + j, a + j))
        p.mat = 'brass'
        ring = [((R + .034) * math.sin(a), 0, (R + .034) * math.cos(a)) for a in (k / 18 * math.tau for k in range(18))]; p.pipe(ring + ring[:2], .013, GOLD, 3)
        for s in (-1, 1): p.pipe([(0, 0, s * R), (0, 0, s * (R + .055))], .016, GOLD, 5)
        p.mat = 'walnut'
    with p.stand():
        plan_ = [(.455 * math.cos(a), .455 * math.sin(a)) for a in (k / 18 * math.tau for k in range(18))]
        p.sweep(plan_, [(-.075, cy - .035, .6), (0, cy - .030, .8), (.015, cy + .020, 1.5), (-.075, cy + .022, 1.2), (-.075, cy - .035, .7)], WOOD * 1.1)
        p.turn([(.05, .26, .6), (.10, .29, 1.3), (.055, .34, .8), (.035, .40, 1.2), (0, .42)], WOOD, 8)
    for k in range(4):
        a = PI / 4 + k * PI / 2; u, v = math.cos(a), math.sin(a)
        p.pipe(curve([(.44 * u, cy - .03, .44 * v), (.39 * u, .54, .39 * v), (.17 * u, .31, .17 * v), (.28 * u, .10, .28 * v), (.385 * u, .030, .385 * v)], 2), lambda t: .036 - .013 * math.sin(t * PI), WOOD, 4)
        p.mat = 'brass'; p.globe(.385 * u, .026, .385 * v, .026, GOLD, 5, 3); p.mat = 'walnut'
    return p.done(.3, .3, (), .6)


def palm():
    p = Kit('palm', 112)
    pot = rgb('#1c5148')
    with p.stand():
        p.turn([(.17, 0, .8), (.19, .03, 1.4), (.165, .06, .8), (.21, .16, 1.0), (.265, .30, 1.1), (.28, .38, 1.2), (.262, .43, .8), (.30, .46, 1.5), (.30, .50, 1.6), (.255, .495, .6), (.24, .45, .3)], pot * 1.1, 12, flute=.03)
        p.face([(.25 * math.cos(a), .25 * math.sin(a), .455) for a in (k / 10 * math.tau for k in range(10))], rgb('#1d130d'))
    p.mat = 'brass'
    for k in range(4):
        with p.moved(rot=(0, k * 90, 0)), p.moved((0, .30, .258), (16, 0, 0)): shell(p, 0, -.07, 0, .13, GOLD * .8, 4, 70, .5)
    p.mat = 'walnut'
    green, stem = rgb('#2f5229'), rgb('#4d5a2a')
    for k in range(9):  # stems in a sheaf, feathers arching out
        a = k * 2.4; u = Vector((math.cos(a), 0, math.sin(a))); tier = k / 8
        far, high = .84 - .46 * tier, 1.74 + .83 * tier
        path = curve([u * .06 + Vector((0, .44, 0)), u * (.10 + .05 * k % .06) + Vector((0, 1.0 + .25 * tier, 0)), u * far * .45 + Vector((0, high, 0)), u * far * .85 + Vector((0, high - .06 + .16 * tier, 0)), u * far * 1.12 + Vector((0, high - .42 + .20 * tier, 0))], 3)
        p.pipe(path[::2], lambda t: .017 - .013 * t, stem, 3)
        tone = (green if k != 3 else rgb('#6b5a2c')) * rng.uniform(.85, 1.3)
        side = Vector((-u.z, 0, u.x))
        for j in range(8):
            t = 5 + j * .93; i = min(len(path) - 2, int(t)); q = path[i].lerp(path[i + 1], min(1, t - i)); along = (path[i + 1] - path[i]).normalized()
            long = (.44 * math.sin(PI * min(1, .28 + j / 9)) + .06) * (.75 + .25 * (1 - tier))
            for s in (-1, 1):
                out = (side * s * .9 + along * .55).normalized(); tip = q + out * long + Vector((0, -.12 * long / .4, 0)); mid = q + out * long * .45 + Vector((0, .02, 0)); wide = along * .032
                leaf2(p, [q, mid - wide, tip, mid + wide] if s > 0 else [q, mid + wide, tip, mid - wide], [tone * .6, tone * .8, tone * 1.6, tone * 1.2])
    return p.done(.3, .4, (), .3)


def bookcase():
    p = Kit('bookcase', 113)
    w, D, S = 2.6, .42, .36
    p.wrap([(.03, 0), (.03, .14), (.015, .16, 1.5), (0, .175, 1.2)], w - .06, .39, DARK * 1.2)
    with p.moved((0, 0, .39)):  # doors below
        quad(p, -1.27, 1.27, .17, .86, 0, WOOD)
        for k in range(4):
            x = -.945 + k * .63
            hang = p.moved((x - .28, .012, .001), (0, 0, -2.2)) if k == 2 else p.moved((x - .28, 0, 0))  # the third door hangs from one hinge and does not close
            if k == 2: p.face([(x - .275, .22, .001), (x + .275, .22, .001), (x + .275, .81, .001), (x - .275, .81, .001)], BLACK * .4, False)
            with hang, p.of(30 + k):
                x = .28
                p.sweep(rect(.56, .60, x, .515), [(0, 0), (-.010, .014, 1.7), (-.032, .012, 1.2), (-.046, .001, .5), (-.080, .012, 1.4)], WOOD)
                lumber(p, rings(x - .20, x + .20, 3, k), (.295, .735), .012, WOOD * 1.15, 40 + k)
                p.sweep([(x, .39), (x + .05, .515), (x, .64), (x - .05, .515)], [(0, .012), (-.012, .024, 1.5)], DARK * 1.2, cap=1.1)
                p.mat = 'brass'; p.globe(x + (.235 if k % 2 == 0 else -.235), .56, .026, .018, GOLD, 6, 3); p.mat = 'walnut'
    for s in (-1, 1): p.face([(s * 1.27, .17, .39), (s * 1.27, .17, 0), (s * 1.27, .86, 0), (s * 1.27, .86, .39)][::s], WOOD * .8)
    p.wrap([(-.02, .85, .6), (.010, .865, 1.3), (.022, .885, 1.4), (.010, .905, 1.6)], 2.55, .39, WOOD * 1.1, top=1.3)
    lo, hi = .905, 2.70
    lumber(p, [(-1.25 + k * .25 + d, m) for k in range(11) for d, m in ((0, .75), (.004, 1.5)) if -1.25 <= -1.25 + k * .25 + d <= 1.25], (lo, hi), .035, HOLLOW * 1.7, 50)  # boards at the back
    for x, t in ((-1.205, .13), (-.42, .055), (.42, .055), (1.205, .13)): p.block(t, hi - lo, S - .035, x, (lo + hi) / 2, (S + .035) / 2, WOOD, 'BTD')
    bays = [(-1.14, -.4475), (-.3925, .3925), (.4475, 1.14)]
    levels = [lo, 1.36, 1.80, 2.22]
    for y in levels[1:]:
        for a, b in bays:
            row = [(a + (b - a) * k / 3, (.014 + .010 * (y < 1.5)) * math.sin(PI * k / 3)) for k in range(4)]
            with p.of(round(y * 9 + a * 4)):
                p.grid([[(x, y - sag, z) for x, sag in row] for z in (S - .01, .05)], lambda j, i: WOOD * (1.0 if j == 0 else .7)); p.grid([[(x, y - .030 - sag if j == 0 else y - sag, S - .01) for x, sag in row] for j in (0, 1)], lambda j, i: EDGE * (.75 if j == 0 else 1.0)); p.grid([[(x, y - .030 - sag, z) for x, sag in row] for z in (.05, S - .01)], WOOD * .6)
    empty = {(1, 2), (2, 1), (0, 3)}
    library.rng.seed(6)
    for i, (a, b) in enumerate(bays):
        for j, y in enumerate(levels):
            clear = (levels + [hi])[j + 1] - y - .03
            if (i, j) in empty: continue
            stop = b - .01 if (i + j) % 3 else a + (b - a) * .6
            with p.stand(): library.books(p, a + .01, stop, y, -(S - .05), clear, True, j == 0, .24)
    # what was left behind: one volume lying on its face, a candle end
    p.block(.17, .035, .24, .02, levels[2] + .018, .20, WINE * .9, 'BD')
    spindle(p, .80, levels[1], .20, [(.045, 0, .8), (.048, .012, 1.3), (.020, .016, .8), (.018, .075, 1.2), (0, .080, 1.4)], CREAM, 7)
    # fronts of the uprights, frieze, cornice, crest
    for x in (-1.205, 1.205): p.sweep(rect(.09, 1.62, x, 1.80), [(0, S), (-.008, S + .012, 1.6), (-.020, S + .001, .6)], WOOD, cap=1.1)
    p.wrap([(0, hi - .02, .7), (.008, hi, 1.4), (.004, hi + .02), (.004, hi + .13), (.022, hi + .15, .8), (.045, hi + .19, 1.3), (.050, hi + .215, 1.5), (.035, hi + .23, 1.4)], 2.50, S, WOOD * 1.05, top=.9)
    p.face([(-1.25, hi - .02, 0), (1.25, hi - .02, 0), (1.25, hi - .02, S), (-1.25, hi - .02, S)], DARK * .6)
    for k in range(13): p.stud(-1.14 + k * .19, hi + .075, S + .004, .035, EDGE, .4, .020)
    top = hi + .23
    p.sweep([(-.62, top), (.62, top), (.40, top + .05), (.17, top + .13), (-.17, top + .13), (-.40, top + .05)], [(0, S - .06), (0, S - .01), (-.012, S + .004, 1.5)], WOOD * 1.1, cap=1.0)
    p.face([(x, y, S - .06) for x, y in [(-.62, top), (.62, top), (.40, top + .05), (.17, top + .13), (-.17, top + .13), (-.40, top + .05)]][::-1], DARK)
    shell(p, 0, top + .015, S + .004, .115, EDGE * 1.1)
    for s in (-1, 1): spindle(p, s * 1.18, top, S - .08, [(.045, 0), (.030, .02, .8), (.050, .07, 1.4), (.018, .11, .8), (.022, .13, 1.4), (0, .17, 1.5)], EDGE, 6)
    return p.done(.3, .2)


def stuffed_bear():
    """The porter's bear. Look into its mouth: somebody looks back."""
    p = Kit('stuffed_bear', 114)
    mat, black = library.MATS['walnut'], library.MATS['brass']
    B = lambda x, y, z: (x, -z, y)
    lumps = [ball('b', mat, B(0, .88, .0), (.285, .26, .34), 3), ball('b', mat, B(0, 1.27, -.02), (.265, .215, .29), 3), ball('b', mat, B(0, 1.60, .02), (.165, .155, .17), 3), ball('b', mat, B(0, 1.81, .05), (.165, .17, .145), 3),
             ball('b', mat, B(0, 1.785, .235), (.080, .130, .062), 3), ball('b', mat, B(0, 1.668, .175), (.068, .120, .032), 3)]
    for s in (-1, 1):
        lumps += [ball('b', mat, B(s * .165, .24, .05), (.105, .185, .085), 3), ball('b', mat, B(s * .165, .46, .0), (.135, .15, .25), 3), ball('b', mat, B(s * .20, 1.44, -.01), (.125, .125, .135), 3), ball('b', mat, B(s * .130, 1.945, .01), (.052, .030, .058), 2), ball('b', mat, B(s * .075, 1.875, .150), (.050, .040, .026), 2)]
    lumps += [tube('b', mat, [Vector(B(*q)) for q in curve([(-.24, 1.45, .0), (-.375, 1.26, .08), (-.33, 1.12, .20), (-.21, 1.10, .31)], 4)], lambda t: .092 - .030 * t, 10), ball('b', mat, B(-.185, 1.100, .33), (.075, .080, .042), 3),
              tube('b', mat, [Vector(B(*q)) for q in curve([(.24, 1.46, .0), (.375, 1.40, .06), (.415, 1.55, .13), (.375, 1.70, .19)], 4)], lambda t: .092 - .028 * t, 10), ball('b', mat, B(.365, 1.755, .205), (.070, .045, .080), 3)]
    bear = fuse(lumps, 'bear', .016, 4, 999999)
    carve(bear, [ball('cut', mat, B(0, 1.722, .275), (.060, .165, .040), 3)])
    bear = fuse([bear], 'bear', .013, 1, 999999)
    rough_up(bear, .010, 11.0, 3, True)
    heads = bear.vertex_groups.new(name='body')
    for v in bear.data.vertices: heads.add([v.index], 1.0 if v.co.z < 1.58 else .22 if -v.co.y > .08 else .5, 'REPLACE')
    less = bear.modifiers.new('less', 'DECIMATE'); less.ratio = 1280 / sum(len(f.vertices) - 2 for f in bear.data.polygons); less.vertex_group, less.vertex_group_factor = 'body', 1.0
    apply_modifiers(bear)
    print('CHECK bear skin', sum(len(f.vertices) - 2 for f in bear.data.polygons), 'triangles,', sum(f.center.z > 1.58 for f in bear.data.polygons), 'of them on the head')
    n0 = len(p.points)
    for v in bear.data.vertices:
        x, y, z = v.co.x, v.co.z, -v.co.y
        c = FUR * (1.05 + .75 * noise.noise(Vector((x * 16, y * 6, z * 16))))
        if z > .24 and y > 1.6: c = blend(c, rgb('#8a6a48'), .75)
        chest = math.exp(-((x / .13) ** 2 + ((y - 1.36) / .10) ** 2)) if z > .05 else 0
        c = blend(c, rgb('#a58a62'), .8 * chest)
        gap = max(0, 1.25 - Vector((x / .062, (y - 1.722) / .043, (z - .20) / .15)).length)
        p.points.append(v.co.copy()); p.open.append(True); p.tones.append(blend(c, BLACK * .4, 2.5 * gap))
    for f in bear.data.polygons:
        if sum((bear.data.vertices[i].normal for i in f.vertices), Vector()).dot(f.normal) < 0: continue  # a sliver the thinning turned over
        p.mats.append('walnut'); p.faces.append(tuple(n0 + i for i in f.vertices)); p.soft.append(True)
    tree = BVHTree.FromObject(bear, bpy.context.evaluated_depsgraph_get())
    def front(x, y, off=.004):
        hit = tree.ray_cast(Vector((x, -1, y)), Vector((0, 1, 0)))[0]
        return Vector((x, y, (-hit.y if hit else 0) + off))
    bpy.data.objects.remove(bear)
    # The seam down its front is laced, like a coat: from the outside.
    ys = [1.33 - .075 * k for k in range(9)]
    p.pipe([front(.006 * (-1) ** k, y, .001) for k, y in enumerate(ys)], .007, BLACK, 3)
    p.mat = 'brass'
    for k, y in enumerate(ys[:-1]):
        for s in (-1, 1): q = front(s * .040, y, .002); p.stud(q.x, q.y, q.z, .010, GOLD, .7)
    p.mat = 'walnut'
    for k, (y0, y1) in enumerate(zip(ys, ys[1:-1])):
        for s in (-1, 1): p.pipe([front(s * .040, y0, .011), front(-s * .040, y1, .011)], .0048, LINEN, 3)
    # claws, nose, eyes of glass
    for s, (cx, cy, cz), up in ((-1, (-.185, 1.10, .40), 0), (1, (.365, 1.825, .225), 1)):
        for k in range(5):
            d = (k - 2) * .026
            p.pipe([(cx + d, cy + (.0 if not up else -.01 - abs(k - 2) * .008), cz - abs(k - 2) * .008 * (1 - up)), (cx + d * 1.25, cy + (.010 if not up else .040 - abs(k - 2) * .008), cz + (.035 if not up else .030)), (cx + d * 1.3, cy + (-.012 if not up else .055 - abs(k - 2) * .008), cz + (.055 if not up else .062))], lambda t: .012 * (1.05 - t), IVORY * .7, 3)
    for s in (-1, 1):
        for k in range(5): d = (k - 2) * .036; p.pipe([(s * .165 + d, .215, .215 - abs(k - 2) * .012), (s * .165 + d * 1.1, .195, .262 - abs(k - 2) * .012), (s * .165 + d * 1.1, .160, .280 - abs(k - 2) * .012)], lambda t: .014 * (1.05 - t), IVORY * .7, 3)
    p.globe(0, 1.815, .352, .030, BLACK * 1.5, 7, 4, .75)
    p.mat = 'brass'
    for s in (-1, 1):
        q = front(s * .070, 1.862, -.006); p.globe(q.x, q.y, q.z, .022, rgb('#2a1406'), 8, 5); p.stud(q.x + .006, q.y + .008, q.z + .019, .0045, PAGE, .5)
        p.globe(s * .020, 1.727, .150, .0125, IVORY * 1.15, 7, 4); p.face([(s * .020 - .001 + .0068 * math.cos(a), 1.727 + .0068 * math.sin(a), .1632) for a in (k / 6 * math.tau for k in range(6))], BLACK * .3, False)  # deep in the throat
    p.mat = 'walnut'
    for s in (-1, 1):  # teeth, small and even
        for k in range(4): p.block(.0115, .019, .008, s * (.0066 + k * .0132), 1.752, .338 - .0065 * k * k, IVORY * 1.1, 'BT')
    # collar and bow of the hotel, a pillbox cap worn straight
    with p.stand(0, 1.505, .02, (8, 0, 0)): p.turn([(.200, -.02, .7), (.212, .0, 1.3), (.205, .035, 1.5), (.18, .045, .9)], WINE * 1.1, 12)
    for s in (-1, 1): p.sweep([(0, 1.475), (s * .115, 1.42), (s * .125, 1.54), (0, 1.495)][::s], [(0, .185), (-.010, .215, 1.5)], WINE * 1.3, cap=1.1)
    p.globe(0, 1.483, .212, .022, WINE * 1.6, 6, 4)
    with p.stand(0, 1.915, .035, (-6, 0, 4)):
        p.turn([(.108, 0, .7), (.112, .012, 1.0), (.106, .115, 1.2), (.098, .128, 1.6), (0, .130, 1.2)], WINE * 1.1, 14)
        p.mat = 'brass'
        p.turn([(.108, .008), (.116, .018, 1.5), (.108, .028)], GOLD, 14)
        p.mat = 'walnut'
    with p.moved((0, 1.985, .146), (-6, 0, 0)): crest(p, 0, -.005, 0, .30)
    # the tray and the cards of callers who came up to see the rooms
    p.mat = 'brass'
    spindle(p, -.13, 1.142, .335, [(.120, 0, .7), (.150, .006, .8), (.158, .020, 1.5), (.148, .016, 1.3), (.120, .008, .8), (0, .008, .9)], SILVER, 13)
    p.mat = 'walnut'
    for k, (x, z, a) in enumerate(((-.13, .35, 20), (-.10, .31, -35), (-.17, .33, 60), (-.12, .36, -8), (-.15, .30, 100))):
        with p.moved((x, 1.153 + .0025 * k, z), (0, a, 0)):
            p.face([(-.045, 0, .027), (.045, 0, .027), (.045, .0, -.027), (-.045, 0, -.027)], PAGE * (1.3 - .08 * k), False)
            if k == 4: p.face([(-.020, .001, .003), (.020, .001, .003), (.020, .001, -.003), (-.020, .001, -.003)], WINE * .7, False)
    # its stand: a slab of turf-green velvet on a moulded plinth
    with p.stand(): p.sweep(rect(.92, .92), [(.03, 0), (.03, .07), (.005, .09, 1.5), (0, .11), (.012, .125, 1.4), (.0, .14, 1.6), (-.05, .142, 1.0)], WOOD, cap=False); p.face([(x, y, .142) for x, y in rect(.82, .82)], MOSS * 1.2)
    crest(p, 0, .072, .492, .34)
    return p.done(.3, .28, (), .8)


# ---------------------------------------------------------------- carpets
LONG = 1.625


PILE = .008  # height of a carpet's ground; its pattern lies in thin layers above that


def patch(p, pts, z, tone, limit=LONG):
    """A flat piece of pattern, cut off at the two ends of the runner so that the next one continues it."""
    for way in (1, -1):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            ia, ib = way * a[1] <= limit + 1e-9, way * b[1] <= limit + 1e-9
            if ia: out.append(a)
            if ia != ib: t = (way * limit - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * t, way * limit))
        pts = out
        if len(pts) < 3: return
    clean = [q for k, q in enumerate(pts) if math.dist(q, pts[k - 1]) > 1e-6]
    if len(clean) < 3: return
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(clean, clean[1:] + clean[:1])) < 0: clean = clean[::-1]
    p.face([(x, y, PILE + (z - PILE) * 1.7) for x, y in clean], tone, False)


def star(x, y, r, n, dip, turn=0.0, stretch=1.0): return [(x + r * (1 if k % 2 == 0 else dip) * math.cos(a), y + stretch * r * (1 if k % 2 == 0 else dip) * math.sin(a)) for k, a in ((k, k / (2 * n) * math.tau + turn) for k in range(2 * n))]


def worn(tone, s=0.0):
    """Wear that comes round again after 3.25 m."""
    def shade(x, y):
        a = y / LONG * PI
        return tone * (1.0 + .45 * fuzz(x * 1.3 + 2 * math.cos(a), 2 * math.sin(a) + s, s) + .22 * math.exp(-(x / .55) ** 2))
    return shade


def strip(p, x0, x1, z, tone, n=10, m=1):
    shade = tone if callable(tone) else lambda x, y: tone
    p.grid([[(x0 + (x1 - x0) * i / m, -LONG + 2 * LONG * j / n, z) for i in range(m + 1)] for j in range(n + 1)], lambda j, i: shade(x0 + (x1 - x0) * i / m, -LONG + 2 * LONG * j / n), False)


def runner(name, seed):
    p = Kit(name, seed)
    a = name.endswith('a')
    field, border, line, spot = (WINE * .68, INK * .95, GOLD * .48, CREAM * .60) if a else (MOSS * 1.05, RUST * .55, GOLD * .42, CREAM * .55)
    h = PILE
    with p.stand():
        for s in (-1, 1): p.face([(s * 1.5, -LONG, 0), (s * 1.5, LONG, 0), (s * 1.488, LONG, h), (s * 1.488, -LONG, h)][::s], border * .6, False)
        strip(p, -1.05, 1.05, h, worn(field, seed), 10 if a else 8, 6 if a else 4)
        for s in (-1, 1):
            for x0, x1, tone in ((1.05, 1.085, line), (1.085, 1.40, worn(border, seed + 3)), (1.40, 1.425, line), (1.425, 1.488, border * .7)):
                u, v = sorted((s * x0, s * x1)); strip(p, u, v, h, tone, 10 if callable(tone) else 1)
        if a:
            for y in (-LONG / 2, LONG / 2):
                patch(p, star(0, y, .66, 8, .80, 0, .92), h + .002, line); patch(p, star(0, y, .625, 8, .80, 0, .92), h + .003, border)
                patch(p, star(0, y, .43, 6, .52, PI / 6, 1.0), h + .004, line); patch(p, star(0, y, .37, 6, .50, PI / 6, 1.0), h + .005, field * 1.3); patch(p, star(0, y, .13, 4, .5), h + .006, spot)
            for y in (-LONG, 0, LONG):
                for r, tone, z in ((.27, line, .002), (.225, border, .003), (.10, spot, .004)): patch(p, [(r, y), (0, y + r * 1.25), (-r, y), (0, y - r * 1.25)], h + z, tone)
                for s in (-1, 1): patch(p, star(s * .72, y, .15, 4, .45, 0, 1.2), h + .003, line)
            for s in (-1, 1):  # a tendril that swings out round the medallions
                q = [(s * (.80 - .13 * math.cos(2 * PI * y / LONG)), y) for y in (-LONG + 2 * LONG * k / 20 for k in range(21))]
                for (x0, y0), (x1, y1) in zip(q, q[1:]): patch(p, [(x0 - .010, y0), (x0 + .010, y0), (x1 + .010, y1), (x1 - .010, y1)], h + .0025, line)
                for k in range(10):
                    y = -LONG + (k + .5) * 2 * LONG / 10
                    patch(p, [(s * 1.2425 + .11, y), (s * 1.2425, y + .13), (s * 1.2425 - .11, y), (s * 1.2425, y - .13)], h + .002, line); patch(p, [(s * 1.2425 + .055, y), (s * 1.2425, y + .065), (s * 1.2425 - .055, y), (s * 1.2425, y - .065)], h + .003, field * 1.2)
        else:
            cw, ch = 2.1 / 6, LONG / 4
            for i in range(6):
                for j in range(8):
                    x0, y0 = -1.05 + i * cw, -LONG + j * ch
                    (ax, ay), (bx, by) = ((x0, y0), (x0 + cw, y0 + ch)) if (i + j) % 2 == 0 else ((x0, y0 + ch), (x0 + cw, y0))
                    u = Vector((bx - ax, by - ay)).normalized() * .011; patch(p, [(ax + u.y, ay - u.x), (bx + u.y, by - u.x), (bx - u.y, by + u.x), (ax - u.y, ay + u.x)], h + .002, line)
            for i in range(1, 6):
                for j in range(9):
                    x, y = -1.05 + i * cw, -LONG + j * ch
                    if (i + j) % 2 == 0: patch(p, star(x, y, .075, 4, .55), h + .0035, spot)
                    elif i % 2 == 1: patch(p, star(x, y, .150, 5 if False else 6, .55, 0, 1.0), h + .003, RUST * .85)
            for s in (-1, 1):
                for k in range(13):
                    y0 = -LONG + k * 2 * LONG / 13; q = LONG / 13
                    patch(p, [(s * 1.12, y0 + q * .4), (s * 1.365, y0 + q), (s * 1.12, y0 + q * 1.6)], h + .002, line)
    return p.done(.1, 1, dirt=0)


def rug_round():
    p = Kit('rug_round', 117)
    n, h = 32, PILE
    flat_ = lambda pts, z, tone: patch(p, pts, z, tone, 99)
    def ring(r0, r1, z, tone, wave=0.0):
        a = [k / n * math.tau for k in range(n)]
        shade = tone if callable(tone) else lambda x, y: tone
        q = lambda r, k: (r * (1 - wave * (k % 2)) * math.cos(a[k % n]), r * (1 - wave * (k % 2)) * math.sin(a[k % n]))
        first = p.add([(*q(r1, k), z) for k in range(n)] + ([(*q(r0, k), z) for k in range(n)] if r0 else [(0, 0, z)]), [shade(*q(r1, k)) for k in range(n)] + ([shade(*q(r0, k)) for k in range(n)] if r0 else [shade(0, 0)]), False)
        for k in range(n):
            j = (k + 1) % n
            p.tie((first + k, first + j, first + n + j, first + n + k) if r0 else (first + k, first + j, first + n))
    old = lambda tone, s: lambda x, y: tone * (1 + .5 * fuzz(x * .9, y * .9, s))
    with p.stand():
        rim = [(2.3 * math.cos(a), 2.3 * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
        p.sweep(rim, [(0, 0), (-.012, h)], WINE * .5)
        ring(2.13, 2.288, h, GOLD * .40); ring(1.62, 2.13, h, old(INK * 1.0, 1)); ring(1.57, 1.62, h, GOLD * .48); ring(.82, 1.57, h, old(WINE * .75, 2)); ring(0, .82, h, old(INK * .9, 3))
        for k in range(14):
            a = k / 14 * math.tau; u, v = math.cos(a), math.sin(a); t = lambda r, o: (u * r - v * o, v * r + u * o)
            flat_([t(1.70, 0), t(1.88, .13), t(2.07, 0), t(1.88, -.13)][::-1][::-1][::-1], h + .002, GOLD * .48 if k % 2 else RUST)
        for k in range(7):  # petals
            a = k / 7 * math.tau; u, v = math.cos(a), math.sin(a); t = lambda r, o: (u * r - v * o, v * r + u * o)
            for w, tone, z in ((1, GOLD * .48, .002), (.80, INK * 1.1, .003), (.42, CREAM * .55, .004)): flat_([t(1.17 - .33 * w, 0), t(1.10, -.20 * w), t(1.17 + .30 * w, 0), t(1.10, .20 * w)], h + z, tone)
        flat_(star(0, 0, .74, 7, .62, PI / 7), h + .002, GOLD * .48); flat_(star(0, 0, .67, 7, .60, PI / 7), h + .003, WINE * .85); flat_(star(0, 0, .34, 7, .55), h + .004, GOLD * .48); flat_(star(0, 0, .27, 7, .55), h + .005, CREAM * .60)
    return p.done(.1, 1, dirt=0)


# ---------------------------------------------------------------- export and checks
SPEC = {  # what was agreed: x0, x1, y0, y1, z0, z1
    'divider': (-5.25, 5.25, 0, 4.8, -.35, .35), 'divider_b': (-5.25, 5.25, 0, 4.8, -.35, .35), 'screen': (0, 3.3, 0, 4.8, -.225, .225), 'column': (-.475, .475, 0, 4.8, -.475, .475), 'half_column': (-.475, .475, 0, 4.8, 0, .475),
    'fireplace': (-1.5, 1.5, 0, 4.8, 0, .75), 'billiard': (-.9, .9, 0, .999, -1.6, 1.6), 'billiard_lamp': (-.3, .3, 3.45, 4.8, -1.05, 1.05), 'piano': (-.8, .8, 0, 1.95, -1.05, 1.05), 'sofa_group': (-1.6, 1.6, 0, 1.0, 0, 1.5), 'globe': (-.5, .5, 0, 1.25, -.5, .5),
    'palm': (-1.2, 1.2, 0, 2.8, -1.2, 1.2), 'bookcase': (-1.3, 1.3, 0, 3.1, 0, .42), 'stuffed_bear': (-.5, .5, 0, 2.2, -.5, .5), 'runner_a': (-1.5, 1.5, 0, .02, -1.625, 1.625), 'runner_b': (-1.5, 1.5, 0, .02, -1.625, 1.625), 'rug_round': (-2.3, 2.3, 0, .02, -2.3, 2.3)}
NAMES = list(SPEC)
MOST = {'divider': 3000, 'divider_b': 2900, 'screen': 2600, 'column': 900, 'half_column': 900, 'fireplace': 2600, 'billiard': 2600, 'billiard_lamp': 1200, 'piano': 2600, 'sofa_group': 2600, 'globe': 1200, 'palm': 1200, 'bookcase': 2600, 'stuffed_bear': 2600, 'runner_a': 500, 'runner_b': 500, 'rug_round': 500}


def snap(obj):
    """Keeps a part inside its agreed box; tells when more than a hair had to be pushed in."""
    x0, x1, y0, y1, z0, z1 = SPEC[obj.name]
    far, where = 0, None
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.z, -v.co.y
        a, b, c = min(x1, max(x0, x)), min(y1, max(y0, y)), min(z1, max(z0, z))
        off = max(abs(a - x), abs(b - y), abs(c - z))
        if off > far: far, where = off, (round(x, 2), round(y, 2), round(z, 2))
        v.co = (a, -c, b)
    obj.data.update()
    if far > .004: print(f'CHECK {obj.name}: pushed in by {far:.3f} m at {where}')


def inspect(count):
    """Reads the file back: agreed boxes, the free way through the arches, runners that meet, footprints on the floor."""
    raw, head, data = hk.read(GLB)
    bad = []
    print('CHECK whole file %.3f MB, %d triangles, %d vertices' % (len(raw) / 1e6, sum(c[0] for c in count.values()), sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives'])))
    if len(raw) > 1.147e6: bad.append('file over 1.12 MB')
    for i in head['scenes'][0]['nodes']:
        node = head['nodes'][i]; name = node['name']; prims = head['meshes'][node['mesh']]['primitives']
        tri = np.concatenate([data(q['attributes']['POSITION'])[data(q['indices']).ravel().astype(int)].reshape(-1, 3, 3).astype(float) for q in prims])
        lo, hi, spec = tri.min((0, 1)), tri.max((0, 1)), SPEC[name]
        if any(lo[k] < spec[2 * k] - 1e-4 or hi[k] > spec[2 * k + 1] + 1e-4 for k in range(3)): bad.append(name + ' leaves its box')
        # sample every triangle finely for what stands on the ground and what hangs in the way
        pts = np.concatenate([tri[:, 0] * a + tri[:, 1] * b + tri[:, 2] * (1 - a - b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1 - a, 9)])
        low = pts[pts[:, 1] < 1.9]
        foot = {'all': low} if name not in ('divider', 'divider_b') else {'left': low[low[:, 0] < 0], 'right': low[low[:, 0] > 0]}
        if len(low) and hi[1] > .1: print('  FOOT %-14s' % name, {k: [round(float(v), 2) for v in (q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max())] for k, q in foot.items()}, 'below 0.3 m:', [round(float(v), 2) for v in (lambda q: (q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max()))(pts[pts[:, 1] < .3])])
        if name.startswith('divider'):
            for stretch in (.85, 1, 1.35):
                way = pts[np.abs(pts[:, 0] * stretch) < 1.45]; print('  CHECK', name, 'stretched', stretch, 'lowest thing over the middle', round(float(way[:, 1].min()), 3))
                if way[:, 1].min() < 3.4: bad.append(f'{name} hangs into the way at stretch {stretch}')
        if name.startswith('runner'):
            q = prims[0]; pos, col = [np.concatenate([data(q['attributes'][k]).astype(float)[:, :3] for q in prims]) for k in ('POSITION', 'COLOR_0')]
            ends = [np.hstack([pos[k][:, :2], col[k] / (65535 if col.max() > 300 else 255 if col.max() > 1 else 1)]) for k in (np.abs(pos[:, 2] - s * LONG) < 1e-4 for s in (-1, 1))]
            # every point of one end needs a point of the same place and colour at the other
            step = max(min(max(np.abs(a[:2] - b[:2]).max() * 20, np.abs(a[2:] - b[2:]).max()) for b in v) for u, v in (ends, ends[::-1]) for a in u)
            print('  CHECK', name, [len(e) for e in ends], 'points at the two ends, largest step in place (x 20) or colour', round(float(step), 5))
            if step > .01: bad.append(f'{name} has a seam')
    print('CHECK own problems:', bad or 'none')


# ---------------------------------------------------------------- sample rooms
def dress(g, ox, w, l, first, bays, wall, floor, ceiling, extras=(), skip=()):
    """A hall of the first kit at x = ox: panelling, pilasters, cornices, beams and coffers, and what is asked for."""
    x = w / 2
    before = set(g.objects)
    shell_of_room(g, w, l, wall, floor, ceiling)
    for o in set(g.objects) - before: o.location.x = ox
    mids = [first - 3.25 * k for k in range(bays)]
    for side, turn in ((-1, 90), (1, -90)):
        for k, z in enumerate(mids):
            if (side, k) not in skip: put('wainscot', ox + side * x, z, turn, 1, 0, g)
            put('cornice', ox + side * x, z, turn, 1, 0, g)
        for k in range(bays + 1): put('pilaster', ox + side * x, max(first + 1.625 - 3.25 * k, -l + .21), turn, 1, 0, g)
    for k in range(bays + 1): put('beam', ox, max(first + 1.625 - 3.25 * k, -l + .21), 0, w / 10.5, 0, g)
    for k, z in enumerate(mids): put('coffer', ox, z, 180 * (k % 2), w / 10.5, 0, g)
    for side in (-1, 1): put('wainscot', ox + side * (w / 4 + .75), -l, 0, (w / 2 - 1.5) / 3, 0, g)
    for k in (-1, 0, 1): put('cornice', ox + k * w / 3, -l, 0, w / 3 / 3.25, 0, g)
    for name, dx, z, turn, *stretch in extras: put(name, ox + dx, z, turn, stretch[0] if stretch else 1, 0, g)


def boards():
    """The game's wooden floor, near enough for the pictures: planks along the hall."""
    mat = plain('boards', '#4a2f1f', .55); nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where, turn, brick = nodes.new('ShaderNodeNewGeometry'), nodes.new('ShaderNodeMapping'), nodes.new('ShaderNodeTexBrick')
    turn.inputs['Rotation'].default_value = (0, 0, PI / 2)
    for key, value in (('Scale', 1.0), ('Mortar Size', .006), ('Brick Width', 2.6), ('Row Height', .19), ('Color1', (*srgb('#4d3120'), 1)), ('Color2', (*srgb('#3a2417'), 1)), ('Mortar', (*srgb('#170d08'), 1))): brick.inputs[key].default_value = value
    links.new(where.outputs['Position'], turn.inputs['Vector']); links.new(turn.outputs['Vector'], brick.inputs['Vector']); links.new(brick.outputs['Color'], nodes['Principled BSDF'].inputs['Base Color'])
    return mat


def scenes():
    scene = bpy.context.scene
    for name in NAMES: bpy.data.objects[name].name = name  # keep the names while the first kit comes in
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'src', 'assets', 'rooms', 'hall.glb'))
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != 'MESH': continue
        o.data.color_attributes[0].name = 'Col'
        for i, m in enumerate(o.data.materials):
            base = m.name.split('.')[0]
            if base in bpy.data.materials: o.data.materials[i] = bpy.data.materials[base]
    for mat in list(bpy.data.materials):
        if not mat.node_tree or 'Principled BSDF' not in mat.node_tree.nodes: continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 1.0 if 'moon' in mat.name else 1.6 if 'fire' in mat.name else 2.6; continue
        for link in list(shader.inputs['Base Color'].links): links.remove(link)
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    red, blue = plain('wallpaper', '#5a1c22', .8, '#481419'), plain('wallpaper blue', '#1c3346', .8, '#172a3a')
    wood, ceiling = boards(), plain('ceiling', '#2a1c14', .9)
    a, b, c, show = group('hall with dividers'), group('hall with screens'), group('sitting room'), group('parts')
    dress(a, 0, 10.5, 22, -4, 6, red, wood, ceiling, [('divider', 0, -7.25 - .0, 0), ('divider_b', 0, -13.75, 0), ('globe', -4.2, -4.2, 0), ('palm', 4.3, -6.2, 0), ('guestdoor_a', -5.25, -4, 90), ('guestdoor_b', 5.25, -4, -90), ('window', 5.25, -10.5, -90), ('picture_a', -5.25, -10.5, 90), ('bench', -5.15, -10.5, 90),
                                                      ('mirror', -5.25, -17.0, 90), ('stuffed_bear', 4.2, -15.2, -40), ('palm', -4.4, -12.8, 60)] + [('runner_a', 0, -1.7 - 3.25 * k, 0) for k in range(6)])
    dress(b, 40, 10.5, 22, -4, 6, blue, wood, ceiling, [('screen', -5.25, -6.0, 0), ('screen', 5.25, -9.6, 180), ('screen', -5.25, -13.2, 0), ('screen', 5.25, -16.8, 180), ('guestdoor_a', -5.25, -4, 90), ('picture_c', 5.25, -4, -90), ('half_column', -5.25, -8.875, 90), ('bookcase', 5.25, -7.25, -90), ('stuffed_bear', -4.2, -7.4, 60), ('palm', 4.3, -10.9, 0),
                                                       ('mirror', -5.25, -10.5, 90)] + [('runner_b', 0, -1.7 - 3.25 * k, 0) for k in range(6)])
    dress(c, 80, 13.0, 19, -4, 5, red, wood, ceiling, [('fireplace', -6.5, -7.25, 90), ('sofa_group', -3.2, -5.6, 200), ('rug_round', -3.2, -7.0, 0), ('bookcase', 6.5, -10.5, -90), ('picture_c', 6.5, -4.0, -90), ('piano', 3.9, -7.6, -35), ('globe', 5.4, -13.0, 0), ('palm', -5.6, -4.3, 0), ('palm', 5.6, -13.6, 90), ('stuffed_bear', -5.4, -10.6, 55),
                                                      ('billiard', 0, -13.2, 0), ('billiard_lamp', 0, -13.2, 0), ('window', -6.5, -13.75, 90), ('column', -2.6, -10.4, 0), ('column', 2.6, -10.4, 0), ('half_column', -6.5, -17.0, 90), ('half_column', 6.5, -17.0, -90)], skip={(-1, 1), (1, 2)})
    for x0, places in ((0, ((0, -4.2, 520), (0, -10.4, 560), (0, -17.6, 620))), (40, ((0, -4.2, 560), (0, -11, 560), (0, -17.8, 620)))):
        g = a if x0 == 0 else b
        for x, z, w in places: light(g, x0 + x, 3.7, z, w, '#ffb468', .25)
        light(g, x0, 3.0, -1.2, 160, '#ffbe7c', .3, False)
    for x, y, z, w, col, sh in ((0, 3.8, -5.5, 560, '#ffb468', True), (0, 3.5, -13.2, 380, '#ffc27a', False), (-5.6, .5, -7.25, 45, '#ff7a30', False), (3.6, 3.6, -6.4, 240, '#ffb468', True), (0, 3.6, -16.5, 200, '#ffb468', False)): light(c, 80 + x, y, z, w, col, .25, sh)
    # every part once, in two rows far away
    rows = [[('divider', 11.4), ('divider_b', 11.4), ('screen', 3.8), ('column', 1.5), ('half_column', 1.5), ('fireplace', 3.6)], [('billiard', 2.6), ('piano', 2.4), ('sofa_group', 3.7), ('globe', 1.4), ('palm', 2.4), ('bookcase', 3.1), ('stuffed_bear', 1.5)]]
    spots = {}
    for row, z0 in zip(rows, (0, -60)):
        x = (200 if z0 == 0 else 320) - sum(w for _, w in row) / 2
        for name, w in row: spots[name] = (x + w / 2 - (1.65 if name == 'screen' else 0), z0); put(name, *spots[name], 0, 1, 0, show); x += w
    put('billiard_lamp', spots['billiard'][0], -60.0, 0, 1, 0, show).location.z = -2.05
    for k, name in enumerate(('runner_a', 'runner_a', 'runner_b', 'runner_b')): put(name, 434 + 4 * (k // 2), -90 - 3.25 * (k % 2), 0, 1, 0, show)
    put('rug_round', 443, -91.6, 0, 1, 0, show)
    for name in NAMES: bpy.data.objects.remove(bpy.data.objects[name])
    for o in list(scene.collection.objects): bpy.data.objects.remove(o)
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .24, .18, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .55
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12
    scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
    studio = group('studio lamps')
    for x, y, z, watts in ((186, 6, 8, 1500), (200, 7, 9, 1500), (214, 6, 8, 1500), (200, 2, 12, 900), (311, 5, -53, 900), (320, 6, -52, 900), (329, 5, -53, 900), (438, 6, -88, 1500)): light(studio, x, y, z, watts, '#ffdcb0', .4, False)
    return scene, cam, {'dividers': a, 'screens': b, 'sitting': c, 'parts': show, 'studio': studio}, spots


SHOTS_ = {  # name: (rooms, from, to, vertical angle, width, height) in game axes; a part's name as room means its place in the row
    'sheet-walls': (('parts', 'studio'), (200, 1.7, 26), (200, 2.35, 0), 13.0, 2600, 450), 'sheet-furniture': (('parts', 'studio'), (320, 1.7, -40.0), (320, 1.45, -60), 10.0, 2600, 500), 'carpets': (('parts', 'studio'), (438.8, 8.0, -83.5), (438.8, 0, -91.5), 32, 2600, 560),
    'dividers': (('dividers',), (.6, 1.7, -.9), (0, 2.1, -12), 66, 1280, 720), 'dividers-near': (('dividers',), (-1.2, 1.7, -3.6), (2.6, 2.5, -8.0), 66, 1280, 720), 'screens': (('screens',), (40, 1.7, -.9), (40, 2.1, -12), 66, 1280, 720), 'sitting': (('sitting',), (81.0, 1.7, -.7), (79.6, 1.75, -12), 68, 1280, 720),
    'sitting-fire': (('sitting',), (79.4, 1.7, -8.9), (74.2, 1.6, -6.3), 64, 1280, 720), 'sitting-piano': (('sitting',), (80.6, 1.7, -5.2), (84.2, 1.3, -9.4), 62, 1280, 720)}
NEAR = {'divider': ((-3.2, 1.7, 5.0), (-1.4, 2.5, 0), 52), 'divider_b': ((2.6, 1.7, 5.0), (1.6, 2.4, 0), 52), 'screen': ((3.2, 1.7, 3.8), (1.6, 2.3, 0), 62), 'column': ((.7, 1.7, 4.4), (.7, 2.3, 0), 58), 'fireplace': ((-.8, 1.7, 3.8), (0, 2.2, 0), 62), 'billiard': ((1.6, 1.7, 2.6), (0, .6, .1), 48),
        'piano': ((1.5, 1.7, 2.4), (0, .9, 0), 46), 'sofa_group': ((-.3, 1.6, 3.3), (0, .4, .6), 46), 'globe': ((.7, 1.5, 1.8), (0, .65, 0), 42), 'palm': ((0, 1.7, 3.4), (0, 1.4, 0), 52), 'bookcase': ((-.8, 1.7, 3.2), (0, 1.5, 0), 54), 'stuffed_bear': ((-.45, 1.7, 2.1), (0, 1.25, 0), 56), 'bear_face': ((-.05, 1.66, 1.0), (0, 1.76, 0), 34)}


def one_sheet():
    """Lays the three strips under each other as parts-sheet.png."""
    strips, folder = [], os.path.join(ROOT, 'pictures')
    for name in ('carpets', 'sheet-furniture', 'sheet-walls'):  # Blender counts rows from below
        image = bpy.data.images.load(os.path.join(folder, f'parts-{name}.png')); w, h = image.size
        q = np.empty(w * h * 4, np.float32); image.pixels.foreach_get(q); strips.append(q.reshape(h, w, 4)); bpy.data.images.remove(image)
        os.remove(os.path.join(folder, f'parts-{name}.png'))
    whole = np.concatenate(strips)
    out = bpy.data.images.new('sheet', whole.shape[1], whole.shape[0]); out.pixels.foreach_set(whole.ravel())
    out.filepath_raw, out.file_format = os.path.join(folder, 'parts-sheet.png'), 'PNG'; out.save(); bpy.data.images.remove(out)


def pictures(scene, cam, groups, spots):
    for name, (at, aim, angle) in NEAR.items():
        x, z = spots['stuffed_bear' if name == 'bear_face' else name]
        SHOTS_[name] = (('parts', 'studio'), (x + at[0], at[1], z + at[2]), (x + aim[0], aim[1], z + aim[2]), angle, 1000, 760)
    wanted = os.environ.get('SHOTS', ','.join(k for k in SHOTS_ if k not in NEAR))
    for name in wanted.split(','):
        if name not in SHOTS_: continue
        rooms, at, aim, angle, wide, high = SHOTS_[name]
        for key, g in groups.items(): g.hide_render = key not in rooms
        cam.location = (at[0], -at[2], at[1]); cam.data.sensor_fit, cam.data.angle = 'VERTICAL', math.radians(angle)
        cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        less = min(1, 960 / wide); scene.render.resolution_x, scene.render.resolution_y = round(wide * less), round(high * less)
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'parts-{name}.png')
        bpy.ops.render.render(write_still=True)
    if {'carpets', 'sheet-furniture', 'sheet-walls'} <= set(wanted.split(',')): one_sheet()
    for g in groups.values(): g.hide_render = False
    cam.location, cam.data.angle = (.6, .9, 1.7), math.radians(66)
    cam.rotation_euler = (Vector((0, 12, 2.1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()


def main():
    start(7)
    Kit.figured = True
    white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-fire': material('glow-fire', '#7a340c', .5, emit='#e2560f')}
    for make in (divider, divider_b, screen, column, half_column, fireplace, billiard, billiard_lamp, piano, sofa_group, globe, palm, bookcase, stuffed_bear, lambda: runner('runner_a', 115), lambda: runner('runner_b', 116), rug_round): snap(make())
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    hk.GLB, hk.NAMES, hk.LIMITS, hk.CENTRED = GLB, NAMES, MOST, tuple(NAMES)
    inspect(hk.check())
    if os.environ.get('SHOTS') == 'nothing': return
    got = scenes()
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    pictures(*got)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'hall-parts.blend'), compress=True)


if __name__ == '__main__':
    main()
