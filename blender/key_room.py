"""The Key Office, behind Door 049: where the chase of the Turnkey ends. Run with

    blender --background --factory-startup --threads 4 --python blender/key_room.py

Writes src/assets/rooms/keyoffice.glb and keyoffice-layout.json, and only when every check passes. PLAN_ONLY=1 checks the plan
alone, DRAFT=<folder> says where the drafts go, ANYWAY=1 installs in spite of a failed check (never for a release).

Same conventions as lobby_room.py, whose builder, helpers and checks are followed: pieces are modelled in metres, Z up, front
toward -Y (= +Z in the game); plan positions are (x, d), d = distance from the entrance = -z. Inside `p.wall()` coordinates are
(x right, y up, z toward the viewer).

The room's one idea: its columns are keys. Eight brass keys, taller than a house, stand on their bits and hold the ceiling up
on their bows. Beside the door hangs the great board with forty empty hooks, four rows of ten in eight bunches of five: the
forty keys the Turnkey is built of. The floor, the ceiling and the lamps carry the same keys.
"""
import json
import math
import os
import random
import shutil
import struct
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *
import dining_room as dr
import lostproperty_room as lp

W, L, H = lib.W, lib.L, lib.H = 24.0, 26.0, 8.0
STEP = lib.STEP = .25
PI = math.pi
quad = dr.quad

F = .26                           # the wall faces stand this far before the boundary, as in the Lobby
E = W / 2 - F                     # the face of the side walls
B = (L - 2 * F) / 5               # one bay of the side walls; columns and beams stand where bays meet
BAYS = [F + (k + .5) * B for k in range(5)]
ROWS = [F + k * B for k in range(1, 5)]
COLX = 6.3                        # the two rows of key columns
BEAM = 7.35                       # underside of the beams
RACK = .45                        # how far the pigeonholes stand out from the side walls
MED, MEDR = 13.0, 3.05            # the inlaid ring of forty keys in the floor
ARRIVE, HALT = (0.0, 5.6), (0.0, .50)
CORNER = 8.5                      # a lamp on the near wall, over the dresser in each corner

# The great board: ten hooks in a row, two bunches of five, four rows.
BX, BHW, V0, V1 = 3.94, 2.12, .62, 4.22
COLS = [(i - 4.5) * .36 + (.09 if i >= 5 else -.09) for i in range(10)]
HOOKV = [3.72, 2.97, 2.22, 1.47]
# Where the game hangs a key (keyRunMethods.setupKeyOffice): its origin .14 under the hook point of the layout, scaled 1.1; the
# ring of its bow is then centred .036 over the hook point and its hole has a radius of .0506. So the inside of the ring rests in
# the crook of a J (its floor CROOK under the row's line) when the hook point lies DROP under that line.
CROOK = -.057
DROP = -CROOK + .036 + .0506

WOOD, DARK, EDGE, BLACK = rgb('#673324'), rgb('#3a1b13'), rgb('#a0643a'), rgb('#0e0a09')
MAHOG, PARQUET = rgb('#7d3a22'), rgb('#71432a')
BRASS, GILT, OLD, KEYBRASS = rgb('#cb9e4b'), rgb('#bb8e43'), rgb('#6c4f27'), rgb('#b48a40')
WINE, SILK, BAIZE, LEAF = rgb('#6d1c22'), rgb('#1f4433'), rgb('#163a2b'), rgb('#3d5c31')
CREAM, PAPER, INK = rgb('#c8b386'), rgb('#d8c69a'), rgb('#19130f')
STONE, VEIN, REDSTONE = rgb('#21382b'), rgb('#90a077'), rgb('#5c2723')
WARM = np.array([1.5, .9, .42])
MOON = np.array([.45, .75, 1.3])
CLOTH = [rgb(c) for c in ('#7a2028', '#24504a', '#8a642c', '#41395c', '#8f5c38', '#53623a', '#2f4666', '#978563')]
RAISED = [(0, 0), (0, .022, 1.3), (-.022, .030, 1.55), (-.040, .006, .65), (-.072, .006, .7), (-.100, .022, 1.25)]
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


def fuzz(x, y, seed=0): return noise.fractal(Vector((x, y, seed * 1.71)), 1.0, 2.0, 4)


def done(p, reach=.45, floor=.3, lamps=(), grime=.4, stand=True, tiny=.003, area=.010):
    """Mesh, creases, lamplight, wear - as the Lobby's."""
    if stand: p.points = [Vector((q.x, q.y, max(0, q.z))) for q in p.points]
    return lp.soften(lp.weld(p.build(reach, floor, lamps), grime, .40), tiny, area)


# ---------------------------------------------------------------- small things
def mir(pts, s): return pts if s > 0 else [(-q[0], *q[1:]) for q in reversed(pts)]


def flat_key(p, x, y, z, s, tone, turn=0.0, n=6):
    """A key seen flat, `s` long: bow toward +y, bit below on the right. Lies on the plane z."""
    with p.moved((x, y, z), (0, 0, turn)):
        ro, ri, w = .20 * s, .11 * s, .045 * s; cy = .5 * s - ro
        for k in range(n):
            a, b = PI / 2 + k * math.tau / n, PI / 2 + (k + 1) * math.tau / n
            p.face([(ro * math.cos(a), cy + ro * math.sin(a), 0), (ro * math.cos(b), cy + ro * math.sin(b), 0), (ri * math.cos(b), cy + ri * math.sin(b), 0), (ri * math.cos(a), cy + ri * math.sin(a), 0)], tone, False)
        quad(p, -w, w, -.5 * s, cy - ro * .9, 0, tone, False)
        quad(p, w, w + .17 * s, -.48 * s, -.36 * s, 0, tone, False); quad(p, w, w + .12 * s, -.31 * s, -.24 * s, 0, tone, False)


def key3d(p, s, tone, thick=None, sides=4, bow=8):
    """A room key with body, in the xy plane: bow up, `s` long, centred on the origin, its front toward +z."""
    ro = .2 * s; cy = .5 * s - ro; t = thick or .036 * s
    p.pipe([(ro * math.cos(a), cy + ro * math.sin(a), 0) for a in (PI / 2 + k * math.tau / bow for k in range(bow + 1))], t, tone * 1.1, sides)
    p.pipe([(0, cy - ro, 0), (0, -.5 * s, 0)], lambda q: t * (1.5 if q < .01 else .95), tone, sides)
    p.box((.17 * s, .10 * s, t * 1.5), (t * .8 + .08 * s, -.44 * s, 0), tone, 'DL')
    p.box((.11 * s, .055 * s, t * 1.5), (t * .8 + .05 * s, -.29 * s, 0), tone, 'DL')


def crossed_keys(p, x, y, z, s, tone, turn=40, thick=None, sides=5):
    """The porter's badge: two keys crossed (wall coordinates)."""
    for k, a in enumerate((turn, -turn)):
        with p.moved((x, y, z + .022 * k), (0, 0, a)): key3d(p, s, tone * (1 - .12 * k), thick, sides, 10)
    with p.moved((x, y, z + .05)): p.turn([(.085 * s, -.02, .8), (.075 * s, .0, 1.4), (.03 * s, .016, 1.1), (0, .03 * s, 1.5)], tone * 1.15, 10)


def hole(p, x, y, z, s, tone=BLACK, inner=0.0):
    """A flat keyhole, `s` metres tall (and .46 s wide). With `inner`, only the rim round a keyhole of that size: nothing of it lies hidden,
    so the trimming of unseen faces cannot take it for unseen."""
    outline = lambda s: [(x - .21 * s, y - .54 * s, z), (x + .21 * s, y - .54 * s, z)] + [(x + .25 * s * math.cos(a), y + .22 * s + .25 * s * math.sin(a), z) for a in (math.radians(k) for k in range(-54, 235, 24))]
    if not inner: p.face(outline(s), tone, False); return
    a, b = outline(s), outline(inner)
    for i in range(len(a)): p.face([a[i - 1], a[i], b[i], b[i - 1]], tone, False)


def globe(p, x, y, z, r, n=10):
    old, p.mat = p.mat, 'glow-lamp'
    with p.moved((x, y, z)): p.turn([(0, -r), (r * .66, -r * .76), (r * .97, -r * .24), (r * .97, r * .24), (r * .66, r * .76), (0, r)], PAPER, n)
    p.mat = old


def knob(p, x, y, z, r, tone=BRASS):
    """A turned knob that looks at the viewer (wall coordinates)."""
    old, p.mat = p.mat, 'brass'
    with p.moved((x, y, z)): p.turn([(r * .55, 0), (r * .45, r * .5), (r, r * .95, 1.3), (r * .62, r * 1.45, 1.55), (0, r * 1.55, 1.3)], tone, 8)
    p.mat = old


# Sign writer's figures: the brush strokes of each in a box one wide and one high.
FIGURES = {'0': [[(.5, 0), (0, .22), (0, .78), (.5, 1), (1, .78), (1, .22), (.5, 0)]],
           '1': [[(.12, .74), (.6, 1), (.6, 0)], [(.2, 0), (1, 0)]],
           '2': [[(0, .76), (.45, 1), (1, .78), (.8, .52), (0, 0), (1, 0)]],
           '3': [[(0, 1), (1, 1), (.4, .6), (1, .34), (.72, 0), (0, .06)]],
           '4': [[(.74, 0), (.74, 1), (0, .28), (1, .28)]],
           '5': [[(.95, 1), (.12, 1), (.06, .54), (.64, .62), (1, .34), (.66, 0), (0, .06)]],
           '6': [[(.86, 1), (.2, .66), (0, .24), (.45, 0), (1, .25), (.62, .55), (.06, .4)]],
           '7': [[(0, 1), (1, 1), (.34, 0)]],
           '8': [[(.5, .54), (.1, .77), (.5, 1), (.9, .77), (.5, .54), (0, .26), (.5, 0), (1, .26), (.5, .54)]]}
FIGURES['9'] = [[(1 - u, 1 - v) for u, v in FIGURES['6'][0]]]


def digits(p, text, x, y, z, h, tone):
    """Painted figures, a few strokes each, centred on x, y (wall coordinates)."""
    w, t = h * .55, h * .15; step = w + h * .22; x -= step * (len(text) - 1) / 2
    for k, c in enumerate(text):
        u = x + k * step
        for line in FIGURES[c]:
            pts = [Vector((u + (a - .5) * (w - t), y + (b - .5) * (h - t))) for a, b in line]
            for a, b in zip(pts, pts[1:]):      # a stroke reaches half its width past its ends, so that the corners close
                along = (b - a).normalized() * (t / 2); side = Vector((-along.y, along.x))
                p.face([(q.x, q.y, z) for q in (a - along - side, b + along - side, b + along + side, a - along + side)], tone, False)


def stone(x, y, z=0.0, tone=STONE, vein=VEIN):
    """Polished stone with veins."""
    k = fuzz(x * 1.3 + z * .7, y * 1.3 + z * .6, 3); v = max(0, 1 - abs(fuzz(x * .8 + z * .9, y * .8 + z * .4, 9)) * 7)
    return tone * (1 + .5 * k) * (1 - .55 * v) + vein * .55 * v


def keyhole_outline(rc, cy, wt, wb, y0, n=20):
    """The shape of a keyhole: a round head (radius rc round (0, cy)) on a skirt from y0, wt wide at the neck, wb at the foot."""
    a0 = -math.acos(min(.99, wt / rc))
    head = [(rc * math.cos(a), cy + rc * math.sin(a)) for a in (a0 + (PI - 2 * a0) * k / n for k in range(n + 1))]
    neck = cy + rc * math.sin(a0)
    return [(-wb, y0), (wb, y0)] + head, head, [(-wb, y0), (wb, y0), (wt, neck), (-wt, neck)]


# ---------------------------------------------------------------- floor
def floor():
    """4 x 4.33 m of parquet in basket weave, three boards to a square, brass pins at every other corner."""
    p = Piece('floor'); r = random.Random(11); fw, fd, nx, ny = 4.0, L / 6, 6, 6; sw, sd = fw / nx, fd / ny; g = .0032
    quad(p, -fw / 2, fw / 2, -fd / 2, fd / 2, .001, BLACK * .9, False)
    for i in range(nx):
        for j in range(ny):
            x0, y0 = -fw / 2 + i * sw, -fd / 2 + j * sd; along = (i + j) % 2 == 0
            base = PARQUET * r.uniform(.84, 1.14)
            for k in range(3):
                t = base * r.uniform(.84, 1.16); tones = [t * r.uniform(.90, 1.10) for _ in range(4)]
                if along: quad(p, x0 + g, x0 + sw - g, y0 + k * sd / 3 + g, y0 + (k + 1) * sd / 3 - g, .006, tones, False)
                else: quad(p, x0 + k * sw / 3 + g, x0 + (k + 1) * sw / 3 - g, y0 + g, y0 + sd - g, .006, tones, False)
    for i in range(nx):
        for j in range(ny):
            if (i + j) % 2 == 0:
                x, y = -fw / 2 + i * sw, -fd / 2 + j * sd
                if i and j: p.face([(x - .03, y, .0072), (x, y - .03, .0072), (x + .03, y, .0072), (x, y + .03, .0072)], BRASS * .7, False)
    return done(p, .1, 1, grime=.25)


def annulus(p, r0, r1, z, tone, n=64):
    """A flat ring from r0 (outer) to r1; `tone` is a colour or a function of the place."""
    f = tone if callable(tone) else (lambda x, y: tone)
    ang = [math.tau * k / n for k in range(n)]
    o = p.add([(r0 * math.cos(a), r0 * math.sin(a), z) for a in ang], [f(r0 * math.cos(a), r0 * math.sin(a)) for a in ang], False)
    i = p.add([(r1 * math.cos(a), r1 * math.sin(a), z) for a in ang], [f(r1 * math.cos(a), r1 * math.sin(a)) for a in ang], False)
    for k in range(n): j = (k + 1) % n; p.tie((o + k, o + j, i + j, i + k), False)


