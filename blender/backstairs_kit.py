"""Four things for the servants' passages of the Back Stairs: `flight`, `boot_rack`, `livery_rack` and `ironing`.

    blender --background --factory-startup --threads 2 --python blender/backstairs_kit.py

Writes src/assets/rooms/backstairs.glb after checking it. Pictures: backstairs_kit_preview.py. Original designs.

Conventions and tones of service_kit.py: GAME axes, x right, y up, z out of the wall, back at z = 0, standing on the floor. The
boxes in BOXES are also what the game collides with, so nothing may leave them. The uniforms on `livery_rack` are those of the
creature The Livery: black tailcoats, white aprons, a cook's cream jacket, a page's wine-red coat with brass buttons, and in every
collar a plain dome-shaped call bell on a coiled spring.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from winding_clock import *
import service_kit as service
from service_kit import GREEN, DEEP, PAINT, OAK, PINE, HIDE, SHEET, ZINC, STEEL, RUST, UP, disc, number, streak

GLB = os.path.join(ROOMS, 'backstairs.glb')
COAT, PAGE_RED, COOK, APRON, SHIRT, LEATHER = rgb('#1c1c22'), rgb('#6a1521'), rgb('#c6b083'), rgb('#c6bfad'), rgb('#c2baa5'), rgb('#33231a')
BOXES = {'flight': ((-1.5, 1.5), (0, 4.4), (0, 1.30)), 'boot_rack': ((-1.0, 1.0), (0, 1.3), (0, .50)), 'livery_rack': ((-1.2, 1.2), (0, 2.1), (0, .45)), 'ironing': ((-.9, .9), (0, 1.0), (0, .70))}


# ---------------------------------------------------------------- helpers
def deck(p, x0, x1, z0, z1, y, tone): p.face([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], tone)
def under(p, x0, x1, z0, z1, y, tone): p.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], tone)
def side(p, x, y0, y1, z0, z1, tone, right=True): q = [(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)]; p.face(q if right else q[::-1], tone)


def bar(p, a, b, w, h, tone, ends=''):
    """A square rail from a to b, w wide across and h high."""
    a, b = Vector(a), Vector(b); way = (b - a).normalized(); s = Vector((0, 1, 0)).cross(way).normalized() * w / 2; u = way.cross(s).normalized() * h / 2
    q = lambda c: [c - s - u, c + s - u, c + s + u, c - s + u]
    for i, t in enumerate((.6, 1.0, 1.45, 1.0)): j = (i + 1) % 4; p.face([q(a)[i], q(a)[j], q(b)[j], q(b)[i]], tone * t)
    if 'A' in ends: p.face(q(a)[::-1], tone * 1.1)
    if 'B' in ends: p.face(q(b), tone * 1.1)


def chain(p, a, b, sag, tone, link=.050):
    """Real links, every other one on its edge, hanging between a and b."""
    a, b = Vector(a), Vector(b); at = lambda t: a.lerp(b, t) + Vector((0, -4 * sag * t * (1 - t), 0)); n = max(3, round((b - a).length * (1 + 2.6 * (sag / (b - a).length) ** 2) / (link * .74)))
    for k in range(n):
        u, v = at(k / n), at((k + 1) / n); way = (v - u).normalized(); m = (u + v) / 2; s = way.cross(Vector((0, 0, 1))).normalized(); s = s if k % 2 else way.cross(s).normalized()
        loop = [m + way * c * link * .52 + s * d * link * .30 for c, d in ((-1, 0), (-.55, 1), (.55, 1), (1, 0), (.55, -1), (-.55, -1))]; p.pipe(loop + loop[:2], link * .095, tone * (1.0 if k % 2 else 1.25), 3)
    return at


GLYPHS = {'N': [((0, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (1, 1))], 'O': [((0, .25), (0, .75)), ((0, .75), (.3, 1)), ((.3, 1), (.7, 1)), ((.7, 1), (1, .75)), ((1, .75), (1, .25)), ((1, .25), (.7, 0)), ((.7, 0), (.3, 0)), ((.3, 0), (0, .25))],
          'T': [((0, 1), (1, 1)), ((.5, 0), (.5, 1))], 'H': [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, .52), (1, .52))], 'R': [((0, 0), (0, 1)), ((0, 1), (.7, 1)), ((.7, 1), (1, .8)), ((1, .8), (1, .66)), ((1, .66), (.7, .48)), ((.7, .48), (0, .48)), ((.45, .48), (1, 0))],
          'U': [((0, 1), (0, .25)), ((0, .25), (.3, 0)), ((.3, 0), (.7, 0)), ((.7, 0), (1, .25)), ((1, .25), (1, 1))], 'G': [((1, .78), (.7, 1)), ((.7, 1), (.3, 1)), ((.3, 1), (0, .75)), ((0, .75), (0, .25)), ((0, .25), (.3, 0)), ((.3, 0), (1, 0)), ((1, 0), (1, .46)), ((1, .46), (.55, .46))],
          'W': [((0, 1), (.22, 0)), ((.22, 0), (.5, .72)), ((.5, .72), (.78, 0)), ((.78, 0), (1, 1))], 'A': [((0, 0), (.5, 1)), ((.5, 1), (1, 0)), ((.2, .34), (.8, .34))], 'Y': [((0, 1), (.5, .48)), ((1, 1), (.5, .48)), ((.5, .48), (.5, 0))]}
def words(p, text, x, y, z, h, tone, w=.62, gap=.34, thick=.085):
    """Our own sign painter's capitals: straight strokes, centred on x, foot at y."""
    w, t = h * w, h * thick; step = w + h * gap; x -= (len(text) - 1) * step / 2 + w / 2
    for k, c in enumerate(text):
        for (a, b), (c_, d) in GLYPHS.get(c, ()):
            u, v = Vector((x + k * step + a * w, y + b * h)), Vector((x + k * step + c_ * w, y + d * h)); way = (v - u).normalized() * t; n = Vector((-way.y, way.x)); u, v = u - way * .6, v + way * .6
            p.face([(q.x, q.y, z) for q in (u - n, v - n, v + n, u + n)], tone, False)


def shell_of(p, rings, tones, inside=False):
    """Skin through rings that run counter-clockwise seen from the last one."""
    n = len(rings[0]); rows = [p.add(r, t if isinstance(t, list) else [t] * n) for r, t in zip(rings, tones)]
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i) if not inside else (a + i, b + i, b + j, a + j))


