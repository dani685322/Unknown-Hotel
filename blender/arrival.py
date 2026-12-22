"""The lift in which every run begins: its front in the lobby, with doors that open, and the cabin behind it.

    blender --background --factory-startup --threads 4 --python blender/arrival.py

Writes src/assets/rooms/arrival.glb, checks it (names, sizes, doors clear, no holes seen from inside) and saves
scenes/arrival.blend. `arrival_preview.py` takes the pictures. Original designs, in the manner of `hall_kit.lift_lobby`.

All coordinates are GAME axes: x right, y up, front +z. Two top-level nodes at the origin:
  lift_front   children doorLeft, doorRight (position 0 = closed; open = x -0.86 / +0.86) and
               needle (turns about z: 0 = pointing left at the lobby, -180 degrees = pointing right at the top floor)
  lift_cabin   z = -0.05 .. -2.55, seen from inside only
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hall_kit
from hall_kit import *

GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'arrival.glb')
BLEND = os.path.join(HERE, 'scenes', 'arrival.blend')
OW, OH, SLIDE = .85, 2.75, .86          # half width and height of the opening, travel of a leaf
F = .24                                  # front of the facade
NEEDLE = (0, 3.005, F + .075)
EYE = (0, 1.7, -1.5)
MAHOGANY, OXBLOOD, LACQUER = rgb('#653220'), rgb('#7a1c20'), rgb('#1c4a3a')
FELT, CANVAS = rgb('#94836a'), rgb('#56674a')


# ---------------------------------------------------------------- small helpers
def sided(nx, ny, tone, soft=.42):
    """Tone of a carved flank by the way it looks: brighter toward the lamps above."""
    return tone * (1.12 + soft * (.35 * -nx + .94 * ny))


def bends(pts, off):
    """Keeps only the points a line needs to stay within `off` of its curve: many in the curls, few in between."""
    a, b = pts[0], pts[-1]; d = b - a
    far, k = max((abs(d.x * (q.y - a.y) - d.y * (q.x - a.x)) / max(1e-9, d.length) if d.length > 1e-6 else (q - a).length, i) for i, q in enumerate(pts))
    return [a, b] if far < off or len(pts) < 3 else bends(pts[:k + 1], off)[:-1] + bends(pts[k:], off)


def vine(p, points, thick, base, tone, high=.014, off=.0065, tip=.25):
    """A whiplash line of the art nouveau: a ridge with two flanks that swells and thins out. `points` are flat."""
    line = bends([Vector((q.x, q.y)) for q in curve([(x, y, 0) for x, y in points], 8)], off)
    n, rows = len(line) - 1, []
    for k, q in enumerate(line):
        d = (line[min(k + 1, n)] - line[max(k - 1, 0)]).normalized(); t = k / n
        w = thick * (.55 + .75 * math.sin(PI * min(1, t * 1.15 + .12))) * (1 if t < .75 else max(tip, 1 - (t - .75) * 3)); side = Vector((-d.y, d.x))
        rows.append((q + side * w, q, q - side * w, side, base + high * min(1, .45 + .55 * w / thick)))
    for (l0, m0, r0, s0, h0), (l1, m1, r1, s1, h1) in zip(rows, rows[1:]):
        s = (s0 + s1) / 2
        p.face([(*m0, h0), (*m1, h1), (*l1, base), (*l0, base)], sided(s.x, s.y, tone))
        p.face([(*r0, base), (*r1, base), (*m1, h1), (*m0, h0)], sided(-s.x, -s.y, tone))


def petal(p, x, y, angle, long, wide, base, tone, high=.012, fat_at=.5):
    a = math.radians(angle); d, s = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a))); b = Vector((x, y))
    left, right, tip, mid = b + d * long * fat_at + s * wide / 2, b + d * long * fat_at - s * wide / 2, b + d * long, b + d * long * fat_at
    for way, q in ((1, left), (-1, right)):
        for u, v in ((b, mid), (mid, tip)):
            pts = [(*u, base if u is b else base + high), (*v, base + high if v is mid else base), (*q, base)]
            p.face(pts if way > 0 else [pts[0], pts[2], pts[1]], sided(s.x * way, s.y * way, tone))


def ridge(p, a, b, w, z, high, tone):
    """A straight bar with a sharp back."""
    a, b = Vector(a), Vector(b); s = Vector((a.y - b.y, b.x - a.x)).normalized() * w
    p.face([(*a, z + high), (*b, z + high), (*(b + s), z), (*(a + s), z)], tone * 1.45); p.face([(*(a - s), z), (*(b - s), z), (*b, z + high), (*a, z + high)], tone * .85)


def line(p, a, b, w, z, tone):
    """A flat pen stroke."""
    a, b = Vector(a), Vector(b); s = Vector((a.y - b.y, b.x - a.x)).normalized() * w
    p.face([(*(a - s), z), (*(b - s), z), (*(b + s), z), (*(a + s), z)], tone, False)


def hole(p, x, y, z, s, tone, half=0):
    """A flat keyhole; half = +-1 draws only that side of it."""
    pts = [(-.032, -.08), (.032, -.08), (.012, .01), (.036, .045), (.024, .076), (0, .085), (-.024, .076), (-.036, .045), (-.012, .01)]
    if half > 0: pts = [(0, -.08)] + pts[1:6]
    if half < 0: pts = [(0, .085)] + pts[6:] + [(-.032, -.08), (0, -.08)]
    p.face([(x + a * s, y + b * s, z) for a, b in pts], tone, False)


def stilted(r, n, foot):
    """A half circle standing on two short legs, from right to left."""
    return [(r, -foot)] + [(r * math.cos(a), r * math.sin(a)) for a in (k / n * PI for k in range(n + 1))] + [(-r, -foot)]


# ---------------------------------------------------------------- the front in the lobby
def numeral(k):
    """Floors as bare strokes: one to six, on a square one high."""
    vee = lambda x: [((x - .27, .5), (x, -.5)), ((x, -.5), (x + .27, .5))]
    bar = lambda x: [((x, -.5), (x, .5))]
    return {1: bar(0), 2: bar(-.17) + bar(.17), 3: bar(-.32) + bar(0) + bar(.32), 4: bar(-.40) + vee(.14), 5: vee(0), 6: vee(-.14) + bar(.40)}[k]


def front():
    p = Kit('lift_front', 71)
    out = OW + .12
    for s in (-1, 1): x0, x1 = sorted((s * OW, s * 1.66)); p.grid([[(x0 + (x1 - x0) * i / 2, y, F) for i in range(3)] for y in (0, .9, 1.8, OH)], lambda j, i: ENAMEL * (1.15 - .1 * j))
    p.grid([[(-1.66 + 3.32 * i / 6, y, F) for i in range(7)] for y in (OH, 3.25, 3.86)], lambda j, i: ENAMEL * (1.2 if i in (2, 3, 4) else .95))
    for s in (-1, 1):
        p.face([(s * 1.66, 0, F), (s * 1.66, 0, .05), (s * 1.66, 3.86, .05), (s * 1.66, 3.86, F)][::s], ENAMEL * .8)
        # a board along the wall: the open leaf ends behind it
        x0, x1 = sorted((s * 1.65, s * 1.70)); quad(p, x0, x1, 0, 3.88, .05, DARK * 1.3); p.face([(s * 1.70, 0, .05), (s * 1.70, 0, 0), (s * 1.70, 3.88, 0), (s * 1.70, 3.88, .05)][::s], DARK * 1.1)
        x0, x1 = sorted((s * (out - .01), s * 1.672)); p.run([(F + .042, 0), (F + .042, .17), (F + .030, .19, 1.5), (F + .030, .20)], x0, x1, IRON * 1.1, 'R' if s > 0 else 'L')
        p.sweep(rect(.20, 1.02, s * 1.11, .78), [(0, F), (-.003, F + .014, 1.6), (-.02, F + .010, 1.2), (-.032, F + .001, .6), (-.05, F + .008, 1.4)], ENAMEL * 1.3, cap=1.15)
    # crown, as before
    p.wrap([(0, 3.86, .7), (.012, 3.872, 1.5), (.004, 3.89), (.004, 3.955), (.02, 3.97, .7), (.04, 3.985, 1.4), (.07, 4.03, 1.1), (.10, 4.06, 1.4), (.105, 4.085, 1.5), (.09, 4.10, 1.3), (.02, 4.11, 1.2)], 3.18, F + .05, WOOD * 1.1, top=1)
    p.mat = 'brass'
    for k in range(25): p.stud(-1.50 + k * .125, 3.922, F + .054, .030, GOLD, .6, .022)
    p.sweep([(-.36, 4.10), (.36, 4.10), (.20, 4.15), (.10, 4.2), (-.10, 4.2), (-.20, 4.15)], [(0, F), (0, F + .09), (-.012, F + .105, 1.5)], GOLD * .85, cap=1)
    p.mat = 'walnut'; p.face([(-1.60, 4.105, 0), (-1.60, 4.105, F + .06), (1.60, 4.105, F + .06), (1.60, 4.105, 0)], DARK * .6)
    # the opening: a heavy brass frame; its reveal runs back to the leaves
    p.mat = 'brass'
    p.sweep([(OW, .02), (OW, OH), (-OW, OH), (-OW, .02)], [(.12, F, .7), (.12, F + .045, 1.0), (.108, F + .068, 1.5), (.084, F + .070, 1.3), (.072, F + .040, .7), (.042, F + .040, 1.0), (.030, F + .060, 1.5), (.008, F + .056, 1.3), (0, F + .03, .9), (0, .045, .6)], GOLD, False)
    for s in (-1, 1):
        for k in range(10): p.stud(s * (OW + .057), .20 + k * .275, F + .040, .015, GOLD * 1.3, .8)
    p.block(2 * out + .06, .022, .33, 0, .011, .215, GOLD * .7, 'BD')  # sill
    # Track, head and pocket of the leaves: dark strips, so that no gap shows daylight from either side.
    p.face([(1.0, .003, .05), (-1.0, .003, .05), (-1.0, .022, .05), (1.0, .022, .05)], GOLD * .5, False)
    flat_ = lambda z0, z1, y, tone: p.face([(-1.0, y, z1), (1.0, y, z1), (1.0, y, z0), (-1.0, y, z0)], tone, False)
    flat_(-.05, .05, .003, GOLD * .30)
    for z in (-.034, .010, .044): flat_(z - .006, z + .004, .0045, GOLD * .85)
    p.mat = 'walnut'
    p.face([(-1.0, OH + .015, -.05), (1.0, OH + .015, -.05), (1.0, OH + .015, .05), (-1.0, OH + .015, .05)], IRON * .5, False)
    quad(p, -1.0, 1.0, OH - .006, OH + .016, -.0495, IRON * .5, False)
    p.face([(1.0, OH - .005, .047), (-1.0, OH - .005, .047), (-1.0, OH + .016, .047), (1.0, OH + .016, .047)], IRON * .5, False)
    for s in (-1, 1):
        x0, x1 = sorted((s * (OW - .001), s * 1.12))
        p.face([(x1, 0, .047), (x0, 0, .047), (x0, OH + .016, .047), (x1, OH + .016, .047)], IRON * .5, False)
        x0, x1 = sorted((s * (OW + .005), s * 1.12)); quad(p, x0, x1, 0, OH + .016, -.048, IRON * .5, False)
    dial(p)
    # columns with their globes
    for s in (-1, 1):
        with p.stand(s * 1.42, 0, .30):
            p.mat = 'walnut'
            p.sweep(rect(.30, .30), [(.02, 0), (.02, .20), (0, .22, 1.5), (0, .62), (.02, .65, 1.5), (.02, .69, 1.4)], IRON * 1.2, cap=1.2)
            p.turn([(.088, .74), (.092, 1.2), (.078, 2.70)], ENAMEL * 1.8, 12, flute=.16)
            p.mat = 'brass'
            p.turn([(.130, .69), (.132, .715, 1.4), (.098, .74, .8), (.112, .765, 1.5), (.088, .785)], GOLD, 10)
            p.turn([(.082, 2.68), (.098, 2.70, 1.5), (.080, 2.73, .8), (.100, 2.80), (.150, 2.88, 1.4), (.150, 2.91, 1.5), (.046, 2.94), (.075, 2.99, 1.4), (.050, 3.0)], GOLD, 10)
            p.mat = 'glow-lamp'; p.turn([(.050, 2.99), (.105, 3.03), (.130, 3.12), (.105, 3.21), (.040, 3.245)], STONE, 10)
            p.mat = 'brass'; p.turn([(.050, 3.235), (.044, 3.265, 1.4), (.015, 3.285), (.024, 3.31, 1.5), (0, 3.36, 1.5)], GOLD, 6)
            for k in range(4): a = (k + .5) * PI / 2; p.pipe([(r * math.cos(a), r * math.sin(a), z) for r, z in ((.06, 2.985), (.138, 3.07), (.140, 3.16), (.05, 3.245))], .007, GOLD, 3)
        p.mat = 'walnut'
        with p.moved((s * 1.42, .41, .45)): p.sweep(rect(.20, .28), [(0, 0), (-.012, .014, 1.6), (-.03, .004, .7)], IRON * 1.3, cap=1.1)
    # call plate: one button is lit
    p.mat = 'brass'; x = 1.11
    p.sweep(notched(.13, .36, x, 1.50, .025), [(0, F), (-.004, F + .014, 1.3), (-.014, F + .016, 1.5)], GOLD * 1.1, cap=1)
    keyhole(p, x, 1.60, F + .016, .26, GOLD * 1.2)
    for y in (1.51, 1.41):
        with p.moved((x, y, F + .015)): p.turn([(.032, 0), (.030, .010, 1.5), (.021, .006, .7)], GOLD, 9)
    p.mat = 'glow-lamp'; p.globe(x, 1.51, F + .018, .019, STONE, 7, 3, .9)
    p.mat = 'walnut'; p.globe(x, 1.41, F + .016, .019, CREAM, 7, 3, .9)
    return p.done(.4, .24, [((s * 1.42, 3.12, .52), WARM, .9, 1.7) for s in (-1, 1)])


def dial(p):
    """A golden fan round a half dial with seven stops: the lobby's keyhole on the left, then the floors one to six."""
    foot, inner = .055, .47
    with p.moved((0, NEEDLE[1], 0)):
        n = 11
        for k in range(n):
            a, b = k / n * PI, (k + 1) / n * PI; m = (a + b) / 2
            q = lambda r, t, z: (r * math.cos(t), r * math.sin(t), F + z)
            p.face([q(inner, a, .012), q(.75, a, .012), q(.79, m, .045), q(inner, m, .045)], GOLD * (1.2 if k % 2 else 1.0)); p.face([q(inner, m, .045), q(.79, m, .045), q(.75, b, .012), q(inner, b, .012)], GOLD * (.72 if k % 2 else .6))
        for s in (-1, 1): x0, x1 = sorted((s * inner, s * .75)); quad(p, x0, x1, -foot, 0, F + .012, GOLD * .7)
        p.sweep(stilted(.775, 20, foot), [(.070, F), (.068, F + .042, 1.0), (.045, F + .066, 1.6), (-.004, F + .050, .9), (-.040, F + .010, .7)], GOLD, False)
        p.sweep(stilted(inner, 18, foot), [(.014, F + .02), (.012, F + .060, 1.0), (-.008, F + .080, 1.6), (-.034, F + .040, .7)], GOLD, False)
        p.run([(F, -.135), (F + .060, -.130, .8), (F + .074, -.115, 1.5), (F + .074, -.075, 1.2), (F + .055, -.058, 1.5), (F, -.054, 1.2)], -.97, .97, GOLD, 'LR')
        p.mat = 'walnut'; z = F + .042
        rim = stilted(.442, 18, foot)
        mid = p.add([(0, 0, z)], [CREAM * 1.35], False); edge = p.add([(a, b, z) for a, b in rim], [CREAM * .95] * len(rim), False)
        for k in range(len(rim)): p.tie((mid, edge + k, edge + (k + 1) % len(rim)))
        z += .002
        for k in range(13):
            a = PI - k / 12 * PI; c, s = math.cos(a), math.sin(a); r0 = .392 if k % 2 == 0 else .408
            line(p, (c * r0, s * r0), (c * .428, s * .428), .006 if k % 2 == 0 else .003, z, RED if k == 12 else BLACK)
        for k in range(1, 7):
            a = PI - k / 6 * PI; up, right = Vector((math.cos(a), math.sin(a))), Vector((math.sin(a), -math.cos(a))); at = up * .335
            for (x0, y0), (x1, y1) in numeral(k): line(p, at + right * x0 * .085 + up * y0 * .085, at + right * x1 * .085 + up * y1 * .085, .0062, z, RED if k == 6 else BLACK)
        with p.moved((-.335, 0, 0), (0, 0, 90)): hole(p, 0, 0, z, .52, BLACK)
        for k in range(12):  # a fine line under the numerals
            a, b = k / 12 * PI, (k + 1) / 12 * PI; p.face([(r * math.cos(t), r * math.sin(t), z) for r, t in ((.264, a), (.269, a), (.269, b), (.264, b))], BLACK, False)
        p.mat = 'brass'
        p.turn([(.052, F + .042), (.050, F + .088, 1.2), (.034, F + .102, 1.5), (0, F + .106, 1.5)], GOLD, 10)
        for s in (-1, 1): p.pipe(spiral(s * 1.17, .565, .105, -s, -1, 1.25, 10, F + .02, [(.14, .025), (.32, .030), (.50, -.005)]), fat(.030, .15), GOLD * .9, 3)