def medallion(p):
    """A ring of forty keys, their bows outward, round the hotel's keyhole: everything the Turnkey is made of, laid to rest."""
    R = MEDR
    p.mat = 'brass'; annulus(p, R, R - .07, .012, BRASS * .85)
    p.mat = 'marble'; annulus(p, R - .07, R - .17, .011, DARK); annulus(p, R - .17, R - 1.00, .010, lambda x, y: stone(x, y, 1))
    p.mat = 'brass'
    for k in range(40):
        a = math.tau * (k + .5) / 40; q = R - .585
        flat_key(p, q * math.cos(a), q * math.sin(a), .013, .70, BRASS * (1.15 if k % 5 == 0 else .9), math.degrees(a) - 90)
    annulus(p, R - 1.00, R - 1.07, .012, BRASS * .85)
    p.mat = 'marble'; annulus(p, R - 1.07, 1.24, .009, lambda x, y: stone(x, y, 2, CREAM * .72, CREAM * .35))
    for k in range(16):                                   # a sunburst of sixteen points
        a = math.tau * k / 16; long = (R - 1.12) if k % 2 == 0 else (R - 1.40); w = .20 if k % 2 == 0 else .15
        tip = (long * math.cos(a), long * math.sin(a), .012)
        for s in (-1, 1):
            q = [(1.24 * math.cos(a), 1.24 * math.sin(a), .012), (1.27 * math.cos(a + s * w), 1.27 * math.sin(a + s * w), .012), tip]
            tone = (STONE if k % 4 == 0 else REDSTONE if k % 2 == 0 else OLD * .8) * (1.45 if s > 0 else .8)
            p.face(q[::-s], tone, False)
    p.mat = 'brass'; annulus(p, 1.24, 1.15, .014, BRASS * .9)
    p.mat = 'marble'; annulus(p, 1.15, .02, .010, lambda x, y: stone(x, y, 3, REDSTONE * .9, REDSTONE * 2))
    p.mat = 'brass'; hole(p, 0, -.02, .0135, 1.66, BRASS)
    p.mat = 'marble'; hole(p, 0, -.02, .016, 1.42, BLACK)


def runner(p):
    """Wine red from door to door, brass keys woven in that all point the way out."""
    hw = 1.30; p.mat = 'walnut'
    bands = [(hw, hw - .05, DARK * .9), (hw - .05, hw - .13, GILT * .78), (hw - .13, hw - .40, WINE * .60), (hw - .40, hw - .45, GILT * .66), (hw - .45, 0, WINE * 1.02)]
    cut = lambda x: math.sqrt(max(0, (MEDR + .04) ** 2 - x * x))
    for start_, end_, side in ((.40, None, -1), (None, L - .40, 1)):
        m = 12
        for s in (-1, 1):
            for o, q, tone in bands:
                rows = []
                for x in (o, q):
                    y0, y1 = (start_, MED - cut(x)) if side < 0 else (MED + cut(x), end_)
                    rows.append(p.add([(s * x, y0 + (y1 - y0) * k / m, .016 if x < hw else .009) for k in range(m + 1)], [tone * (1 + .34 * fuzz(x * s * 2, (y0 + (y1 - y0) * k / m) * .7, 2)) for k in range(m + 1)], False))
                for k in range(m): f = (rows[0] + k, rows[1] + k, rows[1] + k + 1, rows[0] + k + 1); p.tie(f if s < 0 else f[::-1], False)
    y = 1.35
    while y < L - 1.0:
        if abs(y - MED) > MEDR + .75:
            flat_key(p, 0, y, .0185, .64, GILT * .62, 180)
            for s in (-1, 1): p.face([(s * 1.085, y - .11, .0185), (s * 1.085 + .055, y, .0185), (s * 1.085, y + .11, .0185), (s * 1.085 - .055, y, .0185)], GILT * .6, False)
        y += 1.3


def ground():
    """What lies on the boards, in the room's own frame."""
    p = Piece('ground')
    with p.moved((0, MED, 0)): medallion(p)
    runner(p)
    return done(p, .1, 1, grime=.25)


# ---------------------------------------------------------------- walls. Frame: the face at y = 0, the viewer toward -Y
def pilaster(p, x, v0, v1, w=.24, d=.09, emblem=True):
    with p.wall():
        p.sweep(rect(w, v1 - v0, x, (v0 + v1) / 2), [(0, 0), (0, d, 1.0), (-.030, d + .012, 1.5)], WOOD * 1.08, cap=.92)
        for v in (v0 + .09, v1 - .09): p.box((w + .05, .10, d + .04), (x, v, (d + .04) / 2), WOOD * 1.3, 'D')
        if emblem:
            p.mat = 'brass'; flat_key(p, x, (v0 + v1) / 2 + .2, d + .016, .46, GILT * .9, 0, 6); p.mat = 'walnut'


def cornice(p, a, b):
    """The string and frieze above the panelling, 3.50 to 3.98."""
    line = [(a, 0), (b, 0)]
    p.sweep(line, [(0, 3.50, .7), (.035, 3.53, 1.45), (.035, 3.60, .9), (.004, 3.62, 1.2)], GILT, False)
    # the frieze board stands .004 before the face behind: two faces in one plane flicker
    p.sweep(line, [(.004, 3.62), (.004, 3.77, .85), (.05, 3.79, 1.35), (.06, 3.86, .8), (.115, 3.90, 1.35), (.125, 3.97, 1.05), (0, 3.98, 1.2)], WOOD, False)


def lower_wall(p, a, b, n):
    """Skirting, a dado of raised panels, tall panels above it, up to the cornice."""
    line = [(a, 0), (b, 0)]; w = (b - a) / n
    p.sweep(line, [(.06, 0, .7), (.06, .17), (.022, .23, 1.45), (0, .25, 1.3)], DARK * 1.3, False)
    p.sweep(line, [(0, 1.10, .7), (.045, 1.14, 1.2), (.062, 1.21, 1.55), (0, 1.27, 1.3)], WOOD * 1.12, False)
    with p.wall():      # the face behind has no gaps: an open end of a moulding would else show the night
        quad(p, a, b, .0, 1.18, 0, DARK); quad(p, a, b, 1.18, 3.52, 0, WOOD * .72); quad(p, a, b, 3.52, 3.96, 0, DARK)
        for k in range(n):
            x = a + (k + .5) * w
            p.sweep(rect(w - .16, .66, x, .69), RAISED, WOOD, cap=1.1)
            p.sweep(rect(w - .16, 1.98, x, 2.38), RAISED, WOOD * .96, cap=1.05)
    cornice(p, a, b)


def silk_panel(p, x, y, w, h, motif=True):
    """Bottle green silk woven with keys, in a gilt moulding (wall coordinates)."""
    p.sweep(rect(w, h, x, y), [(.036, 0, .7), (.012, .040, 1.45), (-.028, .006, .8)], GILT * .85)
    p.face([(a, b, .007) for a, b in rect(w - .05, h - .05, x, y)], [SILK * .82, SILK * .82, SILK * 1.22, SILK * 1.22])
    if motif:                  # a damask of keys and little diamonds, turn and turn about
        cols = max(1, int((w - .15) / .56)); rows = max(2, int(h / .66))
        for j in range(rows):
            for i in range(cols - (j % 2 if cols > 1 else 0)):
                u = x + (i - (cols - 1 - (j % 2 if cols > 1 else 0)) / 2) * .56; v = y - h / 2 + (j + .5) * h / rows
                if (i + j // 2) % 2 == 0: flat_key(p, u, v, .009, .42, GILT * .50, 180 if j % 2 else 0, 6)
                else: p.face([(u - .055, v, .009), (u, v - .085, .009), (u + .055, v, .009), (u, v + .085, .009)], GILT * .36, False)


def frieze(p, a, b):
    """The crown of the walls, up to the ceiling."""
    line = [(a, 0), (b, 0)]
    p.sweep(line, [(0, 6.98, .7), (.045, 7.01, 1.45), (.045, 7.08, .9), (.02, 7.10), (.02, 7.22, .8), (.09, 7.25, 1.35), (.14, 7.34, 1.0), (.02, 7.36, 1.2), (.02, 8.0, .7)], WOOD, False)
    with p.wall():
        n = max(1, round((b - a) / .40))
        for k in range(n):
            x = a + (k + .5) * (b - a) / n
            p.face([(x - .08, 7.16, .024), (x, 7.12, .024), (x + .08, 7.16, .024), (x, 7.20, .024)], GILT * (.95 if k % 2 else .65), False)


def upper_wall(p, a, b, panels=1, motif=True, rail=True):
    """From the rail at 4.0 to the ceiling."""
    if rail: p.sweep([(a, 0), (b, 0)], [(0, 3.97, .7), (.045, 4.00, 1.2), (.062, 4.09, 1.55), (0, 4.14, 1.2)], WOOD * 1.15, False)
    with p.wall():
        quad(p, a, b, 4.12, 7.0, 0, SILK * .55)
        quad(p, a, b, 3.96, 4.12, 0, DARK)
        for k in range(panels): w = (b - a) / panels; silk_panel(p, a + (k + .5) * w, 5.55, w - .46, 2.52, motif)
    frieze(p, a, b)


def doorway(p):
    """The wall round a door: an opening 2.4 wide and 3.5 high with its reveals, plain where the game's casing stands.
    Nothing may stand proud of it below 4.1 m: the casing is only 0.1 m deep in front of this face."""
    with p.wall():
        for s in (-1, 1):
            a, b = sorted((s * 1.2, s * 1.63)); quad(p, a, b, 0, 3.96, 0, DARK)
            p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], DARK)
        quad(p, -1.2, 1.2, 3.5, 3.96, 0, DARK)
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)


def sunburst(p, y):
    """Above the way in: a clock, and keys going out from it like the rays of a sun (wall coordinates)."""
    p.mat = 'brass'
    for k in range(16):
        a = math.tau * k / 16; long = .56 if k % 2 == 0 else .40; r = .47 + long / 2
        with p.moved((r * math.cos(a), y + r * math.sin(a), .07), (0, 0, math.degrees(a) + 90)): key3d(p, long, BRASS * (1.0 if k % 2 == 0 else .82), .022 if k % 2 == 0 else .018, 4, 7)
    ring = [(.46 * math.cos(math.tau * k / 24), y + .46 * math.sin(math.tau * k / 24)) for k in range(24)]
    p.sweep(ring, [(.065, .0), (.065, .10, 1.1), (.022, .15, 1.6), (-.02, .12, .9), (-.04, .08, .6)], BRASS)
    p.mat = 'walnut'; p.face([(.43 * math.cos(math.tau * k / 24), y + .43 * math.sin(math.tau * k / 24), .085) for k in range(24)], CREAM * 1.15, False)
    for k in range(12):
        a = math.tau * k / 12; c, s = math.cos(a), math.sin(a); w = .016 if k % 3 else .030
        p.face([(.30 * c + s * w, y + .30 * s - c * w, .087), (.39 * c + s * w, y + .39 * s - c * w, .087), (.39 * c - s * w, y + .39 * s + c * w, .087), (.30 * c - s * w, y + .30 * s + c * w, .087)], INK, False)
    for deg, long, w in ((90 - 6, .33, .016), (90 + 30, .22, .024)):        # one minute past midnight, or so
        a = math.radians(deg); c, s = math.cos(a), math.sin(a)
        p.face([(s * w, y - c * w, .09), (c * long, y + s * long, .09), (-s * w, y + c * w, .09), (-c * .08, y - s * .08, .09)], INK * .8, False)
    knob(p, 0, y, .088, .028)


def entry_wall():
    """Round the way in. Its own frame looks into the room, so local x is the room's -x: the board hangs at local x < 0."""
    p = Piece('entry_wall'); doorway(p); past = BX + BHW + .30
    lower_wall(p, -E, -past, 4)                     # past the board
    lower_wall(p, 1.81, past - .14, 3)              # behind the porter
    lower_wall(p, past + .14, E, 4)
    with p.wall():
        quad(p, -past, -1.63, 0, 3.96, 0, DARK * .8)           # behind the board
        quad(p, 1.63, 1.81, 0, 3.96, 0, DARK); quad(p, past - .14, past + .14, 0, 3.96, 0, DARK)
    for x in (-E + .12, past, E - .12): pilaster(p, x, .02, 3.96, .24, .09, True)
    upper_wall(p, -E, -6.3, 2); upper_wall(p, -6.3, -1.75, 2, False)
    upper_wall(p, -1.75, 1.75, 1, False, False); upper_wall(p, 1.75, 6.3, 2); upper_wall(p, 6.3, E, 2)
    for x in (-E + .12, -6.3, -1.75, 1.75, 6.3, E - .12): pilaster(p, x, 4.16, 6.96, .24, .09)
    with p.wall(): sunburst(p, 5.34)
    return done(p, .35, .36, [((x, -.9, 3.0), WARM, .25, 2.6) for x in (-BX, 4.0)] + [((x, -.55, 2.62), WARM, .55, 2.5) for x in (-CORNER, CORNER)])