# ---------------------------------------------------------------- the servants' stair
def flight():
    """So steep that you climb it with your hands. Up under the ceiling is a door too small for anybody you have met, and behind it
    a light is on."""
    p = Kit('flight', 51); X0, X1, TOP, N = .80, -.74, 2.82, 12   # the stair climbs from X0 to X1 in N rises above the first broad step
    LOW, Z, FRONT = .22, 1.16, 1.20; go, rise = (X0 - X1) / (N - 1), (TOP - LOW) / N; tread = OAK * 1.25
    edge_ = lambda k: X0 - k * go                           # front edge of the tread of rise k (0 = the first above the broad step)
    high = lambda k: LOW + (k + 1) * rise
    line = lambda x, up: LOW + rise + (X0 - x) / go * rise + up
    # ---- the broad step at the foot, hollowed by two hundred years of feet
    foot = [(.78, 1.295), (1.40, 1.295), (1.497, 1.20), (1.497, .25), (1.42, .25), (1.42, 0), (.78, 0)]   # x, z
    for (a, b), (c, d) in zip(foot[:5], foot[1:6]):
        p.face([(a, 0, b), (c, 0, d), (c, LOW - .035, d), (a, LOW - .035, b)], [OAK * .7, OAK * .7, OAK * 1.0, OAK * 1.0]); p.face([(a, LOW - .035, b), (c, LOW - .035, d), (c, LOW, d), (a, LOW, b)], tread * 1.35)
    hollow = lambda x, z: LOW - .016 * math.exp(-((x - 1.12) / .20) ** 2 - ((z - 1.0) / .28) ** 2)
    xs, zs = (.78, .95, 1.12, 1.29, 1.42), (1.295, 1.10, .85, .55, .02)
    p.grid([[(x, hollow(x, z), z) for x in xs] for z in zs], lambda j, i: tread * (1.55 if 0 < i < 4 and j in (1, 2) else 1.05)); p.face([(1.42, LOW, 1.28), (1.497, LOW, 1.20), (1.497, LOW, .25), (1.42, LOW, .25)], tread * 1.05)
    # ---- treads, risers and one board of the partition under each step
    def board(x0, x1, y1, k, z=Z):
        f = rng.uniform(.84, 1.10); low, up = DEEP * 2.9, rgb('#a59c78')
        for a, b, t in ((0, .10, DEEP * 1.3), (.10, 1.27, low), (1.33, 9, up)):
            if y1 > a: b = min(b, y1); p.face([(x0 + .004, a, z), (x1 - .004, a, z), (x1 - .004, b, z), (x0 + .004, b, z)], [t * f * (.8 if a < 1.3 else .9)] * 2 + [t * f * 1.1] * 2)
        if y1 > 1.33: p.face([(x0, 1.27, z + .016), (x1, 1.27, z + .016), (x1, 1.33, z + .016), (x0, 1.33, z + .016)], OAK * 1.2); p.face([(x0, 1.33, z + .016), (x1, 1.33, z + .016), (x1, 1.33, z), (x0, 1.33, z)], OAK * 1.6)
    for k in range(N - 1):
        x1, x0, y = edge_(k), edge_(k + 1), high(k); wear = .85 + .3 * rng.random()
        side(p, x1, y - rise, y - .035, .02, Z, OAK * .72 * wear)
        t = tread * (.9 + .2 * rng.random()); a, b, z1 = x0, x1 + .028, FRONT + .010
        side(p, b, y - .035, y, .02, z1, t * 1.5); quad(p, a, b, y - .035, y, z1, t * 1.35); under(p, x1, b, .02, z1, y - .035, t * .4); under(p, a, b, Z, z1, y - .035, t * .4)
        p.face([(a, y, z1), (b, y, z1), (b, y, .66), (a, y, .66)], [t * 1.05, t * 1.25, t * 1.7, t * 1.3]); p.face([(a, y, .66), (b, y, .66), (b, y, .02), (a, y, .02)], [t * 1.3, t * 1.7, t * .9, t * .8])
        board(x0, x1, y - .035, k)
        p.sweep([(x0 + .012, y - rise * .72), (x1 - .012, y - .10), (x1 - .012, y - .040), (x0 + .012, y - .040)], [(0, Z), (0, Z + .014), (-.004, Z + .018, 1.4)], OAK * 1.1, cap=1)   # carved bracket under each tread end
    quad(p, -1.485, X1 + .004, 0, TOP - .06, Z - .008, BLACK * .6, False); p.face([(X1, 0, Z - .008), (X0, 0, Z - .008), (X0, LOW, Z - .008), (X1, TOP - .10, Z - .008)], BLACK, False)
    side(p, X1, high(N - 2), TOP - .05, .02, Z, OAK * .7)
    # ---- the landing and the cupboard below it
    XL = -1.497; p.block(X1 + .028 - XL, .05, FRONT + .010 - .25, (X1 + .028 + XL) / 2, TOP - .025, (FRONT + .26) / 2, tread, 'BL'); deck(p, -1.42, X1 + .028, .02, .25, TOP, tread * .7); side(p, XL, TOP - .05, TOP, .25, FRONT + .010, tread, False)
    p.block(X1 - XL, .15, .03, (X1 + XL) / 2, TOP - .125, Z + .015, OAK, 'BT')
    d0, d1, dh = -1.40, -.84, 1.72   # a cupboard door, padlocked, with a keyhole sawn in it to let the brooms breathe
    for a, b in ((XL, -1.45), (-1.45, d0), (d1, X1)): board(a, b, TOP - .20, 0)
    for a, b in ((d0, (d0 + d1) / 2), ((d0 + d1) / 2, d1)): f = rng.uniform(.9, 1.1); quad(p, a + .004, b - .004, dh + .06, TOP - .20, Z, rgb('#a59c78') * f * .92)
    for k in range(6):   # the end toward the hall is boarded like the front
        a, b = .25 + k * (Z - .25) / 6 + .004, .25 + (k + 1) * (Z - .25) / 6 - .004; f = rng.uniform(.82, 1.08)
        for y0, y1, tone in ((0, .10, DEEP * 1.3), (.10, 1.27, DEEP * 2.6), (1.33, TOP - .05, rgb('#a59c78') * .85)): side(p, XL, y0, y1, a, b, tone * f, False)
    side(p, XL + .008, 0, TOP - .05, .25, Z, BLACK * .6, False); side(p, XL - .002, 1.27, 1.33, .25, Z + .014, OAK * 1.2, False)
    p.sweep([(d1, .03), (d1, dh), (d0, dh), (d0, .03)], [(.052, Z), (.052, Z + .022), (.044, Z + .030, 1.5), (.004, Z + .030), (0, Z + .024, 1.3), (0, Z - .02, .5)], OAK * 1.1, False)
    m = 4
    for k in range(m):
        a, b = d0 + (d1 - d0) * k / m, d0 + (d1 - d0) * (k + 1) / m; t = PAINT * rng.uniform(1.05, 1.35); p.face([(a + .003, .03, Z + .004), (b - .003, .03, Z + .004), (b - .003, dh, Z + .004), (a + .003, dh, Z + .004)], [t * .7, t * .7, t * 1.15, t * 1.15])
    quad(p, d0, d1, .02, dh, Z + .001, BLACK * .6, False)
    for y in (.24, 1.46): p.sweep(rect(d1 - d0 - .03, .095, (d0 + d1) / 2, y), [(0, Z + .004), (0, Z + .020), (-.006, Z + .025, 1.4)], PAINT * .95, cap=1)
    s, kx, ky = 1.0, (d0 + d1) / 2, 1.24; p.face([(kx + a * s, ky + b * s, Z + .006) for a, b in ((-.030, -.075), (.030, -.075), (.013, .005), (.036, .038), (.022, .072), (-.022, .072), (-.036, .038), (-.013, .005))], BLACK * .5, False)
    p.block(.16, .035, .010, d1 - .02, .92, Z + .034, IRON * 1.9, 'B')
    p.mat = 'brass'; p.pipe([(d1 - .045, .915, Z + .042), (d1 - .045, .875, Z + .055), (d1 - .005, .875, Z + .055), (d1 - .005, .915, Z + .042)], .006, ZINC, 4); p.sweep(notched(.062, .062, d1 - .025, .848, .008), [(0, Z + .036), (0, Z + .058), (-.006, Z + .063, 1.5)], GOLD * .9, cap=1); p.mat = 'walnut'
    for y in (.36, 1.34): p.block(.20, .030, .010, d0 + .07, y, Z + .030, IRON * 1.7, 'B')
    # ---- the little house under the ceiling: its front stands before the pipes, which run through it
    HX0, HX1, HZ, HT = -1.42, X1 - .005, .44, 4.40; cream = rgb('#a59c78'); wide = (HX1 - HX0) / 5
    dx, dw, dy, dt = (HX0 + HX1) / 2, .42, TOP + .012, 3.98
    for k in range(5):
        a, b = HX0 + k * wide, HX0 + (k + 1) * wide; t = cream * rng.uniform(.82, 1.05)
        if k in (0, 4): p.face([(a + .003, TOP, HZ), (b - .003, TOP, HZ), (b - .003, HT, HZ), (a + .003, HT, HZ)], [t * .8, t * .8, t, t])
        else: quad(p, a + .003, b - .003, dt + .03, HT, HZ, t * .95)
    quad(p, HX0, HX1, TOP, HT, HZ - .006, BLACK, False)
    for k in range(3): a, b = .02 + k * .14, .02 + (k + 1) * .14; side(p, HX1, TOP, HT, a + .003, b - .003, cream * rng.uniform(.7, .95)); side(p, HX0, TOP, HT, a + .003, b - .003, cream * rng.uniform(.55, .7), False)
    p.sweep([(dx + dw / 2, dy), (dx + dw / 2, dt), (dx - dw / 2, dt), (dx - dw / 2, dy)], [(.058, HZ), (.058, HZ + .030), (.048, HZ + .040, 1.6), (.010, HZ + .038, 1.1), (0, HZ + .030, 1.4), (0, HZ - .01, .4)], OAK * 1.15, False)
    p.wrap([(0, dt + .058, .8), (.012, dt + .066, 1.0), (.028, dt + .090, 1.6), (-.02, dt + .100, 1.3)], dw + .116, .040, OAK * 1.2, dx, HZ, top=1)
    leaf = PAINT * 1.05; gap = .024
    quad(p, dx - dw / 2, dx + dw / 2 - .009, dy + gap, dt - .008, HZ + .006, leaf)
    for y, h in ((dy + .30, .40), (dy + .82, .46)): p.sweep(rect(dw - .12, h, dx, y), [(0, HZ + .006), (-.006, HZ + .016, 1.6), (-.020, HZ + .004, .5), (-.034, HZ + .003, .6), (-.060, HZ + .013, 1.4)], leaf, cap=1.15)
    p.mat = 'glow-lamp'; quad(p, dx - dw / 2, dx + dw / 2, dy, dy + gap, HZ + .004, STONE, False); quad(p, dx + dw / 2 - .009, dx + dw / 2, dy + gap, dt, HZ + .004, STONE, False); quad(p, dx - dw / 2, dx + dw / 2 - .009, dt - .008, dt, HZ + .004, STONE, False)   # the light round it
    p.face([(dx + dw / 2 - .070, dy + .555, HZ + .0085), (dx + dw / 2 - .058, dy + .555, HZ + .0085), (dx + dw / 2 - .060, dy + .585, HZ + .0085), (dx + dw / 2 - .068, dy + .585, HZ + .0085)], STONE, False)
    p.mat = 'brass'; p.sweep(oval(.040, .012, 6, dx + dw / 2 - .064, dy + .63), [(0, HZ + .006), (-.002, HZ + .010, 1.3)], GOLD, cap=1)
    with p.moved((dx + dw / 2 - .064, dy + .63, HZ + .006)): p.turn([(.010, 0), (.009, .022, .8), (.024, .032, 1.3), (.024, .044, 1.6), (0, .050, 1.5)], GOLD, 7)
    for y in (dy + .16, dy + .96): p.pipe([(dx - dw / 2 + .004, y - .035, HZ + .012), (dx - dw / 2 + .004, y + .035, HZ + .012)], .009, ZINC * .8, 4)
    p.mat = 'walnut'
    # ---- newels, rail, iron balusters
    def newel(x, y, h, z=FRONT - .035, w=.090):
        with p.stand(x, y, z): p.sweep(rect(w, w), [(0, 0), (0, h * .16), (-.012, h * .18, 1.4), (-.012, h * .80), (0, h * .82, 1.4), (0, h - .03), (.016, h - .02, 1.4), (.016, h, 1.6), (-.02, h + .014, 1.4)], OAK * 1.15, cap=1.2)
        p.globe(x, y + h + .044, z, .044, OAK * 1.6, 9, 5)
    zr = FRONT - .035; hand = OAK * 1.35
    newel(X0 + .045, LOW, 1.10); newel(X1 - .035, TOP, 1.02); newel(-1.438, TOP, 1.02); newel(1.438, 0, 1.32)
    bar(p, (X0, line(X0, .86), zr), (X1 + .010, line(X1, .74), zr), .060, .050, hand); bar(p, (X1 - .08, TOP + .95, zr), (-1.41, TOP + .95, zr), .060, .050, hand); bar(p, (-1.45, TOP + .95, zr - .045), (-1.45, TOP + .95, HZ), .050, .050, hand)
    iron = IRON * 1.9
    for k in range(N - 1):
        x, y = (edge_(k) + edge_(k + 1)) / 2 + .01, high(k); top = line(X0, .86) + (line(X1, .74) - line(X0, .86)) * (X0 - x) / (X0 - X1 - .010) - .02
        p.pipe([(x, y, zr), (x, top, zr)], .0095, iron, 4)
        if k % 2 == 0: p.globe(x, (y + top) / 2, zr, .022, iron * 1.2, 5, 3)
    for k in range(4): x = X1 - .19 - k * .145; p.pipe([(x, TOP, zr), (x, TOP + .93, zr)], .0095, iron, 4)
    for k in range(4): z = HZ + .12 + k * .155; p.pipe([(-1.45, TOP, z), (-1.45, TOP + .93, z)], .0095, iron, 4)
    # closed on the right, with a rope along the wall
    bar(p, (1.440, 1.24, zr - .04), (1.440, 1.24, .02), .045, .045, hand); bar(p, (1.440, .74, zr - .04), (1.440, .74, .02), .030, .040, hand * .8)
    p.pipe([(1.40, 1.16, .05), (X0 + .3, 1.18, .07), (X0, line(X0, .72), .07), (.05, line(.05, .66), .07), (X1 + .06, line(X1, .70), .06)], .016, rgb('#8d7850'), 5)
    # ---- the chain and what it says
    p.mat = 'brass'; link = ZINC * .62; zc = zr + .055
    for x in (X0 + .045, 1.440): p.pipe([(x, 1.13, zr + .040), (x, 1.13, zc + .012), (x, 1.155, zc + .014)], .009, GOLD, 4)
    at = chain(p, (X0 + .045, 1.135, zc), (1.440, 1.135, zc), .085, link)
    sx, sy, sw, sh = (X0 + .045 + 1.440) / 2, .825, .50, .335
    for q in (.24, .76): u = at(q); p.pipe([(u.x, u.y - .012, zc), (u.x, sy + sh / 2 - .012, zc)], .006, link * 1.3, 4)
    p.mat = 'walnut'
    with p.moved((sx, sy, zc - .012), (0, 0, -1.6)):
        p.sweep(notched(sw, sh, 0, 0, .022), [(0, 0), (0, .014, .8), (-.004, .018, 1.3)], RED * 1.5, cap=1.0); quad(p, -sw / 2 + .018, sw / 2 - .018, -sh / 2 + .018, sh / 2 - .018, .0186, CREAM * 1.45, False); p.face([(-sw / 2 + .02, -sh / 2 + .02, 0), (-sw / 2 + .02, sh / 2 - .02, 0), (sw / 2 - .02, sh / 2 - .02, 0), (sw / 2 - .02, -sh / 2 + .02, 0)], OAK * .8)
        words(p, 'NO', 0, .058, .0194, .070, BLACK); words(p, 'THROUGH', 0, -.040, .0194, .070, BLACK, .50, .28); words(p, 'WAY', 0, -.138, .0194, .070, BLACK)
        for a in (-1, 1): p.face([(a * .218 + b, .098 + c, .0194) for b, c in ((-.010, 0), (0, -.010), (.010, 0), (0, .010))], RED * 1.5, False)
    # what somebody left on the way up: a candlestick on the fifth step, a glove on the ninth
    x, y = edge_(4) - .07, high(4); p.mat = 'brass'; spindle(p, x, y, .88, [(.048, 0, .7), (.050, .008, 1.4), (.015, .014, .8), (.013, .040), (.022, .046, 1.5), (.010, .050, .6)], GOLD, 8); p.mat = 'walnut'; spindle(p, x, y + .046, .88, [(.010, 0), (.010, .045, 1.2), (.004, .058, 1.3), (0, .060, .3)], CREAM * 1.3, 6)
    return flush(p.done(.40, .24, [((dx, dy + .02, HZ + .16), WARM, 1.6, .60)], dirt=.7))