def needle():
    """Points left at rest. The brass boss over its middle belongs to the dial and does not turn."""
    p = Kit('needle', 72)
    red = RED * 1.35
    top = [(0, -.012), (-.24, -.009), (-.255, -.024), (-.405, 0), (-.255, .024), (-.24, .009), (0, .012), (.10, .020), (.115, 0), (.10, -.020)]
    p.face([(x, y, .004) for x, y in top][::-1], red, False)
    p.sweep(top[::-1], [(0, -.006), (0, .004)], red * .45)
    return p.done(.1, .8, dirt=0)


# ---------------------------------------------------------------- the leaves
def leaf_side(p, s, inside):
    """One face of a leaf. The seam is at x = 0, the leaf reaches to s * 0.86. Flat at .014, nothing prouder than .030."""
    S = .014
    X = lambda pts: [(s * x, y) for x, y in pts]
    ring = lambda pts: X(pts)[::s]
    y0, y1, w = .008, 2.758, .84
    p.mat = 'gloss'
    cols, rows = (0, .28, .56, w), (y0, .6, 1.3, 2.0, y1)
    # lacquer, a little brighter where hands and lamps have been, with a long soft sheen
    p.grid([[(s * x, y, S) for x in cols][::s] for y in rows], lambda j, i: LACQUER * (.82 + .10 * j - .16 * abs((i if s > 0 else 3 - i) - 1) + (.20 if j in (2, 3) else 0)))
    p.mat = 'brass'
    p.sweep(rect(w - .004, y1 - y0 - .004, s * w / 2, (y0 + y1) / 2), [(0, S), (-.004, S + .009, 1.4), (-.024, S + .009, 1.1), (-.030, S + .001, .6)], GOLD)
    p.sweep(rect(w - .11, y1 - y0 - .11, s * w / 2, (y0 + y1) / 2), [(0, S), (-.005, S + .005, 1.4), (-.010, S, .7)], GOLD * .9)
    # window
    cx, cy = s * .435, 1.745
    p.sweep(oval(.27, .42, 15, cx, cy), [(.046, S), (.038, S + .011, 1.35), (.012, S + .016, 1.6), (0, S + .003, .6)], GOLD)
    p.mat = 'pane'
    glass = rgb('#7d8a78') if inside else rgb('#a3b8a6')
    tones = [glass * (.42 + .40 * max(0, math.sin(k / 15 * math.tau + .5))) for k in range(15)]
    mid = p.add([(cx, cy + .02, S + .004)], [glass * 1.05], False); edge = p.add([(a, b, S + .004) for a, b in oval(.272, .422, 15, cx, cy)], tones, False)
    for k in range(15): p.tie((mid, edge + k, edge + (k + 1) % 15))
    hole(p, cx, cy - .005, S + .0055, 1.15, glass * .34)
    # whiplash stems: one round the window, one curled below, one over the top
    p.mat = 'brass'; g = GOLD * 1.05
    vine(p, X([(.075, .14), (.10, .50), (.22, .86), (.50, 1.14), (.71, 1.40), (.755, 1.76), (.66, 2.09), (.44, 2.23), (.25, 2.16), (.19, 2.03), (.25, 1.95)]), .0135, S, g)
    vine(p, X([(.085, .14), (.26, .34), (.52, .42), (.71, .58), (.735, .84), (.62, .98), (.48, .92), (.47, .79), (.55, .75)]), .0125, S, g)
    vine(p, X([(.050, 1.33), (.070, 1.62), (.095, 2.0), (.105, 2.32), (.22, 2.54), (.45, 2.60), (.66, 2.52), (.72, 2.38), (.64, 2.29)]), .0115, S, g)
    turned = lambda a: a if s > 0 else 180 - a
    for x, y, a, long, wide in ((.55, .75, 40, .13, .045), (.55, .75, -10, .11, .04), (.55, .75, 90, .10, .036),       # lilies at the ends
                                (.64, 2.29, 200, .13, .045), (.64, 2.29, 245, .12, .04), (.64, 2.29, 155, .10, .036),
                                (.25, 1.95, -80, .10, .036), (.25, .93, 118, .20, .055), (.42, .385, 65, .17, .05), (.105, 2.32, 60, .19, .05), (.30, 2.565, -52, .14, .042), (.735, .84, 95, .24, .05), (.09, 1.90, 48, .13, .04)):
        petal(p, s * x, y, turned(a), long, wide, S, g * 1.05)
    for a, long in ((84, .40), (62, .37), (40, .34), (18, .32)): petal(p, s * .030, .075, turned(a), long, .085, S, g * .95, .013, .62)  # half a palmette at the foot
    # half of the hotel's crest; the seam splits its keyhole
    y, t = 1.13, S + .016
    shield = [(0, -.20), (.105, -.10), (.130, .06), (.075, .17), (0, .17)]; rim = [(0, -.185), (.095, -.093), (.117, .055), (.068, .157), (0, .157)]; top = [(0, -.15), (.072, -.075), (.092, .05), (.052, .13), (0, .13)]
    for (a, b), (c, d), (e, f), (h, i), (m, n), (q, r) in zip(shield, shield[1:], rim, rim[1:], top, top[1:]):
        lit = lambda v: sided(s * (d - b), -(c - a), GOLD * 1.15, 3.0)
        p.face([(s * a, y + b, S), (s * c, y + d, S), (s * h, y + i, t), (s * e, y + f, t)][::s], lit(0)); p.face([(s * e, y + f, t), (s * h, y + i, t), (s * q, y + r, t - .004), (s * m, y + n, t - .004)][::s], GOLD * 1.6)
    p.face([(s * a, y + b, t - .004) for a, b in top][::s], GOLD * 1.0)
    p.face([(0, y - .20, S), (0, y - .185, t), (0, y + .157, t), (0, y + .17, S)][::s], GOLD * .6)
    hole(p, 0, y - .005, t - .0025, 1.25, BLACK, s)