# ---------------------------------------------------------------- the great board
def board():
    """Forty hooks on green baize, a number over each, all of them empty. Origin on the wall, on the floor, in the middle."""
    p = Piece('board'); h = V1 - V0; mid = (V0 + V1) / 2
    with p.wall():
        quad(p, -BHW + .1, BHW - .1, V0 + .1, V1 - .1, .030, [BAIZE * .70, BAIZE * .70, BAIZE * 1.12, BAIZE * 1.12], False)
        p.sweep(rect(2 * BHW, h, 0, mid), [(0, 0, .8), (0, .085, 1.0), (-.022, .125, 1.65), (-.075, .130, 1.2), (-.095, .080, .65), (-.125, .085, 1.45), (-.150, .030, .6)], WOOD * 1.18)   # shallow: the keys fly past it from the door
        p.mat = 'brass'
        p.sweep(rect(2 * BHW - .30, h - .30, 0, mid), [(0, .03, .7), (-.014, .062, 1.55), (-.032, .03, .7)], BRASS)
        for x in (-BHW + .075, BHW - .075):
            for v in (V0 + .075, V1 - .075): knob(p, x, v, .128, .040)
        quad(p, -.011, .011, V0 + .2, V1 - .2, .034, BRASS * .8, False)          # between the two bunches of a row
        for row, hv in enumerate(HOOKV):
            for s in (-1, 1):
                p.mat = 'walnut'; p.box((1.68, .115, .034), (s * .99, hv + .012, .047), WOOD * 1.05, 'D')
                p.mat = 'brass'; quad(p, s * .99 - .84, s * .99 + .84, hv - .050, hv - .042, .0655, BRASS * .8, False)
            for col, u in enumerate(COLS):                      # a turned rosette, a J of brass under it, its number
                p.mat = 'brass'
                with p.moved((u + .028, hv + .052, .064)): p.turn([(.045, 0, .8), (.035, .018, 1.35), (0, .032, 1.4)], BRASS * 1.1, 8)
                # a big J, to be read across the room; a key's ring hangs on the floor of its crook (CROOK)
                p.pipe([(u + .028, hv + .050, .084), (u + .028, hv + .026, .120), (u + .028, hv - .042, .128), (u + .017, hv - .068, .129), (u, CROOK + hv - .018, .128), (u - .020, hv - .067, .127), (u - .032, hv - .046, .126), (u - .034, hv - .016, .125)],
                       lambda q: .018 if q < .99 else .027, BRASS * 1.5, 5)
                # its number, on enamel, high enough to be read over the key that hangs there
                y = hv + .188
                p.mat = 'walnut'; quad(p, u - .092, u + .092, y - .052, y + .052, .034, INK * 1.2, False); quad(p, u - .082, u + .082, y - .043, y + .043, .036, CREAM * 1.3, False)
                digits(p, f'{row * 10 + col + 1:02d}', u, y, .038, .064, INK)
        # a cupboard under it, a ledge for whatever is signed for
        p.mat = 'walnut'
        quad(p, -BHW + .12, BHW - .12, 0, V0 - .06, .14, DARK * 1.1)
        for s in (-1, 1): p.face([(s * (BHW - .12), 0, 0), (s * (BHW - .12), 0, .14), (s * (BHW - .12), V0 - .06, .14), (s * (BHW - .12), V0 - .06, 0)][::-s], DARK)
        for k in range(6):
            x = -BHW + .14 + (k + .5) * (2 * BHW - .28) / 6
            p.sweep(rect((2 * BHW - .28) / 6 - .09, .37, x, .29), [(0, .14), (0, .165, 1.3), (-.022, .172, 1.55), (-.045, .148, .65)], WOOD, cap=1.1)
            knob(p, x, .38, .165, .028)
        p.box((2 * BHW + .04, .055, .22), (0, V0 - .028, .11), WOOD * 1.3, 'D')
        p.mat = 'brass'; quad(p, -BHW, BHW, V0 - .045, V0 - .02, .221, BRASS * .9, False)
        # crown: the hotel's shield, lit from behind, the porter's crossed keys at either side
        p.mat = 'walnut'
        outline = [(-BHW - .03, V1), (BHW + .03, V1), (BHW + .03, V1 + .13), (1.66, V1 + .19), (1.02, V1 + .36), (.62, V1 + .80), (0, V1 + 1.02), (-.62, V1 + .80), (-1.02, V1 + .36), (-1.66, V1 + .19), (-BHW - .03, V1 + .13)]
        p.sweep(outline, [(0, 0, .7), (0, .10, 1.0), (-.022, .135, 1.6), (-.060, .10, .7)], WOOD * 1.15, cap=.85)
        p.mat = 'brass'
        with p.moved((0, 0, .10)): keyhole(p, 0, V1 + .50, 2.3, True)
        p.mat = 'glow-lamp'; hole(p, 0, V1 + .50, .1365, .44, PAPER)
        p.mat = 'brass'
        for s in (-1, 1):
            knob(p, s * (BHW - .06), V1 + .20, .06, .070)     # sits into the crown's end
            for k in range(2): x = s * (1.22 + .34 * k); p.face([(x - .08, V1 + .07, .137), (x, V1 + .03, .137), (x + .08, V1 + .07, .137), (x, V1 + .11, .137)], GILT * 1.1, False)
    # two short lamps over the hooks, the shield free between them
    for s in (-1, 1):
        x = s * 1.22; p.mat = 'brass'
        p.pipe([(x, -.12, V1 - .09), (x, -.28, V1 - .01), (x, -.42, V1 + .01), (x, -.46, V1 - .04)], .015, BRASS * .9, 5)
        with p.moved((x, -.47, V1 - .06), (0, 90, 0)): p.turn([(.0, -.56, 1.3), (.050, -.54, 1.5), (.060, -.47), (.060, .47), (.050, .54, 1.5), (0, .56, 1.3)], BRASS, 10)
        p.mat = 'glow-lamp'; p.face([(x - .45, -.445, V1 - .119), (x + .45, -.445, V1 - .119), (x + .45, -.497, V1 - .119), (x - .45, -.497, V1 - .119)], PAPER)
    p.mat = 'walnut'
    lamps = [((x, -.56, V1 - .14), WARM, .36, 3.6) for x in (-1.22, 0, 1.22)]
    return done(p, .22, .42, lamps, grime=.25, tiny=.0035)


# ---------------------------------------------------------------- the pigeonholes down both side walls
SLOTS = (8, 5)                      # forty to a bay
RY0, RY1 = 1.02, 3.50
SW, SH = (B - .22) / SLOTS[0], (RY1 - RY0) / SLOTS[1]


def slot(i, j): return -B / 2 + .11 + i * SW, RY0 + j * SH          # lower left corner of a slot


def rack():
    """One bay: cupboards, a ledge, forty pigeonholes, a crown with the shield. Origin on the wall face."""
    p = Piece('rack'); D = RACK; lit, dim = MAHOG * 1.15, DARK * .50
    line = [(-B / 2, 0), (B / 2, 0)]
    p.sweep(line, [(D + .03, 0, .6), (D + .03, .10, .8), (D, .13, 1.4), (D - .02, .14, .9)], DARK * 1.2, False)
    with p.wall():
        quad(p, -B / 2, B / 2, .13, .93, D - .02, DARK * 1.15)
        n = 6
        for k in range(n):
            x = -B / 2 + .11 + (k + .5) * (B - .22) / n; w = (B - .22) / n - .07
            p.sweep(rect(w, .66, x, .53), [(0, D - .02), (0, D + .006, 1.3), (-.024, D + .016, 1.55), (-.046, D - .008, .6), (-.085, D - .008, .7), (-.11, D + .006, 1.25)], MAHOG, cap=1.08)
            knob(p, x + (w / 2 - .09) * (1 if k % 2 == 0 else -1), .60, D + .004, .026)
        # the ledge
        p.box((B, .075, D + .07), (0, .965, (D + .07) / 2), MAHOG * 1.3, 'DLR')
        p.mat = 'brass'; quad(p, -B / 2, B / 2, .945, .975, D + .072, BRASS * .8, False); p.mat = 'walnut'
        quad(p, -B / 2, B / 2, RY0 - .02, RY1 + .02, .03, DARK * .48)
        cols, rows = SLOTS
        for i in range(cols + 1):
            x = -B / 2 + .11 + i * SW
            quad(p, x - .014, x + .014, RY0, RY1, D, EDGE * .95)
            for s in (-1, 1):
                if (i == 0 and s < 0) or (i == cols and s > 0): continue
                q = [(x + s * .014, RY0, D), (x + s * .014, RY0, .03), (x + s * .014, RY1, .03), (x + s * .014, RY1, D)]
                tones = [lit, dim, dim, lit]
                p.face(q if s > 0 else q[::-1], tones if s > 0 else tones[::-1], False)
        for j in range(rows + 1):
            y = RY0 + j * SH; x0, x1 = -B / 2 + .11, B / 2 - .11
            quad(p, x0, x1, y - .030, y + .030, D + .004, MAHOG * 1.35)
            if j < rows: p.face([(x0, y + .030, D + .004), (x1, y + .030, D + .004), (x1, y + .030, .03), (x0, y + .030, .03)], [lit * 1.15, lit * 1.15, dim, dim], False)
            if j: p.face([(x0, y - .030, .03), (x1, y - .030, .03), (x1, y - .030, D + .004), (x0, y - .030, D + .004)], [dim * .7, dim * .7, lit * .55, lit * .55], False)
    # the crown
    p.sweep(line, [(D, RY1, .7), (D + .035, RY1 + .04, 1.4), (D + .035, RY1 + .13, .85), (D + .075, RY1 + .18, 1.35), (D + .09, RY1 + .30, .9), (D + .135, RY1 + .36, 1.5), (D + .135, 3.95, 1.2), (0, 3.955, 1.0)], WOOD * 1.1, False)
    with p.wall():
        for k in range(24):
            x = -B / 2 + (k + .5) * B / 24
            p.box((.085, .07, .03), (x, RY1 + .085, D + .048), EDGE * .95, 'D')
        p.mat = 'brass'
        with p.moved((0, 0, D + .088)): keyhole(p, 0, RY1 + .27, .78, False)
        for x in (-B / 4, B / 4):
            with p.moved((x, RY1 + .27, D + .092), (0, 0, 90)): key3d(p, .52, BRASS * .9, .016, 4, 8)
        p.mat = 'walnut'
        # half a pilaster at either end: two bays make one (its face stands .004 before the ledge's, which runs through behind it)
        for s in (-1, 1):
            a, b = sorted((s * (B / 2 - .115), s * B / 2))
            quad(p, a, b, .0, 3.955, D + .074, WOOD * 1.15)
            q = s * (B / 2 - .115)
            p.face([(q, 0, D + .074), (q, 0, 0), (q, 3.955, 0), (q, 3.955, D + .074)][::-s], WOOD * .9)
            for v in (.20, 3.62): p.box((.115, .16, .036), (s * (B / 2 - .0575), v, D + .092), WOOD * 1.35, 'DR' if s > 0 else 'DL')
            p.mat = 'brass'; quad(p, a if s < 0 else a + .03, b - .03 if s < 0 else b, 1.00, 3.45, D + .076, GILT * .55, False); p.mat = 'walnut'   # runs to the edge, where the next bay's half meets it
        # and the pilaster over it, to the ceiling's crown, in halves likewise (drawn once by each bay, never twice in one place)
        for s in (-1, 1):    # (2 to 5 mm short of the corner pilasters of the end walls, never in one plane with them)
            q, end = s * (B / 2 - .128), s * B / 2
            lip = q + s * .03; lo_, hi_, tone = 4.165, 6.955, WOOD * 1.08
            p.face([(q, lo_, 0), (q, lo_, .10), (q, hi_, .10), (q, hi_, 0)][::s], tone)
            p.face([(q, lo_, .10), (lip, lo_, .112), (lip, hi_, .112), (q, hi_, .10)][::s], tone * 1.5)
            quad(p, min(lip, end), max(lip, end), lo_, hi_, .112, tone * .92)
            p.face([(q, lo_, 0), (end, lo_, 0), (end, lo_, .112), (lip, lo_, .112), (q, lo_, .10)][::s], tone)
            for v in (lo_ + .095, hi_ - .095): p.box((.155, .10, .14), (s * (B / 2 - .0775), v, .07), WOOD * 1.3, 'DR' if s > 0 else 'DL')
    return done(p, .30, .34, [((x, -D - .30, 2.95), WARM, .42, 2.7) for x in (-B / 2, B / 2)], grime=.3)


def numbers(name, first):
    """The numbers of one bay of pigeonholes, forty of them, on the shelf edges. Variant by variant they go on."""
    p = Piece(name)
    with p.wall():
        cols, rows = SLOTS
        for j in range(rows):
            for i in range(cols):
                x, y = slot(i, j); x += SW / 2; n = first + (rows - 1 - j) * cols + i
                quad(p, x - .075, x + .075, y - .034, y + .034, RACK + .008, CREAM * 1.15, False)
                digits(p, f'{n:02d}', x, y, RACK + .0095, .050, INK)
    return done(p, .1, 1, grime=0, stand=False)


def letters(name, seed):
    """What waits in the pigeonholes: post, parcels, notes. Nobody has fetched any of it."""
    p = Piece(name); r = random.Random(seed)
    with p.wall():
        cols, rows = SLOTS
        for j in range(rows):
            for i in range(cols):
                x0, y0 = slot(i, j); y0 += .030; cx = x0 + SW / 2; kind = r.choice((0, 0, 0, 1, 1, 2, 3, 4, 5, 5, 6, 7, 7))
                if kind == 0:      # envelopes leaning
                    q = r.randint(2, 3)
                    for k in range(q):
                        w, hh, lean = r.uniform(.24, .34), r.uniform(.15, .22), r.uniform(-.05, .05); x = x0 + .07 + r.uniform(0, SW - w - .12); z = .14 + .07 * k
                        t = PAPER * r.uniform(.70, 1.10)
                        p.face([(x, y0, z + .06), (x + w, y0, z + .06), (x + w + lean, y0 + hh, z), (x + lean, y0 + hh, z)], [t * .8, t * .8, t * 1.1, t * 1.1])
                        if k == q - 1: p.face([(x + w / 2 - .022 + lean * .5, y0 + hh * .48, z + .036), (x + w / 2 + lean * .5, y0 + hh * .42, z + .040), (x + w / 2 + .022 + lean * .5, y0 + hh * .48, z + .036), (x + w / 2 + lean * .5, y0 + hh * .56, z + .034)], WINE * 1.6, False)
                elif kind == 1:    # a bundle tied with ribbon
                    w, hh = r.uniform(.24, .36), r.uniform(.08, .15); x = cx + r.uniform(-.06, .06); t = PAPER * r.uniform(.6, .95)
                    p.box((w, hh, .24), (x, y0 + hh / 2, .22), t, 'DF'); rib = CLOTH[r.randrange(4)] * 1.4
                    p.box((.028, hh + .006, .246), (x, y0 + hh / 2 + .003, .22), rib, 'DFLR')
                elif kind == 2:    # a parcel in brown paper, string round it
                    w, hh = r.uniform(.28, .40), r.uniform(.17, .28); x = cx + r.uniform(-.04, .04); t = rgb('#8a5f34') * r.uniform(.7, 1.1)
                    p.box((w, hh, .26), (x, y0 + hh / 2, .23), t, 'DF'); s = CREAM * .8
                    quad(p, x - .007, x + .007, y0, y0 + hh, .362, s, False); quad(p, x - w / 2, x + w / 2, y0 + hh * .55, y0 + hh * .55 + .012, .363, s, False)
                elif kind == 3:    # rolls
                    for k in range(r.randint(2, 4)):
                        x = x0 + .10 + k * .10; q = r.uniform(.030, .045)
                        with p.moved((x, y0 + q, .10)): p.turn([(q, 0, .8), (q, .26, 1.0), (q * .8, .30, 1.3), (0, .30, .6)], PAPER * r.uniform(.6, 1.0), 8)
                elif kind == 4:    # ledgers standing
                    x = x0 + .06
                    for k in range(r.randint(3, 5)):
                        w, hh = r.uniform(.045, .075), r.uniform(.26, .36); t = CLOTH[r.randrange(8)] * r.uniform(.8, 1.2)
                        p.box((w, hh, .24), (x + w / 2, y0 + hh / 2, .22), t, 'DF'); quad(p, x + .008, x + w - .008, y0 + hh * .66, y0 + hh * .76, .3415, GILT, False); x += w + .006
                elif kind == 5:    # one note, and the tag of a key that is not there
                    w = r.uniform(.20, .28); x = x0 + r.uniform(.05, SW - w - .08)
                    p.face([(x, y0 + .006, .34), (x + w, y0 + .006, .34), (x + w, y0 + .012, .18), (x, y0 + .012, .18)], PAPER * r.uniform(.8, 1.15))
                    u = x0 + SW - .14; p.face([(u - .045, y0 + SH - .25, .30), (u + .045, y0 + SH - .25, .30), (u + .045, y0 + SH - .13, .30), (u, y0 + SH - .10, .30), (u - .045, y0 + SH - .13, .30)], CREAM * 1.1, False)
                    p.face([(u - .004, y0 + SH - .10, .30), (u + .004, y0 + SH - .10, .30), (u + .004, y0 + SH - .066, .30), (u - .004, y0 + SH - .066, .30)], CLOTH[0], False)
                elif kind == 6:    # a hat box, a folded scarf
                    q = r.uniform(.13, .17); x = cx + r.uniform(-.04, .04); t = CLOTH[r.randrange(8)]
                    with p.moved((x, y0, .22), (-90, 0, 0)): p.turn([(q, 0, .7), (q, .15, 1.0), (q + .012, .155, 1.3), (q + .012, .20, 1.2), (0, .205, 1.3)], t * 1.1, 12)
    return done(p, .18, .4, grime=.2, tiny=.005)