# ---------------------------------------------------------------- boots
def boot(p, s, foot, tone, tall=1.0, n=7, wet=False):
    """One boot at the origin of the present frame, sole on the ground, toe to +z; s = 1 is a man's size. `foot` -1 left, 1 right."""
    q = lambda v: v * s; hole = BLACK * .5
    with Within(p, Matrix.Diagonal((s, s, s, 1))):
        out = foot * .008   # the toe turns out a little
        line = [(.020, .108, .030, .034, out), (.040, .085, .045, .052, out), (.058, .048, .054, .058, out * .8), (.086, .004, .047, .062, 0), (.128, -.048, .044, .062, 0), (.128 + .055 * tall, -.058, .043, .054, 0), (.128 + .125 * tall, -.060, .049, .057, 0), (.128 + .175 * tall, -.060, .052, .060, 0)]
        tilt = [-78, -66, -52, -40, -18, -4, 0, 0]; rings, tones = [], []
        for i, ((y, z, w, d, x), a) in enumerate(zip(line, tilt)):
            c, e = math.cos(math.radians(a)), math.sin(math.radians(a)); crease = .10 * math.sin(i * 2.1) if 3 <= i <= 5 else 0
            rings.append([(x + w * math.cos(k) , max(.014, y + d * math.sin(k) * e), z + d * -math.sin(k) * c) for k in (j / n * math.tau for j in range(n))])
            tones.append([tone * (1.05 + .30 * max(0, -math.sin(j / n * math.tau)) + crease) for j in range(n)])
        toe = p.add([(out, .034, .140)], [tone * 1.7]); shell_of(p, rings, tones); first = toe + 1
        for j in range(n): p.tie((toe, first + (j + 1) % n, first + j))
        top = rings[-1]; inner = [(a * .84, b - .004, -.060 + (c + .060) * .84) for a, b, c in top]; deep = [(a * .78, b - .05, -.060 + (c + .060) * .78) for a, b, c in top]
        shell_of(p, [top, inner, deep], [tone * 1.5, tone * .8, hole]); p.face(deep, hole, False)
        sole = [(-.032, -.114), (.032, -.114), (.037, -.018), (.052 + out, .055), (.036 + out, .118), (0 + out, .146), (-.036 + out, .118), (-.052 + out, .055), (-.037, -.018)]
        for (a, b), (c, d) in zip(sole, sole[1:] + sole[:1]): h = 0 if (b < -.02 or b > .03) else .008; p.face([(c, 0, d), (a, 0, b), (a, .018, b), (c, .018, d)], [LEATHER * .7] * 2 + [LEATHER * 1.5] * 2)
        p.face([(a * .985, .018, b) for a, b in sole][::-1], LEATHER * 1.3)
        for k in range(3):   # laces
            t = k / 3; y, z = .083 + .075 * t * (1 + tall * .3), .062 - .070 * t ** .75; w = .020
            c_ = (SHEET if not wet else SHEET * .5) * .9
            for e in (-1, 1): p.face([(0, y - .0035, z + .006), (e * w, y - .010, z - .001), (e * w, y - .003, z - .003), (0, y + .0035, z + .004)][::e], c_, False)
        p.face([(-.010, line[-1][0] - .02, -.121), (-.010, line[-1][0] + .020, -.124), (.010, line[-1][0] + .020, -.124), (.010, line[-1][0] - .02, -.121)], tone * .9); p.face([(.010, line[-1][0] - .002, -.112), (.010, line[-1][0] + .020, -.124), (-.010, line[-1][0] + .020, -.124), (-.010, line[-1][0] - .002, -.112)], tone * 1.1)