def door(s):
    p = Kit('doorRight' if s > 0 else 'doorLeft', 73)
    with p.moved((0, 0, .010)): leaf_side(p, s, False)
    with p.moved((0, 0, .010), (0, 180, 0)): leaf_side(p, -s, True)
    y0, y1, a, b = .008, 2.758, -.004, .024
    p.mat = 'brass'; p.face([(0, y0, a), (0, y0, b), (0, y1, b), (0, y1, a)][::s], GOLD * .55)   # the edge that meets the other leaf
    # The last two centimetres are a thin tongue behind the jamb; when open it lies in the wall, not beside the facade.
    p.mat = 'gloss'; x0, x1 = sorted((s * .840, s * .860)); quad(p, x0, x1, y0, y1, -.0015, LACQUER * .4, False)
    p.face([(x1, y0, -.0125), (x0, y0, -.0125), (x0, y1, -.0125), (x1, y1, -.0125)], LACQUER * .5, False)
    p.face([(s * .840, y0, b), (s * .840, y0, -.0015), (s * .840, y1, -.0015), (s * .840, y1, b)][::s], LACQUER * .4, False)
    return p.done(.25, .35, dirt=.55)


# ---------------------------------------------------------------- the cabin
WX, Z0, Z1 = 1.15, .05, 2.55       # half width; front and back, as distances behind the facade
UP = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # drawing on the floor, read by someone who looks at the doors