# ---------------------------------------------------------------- upper side walls
SKYLINE = [(-1, .16), (-.76, .16), (-.76, .30), (-.62, .30), (-.62, .16), (-.42, .16), (-.22, .34), (-.02, .16), (.12, .16), (.12, .25), (.40, .25), (.46, .42), (.57, .42), (.57, .21), (.80, .21), (.80, .28), (1, .28)]


def keyhole_window(p, x, cy, rc, wt, wb, y0, moon=False, bars='brass', wet=False, seed=1):
    """A window shaped like a keyhole, deep-framed, onto a wet night: the roofs of the town over the way (wall coordinates)."""
    with p.moved((x, 0, 0)):
        outline, head, skirt = keyhole_outline(rc, cy, wt, wb, y0)
        p.mat = 'walnut'
        p.sweep(outline, [(.17, 0, .6), (.17, .075, 1.05), (.115, .130, 1.6), (.055, .080, .8), (.022, .105, 1.45), (-.020, .040, .5)], WOOD * 1.1)
        p.mat = 'glow-night'
        p.face([(a, b, .030) for a, b in head], PAPER, False); p.face([(a, b, .030) for a, b in skirt], PAPER, False)
        neck = skirt[2][1]; tall = neck - y0
        wide = lambda h: wb + (wt - wb) * min(1, h)
        if moon:
            p.mat = 'glow-moon'; p.face([(.16 * rc + .30 * rc * math.cos(a), cy + .28 * rc + .30 * rc * math.sin(a), .032) for a in (math.tau * k / 14 for k in range(14))], PAPER, False)
        p.mat = 'walnut'; roof = rgb('#06080d')
        line = [(u * (wide(h * .9) - .02), y0 + h * .9 * tall, .034) for u, h in SKYLINE]
        p.face([(-wide(0) + .02, y0, .034), (wide(0) - .02, y0, .034)] + line[::-1], roof, False)
        if wet:
            r = random.Random(seed)
            p.mat = 'glow-lamp'
            for u, h in ((-.34, .07), (.26, .12), (.66, .08)):
                a, b = u * (wb - .1), y0 + h * tall; quad(p, a - .022, a + .022, b - .030, b + .030, .036, PAPER, False)
            p.mat = 'glow-moon'
            for k in range(22):       # rain on the glass
                h = r.uniform(.30, 1.25); v = y0 + h * tall
                half = wide(h) if h <= 1 else math.sqrt(max(0, rc * rc - (v - cy) ** 2))
                u = r.uniform(-.9, .9) * half; long = r.uniform(.07, .22); w = r.uniform(.0035, .006)
                p.face([(u + .012 - w, v - long, .036), (u + .012 + w, v - long, .036), (u, v, .036)], PAPER, False)
        # leading and glazing bars
        p.mat = bars; t = BRASS * .50
        quad(p, -.016, .016, y0, neck, .044, t, False)
        for v in (y0 + (neck - y0) * .36, y0 + (neck - y0) * .72, neck):
            hw = wb + (wt - wb) * (v - y0) / (neck - y0); quad(p, -hw, hw, v - .013, v + .013, .046, t, False)
        ring = [(rc * .46 * math.cos(math.tau * k / 16), cy + rc * .46 * math.sin(math.tau * k / 16)) for k in range(16)]
        p.sweep(ring, [(.016, .032), (0, .052, 1.5), (-.016, .032)], t)
        for k in range(8):
            a = math.tau * k / 8; c, s = math.cos(a), math.sin(a)
            p.face([(.46 * rc * c + s * .012, cy + .46 * rc * s - c * .012, .045), (rc * c + s * .012, cy + rc * s - c * .012, .045), (rc * c - s * .012, cy + rc * s + c * .012, .045), (.46 * rc * c - s * .012, cy + .46 * rc * s + c * .012, .045)], t, False)
        p.mat = 'walnut'
        p.box((2 * wb + .46, .09, .19), (0, y0 - .10, .095), WOOD * 1.3, 'D')
        for s in (-1, 1): p.box((.09, .16, .12), (s * wb * .8, y0 - .22, .06), WOOD, 'D')


def upper(name, window):
    p = Piece(name)
    if window:
        upper_wall(p, -B / 2, B / 2, 0)
        with p.wall():
            for s in (-1, 1): silk_panel(p, s * 1.66, 5.55, 1.36, 2.52)
            keyhole_window(p, 0, 5.98, .70, .36, .58, 4.55, False, 'walnut')
    else:                                        # one broad panel: the porter's crossed keys in a ring, small keys beside
        upper_wall(p, -B / 2, B / 2, 0)
        with p.wall():
            silk_panel(p, 0, 5.55, B - .62, 2.52, False)
            for s in (-1, 1):
                for j in range(3):
                    for i in range(2 - j % 2): flat_key(p, s * (1.28 + .56 * i + .28 * (j % 2)), 4.78 + .77 * j, .009, .42, GILT * .50, 180 if j % 2 else 0, 6)
            ring = [(.86 * math.cos(math.tau * k / 24), 5.55 + .86 * math.sin(math.tau * k / 24)) for k in range(24)]
            p.sweep(ring, [(.045, .006, .7), (.020, .052, 1.45), (-.030, .050, 1.1), (-.050, .006, .6)], GILT * .9)
            crossed_keys(p, 0, 5.55, .046, 1.24, GILT, 40, .040, 5)
    lamps = [((0, -.8, 5.6), MOON, .50, 2.2)] if window else []
    return done(p, .35, .36, lamps, grime=.3, stand=False)


# ---------------------------------------------------------------- the far wall
def exit_wall():
    """The way out: the great lit keyhole over the door, a keyhole window at either side. Local x is the room's x."""
    p = Piece('exit_wall'); doorway(p)
    for s in (-1, 1):
        m = lambda a, b: sorted((s * a, s * b))
        lower_wall(p, *m(1.87, 3.95), 1); lower_wall(p, *m(7.35, E - .24), 2)
        a, b = m(3.95, 7.23)                             # round the window: no rail, no cornice
        p.sweep([(m(3.95, 7.35)[0], 0), (m(3.95, 7.35)[1], 0)], [(.06, 0, .7), (.06, .17), (.022, .23, 1.45), (0, .25, 1.3)], DARK * 1.3, False)
        with p.wall():
            quad(p, *m(3.95, 7.35), 0, 3.96, 0, WOOD * .5); quad(p, a, b, 3.96, 7.0, 0, SILK * .55)
        frieze(p, a, b)
        for x in (1.75, 3.95, 7.23, E - .12): pilaster(p, s * x, .02, 3.96, .24, .09, x > 3)
        upper_wall(p, *m(1.75, 3.95), 1); upper_wall(p, *m(7.23, E), 2)
        for x in (1.75, 3.95, 7.23, E - .12): pilaster(p, s * x, 4.16, 6.96, .24, .09, x < 7)
        with p.wall(): keyhole_window(p, s * 5.55, 4.45, .98, .52, .86, 1.30, s > 0, 'brass', True, 3 + s)
    upper_wall(p, -1.75, 1.75, 1, False, False)
    # the great shield over the door, its keyhole alight
    with p.wall():
        shield = [(0, 4.22), (.56, 4.40), (.86, 5.04), (.84, 5.76), (.52, 6.32), (0, 6.52), (-.52, 6.32), (-.84, 5.76), (-.86, 5.04), (-.56, 4.40)]
        p.mat = 'brass'
        p.sweep(shield, [(.075, 0, .7), (.075, .10, 1.0), (.025, .165, 1.6), (-.035, .150, .9), (-.075, .09, .55)], BRASS * .95)
        p.mat = 'walnut'; p.face([(a * .93, 5.34 + (b - 5.34) * .93, .092) for a, b in shield], [SILK * .75] * 2 + [SILK * 1.3] * 8)
        p.mat = 'brass'; hole(p, 0, 5.34, .106, 1.62, BRASS * 1.1, 1.36)
        p.mat = 'glow-lamp'; hole(p, 0, 5.34, .106, 1.36, PAPER)
        p.mat = 'brass'
        for s in (-1, 1):
            for path, r in (([(.90, 4.55), (1.22, 4.45), (1.52, 4.66), (1.55, 4.98), (1.34, 5.10), (1.18, 4.96), (1.26, 4.82)], .060), ([(.92, 5.90), (1.18, 6.12), (1.46, 6.10), (1.58, 5.88), (1.46, 5.72), (1.32, 5.80)], .048), ([(.86, 5.30), (1.20, 5.36), (1.62, 5.30), (2.02, 5.44)], .040)):
                p.pipe([(s * a, b, .07) for a, b in path], lambda t, r=r: r * (1 - .55 * t), BRASS, 6)
            knob(p, s * 2.05, 5.45, .05, .075)
        p.mat = 'brass'; crossed_keys(p, 0, 6.76, .09, .80, BRASS * 1.05, 52, .028, 4)
        p.mat = 'walnut'
    lamps = [((0, -1.0, 5.3), WARM, .50, 3.4)] + [((s * 5.55, -.9, 3.6), MOON, .45, 2.6) for s in (-1, 1)] + [((s * 2.55, -.7, 2.9), WARM, .55, 2.2) for s in (-1, 1)]
    return done(p, .35, .36, lamps, grime=.3)


# ---------------------------------------------------------------- the key columns
def shrunk(outline, c):
    """A counter-clockwise outline, every edge of it moved `c` inward."""
    n = len(outline); inner = []
    for i, (x, z) in enumerate(outline):
        a, b = Vector((x, z)) - Vector(outline[i - 1]), Vector(outline[(i + 1) % n]) - Vector((x, z))
        u, v = Vector((-a.y, a.x)).normalized(), Vector((-b.y, b.x)).normalized(); m = (u + v) / max(.3, 1 + u.dot(v))
        inner.append((x + m.x * c, z + m.y * c))
    return inner


def chamfered(p, outline, thick, c, tone):
    """A plate in the xz plane, `thick` along y, from a counter-clockwise outline, its edges taken off at 45 degrees."""
    n = len(outline); inner = shrunk(outline, c)
    h = thick / 2; at = lambda ring, y: [(x, y, z) for x, z in ring]
    front, fore, aft, back = at(inner, -h), at(outline, -h + c), at(outline, h - c), at(inner, h)
    p.face(front, tone); p.face(back[::-1], tone)
    for i in range(n):
        j = (i + 1) % n
        p.face([fore[i], fore[j], front[j], front[i]], tone * 1.3); p.face([back[i], back[j], aft[j], aft[i]], tone * 1.3)
        p.face([fore[i], aft[i], aft[j], fore[j]], tone * .72)


def twist(p, z0, z1, r, tone, sides=20, rings=11, flutes=4, turns=.6, depth=.26):
    """A barley-sugar shaft."""
    rows = []
    for j in range(rings + 1):
        t = j / rings; z = z0 + (z1 - z0) * t; ph = turns * math.tau * t; ends = min(1, t * 5, (1 - t) * 5)
        ring, tones = [], []
        for i in range(sides):
            a = i * math.tau / sides; k = .5 + .5 * math.cos(flutes * (a - ph)); rr = r * (1 - depth * ends * (1 - k))
            ring.append((rr * math.cos(a), rr * math.sin(a), z)); tones.append(tone * (1 - .45 * ends * (1 - k) + .22 * ends * k))
        rows.append(p.add(ring, tones))
    for a, b in zip(rows, rows[1:]):
        for i in range(sides): j = (i + 1) % sides; p.tie((a + i, a + j, b + j, b + i))