def boot_rack():
    """From the kitchen boy to somebody who cannot possibly work here. The biggest pair has just come in out of the rain."""
    p = Kit('boot_rack', 52); t = OAK * 1.2; W_, D = 1.90, .36
    for s in (-1, 1):   # ends with a curved foot
        x = s * .965; q = [(0, 0), (.44, 0), (.44, .05), (.38, .09), (.36, .70), (.30, 1.02), (.19, 1.12), (0, 1.14)]   # z, y
        for f in (-1, 1): r = [(x + f * .018, y, z) for z, y in q]; p.face(r if f < 0 else r[::-1], t * (1.0 if f == -s else .75))
        for (a, b), (c, d) in zip(q[1:], q[2:]): p.face([(x - .018, b, a), (x + .018, b, a), (x + .018, d, c), (x - .018, d, c)], t * 1.4)
    for y, tone in ((.105, t), (.665, t * 1.05)):   # two slatted shelves with a lip
        for k in range(3): a, b = .02 + k * .115, .02 + k * .115 + .100; deck(p, -.947, .947, a, b, y, tone * rng.uniform(.95, 1.25)); under(p, -.947, .947, a, b, y - .018, tone * .4); quad(p, -.947, .947, y - .018, y, b, tone * 1.3)
        p.block(1.894, .050, .016, 0, y - .012, D + .008, tone * 1.2, 'BLR');
    quad(p, -.947, .947, .12, 1.12, .012, OAK * .55); p.run([(.012, 1.10, .7), (.20, 1.105, .6), (.215, 1.118, 1.4), (.215, 1.130, 1.5), (0, 1.140, 1.2)], -.947, .947, t)   # back and top board
    # ---- ten pairs in a row, and every pair is larger than the one before
    sizes = [.50, .58, .66, .74, .83, .92, 1.02, 1.14, 1.28, 1.46]
    tones = [rgb(c) for c in ('#5a3a24', '#3c2a20', '#6a4426', '#2c2523', '#4a2f20', '#2a2422', '#5c3c26', '#252124', '#3a2a22', '#1b2022')]
    n = 0
    for y, group_ in ((.665, sizes[:6]), (.105, sizes[6:])):
        room = 1.84 - sum(.232 * s for s in group_); gap = room / len(group_); x = -.92 + gap / 2
        for s in group_:
            w = .232 * s; m = x + w / 2; x += w + gap; wet = n == 9; tall = (.8, 1.0, .75, 1.1, .9, 1.15, .95, 1.1, 1.0, 1.0)[n]
            for f in (-1, 1):
                p.mat = 'brass' if wet else 'walnut'
                with p.moved((m + f * w * .245, y, .128 * s + .030 + rng.uniform(0, .012)), (0, f * 3 + rng.uniform(-4, 4), 0)):
                    boot(p, s, f, tones[n] * (1.25 if wet else rng.uniform(.95, 1.15)), tall, 7 if n < 7 else 9, wet)
                p.mat = 'walnut'
            p.mat = 'brass'; p.sweep(notched(.070, .036, m, y - .012, .006), [(0, D + .016), (-.002, D + .021, 1.4)], GOLD * .9, cap=1); p.mat = 'walnut'; number(p, str(n + 1), m, y - .012, D + .0216, .020, BLACK)
            if wet: far = m
            n += 1
    # ---- the wet pair: a pool on the shelf, drops from its edge, a puddle on the tiles
    p.mat = 'brass'; water, deep = rgb('#525a4e'), rgb('#1b221d')
    def pool(cx, cz, w, d, y, k_=14):
        rim = [(cx + w * (1 + .16 * math.sin(3 * a + 1)) * math.cos(a), y, cz - d * (1 + .14 * math.cos(2 * a)) * math.sin(a)) for a in (k / k_ * math.tau for k in range(k_))]; a = p.add(rim, [water] * k_, False); b = p.add([(cx + (u - cx) * .82, y + .003, cz + (v - cz) * .82) for u, _, v in rim], [deep * 1.2] * k_, False); c = p.add([(cx, y + .0035, cz)], [deep], False)
        for k in range(k_): j = (k + 1) % k_; p.tie((a + k, a + j, b + j, b + k)); p.tie((c, b + k, b + j))
    pool(far - .02, .25, .185, .095, .1065); pool(far - .10, .405, .255, .080, .0015, 18)
    for k, x in enumerate((far - .13, far - .05, far + .04, far + .12)):
        long = (.050, .078, .036, .022)[k]; p.pipe([(x, .108, D + .012), (x, .100, D + .021), (x, .100 - long * .6, D + .020), (x, .100 - long, D + .020)], lambda q: .0040 + .0035 * q, water * 1.7, 4)
    for x, y, r in ((far - .05, .048, .0055), (far - .13, .026, .005)): p.globe(x, y, D + .020, r, water * 1.8, 5, 3, 1.4)
    p.mat = 'walnut'
    p.mat = 'brass'   # what little light there is, caught in the water
    for cx, cz, w, d, y in ((far - .20, .425, .070, .010, .0055), (far + .02, .445, .045, .006, .0055), (far - .06, .320, .040, .006, .1105)): p.face([(cx - w, y, cz), (cx, y, cz + d), (cx + w, y, cz), (cx, y, cz - d * .3)], rgb('#77806f'), False)
    p.mat = 'walnut'
    # ---- on top: brushes, blacking, a rag, a stub of candle
    y = 1.140
    for x, z, turn, tone in ((-.70, .10, 12, OAK * 1.6), (-.44, .115, -24, DARK * 1.8)):
        with p.stand(x, y, z, (0, turn, 0)): p.box((.20, .058, .030), (0, 0, .015), rgb('#1f1a16'), 'BDT'); p.sweep([(-.105, -.030), (.105, -.030), (.120, 0), (.105, .030), (-.105, .030), (-.120, 0)], [(-.004, .028, .7), (0, .036, 1.1), (-.004, .050, 1.5)], tone, cap=1.2)
    p.mat = 'brass'; spindle(p, -.18, y, .10, [(.052, 0, .7), (.054, .030, 1.2), (.050, .034, 1.5), (.046, .026, .5), (0, .024, .2)], rgb('#7a2a20'), 12)
    with p.moved((-.075, y + .046, .055), (62, 0, 10)): p.turn([(.054, -.004, .7), (.056, .006, 1.2), (.050, .010, 1.5), (0, .010, 1.1)], GOLD * .8, 12)
    spindle(p, .74, y, .10, [(.046, 0, .7), (.048, .006, 1.5), (.014, .010, .8), (.013, .022, 1.2)], GOLD * .9, 9); p.mat = 'walnut'
    spindle(p, .74, y + .020, .10, [(.013, 0), (.0135, .116, 1.2), (.008, .124, 1.3), (0, .124, .4)], CREAM * 1.3, 7)
    n_ = 8; p.grid([[(.10 + .32 * i / n_ + .01 * j, y + .012 + .014 * math.sin(i * 1.7 + j) + (.006 if j else 0) - (.10 + .05 * math.sin(i) if j == 0 else 0), (.236, .222, .15, .03)[j]) for i in range(n_ + 1)] for j in range(4)], lambda j, i: rgb('#7c6a4a') * (1.0 + .35 * math.sin(i * 1.7 + j)))
    with p.moved((.47, y + .04, .10), (90, 0, 30)): p.pipe([(0, -.16, 0), (0, .03, 0), (.012, .10, 0), (.030, .13, 0)], lambda q: .012 + .004 * math.sin(q * 6), ZINC, 5)   # a shoe horn that has seen use
    return flush(p.done(.24, .26, dirt=.7))


# ---------------------------------------------------------------- the uniforms
POWER = .74
class Body:
    """The hollow trunk of a coat: rows (y, half width, depth to the front, depth to the back, folds) from hem to neck."""
    def __init__(self, p, rows, tone, n=15, lining=True):
        self.p, self.rows = p, rows; rings, tones = [], []
        for i, (y, w, f, b, fold) in enumerate(rows):
            ring, shade = [], []
            for k in range(n):
                a = k / n * math.tau; c, s = math.cos(a), math.sin(a); ripple = 1 + fold * math.sin(k * 2.2 + .4 * i); x = math.copysign(abs(c) ** POWER, c) * w * ripple; z = -math.copysign(abs(s) ** POWER, s) * (f if s < 0 else b) * ripple
                ring.append((x, y, z)); shade.append(tone * (1 + 2.6 * fold * math.sin(k * 2.2 + .4 * i)) * (.86 + .14 * (i / (len(rows) - 1))))
            rings.append(ring); tones.append(shade)
        shell_of(p, rings, tones)
        if lining: low = rings[0]; up = [(x * .94, y + .10, z * .94) for x, y, z in low]; shell_of(p, [low, up], [tone * .5, tone * .12], True); p.face([up[k] for k in range(n)][::-1], tone * .08, False)
        self.top = rings[-1]

    def at(self, x, y, off=0.0):
        rows = self.rows; k = next((i for i in range(1, len(rows)) if y <= rows[i][0]), len(rows) - 1); a, b = rows[k - 1], rows[k]; t = min(1, max(0, (y - a[0]) / (b[0] - a[0]))); w, f = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
        c = min(1, (abs(x) / w) ** (1 / POWER)); return (x, y, f * math.sqrt(max(0, 1 - c * c)) ** POWER + off)

    def patch(self, rows, off, tone, nx=2, rim=.006):
        """Cloth laid on the front: rows (y, x0, x1) from below; its edges bend back to the coat."""
        full = [rows[0]]   # also a row wherever the coat itself bends, or the coat would show through
        for a, b in zip(rows, rows[1:]):
            full += [(y, *(u + (v - u) * (y - a[0]) / (b[0] - a[0]) for u, v in zip(a[1:], b[1:]))) for y, *_ in self.rows if a[0] + .004 < y < b[0] - .004] + [b]
        out = []
        for y, x0, x1 in full:
            mids = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]; e = min(rim, abs(x1 - x0) / 4)
            out.append([self.at(x0, y, .001), self.at(x0 + e, y, off), *[self.at(x, y, off) for x in mids[1:-1]], self.at(x1 - e, y, off), self.at(x1, y, .001)])
        m = len(out[0]); self.p.grid(out, lambda j, i: tone(j, i) if callable(tone) else tone * (.62 if i in (0, m - 1) else 1.0))

    def button(self, x, y, r, tone, off=.006):
        old, self.p.mat = self.p.mat, 'brass'; a, b, z = self.at(x, y, off)
        with self.p.moved((a, b, z)): self.p.turn([(r, 0, .8), (r * .8, r * .5, 1.4), (0, r * .7, 1.6)], tone, 6) if r > .012 else self.p.stud(0, 0, 0, r, tone, .7)
        self.p.mat = old