def around(p, profile, tone, x=.905):
    """A moulding along the front returns, both sides and the back, closed at its two ends beside the doors."""
    ring = [(-x, Z0), (-WX, Z0), (-WX, Z1), (WX, Z1), (WX, Z0), (x, Z0)]
    with p.stand():
        p.sweep(ring, profile, tone, False)
        cut = [(o, u) for o, u, *_ in profile]
        cut = ([(0, cut[0][1])] if cut[0][0] else []) + cut + ([(0, cut[-1][1])] if cut[-1][0] else [])
        p.face([(-x, Z0 + o, u) for o, u in cut], tone); p.face([(x, Z0 + o, u) for o, u in cut[::-1]], tone)


def field(p, x0, x1, y0, y1, bays, c, d, tone):
    """Plain wood round the panels: `bays` [(left, right)] between the heights c and d."""
    marks = [x0] + [v for bay in bays for v in bay] + [x1]
    for a, b in zip(marks[::2], marks[1::2]): quad(p, a, b, y0, y1, 0, tone)
    for a, b in bays: quad(p, a, b, y0, c, 0, tone); quad(p, a, b, d, y1, 0, tone)


def dado(p, x0, x1, bays):
    field(p, x0, x1, .13, .91, bays, .20, .85, MAHOGANY * 1.05)
    for a, b in bays: p.sweep(rect(b - a, .65, (a + b) / 2, .525), [(.003, 0), (-.008, .013, 1.7), (-.030, -.006, .6), (-.064, .008, 1.5)], MAHOGANY, cap=1.12)


def frieze(p, x0, x1, bays):
    field(p, x0, x1, 2.18, 2.51, bays, 2.24, 2.45, MAHOGANY)
    for a, b in bays:
        p.sweep(rect(b - a, .21, (a + b) / 2, 2.345), [(0, 0), (-.007, .010, 1.7), (-.018, -.004, .6)], MAHOGANY, cap=.75)
        p.mat = 'brass'; x, w = (a + b) / 2, min(.17, (b - a) * .3)
        for t in (-1, 1): petal(p, x + t * .020, 2.345, 90 - 90 * t, w, .050, -.004, GOLD * .95, .014, .4)
        p.stud(x, 2.345, -.004, .024, GOLD * 1.2, .9); p.mat = 'walnut'


def padded(p, a, b, nx, ny=6):
    """Buttoned oxblood leather in a mahogany frame with a brass fillet."""
    y0, y1 = 1.075, 2.125; x, y = (a + b) / 2, (y0 + y1) / 2; w, h = b - a, y1 - y0
    p.sweep(rect(w, h, x, y), [(0, 0), (-.007, .022, 1.35), (-.038, .016, 1.3)], MAHOGANY * 1.1)
    p.mat = 'brass'; p.sweep(rect(w - .060, h - .060, x, y), [(0, .012), (-.004, .024, 1.5), (-.010, .008, .8)], GOLD * .9); p.mat = 'walnut'
    m = .036
    tufted(p, lambda u, v, up: (a + m + (w - 2 * m) * u, y0 + m + (h - 2 * m) * v, .004 + up), nx, ny, .046, OXBLOOD, True, .30)