def keycolumn():
    """A key 7.35 m tall that holds the ceiling on its bow. The bit points to local +x, which the plan turns to the middle."""
    p = Piece('keycolumn'); tone = KEYBRASS
    p.mat = 'marble'
    p.sweep(rect(.96, .96), [(0, 0, .7), (0, .10, 1.0), (-.045, .14, 1.45), (-.070, .16, .8), (-.070, .41, 1.0), (-.030, .45, 1.45), (-.030, .50, 1.6), (-.095, .53, 1.2)], STONE * 1.15, cap=1.0)
    p.mat = 'brass'
    for turn in range(0, 360, 90):
        with p.moved(rot=(0, 0, turn)), p.wall((0, -.41, 0)): hole(p, 0, .285, .003, .17, BRASS)
    p.turn([(.41, .50, .7), (.43, .57, 1.35), (.36, .62, 1.0), (.30, .66, .75), (.345, .73, 1.45), (.29, .79, 1.0), (.235, .84, .9)], tone, 16)
    p.turn([(.235, .84, .95), (.235, 1.84, 1.05)], tone, 14)
    p.turn([(.235, 1.84, .8), (.31, 1.90, 1.45), (.32, 1.96, 1.15), (.245, 2.02, .6), (.285, 2.085, 1.4), (.235, 2.17, .9)], tone, 16)
    twist(p, 2.17, 4.52, .245, tone * 1.05)
    p.turn([(.235, 4.52, .8), (.29, 4.58, 1.45), (.25, 4.65, .65), (.33, 4.73, 1.55), (.30, 4.78, 1.0), (.19, 4.86, .75)], tone, 16)
    p.turn([(.19, 4.86, .9), (.175, 5.42, 1.05)], tone, 12)
    p.turn([(.175, 5.42, .7), (.245, 5.50, 1.4), (.19, 5.57, .7), (.285, 5.72, 1.45), (.19, 5.88, .9), (.135, 5.98, .9)], tone, 16)
    p.turn([(.235, 1.62, .7), (.262, 1.665, 1.45), (.235, 1.71, .8)], tone, 14)
    # the bit: its wards cut unevenly, as a real key's, every edge taken off so that it catches the lamps; a ward hole
    bit = [(.16, .80), (1.10, .80), (1.10, 1.20), (.91, 1.20), (.91, 1.02), (.62, 1.02), (.62, 1.40), (1.10, 1.40), (1.10, 1.54), (.79, 1.54), (.79, 1.74), (1.10, 1.74), (1.10, 1.99), (.16, 1.99)]
    chamfered(p, bit, .19, .038, tone * .90)
    groove = shrunk(bit, .062)      # a line engraved round it, on both faces, as a locksmith finishes a fine key
    for a, b in zip(groove, groove[1:] + groove[:1]):
        along = (Vector(b) - Vector(a)).normalized() * .009; side = Vector((-along.y, along.x))
        ring = [Vector(a) - along - side, Vector(b) + along - side, Vector(b) + along + side, Vector(a) - along + side]
        for y, order in ((-.0965, ring), (.0965, ring[::-1])): p.face([(q.x, y, q.y) for q in order], tone * .42, False)
    p.box((.075, .235, 1.21), (.285, 0, 1.395), tone * 1.12, 'TD')
    for s in (-1, 1):
        with p.moved((.45, s * .097, 1.55), (90, 0, 0 if s < 0 else 180)):
            p.face([(.085 * math.cos(math.tau * k / 10), .085 * math.sin(math.tau * k / 10), .001) for k in range(10)], BLACK * 1.5, False)
            p.sweep([(.095 * math.cos(math.tau * k / 10), .095 * math.sin(math.tau * k / 10)) for k in range(10)], [(.020, 0), (0, .022, 1.4), (-.016, .002, .6)], tone * 1.1)
    # the bow: a great ring, three rings within it, the hotel's shield in the middle
    ZC, R = 6.53, .60
    circle = lambda cx, cz, r, n: [(cx + r * math.cos(a), 0, cz + r * math.sin(a)) for a in (-PI / 2 + k * math.tau / n for k in range(n + 1))]
    p.pipe(circle(0, ZC, R, 28), .092, tone * 1.1, 8)
    for deg in (90, 210, 330):
        a = math.radians(deg); p.pipe(circle(.305 * math.cos(a), ZC + .305 * math.sin(a), .195, 14), .048, tone, 5)
    with p.moved((0, 0, ZC), (90, 0, 0)): p.turn([(.0, -.085, 1.3), (.13, -.075, 1.5), (.165, 0, .8), (.13, .075, 1.3), (0, .085, 1.2)], tone * 1.05, 12)
    for s in (-1, 1):
        with p.moved((0, s * .088, ZC), (90, 0, 0 if s < 0 else 180)): hole(p, 0, 0, .004, .15, BLACK)
    for deg in (0, 180):
        a = math.radians(deg)
        with p.moved(((R + .075) * math.cos(a), 0, ZC + (R + .075) * math.sin(a))): p.turn([(0, -.095, .8), (.07, -.065, 1.0), (.095, 0, 1.45), (.07, .065, 1.1), (0, .095, .9)], tone * 1.15, 8)
    # what it carries: a knop, and the block that the two beams cross on
    p.turn([(.07, 7.10, .8), (.17, 7.17, 1.35), (.13, 7.22, .9)], tone, 10)
    p.sweep(rect(.58, .58), [(-.10, 7.21, .7), (-.02, 7.23, 1.0), (.0, 7.26, 1.4), (.04, 7.28, .8), (.05, BEAM - .004, 1.3)], tone * .8, cap=False)
    p.face([(x, y, 7.21) for x, y in reversed(rect(.38, .38))], tone * .6)
    for s in (-1, 1): p.pipe([(s * .06, 0, 5.90), (s * .24, 0, 5.99), (s * .34, 0, 6.09), (s * .33, 0, 6.17), (s * .26, 0, 6.15)], lambda t: .042 * (1 - .5 * t), tone, 6)
    lamps = [((2.4, 0, 4.6), WARM, .30, 4.2)]
    return done(p, .35, .40, lamps, grime=.25, stand=False)


# ---------------------------------------------------------------- ceiling
def coffer(name, cw):
    """One coffer with the half beams round it. Origin at the underside of the beams; its plaster is half a metre up."""
    p = Piece(name); cd = B
    with p.moved(rot=(180, 0, 0)):
        p.sweep(rect(cw, cd), [(0, 0), (-.17, 0, .9), (-.19, .02, 1.45), (-.245, .02, 1.0), (-.28, -.10, .7), (-.30, -.34, .8)], WOOD * 1.05)
        p.sweep(rect(cw - .60, cd - .60), [(0, -.34), (-.15, -.34, 1.1), (-.19, -.38, 1.55), (-.21, -.46, .65), (-.30, -.50, 1.3)], CREAM * .48)
        p.face([(x, y, -.50) for x, y in rect(cw - 1.2, cd - 1.2)], SILK * .95)
        p.sweep(rect(cw - 1.55, cd - 1.55), [(.022, -.50), (0, -.465, 1.45), (-.030, -.50, .8)], GILT * .8, cap=False)
        for k in range(4):
            a = PI / 4 + k * PI / 2; q = .92
            flat_key(p, q * math.cos(a), q * math.sin(a), -.488, 1.05, GILT * .95, math.degrees(a) - 90, 10)
            a = k * PI / 2
            p.face([(.34 * math.cos(a) + .05 * math.sin(a), .34 * math.sin(a) - .05 * math.cos(a), -.488), (.95 * math.cos(a), .95 * math.sin(a), -.488), (.34 * math.cos(a) - .05 * math.sin(a), .34 * math.sin(a) + .05 * math.cos(a), -.488)], GILT * .7, False)
        with p.moved((0, 0, -.50)): p.turn([(.34, 0, .8), (.33, .04, 1.3), (.24, .075, .8), (.17, .085, 1.4), (0, .10, 1.2)], GILT * .9, 16)
        hole(p, 0, 0, -.396, .24, BLACK)
        for x in (-cw / 2 + .10, cw / 2 - .10):        # brass studs where the beams cross
            for y in (-cd / 2 + .10, cd / 2 - .10): p.face([(x - .06, y, .003), (x, y - .06, .003), (x + .06, y, .003), (x, y + .06, .003)], GILT * .7, False)
    return done(p, .6, .34, grime=0, stand=False)


# ---------------------------------------------------------------- the lamps: rings of keys
def hung_key(p, x, y, z, s, heading, tone):
    """A small key on its loop, hanging, its bow looking outward."""
    with p.moved((x, y, z), (0, 0, heading + 90)):
        ro = .17 * s
        p.pipe([(ro * math.cos(a), 0, -ro - .03 + ro * math.sin(a)) for a in (PI / 2 + k * math.tau / 6 for k in range(7))], .030 * s, tone * 1.1, 3)
        p.pipe([(0, 0, .02), (0, 0, -.03)], .006, tone * .8, 3)
        p.pipe([(0, 0, -2 * ro - .03), (0, 0, -s - .03)], .026 * s, tone, 3)
        for w, hh, v in ((.15, .09, -s + .015), (.10, .05, -s + .165 * s)):          # its wards: flat, seen from both sides
            q = [(.01, 0, v - hh * s / 2), (w * s, 0, v - hh * s / 2), (w * s, 0, v + hh * s / 2), (.01, 0, v + hh * s / 2)]
            p.face(q, tone, False); p.face(q[::-1], tone * .8, False)


def keylamp():
    """A great key ring hung flat: six opal lamps on it, a score of keys below. Origin where it hangs from the beam."""
    b = Piece('keylamp'); b.mat = 'brass'
    b.turn([(.03, -.17, 1.3), (.07, -.13, 1.0), (.20, -.085, 1.35), (.29, -.025, 1.2), (.31, 0, .8)], BRASS, 20)
    p = Piece('keylamp_sway'); p.mat = 'brass'; Z, R = -2.22, .98
    dr.links(p, 0, 0, -.13, -1.38, BRASS, .05, .19)
    with p.moved((0, 0, -1.46)): p.turn([(0, -.09, 1.0), (.09, -.05, 1.4), (.05, .02, .8), (.02, .09, 1.2)], BRASS, 10)
    for deg in (90, 210, 330):
        a = math.radians(deg); x, y = R * math.cos(a), R * math.sin(a)
        p.pipe([(0, 0, -1.50), (x * .5, y * .5, -1.50 + (Z + 1.50) * .56), (x, y, Z + .03)], .014, BRASS * .9, 4)
    circle = lambda r, z, n: [(r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), z) for k in range(n + 1)]
    p.pipe(circle(R, Z, 30), .055, BRASS * 1.05, 7)
    p.pipe(circle(.56, Z + .02, 18), .024, BRASS, 4)
    for k in range(6):
        a = k * PI / 3; c, s = math.cos(a), math.sin(a)
        p.pipe([(.06 * c, .06 * s, Z + .05), (.56 * c, .56 * s, Z + .02), (R * c, R * s, Z)], .018, BRASS, 5)
        x, y = R * c, R * s
        with p.moved((x, y, Z)): p.turn([(.02, .02), (.055, .06, 1.3), (.105, .10, 1.5), (.085, .115, .8)], BRASS, 10)
        globe(p, x, y, Z + .22, .115, 9)
        p.mat = 'brass'
        with p.moved((x, y, Z + .33)): p.turn([(.05, -.005, 1.2), (.03, .03, 1.4), (0, .06, 1.2)], BRASS, 8)
    for k in range(20):
        a = (k + .5) * math.tau / 20
        hung_key(p, R * math.cos(a), R * math.sin(a), Z - .05, (.34, .48, .40, .44)[k % 4], math.degrees(a), BRASS * (.95 if k % 2 else .78))
    p.pipe([(0, 0, -1.52), (0, 0, Z + .20)], .022, BRASS, 6)
    with p.moved((0, 0, Z + .02)): p.turn([(.075, .13, 1.2), (.13, .17, 1.5), (.09, .20, .9), (.03, .24, 1.2)], BRASS, 14)
    globe(p, 0, 0, Z - .06, .215, 16)
    p.mat = 'brass'
    with p.moved((0, 0, Z - .30)): p.turn([(.02, -.075, 1.4), (.07, -.035, 1.0), (.11, .02, 1.4), (.05, .06, .8)], BRASS, 12)
    with p.moved((0, 0, Z - .64), (90, 0, 0)): key3d(p, .52, BRASS, .024, 6, 12)
    lamps = [((R * math.cos(k * PI / 3), R * math.sin(k * PI / 3), Z + .22), WARM, .50, 1.3) for k in range(6)] + [((0, 0, Z - .06), WARM, .55, 1.6)]
    return done(b, .3, .5, grime=0, stand=False), done(p, .25, .55, lamps, grime=0, stand=False, tiny=.006)


def sconce():
    """A wall lamp (pigeonhole pilasters, beside the way out, over the dressers): a keyhole of brass, an arm, a flame-shaped
    glass. Origin on its back plate."""
    p = Piece('sconce'); p.mat = 'brass'
    with p.wall():
        ring = [(.085 * math.cos(a), .06 + .085 * math.sin(a)) for a in (math.radians(k) for k in range(-55, 236, 29))]
        p.plate([(-.068, -.16), (.068, -.16)] + ring, .025, BRASS * .9)
    p.pipe([(0, -.02, -.04), (0, -.11, -.09), (0, -.19, -.07), (0, -.21, .02)], .017, BRASS, 6)
    with p.moved((0, -.21, .02)): p.turn([(.02, -.02, 1.3), (.075, .025, 1.5), (.055, .05, .9)], BRASS, 12)
    p.mat = 'glow-lamp'
    with p.moved((0, -.21, .065)): p.turn([(.045, 0), (.082, .06), (.078, .12), (.048, .19), (0, .25)], PAPER, 10)
    p.mat = 'brass'
    with p.moved((0, -.21, -.02)): p.turn([(0, -.055, 1.2), (.022, -.02, 1.4), (.012, .0, 1.0)], BRASS, 8)
    return done(p, .2, .5, grime=0, stand=False)