def arm(p, s, tone, cuff, y=1.545, x=.196, long=.56, r=.060, swing=0, band_=None):
    """An empty sleeve: it hangs, a little bent, and ends in a cuff with nothing in it."""
    pts = [(s * (x - .055), y + .062, -.004, r * .50), (s * (x - .010), y + .030, 0, r * .95), (s * (x + .022), y - .050, .002, r * 1.04), (s * (x + .036), y - long * .45, .004, r * .90), (s * (x + .034), y - long * .72, .020 + swing * .5, r * .84), (s * (x + .024), y - long, .044 + swing, r * .80)]
    n = 8; rings, tones = [], []
    for i, (a, b, c, q) in enumerate(reversed(pts)):
        ring = [(a + q * math.cos(k) * (1 + .07 * math.sin(j * 2.2 + i)), b - .022 * math.sin(k) * (i < 5), c - q * 1.05 * math.sin(k) * (1 + .07 * math.cos(j * 2.2 + i))) for j, k in ((j, j / n * math.tau) for j in range(n))]; rings.append(ring); tones.append([tone * (1 + .22 * math.sin(j * 2.2 + i)) for j in range(n)])
    shell_of(p, rings, tones); low = rings[0]; cx, cz = sum(v[0] for v in low) / n, sum(v[2] for v in low) / n
    ring = lambda q, dy: [(cx + (a - cx) * q, b + dy, cz + (c - cz) * q) for a, b, c in low]
    if band_ is not None: shell_of(p, [ring(1.10, .002), ring(1.12, .050), ring(1.0, .056)], [band_ * .8, band_ * 1.2, band_ * 1.4])
    shell_of(p, [ring(.90, -.034), ring(.92, .004)], [cuff * 1.1, cuff * .8]); shell_of(p, [ring(.90, -.034), ring(.80, -.032), ring(.76, .02)], [cuff * 1.2, cuff * .7, BLACK * .3], True); p.face(ring(.76, .02)[::-1], BLACK * .3, False)


def collar(p, body, tone, high=.048, lining=BLACK * .6, points=None):
    """A stiff standing collar, dark inside."""
    n = len(body.top); top = body.top; cx = sum(v[0] for v in top) / n; cz = sum(v[2] for v in top) / n
    ring = lambda q, dy, lift=0.0: [(cx + (a - cx) * q, b + dy + lift * max(0, -(c - cz)) , cz + (c - cz) * q) for a, b, c in top]
    shell_of(p, [ring(1.03, -.006), ring(.98, high, .25), ring(.90, high + .002, .25), ring(.86, -.02)], [tone * .8, tone * 1.25, tone * 1.0, lining]); p.face(ring(.86, -.02), BLACK * .15, False)
    if points is not None:
        for s in (-1, 1): z = max(v[2] for v in top) * 1.0 + .006; h = top[0][1] + high; p.face([(s * .005, h - .001, z + .010), (s * .050, h - .004, z - .006), (s * .030, h - .043, z + .014)][::-s], [points * 1.0, points * 1.0, points * 1.5])
    return cx, cz


def call_bell(p, x, y, z, lean, tilt, r=.068, tone=GOLD, rise=.088):
    """The plain dome of a servants' bell on its coiled spring. It has nodded off over the collar: `lean` forward, `tilt` sideways."""
    old, p.mat = p.mat, 'brass'; a, b = math.radians(lean), math.radians(tilt); axis = Vector((math.sin(b), math.cos(a) * math.cos(b), math.sin(a) * math.cos(b))).normalized()
    foot = Vector((x, y - .030, z)); mouth = foot + Vector((axis.x * .055, rise, axis.z * .055)); q = [foot, foot + Vector((0, .05, 0)), mouth - axis * .045, mouth + axis * .030]
    way = lambda t: q[0] * (1 - t) ** 3 + q[1] * 3 * t * (1 - t) ** 2 + q[2] * 3 * t * t * (1 - t) + q[3] * t ** 3; coil = []; n = 19
    for k in range(n + 1):
        t = k / n; along = (way(min(1, t + .02)) - way(max(0, t - .02))).normalized(); s = along.cross(Vector((0, 0, 1))).normalized(); u = along.cross(s); w = t * 3.6 * math.tau; coil.append(way(t) + (s * math.cos(w) + u * math.sin(w)) * (.0215 - .005 * t))
    p.pipe(coil, .0046, tone * 1.15, 3)
    turn = Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    with Within(p, Matrix.Translation(mouth) @ turn):
        p.turn([(r * .16, .030, .12), (r * .92, .012, .16), (r * 1.10, -.004, 1.0), (r * 1.17, .000, 1.9), (r * 1.08, .010, 1.35), (r * .90, .028, .80), (r * .82, .056, .95), (r * .73, .084, 1.2), (r * .51, .104, 1.5), (r * .20, .114, 1.7), (r * .17, .121, 1.1), (0, .122, 1.6)], tone, 12)
        p.turn([(0, -.022, 1.2), (.011, -.013, 1.0), (.011, -.005, 1.1), (.004, .014, .5)], IRON * 2.0, 5)
    p.mat = old

TORSO = [(1.16, .172, .108, .085, .030), (1.27, .162, .108, .085, .012), (1.42, .186, .122, .092, 0), (1.53, .205, .112, .092, 0), (1.585, .180, .090, .080, 0), (1.625, .118, .072, .066, 0), (1.648, .078, .066, .062, 0)]
def hem(low, w, f, b, fold): return [(low, w, f, b, fold)] + TORSO[1:]


def tailcoat(p, seed, apron=False):
    rng.seed(seed); t = COAT * 1.25; body = Body(p, [(1.13, .176, .100, .086, .02)] + TORSO[1:], t)
    # shirt, waistcoat, tie
    body.patch([(1.30, -.014, .014), (1.44, -.052, .052), (1.56, -.062, .062), (1.625, -.050, .050)], .005, SHIRT * 1.1, 2); body.patch([(1.085, -.030, .030), (1.135, -.105, .105), (1.24, -.098, .098), (1.33, -.060, .060), (1.352, -.040, .040)], .007, (SHIRT * 1.0 if not apron else COAT * 2.0), 4)
    for k in range(3): body.button(0, 1.15 + k * .055, .0065, GOLD if not apron else IRON * 2, .010)
    for s in (-1, 1):   # lapels with a notch, then the row of buttons that never closes
        q = lambda y, a, b: (y, *sorted((s * a, s * b))); body.patch([q(1.24, .092, .104), q(1.33, .066, .122), q(1.46, .050, .138), q(1.525, .050, .118), q(1.530, .050, .146), q(1.600, .046, .096)], .013, t * 1.55, 2, .010)
        for k in range(3): body.button(s * (.132 + .004 * k), 1.215 + k * .062, .0105, GOLD * 1.1, .003)
        # tails: two long tongues behind
        rows = [(.60, .018, .098, -.052), (.66, .012, .112, -.058), (.90, .010, .142, -.074), (1.16, .006, .172, -.082)]
        out = [[(s * (a + (b - a) * i / 4), y + (.020 * i if j == 0 else 0), z + .014 * math.sin(i * 2.0 + j)) for i in range(5)][::s] for j, (y, a, b, z) in enumerate(rows)]; p.grid(out, lambda j, i: t * (1.15 + .5 * math.sin(i * 2.0 + j)), back=True)
        # the front of the skirt sweeps back to them
        out = [[(s * a, y, z) for a, y, z in r][::s] for r in ([(.128, .86, -.060), (.142, .86, -.066), (.150, .87, -.070)], [(.136, .98, -.004), (.156, .99, -.030), (.166, 1.0, -.060)], [(.112, 1.10, .066), (.156, 1.115, .030), (.176, 1.13, -.020)], [(.100, 1.15, .088), (.160, 1.16, .050), (.178, 1.17, -.010)])]; p.grid(out, lambda j, i: t * (1.35 - .2 * (i == 1)), back=True)
        arm(p, s, t, SHIRT * 1.15, long=.56 + rng.uniform(-.02, .02), swing=rng.uniform(-.01, .02), band_=t * 1.5)
        body_ = p.mat; p.mat = 'brass'
        for k in range(2): p.stud(s * (.196 + .060), 1.03 + k * .022, .060, .007, GOLD, .8)
        p.mat = body_
    c = collar(p, body, SHIRT * 1.2, points=SHIRT * 1.25); body.p.sweep([(-.050, 1.604), (-.010, 1.616), (.010, 1.616), (.050, 1.604), (.050, 1.640), (.010, 1.628), (-.010, 1.628), (-.050, 1.640)], [(0, .068), (0, .083), (-.003, .089, 1.4)], SHIRT * (1.0 if not apron else .06), cap=1.1)
    if apron: skirt_apron(p, body)
    return c