def cabin():
    p = Kit('lift_cabin', 90)
    # floor: narrow boards, worn paler in the middle, and a brass threshold
    n = 9
    for k in range(n):
        a, b = -WX + 2 * WX * k / n, -WX + 2 * WX * (k + 1) / n; t = MAHOGANY * rng.uniform(.62, .95) * (1.15 if 2 < k < 6 else 1)
        for z0, z1 in ((-.10, -.75), (-.75, -1.75), (-1.75, -2.55)): p.face([(a + .002, 0, z0), (b - .002, 0, z0), (b - .002, 0, z1), (a + .002, 0, z1)], t)
    p.face([(-WX, -.003, -.05), (WX, -.003, -.05), (WX, -.003, -2.55), (-WX, -.003, -2.55)], BLACK, False)
    p.mat = 'brass'; p.face([(-.90, .004, -.05), (.90, .004, -.05), (.90, .004, -.115), (-.90, .004, -.115)], GOLD * .8, False)
    p.face([(-.90, .004, -.115), (.90, .004, -.115), (.90, 0, -.120), (-.90, 0, -.120)], GOLD * 1.2, False)
    for z in (-.070, -.094): p.face([(-.90, .0046, z), (.90, .0046, z), (.90, .0046, z - .007), (-.90, .0046, z - .007)], GOLD * .25, False)
    p.mat = 'walnut'
    # mouldings all round
    around(p, [(.028, 0), (.028, .105), (.020, .122, 1.6), (.008, .132, 1.3), (0, .138, .7)], DARK * 1.1)
    around(p, [(0, .895), (.016, .900, .7), (.020, .918, 1.5), (.010, .930), (.010, 1.000, .9), (.034, 1.012, .7), (.032, 1.038, 1.6), (0, 1.050, 1.5)], MAHOGANY * 1.1)
    around(p, [(0, 2.135), (.014, 2.140, .7), (.022, 2.160, 1.6), (.012, 2.175, 1.4), (0, 2.185, .8)], MAHOGANY * 1.1)
    around(p, [(0, 2.500), (.014, 2.505, .7), (.020, 2.520, 1.6), (.012, 2.532, 1.3), (.012, 2.575, .9), (.028, 2.586, 1.5), (.070, 2.612, 1.0), (.104, 2.690, 1.4), (.130, 2.750, 1.1)], MAHOGANY * 1.05)
    p.mat = 'brass'
    walls = [((-WX, 0, -1.30), 90, 1.25), ((WX, 0, -1.30), -90, 1.25), ((0, 0, -Z1), 0, 1.15)]
    for loc, turn, half in walls:
        with p.moved(loc, (0, turn, 0)):
            m = round(2 * half / .23)
            for k in range(1, m): p.stud(-half + 2 * half * k / m, 2.554, .012, .019, GOLD * 1.1, .8, .016)
    p.mat = 'walnut'
    # both sides
    side = [(-1.15, -.59), (-.49, .49), (.59, 1.15)]
    for loc, turn, half in walls[:2]:
        with p.moved(loc, (0, turn, 0)):
            dado(p, -1.25, 1.25, side); frieze(p, -1.25, 1.25, side)
            field(p, -1.25, 1.25, 1.045, 2.14, side, 1.08, 2.12, MAHOGANY)
            for a, b in side: padded(p, a, b, 6 if b - a > .8 else 4)
    # back: leather, the mirror between
    with p.moved((0, 0, -Z1)):
        low = [(-1.05, -.45), (-.35, .35), (.45, 1.05)]; high = [(-1.07, -.67), (.67, 1.07)]
        dado(p, -WX, WX, low); frieze(p, -WX, WX, low); field(p, -WX, WX, 1.045, 2.14, high, 1.08, 2.12, MAHOGANY)
        for a, b in high: padded(p, a, b, 4)
        looking_glass(p)
    # returns beside the doors, and the brass casing of the opening
    with p.moved((0, 0, -Z0), (0, 180, 0)):   # here x points to the viewer's right, z toward the viewer
        for s in (-1, 1):
            a, b = sorted((s * .90, s * WX)); x = s * 1.025
            field(p, a, b, .13, .91, [(x - .085, x + .085)], .20, .85, MAHOGANY * 1.05); field(p, a, b, 2.18, 2.51, [], 0, 0, MAHOGANY); quad(p, a, b, 1.045, 1.60, 0, MAHOGANY); quad(p, a, b, 1.60, 2.14, 0, MAHOGANY)
            p.sweep(rect(.17, .65, x, .525), [(.003, 0), (-.008, .013, 1.7), (-.030, -.006, .5), (-.056, .008, 1.5)], MAHOGANY, cap=1.15)
            p.sweep(rect(.20, 1.03, x, 1.60), [(0, 0), (-.005, .009, 1.7), (-.014, .001, .6)], MAHOGANY)
        p.mat = 'brass'
        p.sweep([(OW, .004), (OW, 2.727), (-OW, 2.727), (-OW, .004)], [(.058, 0), (.058, .018, 1.0), (.048, .031, 1.6), (.030, .032, 1.2), (.020, .020, .7), (.008, .026, 1.6), (0, .018, 1.0), (0, 0, .6)], GOLD, False)
        p.mat = 'walnut'
        operator(p, 1.025)
        rules(p, 1.025, 1.965)
        hat(p, -1.012, 1.79)
    rail(p); seat(p); suitcase(p); carpet(p); ceiling(p)
    return p.done(.40, .26, [((0, 2.62, -1.30), WARM, .55, 1.7), ((0, 2.84, -1.30), WARM, 1.3, .75)], .7)


def looking_glass(p):
    """Tarnished: the doors behind you are a green smear in it, the lamp a yellow one."""
    w, h, y0 = 1.16, 1.03, 1.085
    p.mat = 'brass'
    edge = arch(w, h, 0, y0, 10, .34)
    p.sweep(edge, [(0, 0), (0, .030, .8), (-.012, .044, 1.5), (-.034, .042, 1.3), (-.048, .028, .7), (-.076, .012, 1.0)], GOLD * .8)
    p.mat = 'gloss'
    gw, base, nx = w / 2 - .070, y0 + .070, 8
    top = lambda x: y0 + h - .34 - .0 + (.34 - .070) * math.sqrt(max(0, 1 - (x / (gw + .004)) ** 2))
    rows = [[(x, base + (top(x) - base) * v, .012) for x in (gw * math.sin(PI / 2 * (2 * i / nx - 1)) for i in range(nx + 1))] for v in (0, .10, .25, .42, .58, .74, .87, 1)]
    def glass(x, y):
        rim = max(abs(x) / gw, abs(y - 1.62) / .48) ** 4
        t = blend(rgb('#34393a'), rgb('#8b8878'), .5 + .75 * fuzz(x * 4.2, y * 3.1, 5.2))
        t = blend(t, rgb('#2f5546'), .55 * max(0, 1 - abs(x) / .34) * (1 if y < 1.92 else .3)) + rgb('#ffbf70') * .22 * max(0, 1 - math.hypot(x, (y - 1.98) * 1.6) / .22)
        return t * (1 - .82 * min(1, rim)) * (1.0 + .5 * fuzz(x * 9, y * 9, 1.5))
    p.grid(rows, lambda j, i: glass(rows[j][i][0], rows[j][i][1]), False)
    for x, y, r in ((-.47, 1.22, .060), (-.40, 1.17, .035), (.46, 1.20, .050), (.485, 1.33, .030), (.10, 1.165, .030), (-.455, 1.86, .045), (.43, 1.92, .055), (.36, 1.985, .026)):  # where the silver has come off
        mid = p.add([(x, y, .0135)], [BLACK], False); rim = [(x + r * f * math.cos(b), y + r * f * math.sin(b)) for b, f in ((q / 6 * math.tau, rng.uniform(.6, 1.3)) for q in range(6))]
        edge = p.add([(a, b, .0135) for a, b in rim], [glass(min(gw, max(-gw, a)), b) * .8 for a, b in rim], False)
        for k in range(6): p.tie((mid, edge + k, edge + (k + 1) % 6))
    p.mat = 'brass'; shell(p, 0, y0 + h - .035, .040, .10, GOLD * .95, 5); p.mat = 'walnut'