# ---------------------------------------------------------------- the porter
def porter():
    """Behind the counter: the porter's cupboard of ledgers, the eight bells, his coat and cap. Origin on the wall."""
    p = Piece('porter'); r = random.Random(23)
    with p.wall():
        # cupboard: doors below, open shelves with ledgers above
        cx, w = -.62, 1.66
        p.box((w, .09, .34), (cx, .045, .17), DARK * 1.3, 'D')
        quad(p, cx - w / 2, cx + w / 2, .09, .965, .32, DARK * 1.1)
        for s in (-1, 1):
            x = cx + s * (w / 2 + .003)      # just outside the plinth and the uprights, not in one plane with them
            p.face([(x, 0, 0), (x, 0, .32), (x, 2.34, .32), (x, 2.34, 0)][::-s], WOOD * .9)
            p.sweep(rect(w / 2 - .11, .72, cx + s * w / 4, .52), [(0, .32), (0, .345, 1.3), (-.024, .355, 1.55), (-.046, .328, .65)], WOOD, cap=1.1)
            knob(p, cx + s * .07, .56, .345, .026)
        p.box((w + .08, .06, .40), (cx, .993, .20), WOOD * 1.3, 'D')     # 3 mm over the panels of the wall behind
        quad(p, cx - w / 2 + .05, cx + w / 2 - .05, 1.02, 2.28, .04, DARK * .55)
        for v in (1.02, 1.45, 1.88):
            p.box((w - .06, .035, .28), (cx, v + .005, .16), MAHOG, 'D')
            x = cx - w / 2 + .09
            while x < cx + w / 2 - .12:
                k = r.random()
                if k < .14: x += r.uniform(.08, .18); continue
                tw, th = r.uniform(.075, .125), r.uniform(.26, .37); t = CLOTH[r.randrange(8)] * r.uniform(.75, 1.15)
                if x + tw > cx + w / 2 - .07: break
                p.box((tw, th, .22), (x + tw / 2, v + .022 + th / 2, .17), t, 'DF')
                quad(p, x + .008, x + tw - .008, v + .022 + th * .72, v + .022 + th * .72 + .020, .281, GILT * .8, False)
                x += tw + .009
        for s in (-1, 1): p.box((.075, 1.26, .31), (cx + s * (w / 2 - .0375), 1.66, .155), WOOD * 1.1, 'D')
        p.sweep([(cx - w / 2 - .02, 2.30), (cx + w / 2 + .02, 2.30), (cx + w / 2 + .02, 2.38), (cx + .18, 2.42), (cx, 2.52), (cx - .18, 2.42), (cx - w / 2 - .02, 2.38)], [(0, 0), (0, .34), (-.02, .37, 1.5), (-.05, .33, .7)], WOOD * 1.15, cap=1.0)
        # the eight bells, one for every bunch
        p.box((2.24, .50, .05), (-.30, 2.99, .025), WOOD * .85, 'D')
        p.sweep(rect(2.24, .50, -.30, 2.99), [(0, .05), (-.016, .072, 1.5), (-.04, .05, .7)], WOOD * 1.3, cap=False)
        for k in range(8):
            x = -1.27 + k * .2775
            p.mat = 'brass'
            p.pipe([(x, 3.17, .06), (x + .02, 3.14, .10), (x - .02, 3.10, .11), (x + .015, 3.07, .11), (x, 3.03, .11)], .006, OLD * 1.3, 4)
            with p.moved((x, 2.95, .11), (90, 0, 0)): p.turn([(0, -.075, 1.3), (.030, -.062, 1.45), (.044, -.035, 1.2), (.050, .000, 1.0), (.066, .022, 1.55)], BRASS * 1.1, 9)
            quad(p, x - .008, x + .008, 2.90, 2.93, .152, INK, False)
            quad(p, x - .045, x + .045, 2.775, 2.855, .052, CREAM * 1.2, False)
            p.mat = 'walnut'; digits(p, str(k + 1), x, 2.815, .054, .052, INK)
        # pegs: the porter's coat and cap
        p.box((1.00, .09, .035), (1.14, 1.93, .018), WOOD, 'D')
        p.mat = 'brass'
        for x in (.82, 1.14, 1.46):
            p.pipe([(x, 1.93, .03), (x, 1.90, .10), (x, 1.93, .135), (x, 1.97, .14)], .012, BRASS, 5)
        p.mat = 'walnut'
    # the coat hangs from the middle peg
    n = 12; rows = []; coat = rgb('#5a1a22')
    for z, a, b, fold in ((1.90, .03, .025, 0), (1.84, .13, .055, 0), (1.76, .235, .075, 0), (1.45, .205, .085, .10), (1.10, .215, .095, .16), (.78, .265, .11, .24)):
        rows.append(p.add([(1.14 + a * math.cos(q) * (1 - fold * (i % 2) * .5), -.125 - b * math.sin(q) * (1 - fold * (i % 2)), z) for i, q in ((i, i / n * math.tau) for i in range(n))], [coat * (1.3 if i % 2 else .8) for i in range(n)]))
    for a_, b_ in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a_ + i, a_ + j, b_ + j, b_ + i))
    with p.wall():
        for k in range(4):   # on the cloth, which stands further out toward the hem
            for x in (1.10, 1.19): knob(p, x, 1.56 - k * .17, .197 + .004 * k, .016)
        p.mat = 'walnut'
        for s in (-1, 1):   # collar and sleeves
            p.face([(1.14 + s * .02, 1.76, .203), (1.14 + s * .10, 1.82, .180), (1.14 + s * .03, 1.56, .206)][::s], GILT * .7, False)
            p.pipe([(1.14 + s * .19, 1.73, .10), (1.14 + s * .245, 1.45, .12), (1.14 + s * .255, 1.12, .13)], lambda t: .065 - .018 * t, coat * 1.1, 8)
            p.pipe([(1.14 + s * .255, 1.165, .13), (1.14 + s * .256, 1.10, .13)], .052, GILT * .75, 8)
    with p.moved((.82, -.15, 1.97), (-6, 0, 12)):     # the cap
        p.turn([(.118, 0, .7), (.120, .045, 1.0), (.142, .10, 1.4), (.130, .115, 1.0), (0, .125, 1.15)], coat * 1.2, 16)
        p.mat = 'brass'; p.turn([(.1215, .006, 1.0), (.1235, .030, 1.5), (.1215, .048, 1.1)], GILT, 16)
        with p.wall((0, -.122, .045)): hole(p, 0, 0, .004, .06, BRASS * 1.4)
        p.mat = 'walnut'
        p.face([(-.095, -.085, .012), (-.075, -.165, -.004), (0, -.19, -.010), (.075, -.165, -.004), (.095, -.085, .012)][::-1], BLACK * 2, False)
        p.face([(-.095, -.085, .012), (-.075, -.165, -.004), (0, -.19, -.010), (.075, -.165, -.004), (.095, -.085, .012)], BLACK * 1.4, False)
    p.mats = ['walnut'] * len(p.mats)   # behind the counter: one draw is enough
    return done(p, .25, .34, [((0, -1.0, 2.0), WARM, .35, 2.2)], grime=.3, tiny=.004)


def counter_path():
    out = [(-1.8, .40)]
    for k in range(7):
        a = PI + PI / 2 * k / 6; out.append((-1.45 + .35 * math.cos(a), -.05 + .35 * math.sin(a)))
    for k in range(7):
        a = 1.5 * PI + PI / 2 * k / 6; out.append((1.45 + .35 * math.cos(a), -.05 + .35 * math.sin(a)))
    return out + [(1.8, .40)]


def offset(path, out):
    pts, res = [Vector(q) for q in path], []
    for i, q in enumerate(pts):
        a = (q - pts[i - 1]).normalized() if i else (pts[1] - q).normalized(); b = (pts[i + 1] - q).normalized() if i < len(pts) - 1 else a
        res.append(q + Vector((a.y + b.y, -a.x - b.x)) / max(.3, 1 + a.dot(b)) * out)
    return res


TOP = 1.07


def counter():
    """The porter's counter, 3.6 m, rounded at its ends; bell, ledger, lamp, telephone, his stool behind. Origin in its middle."""
    p = Piece('counter'); path = counter_path(); r = random.Random(4)
    p.sweep(path, [(.035, 0, .5), (.035, .10, .8), (0, .13, 1.5), (-.02, .145, .9), (-.02, .90, .9), (.022, .945, 1.3), (.055, .995, 1.2), (.055, TOP - .012, 1.55), (.040, TOP, 1.7), (-.055, TOP, 1.5)], WOOD, False)
    a, b, c = offset(path, -.055), offset(path, -.14), offset(path, -.15)
    for k in range(len(path) - 1): p.face([(a[k].x, a[k].y, TOP), (a[k + 1].x, a[k + 1].y, TOP), (b[k + 1].x, b[k + 1].y, TOP), (b[k].x, b[k].y, TOP)], WOOD * 1.25, False)
    p.face([(q.x, q.y, TOP - .002) for q in b], BAIZE * 1.35, False)
    p.face([(1.8, .40, 0), (-1.8, .40, 0), (-1.8, .40, TOP), (1.8, .40, TOP)], DARK * .9)
    p.mat = 'brass'
    p.sweep(path, [(.056, .997), (.066, 1.008, 1.3), (.066, 1.032, 1.6), (.056, 1.040, 1.2)], BRASS, False)
    rail = [(q.x, q.y, .20) for q in offset(path, .12)]
    p.pipe(rail, .021, BRASS, 6)
    for k in (1, 6, 9, 14): p.pipe([(rail[k][0], rail[k][1], .20), (offset(path, -.02)[k].x, offset(path, -.02)[k].y, .24)], .014, BRASS * .8, 4)
    p.mat = 'walnut'
    with p.wall((0, -.40 + .012, 0)):
        for k, x in enumerate((-1.08, -.54, 0, .54, 1.08)):
            p.sweep(rect(.45, .62, x, .52), [(0, 0), (-.012, .030, 1.55), (-.045, .006, .6), (-.085, .006, .7), (-.11, .024, 1.3)], WOOD, cap=1.12)
            if k == 2:
                p.mat = 'brass'; keyhole(p, x, .52, .95, False)
            else:
                p.mat = 'brass'
                with p.moved((x, .52, .032), (0, 0, 45 if k < 2 else -45)): key3d(p, .34, BRASS * .9, .014, 4, 8)
            p.mat = 'walnut'
    # ---- on top
    p.mat = 'walnut'
    with p.moved((-.35, -.10, TOP)):                      # the bell
        p.turn([(.075, 0, .7), (.078, .018, 1.3), (.058, .025, 1.2)], DARK * 1.4, 16); p.mat = 'brass'
        p.turn([(.068, .030, 1.55), (.064, .048, .95), (.046, .075, 1.3), (.014, .088, 1.5), (.008, .092), (.008, .108), (.016, .112, 1.4), (.012, .124, 1.5), (0, .126, 1.4)], BRASS * 1.15, 16); p.mat = 'walnut'
    with p.moved((-1.10, -.02, TOP), (0, 0, -7)):          # the ledger, open
        p.box((.62, .42, .024), (0, 0, .012), WINE, 'D')
        for s in (-1, 1):
            p.face(mir([(0, -.19, .034), (.14, -.19, .050), (.29, -.19, .032), (.29, .19, .032), (.14, .19, .050), (0, .19, .034)], s), [PAPER * .6, PAPER * 1.25, PAPER, PAPER, PAPER * 1.25, PAPER * .6] if s > 0 else [PAPER, PAPER * 1.25, PAPER * .6, PAPER * .6, PAPER * 1.25, PAPER], False)
            for j in range(6): quad(p, *sorted((s * .045, s * .24)), -.14 + .05 * j, -.132 + .05 * j, .0525, INK * 2, False)
        p.pipe([(.05, -.12, .075), (.24, .09, .066)], .0065, INK * 2, 4)
    with p.moved((.90, .06, TOP)):                        # the banker's lamp
        p.mat = 'brass'
        p.turn([(.115, 0, .8), (.11, .022, 1.4), (.04, .035, 1.0), (.018, .06, 1.2)], BRASS, 16)
        p.pipe([(0, 0, .05), (0, .02, .22), (0, .0, .34), (0, -.04, .37)], .014, BRASS, 6)
        p.mat = 'walnut'; n = 8; green = rgb('#1f6a48')
        rows = [p.add([(x, -.04 - .10 * math.cos(PI * k / n), .34 + .09 * math.sin(PI * k / n)) for x in (-.21, .21)], [green * (.8 + .5 * math.sin(PI * k / n))] * 2) for k in range(n + 1)]
        for a_, b_ in zip(rows, rows[1:]): p.tie((a_, a_ + 1, b_ + 1, b_))
        for s, x in ((-1, -.21), (1, .21)):
            q = [(x, -.04 - .10 * math.cos(PI * k / n), .34 + .09 * math.sin(PI * k / n)) for k in range(n + 1)]
            p.face(q if s < 0 else q[::-1], green * .9, False)
        p.mat = 'glow-lamp'; p.face([(-.20, -.135, .342), (-.20, .055, .342), (.20, .055, .342), (.20, -.135, .342)], PAPER, False)
        p.mat = 'walnut'
    with p.moved((-1.50, .14, TOP)):                      # candlestick telephone
        p.mat = 'brass'; p.turn([(.085, 0, .8), (.08, .025, 1.35), (.03, .045, 1.0), (.016, .08, 1.3), (.016, .26, 1.0), (.028, .28, 1.45), (.016, .30, 1.0)], BRASS * .9, 16)
        p.mat = 'walnut'
        with p.moved((0, -.01, .33), (72, 0, 0)): p.turn([(.022, -.03, .8), (.028, .02, 1.3), (.050, .055, 1.5), (.040, .06, .6), (0, .045, .4)], INK * 3, 12)
        p.pipe([(.02, 0, .25), (.075, 0, .24), (.09, 0, .22)], .008, INK * 3, 4)
        p.pipe([(.095, 0, .235), (.095, 0, .14)], .018, INK * 3, 8)
        with p.moved((.095, 0, .115)): p.turn([(0, -.01, .6), (.034, -.005, 1.2), (.02, .03, 1.0)], INK * 4, 10)
    with p.moved((.28, -.04, TOP), (0, 0, 9)):             # a tray of tags waiting to be hung up
        p.sweep(rect(.34, .24), [(0, 0), (0, .032, 1.4), (-.016, .034, 1.6), (-.024, .008, .6)], MAHOG * 1.3, cap=1.0)
        p.mat = 'brass'
        for k in range(5):
            with p.moved((r.uniform(-.09, .09), r.uniform(-.06, .06), .012 + .004 * k), (0, 0, r.uniform(0, 180))):
                p.face([(.042 * math.cos(math.tau * j / 8), .030 * math.sin(math.tau * j / 8), 0) for j in range(8)], BRASS * r.uniform(.8, 1.3), False)
        p.mat = 'walnut'
    with p.moved((1.45, -.08, TOP)):                      # a cup of night coffee
        p.turn([(.040, 0, .7), (.052, .02, 1.2), (.055, .10, 1.0), (.058, .108, 1.5), (.048, .107, 1.2), (.046, .09, .8), (0, .09, .5)], CREAM * 1.35, 14)
        p.pipe([(.052, 0, .085), (.088, 0, .075), (.085, 0, .04), (.050, 0, .032)], .009, CREAM * 1.25, 5)
    # ---- his stool, behind
    with p.moved((-.30, .76, 0)):
        for k in range(4):
            a = PI / 4 + k * PI / 2; c, s = math.cos(a), math.sin(a)
            p.pipe([(.17 * c, .17 * s, 0), (.12 * c, .12 * s, .62)], lambda t: .026 - .004 * t, WOOD, 6)
        p.pipe([(.14 * math.cos(PI / 4 + k * PI / 2), .14 * math.sin(PI / 4 + k * PI / 2), .28) for k in range(5)], .012, BRASS, 5)
        p.turn([(.16, .60, .7), (.19, .63, 1.2), (.19, .66, 1.0), (.16, .70, 1.3), (0, .71, 1.1)], rgb('#3a2016') * 1.6, 18)
    return done(p, .3, .34, [((.90, -.06, 1.34), np.array([1.5, 1.0, .5]), .85, 1.3), ((0, -1.2, 2.2), WARM, .30, 2.6)], grime=.25, tiny=.0035)