def skirt_apron(p, body):
    """A waiter's long white apron, tied round the waist and hanging to the shin."""
    n = 12
    rows = [[((i / n * 2 - 1) * w, y + .008 * math.sin(i * 1.3), d + .014 * math.cos(i * 1.9 + j * .35) * f - .060 * (i / n * 2 - 1) ** 2) for i in range(n + 1)] for j, (y, w, d, f) in enumerate(((.44, .172, .100, 1.3), (.70, .170, .108, 1.2), (.95, .166, .118, .8), (1.135, .170, .124, .2)))]
    p.grid(rows, lambda j, i: APRON * (.98 + .30 * math.cos(i * 1.9 + j * .35))); p.grid([[(x, y, z - .004) for x, y, z in r] for r in rows], lambda j, i: APRON * .3, flip=True)
    band_ = [[((i / 8 * 2 - 1) * .182, y, d - .075 * (i / 8 * 2 - 1) ** 2) for i in range(9)] for y, d in ((1.112, .127), (1.120, .134), (1.158, .134), (1.166, .124))]; p.grid(band_, lambda j, i: APRON * (.8, 1.15, 1.3, 1.0)[j])
    for s in (-1, 1): p.pipe([(s * .015, 1.138, .136), (s * .050, 1.160, .150), (s * .058, 1.128, .150), (s * .015, 1.134, .140)], .0055, APRON * 1.2, 3); p.pipe([(s * .010, 1.132, .138), (s * .030, 1.06, .142), (s * .020, .98, .144)], .0050, APRON * 1.1, 3)


def maid(p):
    """Black dress, white bib and apron with a frill over the shoulders."""
    t = COAT * 1.35; body = Body(p, [(.55, .245, .150, .120, .055), (.80, .222, .138, .112, .045), (1.05, .180, .116, .094, .02), (1.17, .150, .100, .080, 0), (1.40, .176, .116, .088, 0), (1.52, .186, .108, .088, 0), (1.580, .162, .088, .078, 0), (1.622, .108, .070, .064, 0), (1.646, .072, .062, .058, 0)], t, 17)
    n = 12; rows = [[((i / n * 2 - 1) * w, y - (.03 * abs(i / n * 2 - 1) ** 3 if j == 1 else 0), body.at(min(.93 * w0, max(-.93 * w0, (i / n * 2 - 1) * w)), y)[2] + .016 + .010 * math.cos(i * 1.9 + j * .4) * f) for i in range(n + 1)] for j, (y, w, w0, f) in enumerate(((.625, .150, .235, 1.4), (.655, .178, .235, .8), (.85, .176, .215, 1.0), (1.05, .150, .178, .8), (1.18, .118, .148, .1)))]
    p.grid(rows, lambda j, i: APRON * (1.0 + .28 * math.cos(i * 1.9 + j * .4)) * (.85 if j == 0 else 1)); body.patch([(1.17, -.146, .146), (1.215, -.148, .148)], .018, APRON * 1.15, 6)
    body.patch([(1.20, -.075, .075), (1.33, -.085, .085), (1.47, -.092, .092)], .012, lambda j, i: APRON * (1.05 if i % 2 else .82), 4)
    for s in (-1, 1):
        body.patch([(1.44, *sorted((s * .070, s * .098))), (1.52, *sorted((s * .078, s * .108))), (1.585, *sorted((s * .088, s * .120)))], .014, APRON * 1.1, 1)
        ys = [1.40 + .0225 * k for k in range(9)]; frill = [[body.at(s * (.098 + .016 * k / 8 - .030 * max(0, k - 6) / 2), y_, .014), body.at(s * (.128 + .012 * k / 8 - .024 * max(0, k - 6) / 2 + .004 * (-1) ** k), y_, .030), body.at(s * min(.150, .156 + .006 * (-1) ** k), y_, .026 + .012 * (k % 2))] for k, y_ in enumerate(ys)]
        p.grid([r[::s] for r in frill], lambda j, i, s=s: APRON * (1.25 if j % 2 else .92) * (1.0 if i == 1 else .9), back=True)
        arm(p, s, t, SHIRT * 1.2, x=.184, long=.54, r=.056, band_=SHIRT * 1.05)
    p.mat = 'brass'; p.mat = 'walnut'
    for k in range(2): body.button(0, 1.515 + k * .045, .0075, IRON * 2.6, .004)
    return collar(p, body, SHIRT * 1.25, .036)


def cook(p):
    """Cream, double-breasted, with knotted buttons, a neckerchief, and stains that did not wash out."""
    t = COOK; body = Body(p, [(.90, .215, .135, .108, .035), (1.05, .205, .134, .104, .02), (1.24, .196, .130, .100, .008), (1.42, .204, .132, .098, 0), (1.53, .214, .116, .096, 0), (1.585, .186, .094, .084, 0), (1.625, .120, .074, .068, 0), (1.648, .080, .068, .064, 0)], t, 15)
    body.patch([(.905, -.045, .150), (1.10, -.055, .138), (1.30, -.070, .134), (1.50, -.082, .124), (1.58, -.040, .092), (1.632, -.012, .046)], .010, lambda j, i: t * (.55 if i in (0, 5) else 1.08), 4, .010)
    for k in range(5):
        for s in (-1, 1): y = 1.00 + k * .108; body.button(.030 + s * (.066 + .005 * k), y, .0125, rgb('#2a211a') * 1.4, .011)
    for s in (-1, 1): arm(p, s, t, COOK * 1.15, x=.206, long=.53, r=.066, band_=COOK * 1.2)
    for x, y, q, tone in ((-.105, 1.10, .034, '#7a4a24'), (-.075, 1.055, .018, '#6a2a1c'), (.105, 1.02, .022, '#7a5a2c'), (-.125, 1.185, .012, '#6a2a1c')):   # gravy, one hopes
        z = .0025 if x < -.05 else .0125; ring = [body.at(x + q * (1 + .25 * math.sin(3 * a)) * math.cos(a), y + q * .8 * (1 + .2 * math.cos(2 * a)) * math.sin(a), z) for a in (k / 9 * math.tau for k in range(9))]; p.face(ring, blend(t, rgb(tone), .62), False)
    c = collar(p, body, t * 1.15, .042); r = RED * 1.35
    p.pipe([(.074 * math.cos(a), 1.652 + .004 * math.sin(2 * a), .066 * math.sin(a) + .004) for a in (k / 10 * math.tau for k in range(12))], .013, r, 5); p.sweep([(-.016, 1.622), (.016, 1.622), (.018, 1.652), (-.018, 1.652)], [(0, .062), (0, .090), (-.004, .096, 1.3)], r * 1.1, cap=1.1)
    for s in (-1, 1): p.face([(s * .006, 1.628, .094), (s * .046, 1.570, .104), (s * .014, 1.548, .116)][::s * -1], r * 1.2); p.face([(s * .006, 1.628, .094), (s * .046, 1.570, .104), (s * .014, 1.548, .116)][::s], r * .5)
    return c


def page(p):
    """A boy's coat in wine red: three rows of brass buttons joined by braid."""
    t = PAGE_RED * 1.15; body = Body(p, [(1.03, .158, .104, .092, .02), (1.09, .152, .106, .090, .01), (1.27, .158, .110, .088, 0), (1.42, .184, .120, .090, 0), (1.53, .200, .110, .090, 0), (1.585, .176, .090, .080, 0), (1.625, .116, .072, .066, 0), (1.648, .078, .066, .062, 0)], t, 16)
    for k in range(7):
        y = 1.095 + k * .072; w = .070 + .010 * k * (k < 6) + (.045 if k == 6 else 0)
        body.patch([(y - .007, -w, w), (y + .007, -w, w)], .006, GOLD * .85, 4, .003)
        for x in (-w, 0, w): body.button(x, y, .0145 if x else .0125, GOLD * 1.2, .005)
    body.patch([(1.030, -.150, .150), (1.050, -.150, .150)], .007, GOLD * .8, 6, .004)
    for s in (-1, 1):
        arm(p, s, t, SHIRT * 1.1, long=.53, r=.057, band_=GOLD * .75)
        with p.stand(s * .176, 1.592, 0, (0, 0, -s * 26)): p.sweep(oval(.085, .110, 9), [(-.004, -.004, .6), (0, .006, 1.1), (-.010, .015, 1.5)], GOLD * .85, cap=1)   # shoulder pieces
    return collar(p, body, t * 1.1, .054, points=None)


def shoe(p, s, foot, tone):
    n = 7; rings, tones = [], []
    for i, (y, z, w, d, a) in enumerate(((.024, .118, .026, .020, -80), (.036, .085, .040, .032, -72), (.046, .035, .045, .038, -60), (.060, -.030, .036, .050, -30), (.082, -.052, .036, .052, -8))):
        c, e = math.cos(math.radians(a)), math.sin(math.radians(a)); rings.append([(foot * .006 * (z > 0) + w * math.cos(k), max(.010, y + d * math.sin(k) * e), z - d * math.sin(k) * c) for k in (j / n * math.tau for j in range(n))]); tones.append([tone * (1.0 + .7 * max(0, -math.sin(j / n * math.tau))) for j in range(n)])
    with Within(p, Matrix.Diagonal((s, s, s, 1))):
        toe = p.add([(foot * .006, .024, .136)], [tone * 2.0]); shell_of(p, rings, tones)
        for j in range(n): p.tie((toe, toe + 1 + (j + 1) % n, toe + 1 + j))
        p.face([(x * .86, y - .006, -.052 + (z + .052) * .86) for x, y, z in rings[-1]], BLACK * .3, False); shell_of(p, [rings[-1], [(x * .86, y - .006, -.052 + (z + .052) * .86) for x, y, z in rings[-1]]], [tone * 1.8, tone * .4])
        q = [(-.036, -.100), (.036, -.100), (.042, .040), (.020, .134), (-.020, .134), (-.042, .040)]
        for (a, b), (c, d) in zip(q, q[1:] + q[:1]): p.face([(c, 0, d), (a, 0, b), (a, .012, b), (c, .012, d)], LEATHER)