def operator(p, x):
    """Brass plate: a crest, eight ivory buttons (the lobby's is lit, one is worn to the metal), the lever on its drum."""
    p.mat = 'brass'
    p.sweep(notched(.200, .66, x, 1.415, .028), [(0, 0), (-.002, .013, 1.2), (-.011, .016, 1.7)], GOLD, cap=.80)
    p.sweep(rect(.150, .325, x, 1.500), [(0, .016), (-.004, .020, 1.5), (-.009, .0165, .7)], GOLD)
    keyhole(p, x, 1.705, .016, .24, GOLD * 1.25)
    worn = [1.0, .80, .92, .60, 1.05, .70, .85, 1.0]
    for k in range(8):
        bx, by = x + (-.038, .038)[k % 2], 1.395 + .070 * (k // 2)
        p.mat = 'brass'
        with p.moved((bx, by, .016)): p.turn([(.0290, 0, .7), (.0190, .010, 1.7)], GOLD * 1.1, 8)
        p.mat = 'glow-lamp' if k == 0 else 'brass' if k == 5 else 'walnut'
        with p.moved((bx, by, .016)): p.turn([(.0190, .008, .85), (0, .0185 if k != 5 else .013, 1.25)], STONE if k == 0 else GOLD * .8 if k == 5 else CREAM * 1.75 * worn[k], 7)
    # lever: a drum with notches, the arm pushed over to "down"
    p.mat = 'brass'; y = 1.205
    with p.moved((x, y, .015)):
        p.turn([(.080, 0, .8), (.070, .022, 1.6), (.060, .014, .6), (0, .014, .85)], GOLD, 14)
        for a in (-60, -30, 0, 30, 60): c, s = math.sin(math.radians(a)), math.cos(math.radians(a)); line(p, (c * .040, s * .040), (c * .057, s * .057), .0035, .0155, BLACK)
        with p.moved((0, 0, 0), (0, 0, 60)):
            p.turn([(.024, .014), (.022, .036, 1.4), (0, .040, 1.5)], GOLD, 7)
            p.pipe([(0, .0, .028), (0, .055, .036), (0, .092, .050)], lambda t: .0105 - .003 * t, GOLD * 1.25, 5)
            p.mat = 'walnut'
            with p.moved((0, .096, .046)): p.turn([(.012, 0), (.013, .016), (.021, .042, 1.3), (.016, .064, 1.6), (0, .070, 1.7)], RED * 1.1, 7)
    p.mat = 'walnut'


def rules(p, x, y):
    with p.moved((x, y, .006), (0, 0, -2.0)):
        p.mat = 'brass'; p.sweep(rect(.190, .285), [(.004, -.004), (.004, .012), (-.004, .018, 1.6), (-.014, .010, .8)], GOLD * .85); p.mat = 'walnut'
        quad(p, -.082, .082, -.130, .130, .010, PAGE * 1.1, False)
        grey = rgb('#6d675c') * .75
        line(p, (-.045, .104), (.045, .104), .0055, .011, grey * .6)
        for k, w in enumerate((.062, .064, .040, .063, .060, .064, .030)):
            yy = .072 - k * .024; line(p, (-.052, yy), (-.052 + 2 * w - .006, yy), .0032, .011, grey); line(p, (-.069, yy), (-.061, yy), .0036, .011, RED * .8)


def hat(p, x, y):
    """A gentleman's felt hat, left on the hook. Eye level is just below its brim."""
    p.mat = 'brass'
    with p.moved((x, y - .075, 0)):
        p.sweep(oval(.050, .110, 9), [(0, 0), (-.007, .012, 1.5)], GOLD, cap=1)
        p.pipe(curve([(0, -.015, .010), (0, -.030, .050), (0, .005, .105), (0, .085, .135)], 2), .0085, GOLD * 1.1, 4)
        p.pipe([(0, -.030, .010), (0, -.066, .024), (0, -.078, .050), (0, -.066, .078), (0, -.045, .086)], .0075, GOLD * 1.1, 4); p.globe(0, -.040, .086, .013, GOLD * 1.2, 5, 3)
    p.mat = 'walnut'
    n = 12
    with p.stand(x, y, .160, (15, 0, 5)):
        def loop(a, b, up, tone, side=0, front_=0, pinch=0):
            pts = []
            for k in range(n):
                t = k / n * math.tau; c, s = math.cos(t), math.sin(t)
                pts.append((a * c * (1 - pinch * max(0, -s) ** 2), b * s, up + side * abs(c) ** 2.5 + front_ * max(0, -s) ** 2))
            return p.add(pts, [tone] * n, tone is not BLACK)
        rings = [loop(.080, .098, .050, FELT * .10), loop(.084, .102, .004, FELT * .22), loop(.133, .156, -.010, FELT * .62, .030, -.010), loop(.136, .159, -.006, FELT * 1.5, .031, -.010), loop(.088, .106, .008, FELT * .75, .003),
                 loop(.0885, .1065, .009, BLACK, .003), loop(.0860, .1040, .043, BLACK, .003), loop(.0850, .1030, .044, FELT * .95, .003), loop(.079, .098, .095, FELT * 1.15, .004, -.006, .22), loop(.060, .082, .118, FELT * 1.5, .010, -.012, .40), loop(.018, .055, .103, FELT * .75, 0, -.012)]
        for q, (a, b) in enumerate(zip(rings, rings[1:])):
            if q in (4,): continue
            for k in range(n): p.tie((a + k, a + (k + 1) % n, b + (k + 1) % n, b + k))
        p.tie([rings[-1] + k for k in range(n)]); p.tie([rings[0] + k for k in range(n)][::-1])


def rail(p):
    y, o, c = .968, .080, .10
    a, b = WX - o, Z1 - o
    bend = lambda s: [(s * (a - c + c * math.cos(t)), b - c + c * math.sin(t)) for t in (0, PI / 4, PI / 2)]
    left = [(-a, .20)] + bend(-1); right = [(a, .20)] + bend(1)
    p.mat = 'brass'
    p.pipe([(u, y, -v) for u, v in left + right[::-1]], .0185, GOLD * 1.15, 6)
    for s in (-1, 1): p.globe(s * a, y, -.195, .027, GOLD * 1.2, 6, 3)
    for loc, turn, spots in (((-WX, y, -1.30), 90, (-1.0, .54)), ((WX, y, -1.30), -90, (1.0, -.54)), ((0, y, -Z1), 0, (-.40, .40))):
        with p.moved(loc, (0, turn, 0)):
            for x in spots:
                with p.moved((x, 0, .010)): p.turn([(.031, 0, .9), (.011, .014, 1.5)], GOLD, 7)
                p.pipe([(x, 0, .018), (x, 0, .068)], .010, GOLD, 4)
    p.mat = 'walnut'


def seat(p):
    """The attendant's folding seat, still down."""
    with p.moved((-WX, 0, -1.30), (0, 90, 0)):
        x, y = -.87, .50
        p.mat = 'brass'
        p.sweep(rect(.30, .070, x, y - .010), [(0, .008), (-.004, .020, 1.5)], GOLD * .9, cap=1)
        for s in (-1, 1):
            p.pipe([(x + s * .125, y - .24, .012), (x + s * .125, y - .020, .235)], .009, GOLD, 4)
            with p.moved((x + s * .125, y - .24, .008)): p.turn([(.024, 0), (.020, .010, 1.4), (0, .013, 1.4)], GOLD, 6)
        with p.moved((x, y, .155), (-90, 0, 0)):   # third axis up, y into the wall
            p.sweep(rect(.340, .265), [(-.004, -.026, .6), (.003, -.022, 1.0), (.003, .000, 1.4), (-.004, .003, 1.2)], GOLD * .95)
            p.mat = 'walnut'
            p.sweep(rect(.336, .261), [(-.004, .000, .6), (.002, .012, 1.0), (.000, .030, 1.2), (-.018, .046, 1.4), (-.075, .050, 1.2)], OXBLOOD, cap=.95)
            p.mat = 'brass'
            for u in (-1, 1): p.stud(u * .10, 0, .0495, .009, GOLD, .6)
    p.mat = 'walnut'


def suitcase(p):
    """Beside the doors, under the hat. Its ticket was never torn off."""
    w, d, h = .50, .365, .165
    stand_ = Matrix(((0, 0, -1, 0), (0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))   # the lid looks into the room, the handle is on top
    with Within(p, Matrix.Translation((1.108, d / 2 + .003, -.395)) @ Matrix.Rotation(math.radians(5), 4, 'Y') @ stand_):
        case(p, w, h, d, CANVAS, (-.30, .30))
        for x, y, ww, hh, a, tone in ((.115, .070, .105, .075, 9, CREAM * .9), (-.020, .110, .085, .060, -7, RED * 1.5)):   # blank labels of other hotels
            with p.moved((x, y, h + .0015), (0, 0, 180 + a)): quad(p, -ww / 2, ww / 2, -hh / 2, hh / 2, 0, tone, False); quad(p, -ww * .36, ww * .36, -hh * .12, hh * .20, .001, tone * .55, False)
        # the claim ticket on its string
        p.pipe([(-.045, -d / 2 - .034, h * .60 - .030), (-.052, -d / 2 - .010, h + .004), (-.050, -d / 2 + .030, h + .012)], .0022, PAGE, 3)
        with p.moved((-.050, -d / 2 + .030, h + .012), (0, 0, 176)), p.moved((0, 0, 0)), Within(p, Matrix.Diagonal((1.28, 1.28, 1, 1))):
            tag = [(-.040, -.150), (.040, -.150), (.040, -.022), (.022, .004), (-.022, .004), (-.040, -.022)]
            p.face([(a, b, 0) for a, b in tag], PAGE * 1.55, False)
            with p.moved((0, -.010, .001)): p.face([(.006 * math.cos(t), .006 * math.sin(t), 0) for t in (k / 6 * math.tau for k in range(6))], BLACK, False)
            for q in (-1, 0, 1): line(p, (q * .016, -.066), (q * .016, -.034), .0035, .001, RED)
            for q in (-.088, -.106, -.124): line(p, (-.028, q), (.028 if q > -.12 else .006, q), .0025, .001, rgb('#6d675c') * .7)


def carpet(p):
    """A small carpet with the hotel's keyhole, to be read by whoever faces the doors."""
    green, dull = rgb('#24483a'), GOLD * .55
    with Within(p, Matrix.Translation((0, 0, -1.24)) @ UP):
        w, h = 1.42, 1.86
        for i, (a, b, tone) in enumerate(((0, .035, WINE * .55), (.035, .050, dull), (.050, .130, green), (.130, .145, dull))):
            p.sweep(rect(w, h), ([(0, 0)] if not i else []) + [(-a, .007), (-b, .007)], tone)
        p.grid([[((w / 2 - .145) * u, (h / 2 - .145) * v, .007) for u in (-1, 0, 1)] for v in (-1, -.3, .3, 1)], lambda j, i: WINE * (1.15 if i == 1 and j in (1, 2) else .85))
        for sx in (-1, 1):
            for sy in (-1, 1): p.face([(sx * .665 + a, sy * .885 + b, .008) for a, b in ((0, -.028), (.028, 0), (0, .028), (-.028, 0))], dull * 1.2, False); petal(p, sx * .55, sy * .77, math.degrees(math.atan2(-sy, -sx)), .20, .09, .0075, dull, .0012, .35)
        y = .10
        for size, up, tone in ((1.0, .0085, dull), (.93, .0092, WINE * .45)): p.face([(a, b, up) for a, b in oval(.86 * size, 1.12 * size, 20, 0, y)], tone, False)
        shield = [(0, -.17), (.10, -.08), (.12, .06), (.07, .15), (-.07, .15), (-.12, .06), (-.10, -.08)]
        for size, up, tone in ((2.55, .0100, dull * 1.5), (2.25, .0108, green * .9)): p.face([(a * size, y + b * size, up) for a, b in shield], tone, False)
        hole(p, 0, y + .01, .0116, 2.7, GOLD * .95)


def ceiling(p):
    """Mahogany round a well with an opal bowl in it; a brass grille of rays and rings across."""
    with p.moved((0, H_IN, -1.30), (90, 0, 0)):   # third axis points down
        q, deep = .50, -.15
        out, inn = [(-WX, -1.25), (WX, -1.25), (WX, 1.25), (-WX, 1.25)], [(-q, -q), (q, -q), (q, q), (-q, q)]
        for k in range(4): a, b, c, d = out[k], out[(k + 1) % 4], inn[(k + 1) % 4], inn[k]; m, n = [((u[0] + v[0]) / 2, (u[1] + v[1]) / 2) for u, v in ((a, d), (b, c))]; p.face([(*a, 0), (*b, 0), (*n, 0), (*m, 0)], MAHOGANY * .9); p.face([(*m, 0), (*n, 0), (*c, 0), (*d, 0)], MAHOGANY * .9)
        p.sweep(rect(1.70, 1.90), [(0, 0), (-.012, .012, 1.6), (-.026, 0, .7)], MAHOGANY)
        p.mat = 'brass'
        p.sweep(rect(2 * q, 2 * q), [(.085, 0), (.080, .018, 1.3), (.045, .020, 1.0), (.020, .034, 1.6), (0, .026, 1.3), (0, deep, 1.0)], GOLD)
        p.face([(a, b, deep) for a, b in inn], GOLD * .9)
        n = 16
        for k in range(n):
            a = (k + .5) / n * math.tau; c, s = math.cos(a), math.sin(a); r = q / max(abs(c), abs(s))
            ridge(p, (c * .09, s * .09), (c * r, s * r), .0065, .004, .012, GOLD * 1.1)
        for r, wide in ((.285, .010), (.475, .010)):
            pts = [(r * math.cos(k / n * math.tau), r * math.sin(k / n * math.tau)) for k in range(n)]
            for a, b in zip(pts, pts[1:] + pts[:1]): ridge(p, a, b, wide, .006, .014, GOLD * 1.1)
        p.turn([(.100, .004, .7), (.094, .022, 1.4), (.030, .040, .9), (.044, .066, 1.5), (0, .090, 1.7)], GOLD * 1.1, 9)
        p.mat = 'glow-lamp'
        p.turn([(.230, deep + .005), (.225, -.075), (.150, -.035), (0, -.020)], STONE, 12)
        p.mat = 'walnut'


H_IN = 2.75


# ---------------------------------------------------------------- export
def export():
    for o in bpy.data.objects:
        if 'hinge' in o: del o['hinge']
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)


# ---------------------------------------------------------------- checks on the exported file
def parts():
    """{node: (triangles, normals)} in game axes at rest, plus the file's head."""
    raw, head, data = hall_kit.read(GLB)
    nodes, out, places, problems = head['nodes'], {}, {}, []
    def walk(i, at, owner):
        node = nodes[i]; at = at + np.array(node.get('translation', (0, 0, 0)), float)
        if any(k in node for k in ('rotation', 'scale', 'matrix')): problems.append('turned or scaled: ' + node['name'])
        name = owner if node['name'].endswith('_mesh') else node['name']
        places.setdefault(name, at); out.setdefault(name, [[], [], []])
        for q in head['meshes'][node['mesh']]['primitives'] if 'mesh' in node else ():
            pos, idx = data(q['attributes']['POSITION']), data(q['indices']).ravel().astype(int)
            out[name][0].append(pos[idx].reshape(-1, 3, 3).astype(float) + at); out[name][1].append(data(q['attributes']['NORMAL'])[idx].reshape(-1, 3, 3).astype(float))
            out[name][2] += [head['materials'][q['material']]['name']] * (len(idx) // 3)
            if 'COLOR_0' not in q['attributes']: problems.append('no colours: ' + name)
        for c in node.get('children', []): walk(c, at, name)
    for i in head['scenes'][0]['nodes']:
        walk(i, np.zeros(3), None)
        if any(abs(v) > 1e-6 for v in nodes[i].get('translation', (0,))): problems.append('moved: ' + nodes[i]['name'])
    return raw, head, {k: (np.concatenate(a), np.concatenate(b), c) for k, (a, b, c) in out.items() if a}, places, problems


def scene_tree(pieces, names, slide):
    tri, who = [], []
    for k in names:
        t = pieces[k][0] + np.array([{'doorLeft': -1, 'doorRight': 1}.get(k, 0) * slide, 0, 0]); tri.append(t); who += [k] * len(t)
    tri = np.concatenate(tri)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); normal /= np.maximum(1e-12, np.linalg.norm(normal, axis=1))[:, None]
    keep = np.linalg.norm(normal, axis=1) > .5
    tri, normal, who = tri[keep], normal[keep], [w for w, k in zip(who, keep) if k]
    return BVHTree.FromPolygons([Vector(v) for v in tri.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))], epsilon=0), normal, who