# ---------------------------------------------------------------- things that stand about
def palm():
    """A palm in a brass tub."""
    p = Piece('palm'); r = random.Random(31)
    p.turn([(.17, 0, .7), (.20, .03, 1.3), (.17, .07, .8), (.27, .50, 1.1), (.30, .53, 1.5), (.27, .55, 1.0), (.25, .50, .5)], BRASS * .85, 16)
    p.turn([(.26, .50, .8), (0, .52, 1.0)], rgb('#24170f'), 12)
    p.pipe([(0, 0, .5), (.02, .01, .9), (-.01, .0, 1.25)], lambda t: .055 - .02 * t, rgb('#5a3f22'), 7)
    for k in range(15):
        a = k * 2.39996 + r.uniform(-.2, .2); c, s = math.cos(a), math.sin(a); long = r.uniform(.55, .88); up = r.uniform(.25, .90); green = LEAF * r.uniform(.8, 1.65)
        spine = [Vector((c * long * t, s * long * t, 1.20 + up * math.sin(PI * .72 * t) - .12 * t * t)) for t in (0, .2, .45, .7, 1.0)]
        side = Vector((-s, c, 0))
        rows = []
        for i, q in enumerate(spine):
            w = (.015, .11, .12, .08, .004)[i]
            rows.append([q - side * w + Vector((0, 0, -w * .35)), q, q + side * w + Vector((0, 0, -w * .35))])
        for a_, b_ in zip(rows, rows[1:]):
            for m, t in ((0, .82), (1, 1.15)):
                q = [a_[m], a_[m + 1], b_[m + 1], b_[m]]
                p.face(q, green * t); p.face(q[::-1], green * t * .7)
    return done(p, .3, .34, grime=.2, tiny=.004)


def trolley():
    """A luggage cart with its brass arches, and the cases nobody came to collect."""
    p = Piece('trolley'); r = random.Random(8); p.mat = 'walnut'
    p.box((1.02, .56, .07), (0, 0, .20), DARK * 1.4, ''); p.box((.96, .50, .012), (0, 0, .241), WINE * .9, 'D')
    p.mat = 'brass'
    for s in (-1, 1):
        p.pipe([(s * .48, -.25, .23), (s * .48, -.25, 1.42), (s * .48, -.18, 1.66), (s * .48, 0, 1.75), (s * .48, .18, 1.66), (s * .48, .25, 1.42), (s * .48, .25, .23)], .021, BRASS, 7)
    p.pipe([(-.48, 0, 1.75), (.48, 0, 1.75)], .018, BRASS, 6)
    with p.moved((0, 0, 1.75)): p.turn([(.03, .0, 1.3), (.055, .035, 1.0), (0, .085, 1.5)], BRASS, 10)
    for x in (-.40, .40):
        for y in (-.22, .22):
            p.pipe([(x, y, .17), (x, y, .085)], .014, BRASS * .7, 5)
            with p.moved((x, y - .022, .075), (-90, 0, 0)): p.turn([(0, 0), (.075, 0, 1.2), (.075, .044), (0, .044)], INK * 3, 14)
    p.mat = 'walnut'
    z = .247
    for w, d, h, tone, turn in ((.78, .42, .24, rgb('#5a3420'), 2), (.62, .38, .19, rgb('#2e4048'), -5), (.44, .30, .15, rgb('#6e2a24'), 7)):
        with p.moved((r.uniform(-.04, .04), 0, z), (0, 0, turn)):
            p.sweep(rect(w, d), [(-.014, 0, .6), (0, .018, 1.0), (0, h - .022, 1.0), (-.02, h, 1.4)], tone * 1.2, cap=1.2)
            for x in (-w * .28, w * .28): p.sweep([(x - .018, -d / 2 - .001), (x + .018, -d / 2 - .001)], [(.004, .01, .8), (.004, h - .012, 1.0), (-.014, h + .004, 1.35)], EDGE * .8, False)
            p.mat = 'brass'; p.pipe([(-.06, -d / 2, h * .55), (-.045, -d / 2 - .032, h * .55), (.045, -d / 2 - .032, h * .55), (.06, -d / 2, h * .55)], .010, BRASS, 4); p.mat = 'walnut'
        z += h + .003
    p.mats = ['walnut'] * len(p.mats)
    return done(p, .3, .34, [((0, y, 2.3), WARM, .55, 3.4) for y in (-1.3, 1.3)], grime=.3, tiny=.004)


def umbrellas():
    """A stand of umbrellas that have been forgotten since the rain began."""
    p = Piece('umbrellas'); r = random.Random(12)
    ring = lambda rr, z, n=14: [(rr * math.cos(math.tau * k / n), rr * math.sin(math.tau * k / n), z) for k in range(n + 1)]
    p.turn([(.24, 0, .7), (.24, .035, 1.3), (.19, .06, .9), (0, .06, .5)], BRASS * .8, 14)
    p.pipe(ring(.21, .66), .022, BRASS, 5); p.pipe(ring(.20, .30), .014, BRASS * .8, 4)
    for k in range(6):
        a = math.tau * k / 6; p.pipe([(.20 * math.cos(a), .20 * math.sin(a), .05), (.21 * math.cos(a), .21 * math.sin(a), .66)], .013, BRASS * .9, 4)
    for k, (x, y) in enumerate(((-.07, -.05), (.08, -.04), (-.02, .09), (.06, .07))):
        with p.moved((x, y, .06), (r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(0, 360))):
            tone = CLOTH[(k * 3) % 8] * r.uniform(1.0, 1.6)
            p.turn([(.010, 0, 1.4), (.014, .08, .7), (.046, .50, 1.0), (.024, .68, 1.35), (.011, .70, .6)], tone, 8, flute=.14)
            p.pipe([(0, 0, .69), (0, 0, .90), (.02, 0, .945), (.058, 0, .95), (.08, 0, .90)], .012, EDGE * 1.1, 5)
    return done(p, .3, .34, [((x, y, 2.0), WARM, .5, 3.0) for x, y in ((1.2, 0), (0, 1.2))], grime=.2, tiny=.004)


def ladder():
    """The porter's ladder, hooked on the crown of the pigeonholes. Origin at the wall's face; it leans out toward -Y."""
    p = Piece('ladder'); foot, top = Vector((0, -1.08, .10)), Vector((0, -RACK - .14, 3.72))
    for x in (-.24, .24): p.pipe([foot + Vector((x, 0, 0)), top + Vector((x, 0, 0))], .033, EDGE, 6)
    for k in range(11):
        q = foot.lerp(top, (k + .7) / 11.8); p.box((.46, .12, .032), q, MAHOG * 1.3, '')
    for x in (-.24, .24):
        p.pipe([top + Vector((x, 0, -.02)), top + Vector((x, .03, .12)), top + Vector((x, .10, .10))], .016, BRASS, 5)
        with p.moved((x - .02, foot.y, .075), (0, 90, 0)): p.turn([(0, 0), (.075, 0, 1.3), (.075, .04), (0, .04)], BRASS, 10)
    return done(p, .3, .4, grime=.2)


# ---------------------------------------------------------------- the plan: x, d = distance from the entrance
def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0.0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})

    for i in range(6):
        for j in range(6): put('floor', -10 + 4 * i, L / 12 + L / 6 * j, 180 * ((i + j) % 2))
    put('ground', 0, 0)
    put('entry_wall', 0, F, 180); put('exit_wall', 0, L - F, 0)
    put('board', BX, F, 180); put('porter', -4.0, F, 180); put('counter', -4.0, 1.60, 180)
    for s, turn in ((-1, 90), (1, -90)):
        for k, d in enumerate(BAYS):
            put('rack', s * E, d, turn)
            variant = 'a' if (k + (s > 0)) % 2 == 0 else 'b'
            put('numbers_' + variant, s * E, d, turn); put('letters_' + variant, s * E, d, turn)
            put('upper_w' if k % 2 == 0 else 'upper_a', s * E, d, turn)
        for d in ROWS:
            put('sconce', s * (E - RACK - .07), d, turn, 2.92)
            put('keycolumn', s * COLX, d, 180 if s > 0 else 0)     # its bit into the room
    put('sconce', -2.55, L - F, 0, 2.75); put('sconce', 2.55, L - F, 0, 2.75)
    put('sconce', -CORNER, F, 180, 2.55); put('sconce', CORNER, F, 180, 2.55)
    for i, (x, cw) in enumerate(((-(COLX + (E - COLX) / 2), E - COLX), (-COLX / 2, COLX), (COLX / 2, COLX), (COLX + (E - COLX) / 2, E - COLX))):
        for d in BAYS: put('coffer_mid' if i in (1, 2) else 'coffer_side', x, d, 0, BEAM)
    put('keylamp', 0, BAYS[1], 0, BEAM); put('keylamp', 0, BAYS[3], 0, BEAM)
    put('keylamp', 0, BAYS[2], 0, BEAM, {'node': 'sway', 'axis': 'y', 'speed': .31, 'swing': .22})   # only the middle one turns: what moves costs draws and shadows
    put('palm', -2.75, L - .80); put('palm', 2.75, L - .80, 160)
    put('trolley', 10.45, 1.12, 180 - 8); put('umbrellas', -10.55, .95)
    put('ladder', E, 8.0, -90); put('ladder', -E, 18.4, 90)

    # What nobody walks through. The game adds the wardrobes and dressers itself.
    side = E - RACK - .09; T = F + .06
    block(-12, -side, 0, L); block(side, 12, 0, L)
    block(-side, -5.95, 0, T); block(-5.95, -2.05, 0, 2.06); block(-2.05, -1.5, 0, T)
    block(1.5, BX - BHW - .06, 0, T); block(BX - BHW - .06, BX + BHW + .08, 0, .56); block(BX + BHW + .08, side, 0, T)
    block(-side, -1.5, L - T, L); block(1.5, side, L - T, L)
    for s in (-1, 1):
        for d in ROWS: a, b = sorted((s * (COLX - 1.15), s * (COLX + .49))); block(a, b, d - .49, d + .49)
        a, b = sorted((s * 4.45, s * 6.65)); block(a, b, L - .48, L - T)          # under the window sills
        block(s * 2.75 - .31, s * 2.75 + .31, L - 1.11, L - .49)
    block(9.88, 11.02, .66, 1.56); block(-10.80, -10.30, .68, 1.22)
    block(side - .66, side, 7.68, 8.32); block(-side, -side + .66, 18.08, 18.72)

    wardrobes = [{'x': -9.0, 'z': -round(L - 1.05, 3), 'rotY': 0.0}, {'x': 9.0, 'z': -round(L - 1.05, 3), 'rotY': 0.0}]   # against the far wall
    dressers = [{'x': -8.55, 'z': -.95, 'rotY': 3.14159}, {'x': 8.40, 'z': -.95, 'rotY': 3.14159}]                       # in the corners of the near one
    lights = [{'x': round(x, 2), 'y': y, 'z': round(-d, 2), 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (BX, F + .42, V1 + .38, '#ffc476', 1.05, 8), (-4.90, 1.62, 1.52, '#ffb862', .80, 6),
        (0, BAYS[1], 4.95, '#ffbe70', 1.55, 16), (0, BAYS[2], 4.95, '#ffbe70', 1.45, 16), (0, BAYS[3], 4.95, '#ffbe70', 1.55, 16),
        (-(E - RACK - .30), ROWS[2], 3.05, '#ffae58', .90, 10), (E - RACK - .30, ROWS[1], 3.05, '#ffae58', .90, 10),
        (0, L - F - .36, 5.34, '#ffb45c', 1.15, 11))]
    hooks = [{'x': round(BX - u, 3), 'y': round(hv - DROP, 3), 'z': round(-(F + .127), 3)} for hv in HOOKV for u in COLS]   # see DROP
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid,
              'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -round((BAYS[1] + BAYS[2]) / 2, 2)}, 'lights': lights,
              'board': {'x': BX, 'y': round((V0 + V1) / 2, 3), 'z': round(-(F + .03), 3), 'rotY': 3.14159},
              'hooks': hooks, 'arrive': {'x': ARRIVE[0], 'z': -ARRIVE[1]}, 'halt': {'x': HALT[0], 'z': -HALT[1]}}
    return layout


# ---------------------------------------------------------------- checks
def over(a, b, slack=0.0): return min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > slack and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > slack
def spin(s): return Matrix.Translation((s['x'], -s['z'], s.get('y', 0))) @ Matrix.Rotation(s['rotY'], 4, 'Z')


def all_boxes(layout): return layout['colliders'] + [lib.box_of(s, 1.02, .72) for s in layout['wardrobes']] + [lib.box_of(s, 1.16, .6) for s in layout['dressers']]