def livery_rack():
    """Six hooks, five uniforms. They hang as if they were waiting for a name to be called; the bells have been put to bed in the collars."""
    p = Kit('livery_rack', 53); t = OAK * 1.1; rail, zr = 1.93, .20
    for s in (-1, 1):   # iron ends, a castor back and front
        x = s * 1.165; p.pipe([(x, .06, zr), (x, 2.0, zr)], .017, IRON * 1.8, 7); bar(p, (x, .062, .006), (x, .062, .444), .034, .034, IRON * 1.7, 'AB'); p.pipe([(x, .30, zr), (x, .12, .060)], .009, IRON * 1.8, 4); p.pipe([(x, .30, zr), (x, .12, .340)], .009, IRON * 1.8, 4)
        for z in (.050, .400):
            with p.moved((x - .012, .026, z), (0, 90, 0)): p.turn([(0, 0), (.026, 0, .8), (.026, .024, 1.4), (0, .024, 1.2)], IRON * 1.3, 8)
    p.mat = 'brass'; p.pipe([(-1.165, rail, zr), (0, rail - .008, zr), (1.165, rail, zr)], .014, GOLD * .85, 7)
    for s in (-1, 1): p.globe(s * 1.165, rail, zr, .026, GOLD, 8, 4)
    p.mat = 'walnut'; p.sweep(rect(2.390, .110, 0, 2.043), [(0, zr - .012), (0, zr + .012, .9), (-.006, zr + .018, 1.5), (-.014, zr + .014, 1.0)], t, cap=1.05); deck(p, -1.195, 1.195, zr - .012, zr + .012, 2.098, t * 1.3); p.face([(1.195, 1.988, zr - .012), (-1.195, 1.988, zr - .012), (-1.195, 2.098, zr - .012), (1.195, 2.098, zr - .012)], t * .5)
    deck(p, -1.15, 1.15, .06, .345, .082, t * .8); quad(p, -1.15, 1.15, .056, .082, .345, t * 1.2)   # board for the shoes
    slots = [(-.905, 14, .97), (-.535, -12, .97), (-.165, 10, .97), (.205, 0, 1.0), (.545, -13, .86), (.905, 9, .97)]
    for k, (x, turn, s) in enumerate(slots):
        p.mat = 'brass'; p.sweep(notched(.082, .064, x, 2.043, .010), [(0, zr + .014), (-.003, zr + .022, 1.3)], CREAM * 1.3, cap=1); p.mat = 'walnut'; number(p, str(k + 1), x, 2.043, zr + .0226, .036, BLACK)
        if k == 3:   # an empty hanger, still swinging
            with p.moved((x, rail, zr), (0, 14, 9)):
                p.pipe([(0, .016, 0), (.014, .006, 0), (.010, -.020, 0), (0, -.030, 0), (0, -.115, 0)], .0045, ZINC, 4); p.pipe([(-.205, -.185, .010), (-.120, -.140, 0), (0, -.112, 0), (.120, -.140, 0), (.205, -.185, .010)], lambda q: .010 + .006 * math.sin(q * PI), PINE * 1.1, 5)
                p.pipe([(-.03, -.120, .012), (-.045, -.20, .020), (-.02, -.28, .018)], .0035, rgb('#8d7850'), 3); p.sweep([(-.060, -.36), (.010, -.36), (.010, -.285), (-.025, -.262), (-.060, -.285)], [(0, .016), (0, .020)], CREAM * 1.3, cap=1); number(p, '4', -.025, -.325, .0206, .040, RED * 1.3)
            continue
        lift = 1.648 * (1 - s)   # the short coat hangs from the same height
        with p.moved((x, lift, zr + .010), (0, turn, 0)), Within(p, Matrix.Diagonal((s, s, s, 1))):
            cx, cz = (lambda: tailcoat(p, 1), lambda: maid(p), lambda: cook(p), None, lambda: page(p), lambda: tailcoat(p, 6, True))[k]()
            lean, tilt = ((26, -20), (14, 24), (34, 8), None, (18, 30), (30, -26))[k]; call_bell(p, cx, 1.690, cz + .004, lean, tilt, .068 if k != 4 else .072, GOLD * (1.10, 1.0, .85, 1, 1.15, 1.0)[k])
        p.pipe([(x, rail + .016, zr + .004), (x + .014, rail + .004, zr - .010), (x + .006, rail - .040, zr - .040), (x, rail - .12, zr - .062), (x, 1.665, zr - .058)], .0045, ZINC, 4)
        for f in (-1, 1):
            with p.moved((x + f * .058 * s, .082, .150 + .012 * (k % 2)), (0, turn * .5 + f * 5, 0)): shoe(p, s * .98, f, rgb('#2a2522') if k != 2 else rgb('#5a4630'))
    return flush(p.done(.22, .24, dirt=.35))


# ---------------------------------------------------------------- the ironing table
def flat_iron(p, tone=IRON * 1.7, hot=False):
    """Sole on the ground, point to +x, 0.20 long. Origin under its middle."""
    line = [(-.085, -.050), (.020, -.050), (.070, -.030), (.105, 0), (.070, .030), (.020, .050), (-.085, .050)]
    with p.stand(): p.sweep(line, [(-.003, 0, .8), (0, .004, 1.6), (0, .034, 1.0), (-.006, .042, 1.6), (-.014, .044, 1.3)], tone, cap=1.0)
    for x in (-.055, .040): p.pipe([(x, .040, 0), (x, .092, 0)], .0085, tone * 1.2, 5)
    p.pipe([(-.075, .100, 0), (-.055, .104, 0), (.040, .104, 0), (.062, .098, 0)], lambda q: .0135 + .004 * math.sin(q * PI), DARK * 1.7, 7)
    p.stud(.0, .046, 0, .012, GOLD, .4)


def scorch(n=1.0): return [(x * n, y * n) for x, y in ((-.058, -.095), (.058, -.095), (.058, .015), (.036, .068), (0, .112), (-.036, .068), (-.058, .015))]