def first_seen(tree, normal, eye, d):
    """The first face that looks at the eye (as in the game, where backs are not drawn), and whether a back came before it."""
    at, back = Vector(eye), False
    for _ in range(60):
        spot, _, i, _ = tree.ray_cast(at, d)
        if spot is None: return None, None, back
        if normal[i] @ np.array(d) < 0: return spot, i, back
        back, at = True, spot + d * 1e-5
    return None, None, back


def sphere(n):
    g = math.pi * (3 - math.sqrt(5))
    for i in range(n): z = 1 - 2 * (i + .5) / n; r = math.sqrt(1 - z * z); yield Vector((r * math.cos(i * g), z, r * math.sin(i * g)))


def check():
    raw, head, pieces, places, bad = parts()
    tops = [head['nodes'][i]['name'] for i in head['scenes'][0]['nodes']]
    if sorted(tops) != ['lift_cabin', 'lift_front']: bad.append(f'top nodes {tops}')
    for k in ('doorLeft', 'doorRight', 'needle'):
        if k not in places: bad.append('missing ' + k)
    mats = [m['name'] for m in head['materials']]
    total = sum(len(t) for t, *_ in pieces.values())
    print(f'CHECK file {len(raw) / 1024:.0f} KB, {total} triangles, materials {mats}, vertices', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']),
          f"animations {len(head.get('animations', []))} textures {len(head.get('textures', []))} lights/extensions {head.get('extensionsUsed', [])}, draw calls {sum(len(m['primitives']) for m in head['meshes'])}")
    if total > 9000: bad.append(f'{total} triangles')
    if len(raw) > 450 * 1024: bad.append('file too big')
    if len(mats) > 5: bad.append('too many materials')
    for k, (tri, nor, names) in pieces.items():
        lo, hi = tri.min((0, 1)), tri.max((0, 1))
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); area = np.linalg.norm(cross, axis=1) / 2; mean = nor.mean(1)
        turned = ((cross * mean).sum(1) < -.3 * area * 2 * np.linalg.norm(mean, axis=1))
        if turned.sum(): bad.append(f'{k}: {turned.sum()} faces wound against their normals ' + str(np.round(tri.mean(1)[turned][:4], 2).tolist()))
        print('  %-11s at %s  x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  %d tris %s' % (k, np.round(places[k], 4).tolist(), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], len(tri), {m: names.count(m) for m in dict.fromkeys(names)}))
    # The leaves: closed they meet and fill the opening, slid by 0.86 they leave all of it free and stay behind the front.
    l, r = pieces['doorLeft'][0], pieces['doorRight'][0]
    print('CHECK leaves: seam', round(float(l[:, :, 0].max()), 4), round(float(r[:, :, 0].min()), 4), '| open: inner edges at', round(float(l[:, :, 0].max() - SLIDE), 4), round(float(r[:, :, 0].min() + SLIDE), 4), '| opening', -OW, OW)
    if r[:, :, 0].min() + SLIDE < OW or l[:, :, 0].max() - SLIDE > -OW: bad.append('the open leaves reach into the opening')
    if l[:, :, 0].max() > 1e-4 or r[:, :, 0].min() < -1e-4: bad.append('the leaves overlap at the seam')
    everything = ('lift_front', 'lift_cabin', 'doorLeft', 'doorRight', 'needle')
    for slide in (0, .1, .43, .86):
        tree, normal, who = scene_tree(pieces, everything, slide)
        holes, odd, free, count = [], {}, 0, 30000
        for d in sphere(count):
            spot, i, back = first_seen(tree, normal, EYE, d)
            if spot is None:
                t = (0 - EYE[2]) / d.z if d.z > 0 else -1; x, y = EYE[0] + d.x * t, EYE[1] + d.y * t
                if t > 0 and abs(x) < min(OW, slide) + 1e-3 and 0 < y < OH: free += 1
                else: holes.append(tuple(round(v, 2) for v in d))
            elif back and who[i] != 'needle': key = f'{who[i]} near ' + str([round(v, 1) for v in spot]); odd[key] = odd.get(key, 0) + 1
        print(f'CHECK from inside, doors {slide:.2f} open: {count} rays, holes {len(holes)}, into the lobby {free}, seen through the back of something {sum(odd.values())}', dict(sorted(odd.items(), key=lambda kv: -kv[1])[:4]))
        if holes: bad.append(f'holes from inside at {slide}: {len(holes)} {holes[:6]}')
    # From the lobby: the facade and all that shows in the opening must be closed too.
    for slide in (0, .43, .86):
        tree, normal, who = scene_tree(pieces, everything, slide)
        holes, seen = [], 0
        for eye in ((0, 1.7, 3), (-1.6, 1.7, 1.6), (1.6, 1.7, 1.6), (-.8, 1.7, .9)):
            for ix in range(110):
                for iy in range(120):
                    aim = Vector((-1.69 + 3.38 * (ix + .5) / 110, .002 + 3.84 * (iy + .5) / 120, .05)); d = (aim - Vector(eye)).normalized(); seen += 1
                    spot, i, back = first_seen(tree, normal, eye, d)
                    if spot is None: holes.append((eye, tuple(round(v, 2) for v in aim)))
        # leaf ends that would show beside the facade
        print(f'CHECK from the lobby, doors {slide:.2f} open: {seen} rays, holes {len(holes)}', holes[:5])
        if holes: bad.append(f'holes from the lobby at {slide}: {len(holes)}')
    past = max(float((r[:, :, 0] + SLIDE)[r[:, :, 2] > 0].max()), float((-l[:, :, 0] + SLIDE)[l[:, :, 2] > 0].max()))
    print(f'CHECK the open leaf in front of the wall (z > 0) reaches x = {past:.3f}; the facade covers 1.70')
    if past > 1.7005: bad.append('the open leaf shows beside the facade')
    print('CHECK problems:', bad or 'none')


def main():
    start(7)
    white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'gloss': material('gloss', white, .30), 'pane': material('pane', white, .18)}
    root = pivot('lift_front', (0, 0, 0), [front()])
    for s, name in ((-1, 'doorLeft'), (1, 'doorRight')): pivot(name, (0, 0, 0), [door(s)], root)
    at = (NEEDLE[0], -NEEDLE[2], NEEDLE[1]); hand = needle(); node = pivot('needle', at, [], root); hand.parent, hand.name = node, 'needle_mesh'; node.name = 'needle'
    pivot('lift_cabin', (0, 0, 0), [cabin()])
    for o in bpy.data.objects:
        if o.type == 'MESH': print('BUILT', o.name, sum(len(f.vertices) - 2 for f in o.data.polygons), 'triangles')
    export()
    check()
    for mat in bpy.data.materials:   # show the vertex colours when the file is opened in Blender
        if not mat.name.startswith('glow'):
            col = mat.node_tree.nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; mat.node_tree.links.new(col.outputs['Color'], mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)


if __name__ == '__main__':
    main()