def check_plan(layout):
    boxes = all_boxes(layout); room = lib.grid(boxes); seen = lib.flood(room >= .4, lib.cell(0, -ARRIVE[1])); wide = lib.flood(room >= .99, lib.cell(0, -ARRIVE[1]))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.4, s['z'] + math.cos(s['rotY']) * 1.4) for s in layout['wardrobes'] + layout['dressers']]
    report = {'exit reached': reached(0, -L + 1.6), 'exit on a way 2.2 m wide': bool(wide[lib.cell(0, -L + 2)]), 'fronts reached': [reached(*f) for f in fronts],
              'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    lane = min(min((b['minX'] for b in boxes if b['minX'] > 0 and b['minZ'] < -d < b['maxZ']), default=12) - max((b['maxX'] for b in boxes if b['maxX'] < 0 and b['minZ'] < -d < b['maxZ']), default=-12) for d in np.arange(.6, L - .6, .1))
    report['narrowest straight way (m)'] = round(float(lane), 2)
    near = lambda x, z: min(math.hypot(max(b['minX'] - x, 0, x - b['maxX']), max(b['minZ'] - z, 0, z - b['maxZ'])) for b in boxes)
    report['nearest collider to arrive, to halt (m)'] = [round(near(ARRIVE[0], -ARRIVE[1]), 2), round(near(HALT[0], -HALT[1]), 2)]
    report['nothing in the entrance'] = not any(c['maxX'] > -1.1 and c['minX'] < 1.1 and c['maxZ'] > -3 for c in layout['colliders'])
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]; report['colliders'] = len(layout['colliders']); report['overlapping'] = len(clash)
    print('CHECK plan', json.dumps(report))
    for c in clash[:8]: print('CLASH', c)
    must(report['exit reached'] and report['exit on a way 2.2 m wide'] and all(report['fronts reached']), 'something cannot be reached')
    must(report['nothing in the entrance'] and not clash and min(report['nearest collider to arrive, to halt (m)']) > 1.1, 'colliders')
    must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4 and len(layout['hooks']) == 40, 'counts')


def gather(layout, by_name, child):
    """All triangles of the room as it will stand, in Blender's frame, and whose they are."""
    pts, tris, owner, count, items = [], [], [], 0, []
    for s in layout['placements'] + layout['moving']:
        items.append((s['piece'], by_name[s['piece']].data, spin(s)))
        if s['piece'] in child: part, at = child[s['piece']]; items.append((s['piece'] + '/part', part.data, spin(s) @ Matrix.Translation(at)))   # also of the copies that stand still
    cache = {}
    for name, mesh, m in items:
        if mesh.name not in cache:
            co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); mesh.calc_loop_triangles()
            t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); cache[mesh.name] = (co.reshape(-1, 3), t.reshape(-1, 3))
        co, t = cache[mesh.name]; m = np.array(m)
        pts.append(co @ m[:3, :3].T + m[:3, 3]); tris.append(t + count); owner += [name] * len(t); count += len(co)
    return np.concatenate(pts), np.concatenate(tris), np.array(owner)


def check_world(layout, by_name, child):
    pts, tris, owner = gather(layout, by_name, child); corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    bad = (lo[:, 0] < -W / 2 - .001) | (hi[:, 0] > W / 2 + .001) | (lo[:, 1] < -.001) | (hi[:, 1] > L + .001) | (lo[:, 2] < -.002) | (hi[:, 2] > H + .001)
    print('CHECK outside the room:', sorted(set(owner[bad].tolist())) or 'none'); must(not bad.any(), 'out of bounds')

    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance 3.6 x 4 m': within(-1.79, 1.79, F + .01, 4, .035, 3.2), 'entrance casing': within(-1.57, 1.57, F + .01, .75, .035, 4.1), 'entrance opening': within(-1.19, 1.19, -1, F - .01, .035, 3.49),
             'exit zone': within(-1.79, 1.79, L - 4, L - .48, .035, 4.1), 'exit casing': within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1), 'exit opening': within(-1.19, 1.19, L - F + .01, L + 1, .035, 3.49),
             'the clear middle (4 m wide, up to 4.1)': within(-2.0, 2.0, .8, L - 1.2, .035, 4.1), 'the ring in the doorway': within(-1.15, 1.15, F + .02, .9, .035, 2.3),
             'where the keys hang': sorted(set(sum((within(h['x'] - .10, h['x'] + .10, -h['z'] - .015, -h['z'] + .05, h['y'] - .45, h['y'] - .06) for h in layout['hooks']), [])))}   # shank and bit, down to .42 of a key half as big again
    for i, s in enumerate(layout['wardrobes']): q = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 3.45)
    for i, s in enumerate(layout['dressers']): q = lib.box_of(s, 1.1, .525); zones[f'dresser {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')

    boxes = layout['colliders']; mids = corner.mean(1); low = (lo[:, 2] < 1.9) & (hi[:, 2] > .06) & (mids[:, 1] > F + .02) & (mids[:, 1] < L - F - .02); free = np.ones(len(mids), bool)   # not the walls' own face
    for b in boxes: free &= ~((mids[:, 0] > b['minX'] - .08) & (mids[:, 0] < b['maxX'] + .08) & (-mids[:, 1] > b['minZ'] - .08) & (-mids[:, 1] < b['maxZ'] + .08))
    walk = sorted(set(owner[low & free].tolist())); print('CHECK things a player could walk through:', walk or 'none'); must(not [n for n in walk if n != 'palm'], 'walk-through')   # palm fronds give way

    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist())
    n, golden, leaks, total = 3000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, 1.2), (0, ARRIVE[1]), (0, 13), (0, 20), (0, 24.6), (-9.5, 2.5), (9.5, 2.5), (-9, 13), (9, 13), (-9, 23), (9, 23), (-3, 9), (4, 17), (-4, 3), (4.5, 1.2)):
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):   # a face seen from behind is not drawn: go on through it
                hit, normal, index, _d = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0
                    if not (abs(x + d.x * q) <= 1.22 and 1.7 + d.z * q <= 3.52): leaks.append([round(v, 2) for v in (x, y, *d)])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:6]); must(not leaks, f'{len(leaks)} holes')

    eye = Vector((ARRIVE[0], ARRIVE[1], 1.72)); hidden = []
    for k, h in enumerate(layout['hooks']):
        goal = Vector((h['x'], -h['z'], h['y'] + DROP + CROOK - .018)); d = goal - eye   # the floor of the J itself
        hit, normal, index, dist = tree.ray_cast(eye, d.normalized(), d.length + .2)
        if hit is not None and dist < d.length - .09: hidden.append((k + 1, str(owner[index])))
    print('CHECK hooks seen from where the player is set down:', 40 - len(hidden), 'of 40', hidden[:6]); must(not hidden, 'hooks hidden')
    off = lambda x: round(math.degrees(math.atan2(x - ARRIVE[0], ARRIVE[1] - F - .17)), 1)
    print('CHECK the board seen from arrive, facing the door:', off(BX - BHW), 'to', off(BX + BHW), 'degrees off the middle (hooks to', off(BX + max(COLS)), '); a 16:10 screen shows 49.3, a 16:9 one 52.2')


# ---------------------------------------------------------------- the file
def pack(path):
    """Stores each corner once, colours in one byte a channel and normals in one byte each (KHR_mesh_quantization, which
    three.js r128 reads, as in dawn_room.py): under half the size, and nothing to see."""
    raw = open(path, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    kinds = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; widths = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read(i):
        a = doc['accessors'][i]; view = doc['bufferViews'][a['bufferView']]; n = widths[a['type']]
        assert view.get('byteStride', n * np.dtype(kinds[a['componentType']]).itemsize) == n * np.dtype(kinds[a['componentType']]).itemsize
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * n, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    heaps = {'POSITION': bytearray(), 'NORMAL': bytearray(), 'COLOR_0': bytearray(), 'indices': bytearray()}
    order_of = list(heaps); accessors = []

    def store(values, heap, **extra):
        h = heaps[heap]; h.extend(b'\0' * (-len(h) % 4))
        accessors.append({'bufferView': order_of.index(heap), 'byteOffset': len(h), 'count': len(values), **extra}); h.extend(values.tobytes()); return len(accessors) - 1
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            pos = read(prim['attributes']['POSITION']).astype('<f4'); nor = np.round(np.clip(read(prim['attributes']['NORMAL']), -1, 1) * 127).astype('i1')
            col = read(prim['attributes']['COLOR_0']); top = {np.dtype('<u2'): 65535, np.dtype('u1'): 255}.get(col.dtype, 1)
            col = np.round(np.clip(col / top, 0, 1) * 255).astype('u1')
            if col.shape[1] == 3: col = np.concatenate([col, np.full((len(col), 1), 255, 'u1')], 1)
            index = read(prim['indices']).ravel().astype(np.int64)
            key = np.concatenate([np.round(pos * 4000).astype(np.int64), nor.astype(np.int64), col.astype(np.int64)], 1)
            _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
            tri = np.asarray(back).ravel()[index].reshape(-1, 3)
            tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
            used, tri = np.unique(tri.ravel(), return_inverse=True); first = first[used]
            assert len(first) < 65535
            pos, nor, col = pos[first], nor[first], col[first]
            four = np.zeros((len(nor), 4), 'i1'); four[:, :3] = nor
            prim['attributes'] = {'POSITION': store(pos, 'POSITION', componentType=5126, type='VEC3', min=[float(v) for v in pos.min(0)], max=[float(v) for v in pos.max(0)]),
                                  'NORMAL': store(four, 'NORMAL', componentType=5120, type='VEC3', normalized=True),
                                  'COLOR_0': store(col.copy(), 'COLOR_0', componentType=5121, type='VEC4', normalized=True)}
            prim['indices'] = store(np.asarray(tri).ravel().astype('<u2'), 'indices', componentType=5123, type='SCALAR')
    out, views = bytearray(), []
    for name in order_of:
        out.extend(b'\0' * (-len(out) % 4))
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(heaps[name]), 'target': 34963 if name == 'indices' else 34962, **({'byteStride': 12} if name == 'POSITION' else {'byteStride': 4} if name != 'indices' else {})})
        out.extend(heaps[name])
    out.extend(b'\0' * (-len(out) % 4))
    doc['accessors'], doc['bufferViews'], doc['buffers'] = accessors, views, [{'byteLength': len(out)}]
    for key in ('extensionsUsed', 'extensionsRequired'): doc[key] = sorted(set(doc.get(key, [])) | {'KHR_mesh_quantization'})
    text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(out)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))


def check_file(path, layout):
    raw = open(path, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}; need = {s['piece'] for s in layout['placements'] + layout['moving']}
    bent = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix'))] + [nodes[i]['name'] for i in head['scenes'][0]['nodes'] if 'translation' in nodes[i]]
    kids = {n['name']: [nodes[c]['name'] for c in n['children']] for n in nodes if n.get('children')}
    print('CHECK file: pieces missing', need - top or 'none', '| not used', top - need or 'none', '| turned or moved', bent or 'none', '| children', kids, '| images, animations:', len(head.get('images', [])), len(head.get('animations', [])),
          '| corners', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']), '| materials', [m['name'] for m in head['materials']])
    must(need == top and not bent and all(s['node'] in kids.get(s['piece'], []) for s in layout['moving']) and not head.get('images') and b'Users' not in raw, 'file nodes')


def materials():
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .58), 'brass': material('brass', white, .32, .45), 'marble': material('marble', white, .28), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'),
                'glow-night': material('glow-night', '#152335', .3, emit='#1b2f47'), 'glow-moon': material('glow-moon', '#2c4a7c', .3, emit='#294674')}


def main():
    start(49); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD, lib.HOLLOW = WOOD, DARK, EDGE, BRASS, rgb('#24140e')
    layout = plan(); check_plan(layout)
    if os.environ.get('PLAN_ONLY'):
        print('RESULT plan only', BAD or 'ok'); return
    materials()
    lamp = keylamp()
    pieces = [floor(), ground(), entry_wall(), exit_wall(), board(), rack(), numbers('numbers_a', 1), numbers('numbers_b', 41), letters('letters_a', 3), letters('letters_b', 8),
              upper('upper_a', False), upper('upper_w', True), keycolumn(), coffer('coffer_mid', COLX), coffer('coffer_side', E - COLX), lamp[0], sconce(), porter(), counter(), palm(), trolley(), umbrellas(), ladder()]
    child = {'keylamp': (lamp[1], (0, 0, 0))}
    e = bpy.data.objects.new('sway', None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = lamp[0], (0, 0, 0); lamp[1].parent = e
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if os.environ.get('TRIM', '1') == '1':   # what nobody can see from anywhere to stand, as the Lobby is trimmed (kitchen_room.py)
        # (the far wall stays whole: it stands once, and the undersides of its window sills are only seen crouching, lower than the trimming looks)
        lp.ki.drop_unseen(layout, by_name, all_boxes(layout), ('ground', 'keylamp', 'exit_wall'))
    draft = os.environ.get('DRAFT') or os.path.join(tempfile.gettempdir(), 'key-office-draft')
    os.makedirs(draft, exist_ok=True); out = os.path.join(draft, 'keyoffice.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    plain = os.path.getsize(out); pack(out)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child[o.name][0]] if o.name in child else [])
        t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        # as the game draws it: the standing copies of a piece in one go for each material, every moving one by itself
        total += t * n; calls += len(mats) * (any(s['piece'] == o.name for s in layout['placements']) + sum(s['piece'] == o.name for s in layout['moving']))
        print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {sum(len(q.data.vertices) for q in parts)} corners')
    kb = os.path.getsize(out) / 1024
    print(f'TOTAL {total} triangles, {calls} draw calls, {kb:.0f} KB (before packing {plain / 1024:.0f} KB), {len(pieces)} pieces, {len(used)} placements')
    must(total <= 110000, f'{total} triangles'); must(calls <= 44, f'{calls} draw calls'); must(kb < 1000, f'{kb:.0f} KB')
    check_file(out, layout); check_world(layout, by_name, child)
    with open(os.path.join(draft, 'keyoffice-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD or os.environ.get('ANYWAY'):
        os.makedirs(ROOMS, exist_ok=True)
        for name in ('keyoffice.glb', 'keyoffice-layout.json'): shutil.copyfile(os.path.join(draft, name), os.path.join(ROOMS, name))


if __name__ == '__main__':
    main()