def ironing():
    """Somebody stood here with a hot iron and then, in the middle of a stroke, did not stand here any more."""
    p = Kit('ironing', 54); t = PINE * .85; X, Z0, Z1, H = .86, .035, .600, .800
    # ---- table: four stout legs, rails, a shelf with folded linen
    for sx in (-1, 1):
        for z in (Z0 + .055, Z1 - .055): p.block(.070, H - .05, .070, sx * (X - .075), (H - .05) / 2, z, t * rng.uniform(.8, 1.0), 'TD' + ('B' if z < .3 else ''))
        side(p, sx * (X - .045), H - .16, H - .045, Z0 + .09, Z1 - .09, t * .8, sx > 0)
    p.block(2 * X - .22, .115, .025, 0, H - .1025, Z1 - .050, t, 'BTLR'); p.sweep(rect(.30, .075, .43, H - .100), [(0, Z1 - .038), (-.003, Z1 - .030, 1.5)], t * 1.1, cap=1.05)
    p.mat = 'brass'; p.globe(.43, H - .100, Z1 - .018, .013, GOLD, 7, 4); p.mat = 'walnut'
    for k in range(3): a = Z0 + .03 + k * .172; deck(p, -X + .06, X - .06, a, a + .160, .190, t * rng.uniform(.85, 1.1)); quad(p, -X + .06, X - .06, .165, .190, a + .160, t * 1.1)
    with p.stand(0, 0, .30):
        for x, n, k, tone in ((-.50, 4, 1, SHEET), (-.02, 3, 2, rgb('#7b8d93')), (.46, 5, 3, SHEET * .88)): service.folded(p, x, -.02, .190, .40, .34, n, k, tone)
    # ---- padded top: blanket and cloth, tacked down along the edge
    p.block(2 * X, .040, Z1 - Z0, 0, H - .030, (Z0 + Z1) / 2, t * 1.15, 'BT'); n = 22; pad = rgb('#a79c80')
    p.grid([[(-X - .010 + (2 * X + .020) * i / n, y - (.012 + .008 * math.sin(i * 1.9) if j == 0 else 0), z) for i in range(n + 1)] for j, (y, z) in enumerate(((H - .045, Z1 + .008), (H - .004, Z1 + .012), (H + .006, Z1 - .006), (H + .006, .32), (H + .006, Z0)))], lambda j, i: pad * (.62 if j == 0 else 1.0) * (1 + .10 * math.sin(i * 1.9 + j)))
    for s in (-1, 1): q = [(s * (X + .010), H - .050, Z1 + .008), (s * (X + .010), H - .050, Z0), (s * (X + .010), H + .006, Z0), (s * (X + .010), H + .006, Z1)]; p.face(q if s > 0 else q[::-1], pad * .8)
    for k in range(12): p.stud(-X + .06 + k * .145, H - .022, Z1 + .010, .006, IRON * 2.4, .6)
    # ---- the shirt: shoulders at the back of the table, its front falling over the edge toward you
    c = -.20; y = H + .009; cloth = SHEET * 1.12
    def fold(u, j): return .010 * math.sin(u * 9.0 + j * .6) + .005 * math.sin(u * 21 + j)
    plan_ = [(.070, .24, 0), (.150, .27, 0), (.300, .255, 0), (.450, .25, 0), (.580, .25, 0)]   # z, half width
    rows = [[(c + u * w, y + .006 + max(0, fold(u, j)) * .5, z) for u in (i / 7 - 1 for i in range(15))] for j, (z, w, _) in enumerate(plan_)]
    fall = [[(c + u * w, yy + (.018 * math.cos(u * 4.2) if j == 3 else 0), z + (.25 if -.95 < u < .05 else 1.0) * abs(fold(u, j + 5)) + .004) for u in (i / 7 - 1 for i in range(15))] for j, (yy, z, w) in enumerate(((H + .002, Z1 + .018, .250), (H - .10, Z1 + .026, .252), (H - .26, Z1 + .030, .262), (H - .42, Z1 + .034, .272)))]
    skin = (rows + fall)[::-1]
    p.grid(skin, lambda j, i: cloth * (.95 + 4.0 * fold(i / 7 - 1, j)) * (.92 if j < 3 else 1.05), back=False); p.grid([[(a, b, z - .003) for a, b, z in r] for r in skin[:4]], lambda j, i: cloth * .4, flip=True)
    # hem at the sides, button band with buttons, collar
    lay_ = lambda u, k: next((Vector(a).lerp(Vector(b), (u - i / 7 + 1) * 7) for i, (a, b) in enumerate(zip(skin[k], skin[k][1:])) if u <= (i + 1) / 7 - 1 + 1e-6), Vector(skin[k][-1]))
    strip = [[tuple(lay_(u, k) + Vector((0, .003 if k > 4 else 0, .004 if k < 5 else 0))) for u in (-.07, .07)] for k in range(len(skin))]; p.grid(strip, lambda j, i: cloth * (1.35 if i else 1.05))
    for k in range(6):
        a = lay_(0, k); up = k > 3
        with p.moved(a + Vector((0, .006, 0) if up else (0, 0, .006)), (-90, 0, 0) if up else (0, 0, 0)): p.turn([(.0085, 0, .7), (.0075, .003, 1.2), (0, .0025, .8)], CREAM * 1.3, 7)
    with p.stand(c, y + .006, .110):   # collar: a dark neck, a band behind it, two points laid open
        p.face([(a, b, .004) for a, b in oval(.130, .075, 10, 0, .018)], BLACK * .7, False); p.pipe([(-.066, .010, .012), (-.050, .048, .020), (0, .062, .024), (.050, .048, .020), (.066, .010, .012)], .013, cloth * 1.2, 5)
        for s in (-1, 1): p.sweep([(s * a, b) for a, b in ((.004, -.028), (.036, -.094), (.092, -.040), (.070, .028))][::s], [(0, .003, .6), (0, .013, 1.0), (-.004, .017, 1.4)], cloth * 1.15, cap=1.1)
    # one sleeve across the table, the other reaching down for the floor
    service.limb(p, [(c - .170, y - .030, .150, .040), (c - .240, y + .012, .180, .064), (c - .330, y + .024, .235, .056), (c - .430, y + .026, .300, .044), (c - .520, y + .022, .360, .040), (c - .575, y + .020, .392, .046)], cloth, 9, .10, .40); p.face([(c - .577 - .026 * math.cos(a), y + .020 + .016 * math.sin(a), .394 + .036 * math.cos(a)) for a in (k / 9 * math.tau for k in range(9))][::-1], BLACK * .5, False)
    service.limb(p, [(c + .170, y - .030, .150, .040), (c + .245, y + .012, .185, .062), (c + .335, y + .028, .300, .054), (c + .375, y + .030, .430, .046), (c + .392, y + .026, .560, .042), (c + .398, y + .002, .628, .038), (c + .400, y - .060, .646, .040), (c + .396, y - .220, .650, .042), (c + .390, y - .330, .648, .038), (c + .386, y - .385, .648, .042)][::1], cloth, 9, .10, .55)
    p.face([(c + .386 + .036 * math.cos(a), y - .384, .648 - .020 * math.sin(a)) for a in (k / 9 * math.tau for k in range(9))][::-1], BLACK * .5, False)
    p.pipe([(c + .386 + .043 * math.cos(a), y - .362, .648 - .025 * math.sin(a)) for a in (k / 9 * math.tau for k in range(11))], .0045, cloth * 1.2, 3)
    # ---- the burn: on the front that hangs down, exactly the shape of the iron, holed in the middle
    def burn(cx, cy, turn, size, k0):
        def spot(a, b, off):
            q = math.radians(turn); u, v = cx + a * math.cos(q) - b * math.sin(q), cy + a * math.sin(q) + b * math.cos(q); w = (u - c) / .258; k = 0 if v < H - .26 else 1 if v < H - .10 else 2; lo, hi = lay_(w, k), lay_(w, k + 1); t_ = (v - lo.y) / (hi.y - lo.y); return (u, v, lo.z + (hi.z - lo.z) * t_ + off)
        for n_, off, tone in ((1.36, .0050, rgb('#b08a52')), (1.13, .0075, rgb('#6a4020')), (.90, .0100, rgb('#2a170d'))):
            pts = scorch(size * n_); mid = p.add([spot(0, 0, off)], [tone], False); m = []
            for (a, b), (d, e) in zip(pts, pts[1:] + pts[:1]): m += [(a, b), ((a + d) / 2, (b + e) / 2)]
            rim = p.add([spot(a, b, off) for a, b in m], [blend(cloth, tone, .75 if n_ > 1.2 else 1.0)] * len(m), False)
            for k in range(len(m)): p.tie((mid, rim + k, rim + (k + 1) % len(m)))
        hole = [(.020 * math.cos(a) * (1 + .3 * math.sin(3 * a)), .010 + .036 * math.sin(a)) for a in (k / 8 * math.tau for k in range(8))]; p.face([spot(a, b, .0125) for a, b in hole], BLACK * .15, False)
    burn(c - .105, H - .205, 9, 1.0, 0)
    q = [(a * .80, b * .80) for a, b in scorch()]   # a fainter one on the table, where it was set down too long
    p.face([(.60 + b, H + .0085, .42 - a) for a, b in q][::-1], rgb('#6a4a28'), False); p.face([(.60 + b * .8, H + .0095, .42 - a * .8) for a, b in q][::-1], rgb('#3a2413'), False)
    # ---- the iron itself, stood on its heel; a second one waits on a trivet
    with p.moved((.285, H + .091, .175), (0, 24, 0)), p.moved((0, 0, 0), (0, 0, 84)): flat_iron(p, IRON * 1.9)
    with p.moved((.70, H + .042, .170), (0, 28, 0)): flat_iron(p, IRON * 1.6)
    p.mat = 'brass'
    with p.stand(.70, H + .006, .170, (0, 28, 0)):
        p.sweep([(-.10, -.062), (.045, -.062), (.125, 0), (.045, .062), (-.10, .062)], [(0, .024, .6), (0, .032, 1.2), (-.008, .034, 1.5), (-.016, .032, 1.1), (-.016, .024, .5)], GOLD * .8)
        for x, y_ in ((-.09, -.052), (-.09, .052), (.105, 0)): p.pipe([(x, y_, 0), (x, y_, .028)], .007, GOLD * .8, 5)
        for k in range(4): p.box((.012, .116 - .016 * k, .006), (-.070 + k * .036, 0, .029), GOLD * .7, 'D')
    p.mat = 'walnut'
    # a bowl of water with a sprig to sprinkle with, a reel of thread, pins
    spindle(p, .485, H + .006, .180, [(.045, 0, .7), (.050, .008, 1.2), (.086, .050, 1.1), (.092, .056, 1.6), (.084, .054, .9), (.060, .030, .45), (0, .028, .4)], CREAM * 1.25, 14); p.mat = 'brass'; spindle(p, .485, H + .006, .180, [(.076, .043, 1.0), (0, .0435, 1.2)], rgb('#3f4a46'), 12); p.mat = 'walnut'
    p.pipe([(.45, H + .050, .195), (.52, H + .072, .245), (.57, H + .085, .280)], .006, PINE, 4)
    return flush(p.done(.24, .27, dirt=.5))


NAMES = {'flight': flight, 'boot_rack': boot_rack, 'livery_rack': livery_rack, 'ironing': ironing}
LIMITS_ = {'flight': 4000, 'boot_rack': 6000, 'livery_rack': 10000, 'ironing': 3500}


def main():
    start(7); white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878')}
    for make in NAMES.values(): make()
    for name in NAMES: bpy.data.objects[name].data.name = name + '_w'
    deliver(GLB, False, {n: [] for n in NAMES}, BOXES, LIMITS_, 900, pivots={n: (0, 0, 0) for n in NAMES}, exact=tuple(NAMES))


if __name__ == '__main__':
    main()
