"""The Swimming Bath: a tiled bathing hall under iron and glass. Run with

    blender --background --factory-startup --threads 2 --python blender/bath_room.py

Built on lobby_room.py and library.py. Same conventions: metres, Z up, front toward -Y (= +Z in the game); plan positions are
(x, d), d = distance from the entrance = -z; inside `p.wall()` coordinates are (x right, y up, z toward the viewer).
PLAN_ONLY=1 checks the plan only, TRIM=0 leaves the unseen faces in. Original designs.

The moon has fallen through the roof into the pool, and the stars with it: they lie on the bottom and go on burning. Whoever
walks round it sees that it was a lamp all the time: brass behind, with a hook, and a little round door. The door stands open,
the seat inside is empty, and wet feet have gone from the ladder to a wardrobe. They did not come back.
"""
import json
import os
import shutil
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vault_kit as vk
import lobby_room as lob
from lobby_room import *

W, L, H = lib.W, lib.L, lib.H = 22.0, 32.0, 8.0
STEP = lib.STEP = .25
DRAFT = os.path.join(tempfile.gettempdir(), 'bath-room-draft')
BOTTLE, TEAL, CREAM_, AQUA = rgb('#1b4a40'), rgb('#2f7d74'), rgb('#cdc5a4'), rgb('#86bfae')
CORAL, GROUT, IRONP, SEA = rgb('#a5402c'), rgb('#2c3a34'), rgb('#a3b79c'), rgb('#0d2a30')
SKYC, CLOTH, WET, GLASS_ = rgb('#1f2f4c'), rgb('#d0c5a8'), rgb('#18211f'), rgb('#0e1d28')
STONE_ = rgb('#8f9a88')                    # the floor
BRONZE = rgb('#8c6d38')
COLD = np.array([.55, .95, .92])
F, IN = .26, 10.74                         # thickness of the walls, their face
A = 5.85                                   # the line of the columns
PX, KERB, P0, P1 = 5.6, .5, 5.3, 26.7      # half width of the pool, width of its kerb, its two ends
KX, K0, K1 = PX + KERB, P0 - KERB, P1 + KERB
WATER, BED = -.25, -1.5
EAVE, AX, AZ = 5.10, 5.75, 2.70            # where the glass begins, half its width, its rise
MOON, R, MZ = (3.5, 10.0), 1.9, .36        # where the moon lies, its radius, the height of its middle
HATCH_AZ, HATCH_EL = math.radians(24), math.radians(14)
CUB = 1.75                                 # depth of the changing cubicles, from the boundary


# ---------------------------------------------------------------- helpers
def stroke(p, path, wide, tone, z=.012):
    """A flat ribbon, drawn with a broad brush: `wide` is half its width, a number or a function of 0..1."""
    pts = [Vector(q) for q in path]; n = len(pts); left, right = [], []
    for i, q in enumerate(pts):
        a = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); w = wide(i / (n - 1)) if callable(wide) else wide
        left.append((q.x - a.y * w, q.y + a.x * w, z)); right.append((q.x + a.y * w, q.y - a.x * w, z))
    first = p.add(left + right, [tone] * (2 * n), False)
    for i in range(n - 1): p.tie((first + n + i, first + n + i + 1, first + i + 1, first + i), False)


def bar(p, pts, out, w, h, tone, ao=True):
    """An iron bar with three sides that are seen, `w` to each side of the line and `h` proud of it toward `out`."""
    pts = [Vector(q) for q in pts]; rows = []
    for i, q in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); o = Vector(out(i) if callable(out) else out); o = (o - along * o.dot(along)).normalized(); s = along.cross(o)
        rows.append(p.add([q + s * w, q + s * w + o * h, q - s * w + o * h, q - s * w], [tone * .7, tone * 1.15, tone * 1.15, tone * .7], ao))
    for a, b in zip(rows, rows[1:]):
        for k in range(3): p.tie((a + k, b + k, b + k + 1, a + k + 1))


def ringof(r, n, z=0.0, x=0.0, y=0.0): return [(x + r * math.cos(k / n * math.tau), y + r * math.sin(k / n * math.tau), z) for k in range(n)]
def hoop(p, r, thick, tone, n=8, sides=3): p.pipe([*ringof(r, n), ringof(r, n)[0]], thick, tone, sides)


def tiles(p, r, x0, x1, y0, y1, nx, ny, tone, z=.010, g=.007, bond=False):
    """Glazed tiles over their bed. No two come out of the kiln alike."""
    w, h = (x1 - x0) / nx, (y1 - y0) / ny
    for j in range(ny):
        off = .5 * w if bond and j % 2 else 0
        for i in range(nx + bool(off)):
            a, b = max(x0, x0 + i * w - off) + g, min(x1, x0 + (i + 1) * w - off) - g; y = y0 + j * h; t = (tone(i, j) if callable(tone) else tone) * r.uniform(.80, 1.12)
            if b - a > .04: p.face([(a, y + g, z), (b, y + g, z), (b, y + h - g, z), (a, y + h - g, z)], [t * .84, t * .92, t * 1.12, t * 1.04], False)


def waves(p, x0, x1, y, h, n, tone, z=.012):
    """The running wave of every bathing house."""
    w = (x1 - x0) / n
    for k in range(n): x = x0 + k * w; stroke(p, [(x + a * w, y + b * h) for a, b in ((-.02, .10), (.26, .26), (.44, .66), (.66, .90), (.90, .78), (.93, .50), (.78, .40), (.70, .54))], lambda t: h * (.17 * (1 - t) ** .8 + .045), tone, z)
    p.face([(x0, y, z - .002), (x1, y, z - .002), (x1, y + .16 * h, z - .002), (x0, y + .16 * h, z - .002)], tone, False)


def fish(p, x, y, s, tone, z=.012, way=1):
    q = lambda pts: [(x + way * a * s, y + b * s, z) for a, b in pts][::way]
    p.face(q([(.50, .02), (.40, .12), (.18, .20), (-.08, .16), (-.34, .03), (-.34, -.04), (-.08, -.14), (.18, -.17), (.40, -.09)]), tone, False)
    p.face(q([(-.30, 0), (-.56, .20), (-.50, .0), (-.58, -.18)]), tone * .8, False); p.face(q([(.10, .17), (.0, .30), (-.16, .24), (-.10, .14)]), tone * .75, False)
    p.face([(x + way * (.33 + .035 * math.cos(a)) * s, y + (.05 + .035 * math.sin(a)) * s, z + .002) for a in (k / 6 * math.tau for k in range(6))], BLACK, False)


# ---------------------------------------------------------------- the walls. Frame: the wall's face at y = 0, the viewer at -Y
def tilewall(p, a, b, r, roundels=()):
    """Bottle green below, cream above, the running wave, and a paler field under the ceiling: 4.45 m."""
    p.mat = 'tile'; line = [(a, 0), (b, 0)]; n = max(1, round((b - a) / .5))
    p.sweep(line, [(.07, 0, .6), (.07, .16, .9), (.03, .23, 1.5), (0, .25, 1.2)], BOTTLE, False)
    p.sweep(line, [(0, 1.16, .7), (.03, 1.18, 1.0), (.055, 1.25, 1.5), (.03, 1.32, 1.2), (0, 1.33, .8)], CORAL, False)
    p.sweep(line, [(0, 2.86, .7), (.025, 2.88, 1.2), (.025, 2.95, 1.0), (0, 2.97, 1.3)], GILT * .9, False); p.sweep(line, [(0, 3.42, .7), (.03, 3.44, 1.2), (.05, 3.50, 1.5), (0, 3.52, 1.3)], BOTTLE * 1.3, False)
    with p.wall():
        quad(p, a, b, .24, 4.46, 0, GROUT); m = max(1, round((b - a) / .335)); tiles(p, r, a, b, .25, 1.16, m, 3, BOTTLE * 1.1, bond=True, g=.005); tiles(p, r, a, b, 1.33, 2.86, m, 5, CREAM_ * .72, bond=True, g=.005)
        quad(p, a, b, 2.97, 3.42, .006, SEA * 1.3, False); waves(p, a, b, 3.01, .34, max(1, round((b - a) / .5)), CREAM_ * .85)
        tiles(p, r, a, b, 3.52, 4.45, m, 3, AQUA * .48, g=.005)
        for x in roundels:
            for q, z, t in ((.41, .013, GILT * .9), (.37, .015, SEA * 1.5)): p.face(ringof(q, 18, z, x, 3.985), t, False)
            fish(p, x, 3.99, .52, GILT * 1.15, .018, 1 if x * 7 % 2 < 1 else -1); stroke(p, [(x - .28 + .07 * k, 3.79 + .018 * (k % 2)) for k in range(9)], .012, CREAM_, .018)


def bay():
    """Four metres of the side: tiled wall, boarded ceiling over the walk, and the iron arch between two columns."""
    p = Piece('bay'); r = random.Random(5); inner = -(11 - A) + .085
    with p.moved((0, -F, 0)):
        tilewall(p, -2, 2, r, (0,))
        for s in (-1, 1): q = [(s * 1.86, 0), (s * 1.86, -.07), (s * 2.0, -.07)]; p.sweep(q[::s], [(.02, 0, .6), (.02, .24), (0, .27, 1.4), (0, 4.10, .9), (.03, 4.14, 1.5), (.03, 4.30, 1.0), (0, 4.45, 1.2)], TEAL * .75, False)
    p.mat = 'walnut'; y0, z0, y1, z1 = -F, 4.45, inner, 4.93; n = 8
    for k in range(n):
        a, b = k / n, (k + 1) / n; t = TEAL * (.34 if k % 2 else .42); up = lambda f: (y0 + (y1 - y0) * f, z0 + (z1 - z0) * f); aim(p, [(-2, *up(a)), (2, *up(a)), (2, *up(b)), (-2, *up(b))], t, (0, -2.5, 0))
    for x, w in ((-1.95, .05), (-1, .04), (0, .04), (1, .04), (1.95, .05)): bar(p, [(x, y0, z0), (x, y1, z1)], (0, 0, -1), w, .10, IRONP * .8)
    y = -(11 - A)
    p.sweep([(-2, y - .10), (2, y - .10)], [(-.10, 4.78, .6), (0, 4.78, .7), (.03, 4.80, 1.3), (.03, 4.86, 1.0), (0, 4.88, .8), (0, 5.0, .9), (.05, 5.04, 1.3), (.05, 5.11, 1.5), (-.12, 5.12, 1.2)], IRONP, False)
    p.sweep([(2, y + .10), (-2, y + .10)], [(-.10, 4.78, .6), (0, 4.78, .7), (.03, 4.80, 1.3), (.03, 4.86, 1.0), (0, 4.88, .8), (0, 5.0, .9)], IRONP, False)
    m = 10; arc = lambda q: [((1.82 + q) * math.cos(PI * k / m), 3.62 + (1.05 + q) * math.sin(PI * k / m)) for k in range(m + 1)]; lo, hi = arc(0), arc(.10)
    for k in range(m):
        for s in (-1, 1): aim(p, [(lo[k][0], y + s * .055, lo[k][1]), (lo[k + 1][0], y + s * .055, lo[k + 1][1]), (hi[k + 1][0], y + s * .055, hi[k + 1][1]), (hi[k][0], y + s * .055, hi[k][1])], IRONP * 1.05, (0, y + s * 9, 4))
        aim(p, [(lo[k][0], y - .055, lo[k][1]), (lo[k + 1][0], y - .055, lo[k + 1][1]), (lo[k + 1][0], y + .055, lo[k + 1][1]), (lo[k][0], y + .055, lo[k][1])], IRONP * .7, (0, y, 3))
    for s in (-1, 1):
        for x, z, q in ((1.655, 4.53, .215), (1.255, 4.635, .130)):
            with p.moved((s * x, y, z), (90, 0, 0)): hoop(p, q, .024, IRONP * 1.1, 8, 3)
    with p.wall((0, y - .101, 0)): [kite(p, -1.75 + .5 * k, 4.94, .002, .10, .035, GILT * 1.0) for k in range(8)]
    p.points = [Vector((min(2, max(-2, q.x)), q.y, q.z)) for q in p.points]
    return done(p, .4, .34, grime=.55)


def vault(t, o=0.0):
    """A point of the glass, x and height; `o` metres inside of it."""
    n = Vector((math.cos(t) / AX, math.sin(t) / AZ)).normalized(); return AX * math.cos(t) - n.x * o, EAVE + AZ * math.sin(t) - n.y * o
def roofz(x): return EAVE + AZ * math.sqrt(max(0, 1 - (x / AX) ** 2))


def column():
    """A cast-iron column with its two gas globes, and half of the rib that it carries. The pool is in front of it."""
    p = Piece('column'); t = IRONP
    p.sweep(rect(.36, .36), [(.02, 0, .6), (.02, .30), (0, .34, 1.4), (0, .50), (-.05, .55, 1.4)], BOTTLE * 1.1, cap=1.0)
    p.turn([(.125, .55, .8), (.130, .59, 1.4), (.100, .64, .8), (.112, .71, 1.3), (.095, .76, .8)], BRONZE, 10)
    p.turn([(.092, .80), (.092, 2.35, 1), (.082, 2.42, .9)], t, 10, flute=.12); p.turn([(.092, 2.42, .8), (.110, 2.46, 1.4), (.110, 2.50, 1.0), (.098, 2.53, .8), (.110, 2.57, 1.4), (.084, 2.62, .8)], BRONZE, 10); p.turn([(.080, 2.62), (.070, 3.42)], t, 10, flute=.12)
    p.turn([(.08, 3.42, .8), (.10, 3.46, 1.4), (.075, 3.50, .8), (.085, 3.62, .9), (.17, 3.80, 1.3), (.13, 3.83, .7)], BRONZE, 10, flute=.10); p.sweep(rect(.26, .26), [(.02, 3.82, .8), (.03, 3.86, 1.4), (0, 3.90), (0, 4.80, .9)], t)
    for s in (-1, 1):
        p.pipe([(0, 0, 2.52), (0, s * .20, 2.50), (0, s * .36, 2.60), (0, s * .38, 2.80)], .016, BRONZE, 4)
        with p.moved((0, s * .38, 2.80)): p.turn([(.02, 0), (.07, .02, 1.4), (.05, .05)], BRONZE, 7)
    p.mat = 'walnut'; n = 9; ts = [PI / 2 * k / n for k in range(n + 1)]; at = lambda t_, o: (0, vault(t_, o)[0] - A, vault(t_, o)[1])
    p.pipe([at(q, .06) for q in ts], .040, t * 1.05, 4); p.pipe([(0, -.08, 4.10), (0, -.20, 4.55)] + [at(q, .42) for q in ts], .034, t * 1.05, 4)
    for k in range(1, n):
        with p.moved(at((ts[k] + ts[k - 1]) / 2, .24), (0, 0, 0)), p.moved(rot=(90, 0, 90)): hoop(p, .125, .020, t * 1.1, 7, 3)
        p.pipe([at(ts[k], .06), at(ts[k], .42)], .018, t, 3)
    with p.moved((0, -A, 7.34), (180, 0, 0)): p.turn([(.09, -.05), (.10, .03, 1.4), (.03, .10), (.06, .18, 1.3), (0, .28, 1.5)], BRONZE, 6, arc=.5)
    return done(p, .35, .36, grime=.35)


def globes(name, lit):
    """The two glass globes of a column, burning or cold."""
    p = Piece(name)
    for s in (-1, 1):
        if lit: globe(p, 0, s * .38, 2.98, .135, 10)
        else:
            with p.moved((0, s * .38, 2.98)): p.turn([(.054, -.124, .8), (.105, -.085, .6), (.131, -.034, .5), (.132, .027, .8), (.108, .081, 1.2), (.061, .120, 1.6), (0, .135, 1.4)], rgb('#5b6f6c'), 10)
    return done(p, .1, 1, grime=0)


N_ = 12                                     # panes across the vault


def roof(name, hole_=False):
    """Four metres of glass vault. Its middle is the origin; x across the hall, y along it."""
    p = Piece(name); r = random.Random(9 if hole_ else 4); heart = (0, 0, 2.6); ys = [-2 + .8 * k for k in range(6)]; ang = [PI * k / N_ for k in range(N_ + 1)]
    P3 = lambda k, y, o=0.0: (vault(ang[k], o)[0], y, vault(ang[k], o)[1]); gone = lambda k, i: hole_ and 1 <= k <= 4 and (1 <= i <= 3 or r.random() < .55)
    lost = {(k, i) for k in range(N_) for i in range(5) if gone(k, i)}
    for k in range(N_):
        for i in range(5):
            q = [Vector(v) for v in (P3(k, ys[i]), P3(k, ys[i + 1]), P3(k + 1, ys[i + 1]), P3(k + 1, ys[i]))]; mid = sum(q, Vector()) / 4
            if (k, i) in lost:
                for e in range(4):  # what still sits in the frame, where the frame still sits
                    a, b = q[e], q[(e + 1) % 4]; edge = (e == 0 and k == 1) or (e == 2 and k == 4) or (e == 3 and i == 0) or (e == 1 and i == 4)
                    if edge:
                        for f, g in ((0, .28), (.28, .60), (.60, 1)):
                            if r.random() < .8: p.mat = 'glow-night'; aim(p, [a.lerp(b, f), a.lerp(b, g), a.lerp(b, r.uniform(f, g)).lerp(mid, r.uniform(.3, .8))], PAPER, heart, False)
                continue
            dark = r.random() < .11; p.mat = 'walnut' if dark else 'glow-night'; aim(p, [tuple(v) for v in q], GLASS_ * r.uniform(.6, 1.6) if dark else PAPER, heart, False)
            if r.random() < .30:  # moss in a corner
                p.mat = 'walnut'; a, b, c = (q[0], q[1], q[3]) if r.random() < .5 else (q[1], q[0], q[2]); s, u = r.uniform(.12, .3), r.uniform(.3, .8); drop_ = Vector((0, 0, -.006)); aim(p, [a + drop_, a.lerp(b, u) + drop_, a.lerp(c, s) + drop_], rgb('#1a2a1c'), heart, False)
    for _ in range(30):  # rain runs down the glass
        k, y, f = r.randrange(N_), r.uniform(-1.95, 1.95), r.uniform(.25, 1); i = min(4, int((y + 2) / .8))
        if (k, i) in lost: continue
        a, b = (Vector(P3(k + q, y, .006)) for q in ((0, 1) if k < N_ / 2 else (1, 0))); s = r.uniform(0, 1 - f); low, high = a.lerp(b, s), a.lerp(b, s + f); w = Vector((0, r.uniform(.004, .009), 0)); p.mat = 'walnut'; aim(p, [low - w, low + w, high], rgb('#8fb0c0'), heart, False)
    p.mat = 'walnut'; way = lambda pts: (lambda i: Vector(heart) - Vector((pts[i][0], 0, pts[i][2])))
    for i in range(1, 5):
        spans = [(0, N_)] if not hole_ else [(0, 1), (5, N_)]
        for a, b in spans: pts = [P3(k, ys[i]) for k in range(a, b + 1)]; bar(p, pts, way(pts), .020, .055, IRONP)
        if hole_:  # torn and bent down where it came through
            (x, y, z), (u, _, v) = P3(5, ys[i], .03), P3(1, ys[i], .03); f, g = r.uniform(.6, 1.15), r.uniform(.25, .6)
            p.pipe([(x, y, z), (x + .32, y + r.uniform(-.1, .1), z - .12), (x + .52, y + r.uniform(-.2, .2), z - .12 - f * .5), (x + .50 + r.uniform(-.2, .3), y + r.uniform(-.3, .3), z - .12 - f)], .024, IRONP * .9, 4)
            p.pipe([(u, y, v), (u - .06, y, v + .22), (u - .28, y + r.uniform(-.2, .2), v + .10), (u - .45, y + r.uniform(-.2, .2), v - g)], .024, IRONP * .9, 4)
    for k in range(1, N_):
        if hole_ and 2 <= k <= 4:
            x, _, z = P3(k, 0, .02)
            for s in (-1, 1): f = r.uniform(.25, .6); p.pipe([(x, s * 2, z), (x + .02, s * (2 - f * .6), z - .03), (x + r.uniform(-.1, .1), s * (2 - f), z - r.uniform(.15, .5))], .022, IRONP * .85, 4)
        else: x, _, z = P3(k, 0); bar(p, [(x, -2, z), (x, 2, z)], Vector((0, 0, 2.6)) - Vector((x, 0, z)), .020, .045, IRONP * .95)
    p.box((.20, 4, .12), (0, 0, EAVE + AZ - .05), IRONP * 1.1, 'TFB'); p.box((.10, 4, .06), (0, 0, EAVE + AZ - .13), GILT, 'TFB')
    if hole_:
        x0, x1 = 1.30, 5.72; top = 7.965; eye = (3.5, 0, 7.4); cx = MOON[0]
        for k in range(5): a, b = x0 + (x1 - x0) * k / 5, x0 + (x1 - x0) * (k + 1) / 5; aim(p, [(a + .008, -2, top), (b - .008, -2, top), (b - .008, 2, top), (a + .008, 2, top)], SKYC * (.62 if k % 2 else .48), (3.5, 0, 0), False)
        aim(p, [(x0, -2, top + .012), (x1, -2, top + .012), (x1, 2, top + .012), (x0, 2, top + .012)], BLACK * .5, (3.5, 0, 0), False)
        for q, z, t in ((1.80, .004, SKYC * .95), (1.72, .008, SKYC * 1.9), (1.60, .012, SKYC * 1.65)): aim(p, ringof(q, 30, top - z, cx, 0), t, (3.5, 0, 0), False)
        for a, q in ((.4, 1.95), (1.9, 1.98), (2.8, 2.0), (3.7, 1.9), (5.1, 1.96), (5.8, 1.9)): x, y = cx + q * math.cos(a), max(-1.9, min(1.9, q * math.sin(a))); aim(p, ringof(.05, 6, top - .01, min(x, 5.4), y), SKYC * 2.4, (3.5, 0, 0), False)
        xs = [x0 + (x1 - x0) * k / 10 for k in range(11)]
        for s in (-1, 1):
            for a, b in zip(xs, xs[1:]): aim(p, [(a, s * 1.995, roofz(a) - .02), (b, s * 1.995, roofz(b) - .02), (b, s * 1.995, top), (a, s * 1.995, top)], SKYC * .4, (3.5, 0, 7), False)
        for x in (x0, x1): aim(p, [(x, -2, roofz(x) - .1), (x, 2, roofz(x) - .1), (x, 2, top), (x, -2, top)], SKYC * .4, eye, False)
    return done(p, .5, .5, grime=.25, stand=False)


def endwall():
    """The wall with the door: the same tiles, a mosaic frame, and a half-round window with the night in it."""
    p = Piece('endwall'); r = random.Random(3); p.mat = 'tile'; e = 1.66; view = (0, 3, 9)
    with p.moved((0, -F, 0)):
        for s in (-1, 1):
            a, b = sorted((s * e, s * IN)); tilewall(p, a, b, r, [s * x for x in (3.75, 8.3)])
            with p.wall():
                p.face([(s * IN, 4.44, 0), (s * (A - .1), 4.44, 0), (s * (A - .1), 4.94, 0), (s * IN, 4.52, 0)][::-s], AQUA * .5)
                quad(p, *sorted((s * 1.2, s * e)), 0, 4.45, 0, DARK); p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], DARK)
            x = s * A; prof = [(.03, 0, .6), (.03, .40), (0, .46, 1.4), (0, 4.62, .95), (.03, 4.66, 1.5), (.03, 4.76, 1.0), (.07, 4.90, 1.4), (.07, 5.12, 1.1)]; p.sweep([(x - .22, 0), (x - .22, -.16), (x + .22, -.16), (x + .22, 0)], prof, TEAL * .75, False)
            with p.wall((x, -.162, 0)): p.sweep(rect(.26, 3.6, 0, 2.5), [(0, 0), (-.01, .014, 1.6), (-.03, .002, .7)], GILT * .9, cap=False); [fish(p, 0, y, .22, GILT * 1.1, .006, 1 if k % 2 else -1) for k, y in enumerate((1.1, 1.9, 2.7, 3.5, 4.1))]
            # the pillar beside the door, gold and coral mosaic
            x = s * 1.90; p.sweep([(x - .22, 0), (x - .22, -.12), (x + .22, -.12), (x + .22, 0)], [(.03, 0, .6), (.03, .30), (0, .36, 1.4), (0, 3.86, .95), (.03, 3.90, 1.5), (.06, 4.06, 1.3), (.06, 4.14, 1.0)], CORAL * .8, False)
            with p.wall((x, -.122, 0)):
                for k in range(9): y = .62 + .385 * k; kite(p, 0, y, .004, .15, .17, GILT * (1.1 if k % 2 else .75)); kite(p, 0, y, .006, .08, .10, SEA * 1.6)
        with p.wall():
            quad(p, -e, e, 3.5, 5.12, 0, SEA * 1.2); quad(p, *(-A, A), 4.44, 5.02, -.004, SEA * 1.2); p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)
            for x in (-5.55, 1.0): waves(p, x, x + 4.55, 4.56, .36, 9, AQUA * .9, .010)
            p.face([(.70 * math.cos(a), 4.22 + .72 * math.sin(a), .008) for a in (k / 14 * PI for k in range(15))], GILT * .8, False)
            for k in range(9): a, b = (k + .08) / 9 * PI, (k + .92) / 9 * PI; p.face([(.16 * math.cos(a), 4.24 + .16 * math.sin(a), .012), (.66 * math.cos(a), 4.24 + .66 * math.sin(a), .012), (.66 * math.cos(b), 4.24 + .66 * math.sin(b), .012), (.16 * math.cos(b), 4.24 + .16 * math.sin(b), .012)], (CORAL if k % 2 else CREAM_) * .9, False)
        p.sweep([(-2.25, 0), (2.25, 0)], [(0, 4.12, .7), (.12, 4.15, 1.2), (.15, 4.21, 1.5), (0, 4.24, 1.2)], GILT, False)
        p.mat = 'walnut'; p.sweep([(-A - .2, 0), (A + .2, 0)], [(0, 4.99, .7), (.06, 5.02, 1.2), (.10, 5.10, 1.4), (.12, 5.18, 1.6), (0, 5.20, 1.2)], IRONP, False)
        with p.wall():  # the window
            n = 14; el = lambda q, z, w=1: [(q * AX * math.cos(k / n * PI), 5.18 + (q * AZ - .06 * (q < 1)) * math.sin(k / n * PI), z) for k in range(n + 1)]
            a, b, c, d = el(1.012, 0), el(.86, 0), el(.56, 0), el(.24, 0); p.mat = 'tile'
            for k in range(n):
                for f, g in ((0, .5), (.5, 1)): u, v, w, x = (Vector(q) for q in (a[k], a[k + 1], b[k + 1], b[k])); aim(p, [u.lerp(v, f + .02), u.lerp(v, g - .02), x.lerp(w, g - .02), x.lerp(w, f + .02)], (CREAM_ * .75 if (2 * k + (f > 0)) % 2 else TEAL * .9) * r.uniform(.85, 1.1), view)
                q = [Vector(v) + Vector((0, 0, -.01)) for v in (a[k], a[k + 1], b[k + 1], b[k])]; aim(p, [tuple(v) for v in q], GROUT, view, False)
                for u, v in ((b, c), (c, d)):
                    odd = (k + (u is c)) % 3 == 1; p.mat = 'tile' if odd else 'glow-night'; aim(p, [Vector(w) - Vector((0, 0, .08)) for w in (u[k], u[k + 1], v[k + 1], v[k])], rgb('#123c3a') if odd else PAPER, view, False); p.mat = 'tile'
            aim(p, [Vector(q) - Vector((0, 0, .06)) for q in d], SEA * 1.6, view, False); p.mat = 'walnut'
            for k in range(0, n + 1): bar(p, [Vector(d[k]) - Vector((0, 0, .08)), Vector(b[k]) - Vector((0, 0, .08))], (0, 0, 1), .026, .08, IRONP)
            for q, w in ((b, .05), (c, .025), (d, .035)): bar(p, [Vector(v) - Vector((0, 0, .08)) for v in q], (0, 0, 1), w, .12, IRONP * 1.05)
        for s in (-1, 1):  # gas globes on both sides of the door
            with p.moved((s * 2.72, 0, 2.62)):
                with p.wall(): p.sweep([(0, -.30), (.09, -.12), (.10, .06), (.05, .22), (-.05, .22), (-.10, .06), (-.09, -.12)], [(0, 0), (0, .03, 1.1), (-.02, .05, 1.6)], GILT, cap=1.0)
                for q in (-1, 1):
                    p.pipe([(0, -.05, -.10), (q * .10, -.18, -.20), (q * .22, -.26, -.10), (q * .24, -.26, .04)], .018, GILT, 4)
                    with p.moved((q * .24, -.26, .04)): p.turn([(.02, 0), (.09, .025, 1.4), (.06, .06)], GILT, 8)
                    globe(p, q * .24, -.26, .25, .165, 10)
                p.mat = 'walnut'
    lamps = [((s * 2.72, -.75, 2.85), WARM, 1.1, 2.6) for s in (-1, 1)] + [((0, -1.4, 3.6), WARM, .35, 2.6)]
    return done(p, .4, .34, lamps, grime=.4, area=.02)


# ---------------------------------------------------------------- the ground: walks, kerb, pool. In the room's own frame
def edge_lines():
    """The four sides of the pool: function (u, out, z) -> point, u from 0 to the length of the side, and that length."""
    w, l = 2 * PX, P1 - P0
    def side(a, b, n): return (lambda u, o, z: (a[0] + (b[0] - a[0]) * u + n[0] * o, a[1] + (b[1] - a[1]) * u + n[1] * o, z))
    return [((PX, P0), (-PX, P0), (0, -1), w), ((-PX, P0), (-PX, P1), (-1, 0), l), ((-PX, P1), (PX, P1), (0, 1), w), ((PX, P1), (PX, P0), (1, 0), l)]


def medallion(p, x0, y0, s=1.0, z=.016):
    """A mosaic at the door: a moon over the waves. Somebody has prised the moon out, and the place was filled with plain cement."""
    n = 28; disc_ = lambda r, h: [(x0 + r * s * math.cos(k / n * math.tau), y0 + r * s * math.sin(k / n * math.tau), h) for k in range(n)]
    for r0, h, t in ((1.62, z, GILT * .8), (1.55, z + .002, BOTTLE * .9), (1.36, z + .004, GILT * .8), (1.30, z + .006, SEA * 1.4)): p.face(disc_(r0, h), t, False)
    for k in range(24): a = (k + .5) / 24 * math.tau; c, q = math.cos(a) * 1.455 * s, math.sin(a) * 1.455 * s; p.face([(x0 + c + .055 * math.cos(b), y0 + q + .055 * math.sin(b), z + .005) for b in (a, a + PI / 2, a + PI, a - PI / 2)], CREAM_ * .8 if k % 2 else CORAL, False)
    for j, (y, t) in enumerate(((-.98, AQUA * .5), (-.66, AQUA * .7), (-.34, AQUA * .9))):
        half = math.sqrt(1.24 ** 2 - y * y); m = max(3, round(half * 2 / .42)); w = 2 * half / m
        for k in range(m): x = -half + k * w; stroke(p, [(x0 + (x + a * w) * s, y0 + (y + b * .24) * s) for a, b in ((0, .1), (.3, .28), (.5, .8), (.75, .95), (.95, .7), (.8, .45))], lambda q: .050 * (1.1 - q), t, z + .010)
    p.face([(x0 + (.10 + .47 * math.cos(a)) * s, y0 + (.52 + .47 * math.sin(a)) * s, z + .009) for a in (k / 20 * math.tau for k in range(20))], rgb('#6d6a5e') * .7, False)
    for a, b in ((-.75, .35), (-.5, .92), (.82, .28), (.72, .85), (-.95, .02)): p.face([(x0 + (a + (.09 if k % 2 == 0 else .036) * math.cos(k * PI / 5 + PI / 2)) * s, y0 + (b + (.09 if k % 2 == 0 else .036) * math.sin(k * PI / 5 + PI / 2)) * s, z + .010) for k in range(10)], GILT * 1.1, False)


def puddle_(p, x, y, z, r_, seed, tone, n):
    """Standing water with a round, uneven shore."""
    p.face([(x + r_ * q * math.cos(a), y + r_ * q * .8 * math.sin(a), z) for a, q in ((k / n * math.tau, 1 + .55 * fuzz(math.cos(k / n * math.tau) * .9 + seed, math.sin(k / n * math.tau) * .9, seed)) for k in range(n))], tone, False)


def footprint(p, x, y, turn, left, tone=WET, z=.0215, s=1.0):
    """The wet print of a bare foot, toes toward +Y."""
    m = -1 if left else 1
    with p.moved((x, y, z), (0, 0, turn)):
        p.face([(m * a * s, b * s, 0) for a, b in ((-.035, -.125), (.0, -.14), (.034, -.12), (.036, -.05), (.034, .02), (.050, .07), (.030, .105), (-.045, .11), (-.052, .06), (-.012, .0), (-.030, -.06))][::m], tone, False)
        for k, (a, b, q) in enumerate(((-.040, .140, .020), (-.012, .150, .015), (.012, .145, .013), (.032, .133, .012), (.049, .115, .011))): p.face([(m * (a + q * math.cos(i * PI / 2.5)) * s, (b + q * 1.2 * math.sin(i * PI / 2.5)) * s, 0) for i in range(5)][::m], tone, False)


def walk(name, w, l, nx, ny, ends):
    """A length of floor: worn octagons with small dark stones between them, a dark border along both long sides."""
    p = Piece(name); p.mat = 'tile'; r = random.Random(nx); g = .005; dx, dy = w / nx, l / ny; p.face([(x, y, .001) for x, y in rect(w, l)], GROUT * .7, False)
    for i in range(nx):
        for j in range(ny):
            x, y = -w / 2 + (i + .5) * dx, -l / 2 + (j + .5) * dy; border = (i in (0, nx - 1) if ends == 'x' else j in (0, ny - 1)); a, b = dx / 2 - g, dy / 2 - g
            t = BOTTLE * .95 if border else (STONE_ if (i + j) % 2 else STONE_ * .80); t = t * r.uniform(.78, 1.10) * (1 + .55 * fuzz(x * .7, y * .7, nx))
            p.face([(x - a, y - b, .006), (x + a, y - b, .006), (x + a, y + b, .006), (x - a, y + b, .006)], [t * r.uniform(.88, 1.08) for _ in range(4)], False)
            if border:
                if (i + j) % 2: k = .11; p.face([(x, y - k, .009), (x + k, y, .009), (x, y + k, .009), (x - k, y, .009)], GILT * .50, False)
            elif 0 < i and 0 < j and not (i == 1 and ends == 'x') and not (j == 1 and ends == 'y'): k = .098; u, v = x - dx / 2, y - dy / 2; p.face([(u, v - k, .009), (u + k, v, .009), (u, v + k, .009), (u - k, v, .009)], (CORAL * .75 if (i + j) % 6 == 0 else TEAL * .42) * r.uniform(.8, 1.1), False)
    return done(p, .1, 1, grime=.55)


def ground():
    p = Piece('ground'); p.mat = 'tile'; r = random.Random(12)
    for d0, d1 in ((0, F), (L - F, L)): p.face([(-1.25, d0, .004), (1.25, d0, .004), (1.25, d1, .004), (-1.25, d1, .004)], BOTTLE * .8, False)
    medallion(p, 0, 2.55)
    # The kerb, the wall of the pool and its bottom.
    prof = [(.50, .0, .6), (.485, .095, 1.0), (.43, .125, 1.35), (.12, .125, 1.1), (.03, .10, 1.3), (.0, .05, 1.0), (.0, -.10, .8)]
    for a, b, n, long in edge_lines():
        u = (Vector(b) - Vector(a)).normalized(); m = round(long / .62); at = lambda s, o, z: (a[0] + u.x * s + n[0] * o, a[1] + u.y * s + n[1] * o, z)
        for k in range(m):
            s0, s1 = long * k / m, long * (k + 1) / m; t = CREAM_ * .82 * r.uniform(.82, 1.08); e = lambda s, o: s + (-o if k == 0 and s == s0 else o if k == m - 1 and s == s1 else .006 if s == s0 else -.006)
            rows = [p.add([at(e(s0, o), o, z), at(e(s1, o), o, z)], [t * f * (1 if z > .02 else .8)] * 2) for o, z, f in prof]
            for q0, q1 in zip(rows, rows[1:]): p.tie((q1, q1 + 1, q0 + 1, q0))
            for z0, z1, tone in ((-.10, -.34, BOTTLE * 1.2), (-.34, -.92, AQUA * .62), (-.92, BED, AQUA * .45)): t = tone * r.uniform(.85, 1.1); p.face([at(s0 + .005, 0, z1 + .01), at(s1 - .005, 0, z1 + .01), at(s1 - .005, 0, z0), at(s0 + .005, 0, z0)], t, False)
            if k % 2: q = (s0 + s1) / 2; p.face([at(q + dx, .275 + dy, .1265) for dx, dy in ((-.10, 0), (0, -.07), (.10, 0), (0, .07))], TEAL * .9, False)
        for o0, z0, o1, z1 in ((.49, .0, .43, .118), (.43, .118, .1, .118), (.1, .118, .004, .06), (.004, .06, .004, BED - .03)): p.face([at(-o1, o1, z1), at(long + o1, o1, z1), at(long + o0, o0, z0), at(-o0, o0, z0)], GROUT * .6, False)
    p.face([(-PX - .1, P0 - .1, BED), (PX + .1, P0 - .1, BED), (PX + .1, P1 + .1, BED), (-PX - .1, P1 + .1, BED)], GROUT * .8, False); mx, my = 10, 20
    for i in range(mx):
        for j in range(my):
            a, b, c, d = -PX + 2 * PX * i / mx, -PX + 2 * PX * (i + 1) / mx, P0 + (P1 - P0) * j / my, P0 + (P1 - P0) * (j + 1) / my; t = (AQUA * .85 if (i + j) % 2 else AQUA * .68) * r.uniform(.9, 1.1); p.face([(a + .008, c + .008, BED + .004), (b - .008, c + .008, BED + .004), (b - .008, d - .008, BED + .004), (a + .008, d - .008, BED + .004)], t, False)
    for x in (-3.73, 0, 3.73): p.face([(x - .13, P0 + 1.9, BED + .008), (x + .13, P0 + 1.9, BED + .008), (x + .13, P1 - 1.0, BED + .008), (x - .13, P1 - 1.0, BED + .008)], SEA, False)
    for k in range(15):  # the bottom is cracked where it struck
        a = k * 2.4; q0, q1 = 1.0, r.uniform(1.7, 2.9); c, s = math.cos(a), math.sin(a); w = r.uniform(.04, .10); bend_ = r.uniform(-.3, .3)
        x, y = MOON[0] + q1 * c - s * bend_, MOON[1] + q1 * s + c * bend_
        if abs(x) < PX - .1: p.face([(MOON[0] + q0 * c + s * w, MOON[1] + q0 * s - c * w, BED + .010), (x, y, BED + .010), (MOON[0] + q0 * c - s * w, MOON[1] + q0 * s + c * w, BED + .010)], BLACK, False)
    # Broad steps go down at the near end, between two brass rails.
    for k, z in enumerate((-.10, -.37, -.66, -.95, -1.24)):
        d0, d1 = P0 + .38 * k, P0 + .38 * (k + 1); t = CREAM_ * .80 * (1 - .05 * k)
        for q in range(5): x0, x1 = -2.4 + .96 * q + .005, -2.4 + .96 * (q + 1) - .005; p.face([(x0, d0, z), (x1, d0, z), (x1, d1, z), (x0, d1, z)], t * r.uniform(.85, 1.05), False); p.face([(x1, d1, z), (x0, d1, z), (x0, d1, z - .30), (x1, d1, z - .30)][::-1], t * .6, False)
        p.face([(-2.4, d1 - .075, z + .003), (2.4, d1 - .075, z + .003), (2.4, d1 - .01, z + .003), (-2.4, d1 - .01, z + .003)], TEAL * .8, False)
        for s in (-1, 1): aim(p, [(s * 2.4, P0, z), (s * 2.4, d1, z), (s * 2.4, d1, BED), (s * 2.4, P0, BED)], t * .6, (s * 9, P0 + 1, -1), False)
    # Wet feet: up the ladder, over the walk, into the wardrobe.
    way = [(6.36, 13.05), (6.86, 13.20), (7.36, 13.44), (7.86, 13.62), (8.36, 13.84), (8.82, 13.93)]
    for k, (x, y) in enumerate(way):
        a = math.degrees(math.atan2(*(Vector(way[min(k + 1, 5)]) - Vector(way[max(0, k - 1)])))); s = 1 if k % 2 else -1; c = math.radians(a); footprint(p, x + s * .09 * math.cos(c), y - s * .09 * math.sin(c), -a, k % 2 == 0, s=1.25); puddle_(p, x + s * .07, y - .02, .019, .11, k + 3, WET * 2.4, 10)
    for x, y, q, k in ((6.45, 12.95, .42, 1), (9.05, 14.0, .36, 2), (-6.75, 8.3, .5, 3), (-7.3, 8.75, .25, 4), (7.0, 6.2, .45, 5), (-2.5, 28.2, .5, 6), (3.0, 4.1, .40, 7), (6.7, 21.5, .5, 8), (-3.4, 2.0, .34, 9), (8.2, 9.8, .4, 10)): puddle_(p, x, y, .012, q, k, rgb('#4a5a52') * .9, 20); puddle_(p, x + .03, y - .02, .015, q * .72, k, rgb('#33433e') * .9, 18)
    # Brass: rails of the steps, two ladders.
    p.mat = 'brass'
    for s in (-1, 1): p.pipe(curve([(s * 2.52, P0 - .30, .12), (s * 2.52, P0 - .30, .80), (s * 2.52, P0 - .05, 1.02), (s * 2.52, P0 + .55, .78), (s * 2.52, P0 + 1.55, .04), (s * 2.52, P0 + 1.72, -.4), (s * 2.52, P0 + 1.75, BED)], 3), .028, BRASS * 1.2, 6)
    for x, d in ((PX, 12.95), (-PX, 24.6), (PX, 23.2), (-PX, 7.6)):
        s = 1 if x > 0 else -1
        for o in (-.24, .24): p.pipe(curve([(x + s * .34, d + o, .12), (x + s * .34, d + o, .78), (x + s * .14, d + o, .98), (x - s * .10, d + o, .80), (x - s * .10, d + o, -.2), (x - s * .10, d + o, -1.2)], 3), .023, BRASS * 1.2, 6)
        for z in (-.02, -.32, -.64, -.96): p.box((.10, .48, .035), (x - s * .10, d, z), BRASS, '')
    p.mat = 'tile'
    return done(p, .2, .8, grime=.30, stand=False)


# ---------------------------------------------------------------- the moon
def frame3():
    """Axes of the moon: x and y across, z out of its door."""
    z = Vector((math.sin(HATCH_AZ) * math.cos(HATCH_EL), math.cos(HATCH_AZ) * math.cos(HATCH_EL), math.sin(HATCH_EL))); x = Vector((0, 0, 1)).cross(z).normalized(); return Matrix((x, z.cross(x), z)).transposed()


SEAM, DOOR = math.radians(82), math.asin(.62 / R)
MARIA = [(-.36, .40, .27, 1.0), (.10, .46, .20, .9), (.40, .22, .20, 1.0), (.47, -.08, .13, .8), (-.60, .02, .22, .9), (-.33, -.08, .14, .6), (.16, .10, .13, .7), (-.18, -.52, .17, .55), (.70, .33, .10, .9)]
CRATERS = [(-.06, -.74, .13), (.34, -.46, .10), (-.46, -.40, .085), (.05, -.30, .07), (.60, -.38, .07), (-.10, .17, .055), (.30, .66, .06), (-.74, -.28, .06), (-.62, .55, .05), (.20, -.62, .05), (.48, .50, .045), (-.28, -.70, .05), (.72, .05, .05)]


def moon():
    p = Piece('moon'); M = frame3(); eye = Vector((-MOON[0], 1.2 - MOON[1], .75)).normalized(); right = eye.cross(Vector((0, 0, 1))).normalized() * -1; up = right.cross(-eye).normalized() * 1
    if up.z < 0: up = -up
    if right.x < 0: right = -right
    seen = lambda u: (u.dot(right), u.dot(up), u.dot(eye))
    def light(u):
        """How bright the glass is there: seas, their ragged shores, and darker toward the rim."""
        a, b, c = seen(u); k = sum(w * math.exp(-((a - x) ** 2 + (b - y) ** 2) / (.98 * q) ** 2) for x, y, q, w in MARIA) if c > 0 else 0
        return .96 - .74 * min(1.05, k) + .30 * noise.fractal(u * 2.4 + Vector((3, 9, 1)), 1.0, 2.0, 4) + .10 * noise.noise(u * 9) - .62 * smooth((.58 - c) / .62)
    cuts, names = (.33, .64), ('glow-mare', 'glow-haze', 'glow-pearl')
    nt, nf = 25, 48; rows = [[M @ Vector((math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t))) for f in (k / nf * math.tau for k in range(nf))] for t in (SEAM + (PI - SEAM) * j / nt for j in range(nt + 1))]
    val = [[light(u) for u in row] for row in rows]
    def split(tri, level=0):
        """Cuts a triangle along the shores."""
        for i, name in enumerate(names):
            lo, hi = (-9, *cuts)[i], (*cuts, 9)[i]; poly = tri
            for lim, sign in ((lo, 1), (hi, -1)):
                out = []
                for (q, v), (s, w) in zip(poly, poly[1:] + poly[:1]):
                    if sign * (v - lim) >= 0: out.append((q, v))
                    if (sign * (v - lim) >= 0) != (sign * (w - lim) >= 0): out.append((q.lerp(s, (lim - v) / (w - v)), lim))
                poly = out
                if len(poly) < 3: break
            if len(poly) > 2: p.mat = name; p.face([tuple(q * R) for q, _ in poly], PAPER, False)
    for j in range(nt):
        for k in range(nf):
            i = (k + 1) % nf; a, b, c, d = ((rows[y][x], val[y][x]) for y, x in ((j, k), (j + 1, k), (j + 1, i), (j, i)))
            if j < nt - 1: split([a, b, c])
            split([a, c, d])
    for a, b, q in CRATERS:
        c = math.sqrt(max(0, 1 - a * a - b * b)); n = (right * a + up * b + eye * c).normalized(); s = n.orthogonal().normalized(); t = n.cross(s); m = 14 if q > .06 else 10; low = light(n) < .5
        put = lambda rr, h: [tuple((n + (s * math.cos(i / m * math.tau) + t * math.sin(i / m * math.tau)) * rr).normalized() * (R + h)) for i in range(m)]
        o, i1, i2, fl = put(q * 1.25, .003), put(q, .030), put(q * .80, .012), put(q * .78, .010)
        for ring0, ring1, mat in ((o, i1, 'glow-pearl' if low else 'glow-haze'), (i1, i2, 'glow-pearl')):
            p.mat = mat
            for k in range(m): f = [ring0[k], ring0[(k + 1) % m], ring1[(k + 1) % m], ring1[k]]; aim(p, f, PAPER, tuple(n * 9), False)
        p.mat = 'glow-mare' if not low else 'glow-haze'; aim(p, fl, PAPER, tuple(n * 9), False)
    # Behind: brass plates, riveted. Where the glass begins it sits in a narrow frame.
    p.mat = 'brass'; g = BRASS * .62
    with Within(p, M.to_4x4()):
        at = lambda t, f, o: ((R + o) * math.sin(t) * math.cos(f), (R + o) * math.sin(t) * math.sin(f), (R + o) * math.cos(t)); e = SEAM + .42; m = 36
        for k in range(m): f0, f1 = k / m * math.tau, (k + 1) / m * math.tau; p.face([at(e - .009, f0, .012), at(e + .009, f0, .012), at(e + .009, f1, .012), at(e - .009, f1, .012)], BRASS * .8, False)
        for k in range(12):
            f = (k + .5) / 12 * math.tau
            for t0, t1 in ((SEAM, SEAM + .14), (SEAM + .14, SEAM + .28), (SEAM + .28, e)): p.face([at(t0, f - .009, .012), at(t1, f - .009, .012), at(t1, f + .009, .012), at(t0, f + .009, .012)], BRASS * .8, False)
    with Within(p, M.to_4x4()):
        sph = lambda t, f, o=0.0: ((R + o) * math.sin(t) * math.cos(f), (R + o) * math.sin(t) * math.sin(f), (R + o) * math.cos(t)); n = 24; ts = [DOOR, .52, .82, 1.13, SEAM]
        for j, (t0, t1) in enumerate(zip(ts, ts[1:])):
            for k in range(n):
                f0, f1 = k / n * math.tau, (k + 1) / n * math.tau; q = g * (.82 + .30 * (((k // 3) * 7 + j // 2 * 5) % 4) / 3); p.face([sph(t0, f0), sph(t1, f0), sph(t1, f1), sph(t0, f1)], [q * 1.1, q * .85, q * .85, q * 1.1])
        for t, w, h in ((SEAM, .055, .055), (.82, .028, .018), (DOOR + .035, .045, .05)):
            m = 32; q = [[sph(t + a, k / m * math.tau, o) for k in range(m)] for a, o in ((-w, 0), (-w * .8, h), (w * .8, h), (w, 0))]
            for a, b, f in zip(q, q[1:], (.8, 1.3, 1.0)): [p.face([a[k], b[k], b[(k + 1) % m], a[(k + 1) % m]], BRASS * .85 * f) for k in range(m)]
        for t, m, o in ((SEAM - .10, 32, 0), (.82 - .06, 20, 0), (.82 + .06, 20, 0), (DOOR + .035, 14, .05)):
            for k in range(m):
                c = Vector(sph(t, (k + .5) / m * math.tau, o)); u = c.normalized(); s = u.orthogonal().normalized() * .026; v = u.cross(s); q = [c + s, c + v, c - s, c - v]; [p.face([q[i], q[(i + 1) % 4], c + u * .022], BRASS * (1.5 if i % 2 else .9), False) for i in range(4)]
        for k in range(8):
            f = k / 8 * math.tau; w = .022
            for t0, t1 in zip(ts, ts[1:]): p.face([sph(t0, f - w / math.sin(t0) / R, .012), sph(t1, f - w / math.sin(t1) / R, .012), sph(t1, f + w / math.sin(t1) / R, .012), sph(t0, f + w / math.sin(t0) / R, .012)], BRASS * .9, False)
        # Inside: a round cabin, quilted, with one seat.
        p.mat = 'walnut'; m = 20; z0 = R * math.cos(DOOR) + .04; q = [[(rr * math.cos(k / m * math.tau), rr * math.sin(k / m * math.tau), z) for k in range(m)] for rr, z in ((.60, z0), (.60, 1.55), (.86, 1.42), (.92, .95), (.80, .55), (.45, .40), (0, .36))]
        for i, (a, b) in enumerate(zip(q, q[1:])):
            for k in range(m): t = (BRASS * .8 if i == 0 else WINE * (1.35 if (k + i) % 2 else .95)); f = [a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]]; p.face(f if i < 5 else f[:3], t, i == 0)
        for k in range(8): a = (k + .5) / 8 * math.tau; p.pipe([(.88 * math.cos(a), .88 * math.sin(a), 1.2), (.62 * math.cos(a), .62 * math.sin(a), .52)], .012, GILT, 3)
        p.box((.86, .30, .62), (0, -.56, 1.0), WOOD * 1.2, 'D'); p.sweep(rect(.80, .10, 0, -.36), [(0, .72, .8), (.02, .76, 1.2), (.02, 1.24, 1.0), (-.02, 1.29, 1.3)], WINE * 1.6, cap=1.2)
        p.sweep(rect(.62, .60, 0, .06), [(0, .52, .7), (.02, .60, 1.1), (-.04, .68, 1.5), (-.16, .64, .9)], WINE * 1.7, cap=1.0); p.box((.26, .03, .20), (.60, -.02, 1.02), WOOD * 1.5, '')
        with p.moved((.60, .0, 1.02), (-90, 0, 0)): p.turn([(.035, 0, .8), (.055, .008, 1.4), (.02, .012), (.036, .06, 1.4), (.03, .055, .6), (0, .045, .4)], PAPER * 1.2, 8)
        with p.moved((-.58, .12, 1.0), (0, 40, 0)): p.pipe([(0, -.2, 0), (0, .10, 0)], .018, BRASS, 5); p.turn([(0, -.05), (.045, 0, 1.4), (0, .05)], CORAL * 1.4, 6)
        p.pipe([(0, .74, .8), (0, .60, .8), (0, .52, .8)], .015, BRASS, 4); p.mat = 'glow-lamp'
        with p.moved((0, .46, .8), (90, 0, 0)): p.turn([(0, -.09), (.07, -.05), (.085, .0), (.05, .07), (0, .08)], PAPER, 8)
        # The ladder of whoever kept the lamp, and the cock of the gas.
        p.mat = 'brass'
        for y in (-.86, -1.10, -1.34, -1.58):
            t = math.asin(min(.99, abs(y) / R)); z = math.sqrt(R * R - y * y); p.pipe([(-.20, y, z - .02), (-.20, y, z + .12), (.20, y, z + .12), (.20, y, z - .02)], .020, BRASS * 1.1, 5)
        with p.moved(sph(.80, math.radians(38), 0)), p.moved(rot=(0, 0, 38)), p.moved(rot=(0, math.degrees(.80), 0)):
            p.turn([(.12, 0, .8), (.13, .03, 1.4), (.06, .06), (.05, .24, 1), (.08, .26, 1.4), (.08, .32), (.03, .33)], BRASS, 10); p.pipe([(-.17, 0, .37), (.17, 0, .37)], .022, BRASS * 1.3, 5); p.pipe([(.04, 0, .15), (.30, .05, .16), (.42, .06, .02), (.46, .08, -.25)], .035, BRASS * .8, 6)
    # The eye by which it hung, and what is left of the chain.
    top = Vector((-.05, .16, 1)).normalized(); s = Vector((1, 0, 0)); q = top * R
    with p.moved(tuple(q)):
        p.turn([(.24, -.05, .7), (.24, .03, 1.2), (.16, .06, 1.4), (.09, .10), (.07, .20, 1.2), (0, .22, 1.3)], BRASS, 12)
        with p.moved((0, 0, .34), (90, 0, 20)): hoop(p, .15, .035, BRASS * 1.2, 12, 6)
    line = [q + Vector((-.06, -.03, .46)), Vector((-.44, -.36, 1.86)), Vector((-.86, -.62, 1.62)), Vector((-1.16, -.92, 1.22)), Vector((-1.32, -1.10, .78)), Vector((-1.36, -1.20, .30)), Vector((-1.38, -1.26, -.20)), Vector((-1.40, -1.35, -.70))]
    path_ = [v if v.length > R + .055 else v.normalized() * (R + .055) for v in curve(line, 5)]; walk = [path_[0]]; far = 0
    for a, b in zip(path_, path_[1:]):
        far += (b - a).length
        if far > .20: walk.append(b); far = 0
    for k, (a, b) in enumerate(zip(walk, walk[1:])): chainlink(p, a, b, k)
    p.mat = 'walnut'
    lamps = [((M @ Vector((0, .30, 1.1))), WARM, .55, 1.5)]
    return share(done(p, .35, .34, lamps, grime=.25, stand=False))


def share(obj):
    """One corner per place for the glass of the moon: it is round, and the file stays small."""
    old = obj.data; mat = np.zeros(len(old.vertices), int); first, back, keep = {}, {}, []
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    glass = {i for i, m in enumerate(old.materials) if m.name in ('glow-pearl', 'glow-haze', 'glow-mare')}
    for v in old.vertices:
        key = (*(round(c * 1500) for c in v.co), int(mat[v.index])) if mat[v.index] in glass and abs(v.co.length - R) < .002 else v.index
        if key not in first: first[key] = len(keep); keep.append(v.index)
        back[v.index] = first[key]
    faces, mats, smooth_ = [], [], []
    for f in old.polygons:
        loop = [back[v] for v in f.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index); smooth_.append(f.use_smooth or f.material_index in glass)
    col = np.empty(len(old.vertices) * 4); old.color_attributes['Col'].data.foreach_get('color', col); mesh = bpy.data.meshes.new('moon_s'); mesh.from_pydata([old.vertices[v].co[:] for v in keep], [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', smooth_); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', col.reshape(-1, 4)[keep].ravel()); mesh.color_attributes.active_color = layer; obj.data = mesh; return obj


def chainlink(p, a, b, k, thick=.022):
    a, b = Vector(a), Vector(b); d = (b - a); u = d.normalized(); s = u.orthogonal().normalized(); s = s if k % 2 else u.cross(s); m = (a + b) / 2; l = d.length * .5 + .035; w = .058
    p.pipe([m + u * x + s * y for x, y in ((-l, 0), (-l * .6, w), (l * .6, w), (l, 0), (l * .6, -w), (-l * .6, -w), (-l, 0))], thick, BRASS * (1.0 if k % 2 else .8), 4)


def hatchdoor():
    """The moon's little round door. It hangs on its hinge and moves a little."""
    p = Piece('hatchdoor_leaf'); p.mat = 'brass'; p.pipe([(0, 0, -.22), (0, 0, .22)], .030, BRASS, 6); n = 20; c = .66
    ring = [(c + .61 * math.cos(k / n * math.tau), .61 * math.sin(k / n * math.tau)) for k in range(n)]
    with p.wall((0, .03, 0)): p.sweep(ring, [(0, 0, .8), (.01, .02, 1.0), (0, .06, 1.4), (-.06, .07, 1.2), (-.08, .05, .8)], BRASS * .9, cap=.62); hole(p, c, 0, .056, .34, BLACK); p.pipe([(c - .36, -.10, .06), (c - .36, -.10, .12), (c - .36, .14, .12), (c - .36, .14, .06)], .018, BRASS * 1.4, 5)
    with p.moved(rot=(0, 0, 180)), p.moved((-2 * c, 0, 0)), p.wall((0, .03, 0)): p.sweep(ring, [(0, 0, .8), (0, .02, 1.0), (-.05, .03, 1.2)], BRASS * .8, cap=False); p.face([(c + (x - c) * .92, y * .92, .032) for x, y in ring], WINE * 1.3); p.sweep([(c + (x - c) * .55, y * .55) for x, y in ring], [(.02, .032), (0, .055, 1.4), (-.02, .032, .8)], GILT, cap=False)
    for z in (-.18, .18): p.box((.16, .05, .05), (.06, 0, z), BRASS * 1.2, '')
    return done(p, .2, .5, grime=.2, stand=False)


def shaft():
    """The light that goes up from the moon to the hole it came through."""
    p = Piece('shaft'); p.mat = 'glow-shaft'; alpha = []
    for k in range(3):
        a = k * PI / 3 + .4; s = Vector((math.cos(a), math.sin(a), 0)); rows = []
        for z, w, f in ((1.0, 1.75, 0), (2.4, 1.62, .9), (4.6, 1.72, .55), (7.3, 1.85, .12)): rows.append(p.add([s * w * u + Vector((0, 0, z)) for u in (-1, -.35, .35, 1)], [PAPER] * 4, False)); alpha += [f * g for g in (0, 1, 1, 0)]
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(3): p.tie((r0 + i, r0 + i + 1, r1 + i + 1, r1 + i))
    obj = p.build(.1)
    for i, a in enumerate(alpha): obj.data.color_attributes['Col'].data[i].color = (1, 1, 1, a)
    return obj


def chain():
    """What is left hanging out of the sky: a hook, some links, and a few stars that have held on by their threads."""
    p = Piece('chain_part'); p.mat = 'brass'; z = -.04; p.turn([(.17, .02, 1.2), (.15, -.05, 1.0), (.06, -.08), (.05, -.16, 1.2), (0, -.17)], BRASS, 10)
    for k in range(8): chainlink(p, (0, 0, z), (0, 0, z - .19), k, .021); z -= .19
    p.pipe([(0, 0, z), (.05, 0, z - .08), (.13, 0, z - .06), (.15, 0, z + .05)], .021, BRASS * 1.2, 5)
    for k, (x, y, long, s) in enumerate(((-1.25, -1.1, 1.75, .17), (1.15, -1.25, 2.35, .15), (-.55, 1.35, 2.05, .16), (1.35, .75, 1.55, .14), (-1.45, .55, 1.25, .13), (.45, -1.55, 1.30, .13))):
        p.mat = 'brass'; p.pipe([(x, y, -.02), (x, y, -long)], .005, CREAM_ * .8, 3); p.mat = 'glow-star'
        for turn in (0, 180):
            with p.moved((x, y, -long - s), (0, 0, 25 * k + turn)), p.wall(): five(p, 0, 0, 0, s, .04)
    return done(p, .2, .6, grime=0, stand=False)


def five(p, x, y, z, s, h):
    """A five-pointed star, raised in its middle."""
    ring = [(x + s * (1 if k % 2 == 0 else .42) * math.sin(k * PI / 5), y + s * (1 if k % 2 == 0 else .42) * math.cos(k * PI / 5), z) for k in range(10)]
    for k in range(10): aim(p, [ring[k], ring[(k + 1) % 10], (x, y, z + h)], PAPER, (x, y, z + 9), False)


def star():
    p = Piece('star'); p.mat = 'glow-star'; five(p, 0, 0, .02, .17, .05); return done(p, .1, 1, grime=0, stand=False)


# ---------------------------------------------------------------- the changing cubicles
def striped(p, x0, x1, y0, y1, folds, seed, z=.0, sag=0.0, a=CORAL * .95, b=CLOTH * .95):
    """Striped cloth on rings, in wall coordinates. `sag` lifts one lower corner."""
    r = random.Random(seed); n = folds * 2; rows = []; deep = [r.uniform(.02, .055) for _ in range(n + 1)]
    for v in (0, .5, 1):
        row = []
        for i in range(n + 1): u = i / n; row.append((x0 + (x1 - x0) * u + .010 * math.sin(i * 2.3 + v * 3), y1 + (y0 + sag * u - y1) * v, z + (deep[i] if i % 2 else -deep[i] * .4) * (.5 + .7 * v)))
        rows.append(row)
    for up, low, v in ((rows[0], rows[1], 0), (rows[1], rows[2], 1)):
        for i in range(n): t = a if (i // 2) % 2 else b; s, q = (.62, 1.15) if i % 2 == 0 else (1.15, .62); p.face([low[i], low[i + 1], up[i + 1], up[i]], [t * s * (.85 - .15 * v), t * q * (.85 - .15 * v), t * q, t * s])


def bathing_dress(p, x, y, z, tone, trim):
    """A striped bathing costume on its hook, in wall coordinates."""
    pts = [(-.10, 0), (.10, 0), (.21, -.10), (.17, -.19), (.13, -.15), (.13, -.42), (.18, -.72), (.03, -.72), (0, -.52), (-.03, -.72), (-.18, -.72), (-.13, -.42), (-.13, -.15), (-.17, -.19), (-.21, -.10)]
    p.face([(x + a, y + b, z) for a, b in pts][::-1], tone, False)
    for k in range(6): h = -.12 - .10 * k; w = .125 + .010 * max(0, k - 2); p.face([(x - w, y + h - .035, z + .003), (x + w, y + h - .035, z + .003), (x + w, y + h, z + .003), (x - w, y + h, z + .003)] if k < 4 else [(x - w, y + h - .035, z + .003), (x - .03, y + h - .035, z + .003), (x - .03, y + h, z + .003), (x - w, y + h, z + .003)], trim, False)


def towel(p, x, y, w, long, tone=CLOTH, z=.03, n=4):
    """Hangs over a rail at height y, in wall coordinates."""
    rows = [[(x - w / 2 + w * i / n, h, z + o + .012 * math.sin(i * 2.1 + h * 5)) for i in range(n + 1)] for h, o in ((y - long, .012), (y - long * .5, .018), (y, .02), (y + .03, 0))]
    for low, up in zip(rows, rows[1:]):
        for i in range(n): p.face([low[i], low[i + 1], up[i + 1], up[i]], tone * (1.05 if i % 2 else .8))
    for h in (.05, .11): p.face([(x - w / 2, y - long + h, z + .032), (x + w / 2, y - long + h, z + .032), (x + w / 2, y - long + h + .03, z + .032), (x - w / 2, y - long + h + .03, z + .032)], CORAL, False)


def cubicles(name, kinds, seed):
    """Three changing cubicles in one bay, mahogany; origin on the boundary."""
    p = Piece(name); r = random.Random(seed); f, back, w = -CUB, -F - .02, 4 / 3; wood = WOOD * .88
    for k in range(4):
        x = -2 + w * k + (.045 if k == 0 else -.045 if k == 3 else 0)
        p.box((.05, CUB - F - .1, 2.02), (x, (f + back) / 2 + .02, 1.19), wood * .75, 'BTF'); p.sweep(rect(.10, .10, x, f + .05), [(.01, 0, .6), (.01, .22), (0, .25, 1.4), (0, 2.22, 1)], wood)
        with p.moved((x, f + .05, 2.52)): p.turn([(.05, 0, .8), (.03, .03), (.055, .09, 1.3), (.02, .15), (0, .20, 1.4)], GILT, 6)
    p.sweep([(-2, f), (2, f)], [(-.05, 2.20, .6), (0, 2.20, .7), (.02, 2.23, 1.4), (0, 2.26, .9), (0, 2.42, 1.0), (.04, 2.46, 1.5), (.05, 2.51, 1.2), (-.10, 2.53, 1.3)], wood, False); p.face([(2, f + .10, 2.22), (-2, f + .10, 2.22), (-2, f + .10, 2.52), (2, f + .10, 2.52)], wood * .6)
    with p.wall((0, f + .02, 0)):  # a pierced valance under the beam
        for k in range(24): x = -2 + (k + .5) * 4 / 24; p.face([(x - .078, 2.205, 0), (x - .078, 2.12, 0), (x - .04, 2.075, 0), (x + .04, 2.075, 0), (x + .078, 2.12, 0), (x + .078, 2.205, 0)], wood * 1.2)
    with p.wall((0, f - .003, 0)):
        for k in range(3): x = -2 + w * (k + .5); p.sweep(ellipse(.17, .11, 12, x, 2.34), [(0, 0), (-.005, .014, 1.3), (-.02, .016, 1.6)], GILT, cap=.9); fish(p, x, 2.34, .17, SEA, .0175, 1)
    for k, kind in enumerate(kinds):
        x = -2 + w * (k + .5); a, b = x - w / 2 + .075, x + w / 2 - .075
        p.box((b - a, .36, .05), (x, back - .19, .46), wood * 1.1, 'B'); p.box((b - a, .03, .12), (x, back - .33, .38), wood * .8, 'BTLR')
        p.pipe([(a, f + .07, 2.03), (b, f + .07, 2.03)], .012, GILT, 4)
        if kind in 'da':  # half door, shut or ajar
            turn = 0 if kind == 'd' else 58
            with p.moved((a, f + .045, 0), (0, 0, turn)), p.moved((-a, 0, 0)), p.wall():
                z0, z1 = .26, 1.40; c = (a + b) / 2; quad(p, a, b, z0, z1, .0, wood * .9)
                p.sweep(rect(b - a, z1 - z0, c, (z0 + z1) / 2), [(0, 0, .8), (-.004, .024, 1.4), (-.085, .024, 1.1), (-.10, .004, .6)], wood * 1.1); p.sweep(rect(b - a - .30, .46, c, .56), [(0, .002), (-.012, .020, 1.6), (-.05, .008, .7)], wood, cap=1.2)
                for j in range(5): y = .90 + .085 * j; p.face([(a + .11, y, .004), (b - .11, y, .004), (b - .11, y + .07, .026), (a + .11, y + .07, .026)], wood * 1.25)
                p.box((.03, .07, .03), (b - .05, .86, .04), BRASS * 1.2, 'B')
        with p.wall((0, f + .10, 0)):
            if kind == 'c': striped(p, a, b, .16, 2.00, 7, seed + k)
            elif kind == 'h': striped(p, a, a + (b - a) * .42, .16, 2.00, 4, seed + k)
            elif kind == 'd': striped(p, a, b, 1.10, 2.00, 7, seed + k, -.04)
        with p.wall((0, back + .0, 0)):
            if kind in 'ah':
                bathing_dress(p, x + .28, 1.72, .05, SEA * 2.2, CLOTH); p.box((.05, .05, .05), (x + .28, 1.74, .03), BRASS, 'B'); towel(p, x - .25, 1.60, .42, .75); p.box((.52, .03, .05), (x - .25, 1.63, .03), wood * 1.3, 'B')
        if kind in 'ah':
            with p.moved((x - .22, back - .20, .485)): lp.hat(p, 'bowler' if kind == 'a' else 'lady', IRON * 1.6 if kind == 'a' else CREAM_ * .9, 10)
            with p.moved((x + .24, back - .18, .485)): p.box((.30, .22, .07), (0, 0, .035), CLOTH * .8, 'D'); p.box((.28, .21, .06), (.01, 0, .10), CORAL * .8, 'D')
            for s in (-1, 1):
                with p.moved((x + .06 + s * .06, back - .24, .0), (0, 0, s * 5)), scaled(p, 1.05): lp.shoe(p, LEATHER * .7 if kind == 'h' else rgb('#3c2418'), kind == 'a')
    return done(p, .35, .26, grime=.35, area=.016)


def ellipse(w, h, n, x=0, y=0): return [(x + w * math.cos(k / n * math.tau), y + h * math.sin(k / n * math.tau)) for k in range(n)]


# ---------------------------------------------------------------- the diving stage. In the room's own frame
def diving():
    p = Piece('diving'); x0, x1, d0, d1 = -5.36, -4.08, 17.9, 20.3; white = IRONP * 1.08; top = 3.05
    for x in (x0, x1):
        for d in (d0, d1): p.pipe([(x, d, BED), (x, d, top + 1.0)], .048, white, 8)
        for d in (d0, d1):
            with p.moved((x, d, top + 1.0)): p.turn([(.05, 0, .8), (.075, .05, 1.4), (.03, .09), (0, .12, 1.5)], GILT, 7)
            with p.moved((x, d, 1.16)): p.turn([(.05, 0), (.085, .03, 1.4), (.085, .08), (.05, .11)], GILT, 8)
        a = [(x, d0 + (d1 - d0) * k / 8, top - .16 - 1.05 * (1 - math.sin(PI * k / 8))) for k in range(9)]; p.pipe(a, .028, white, 5)
        for d, z, q in ((d0 + .24, top - .42, .19), (d1 - .24, top - .42, .19)):
            with p.moved((x, d, z), (0, 90, 0)): hoop(p, q, .020, white * 1.05, 9, 4)
        p.pipe([(x, d0, -.10), (x, d1, 1.02)], .018, white * .9, 4); p.pipe([(x, d1, -.10), (x, d0, 1.02)], .018, white * .9, 4)
    for d in (d0, d1): a = [(x0 + (x1 - x0) * k / 6, d, top - .16 - .55 * (1 - math.sin(PI * k / 6))) for k in range(7)]; p.pipe(a, .024, white, 5)
    def deck_(u0, u1, v0, v1, z, n):
        for k in range(n): a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n; p.box((b - a - .012, v1 - v0, .05), ((a + b) / 2, (v0 + v1) / 2, z), WOOD * (1.35 if k % 2 else 1.1), '')
        for v in (v0 + .06, v1 - .06): p.box((u1 - u0 + .04, .07, .09), ((u0 + u1) / 2, v, z - .07), white * .8, 'T')
    deck_(x0 - .10, x1 + .10, d0 - .10, d1 + .10, top, 6); deck_(x0 + .02, x1 - .02, d0 - .05, d1 + .10, 1.12, 5)
    for u, v, z, far in (((x0 + x1) / 2, .27, top + .04, 15.4), ((x0 + x1) / 2, .25, 1.18, 14.7)):  # the boards, with their coconut matting
        p.box((2 * v, d1 - .3 - far, .055), (u, (far + d1 - .3) / 2, z), WOOD * 1.6, ''); p.box((2 * v - .10, 2.0, .012), (u, far + 1.06, z + .033), rgb('#8a7046'), 'D'); p.box((2 * v + .004, .07, .06), (u, far + .035, z), CORAL * 1.1, '')
        p.box((2 * v + .2, .10, .10), (u, d0 - .02, z - .06), white, '')
    p.pipe([((x0 + x1) / 2, 15.9, 1.13), ((x0 + x1) / 2, 17.0, .55), ((x0 + x1) / 2, d0, .30)], .022, white, 5)
    for z in (top + .92, top + .50): p.pipe([(x1, d0, z), (x1, d1, z), (x0, d1, z), (x0, d1 - 1.55, z)], .020, GILT if z > top + .6 else white, 5); p.pipe([(x0, d0, z), (x0, d0 + .25, z)], .020, white, 4)
    for s in (-1, 1): p.pipe(curve([((x0 + x1) / 2 + s * .34, d0, top + .92), ((x0 + x1) / 2 + s * .34, d0 - .55, top + .80), ((x0 + x1) / 2 + s * .32, d0 - .95, top + .04)], 3), .018, GILT, 5)
    for x in (x0 - .02,):  # the ladder, from the kerb
        for d in (d1 - 1.05, d1 - .55): p.pipe([(x - .10, d, .12), (x - .06, d, top + .95)], .024, GILT, 5)
        for k in range(12): p.box((.09, .50, .03), (x - .10 + .003 * k, d1 - .80, .36 + .235 * k), WOOD * 1.3, 'LR')
    return done(p, .3, .36, grime=.35, stand=False)


# ---------------------------------------------------------------- things
def bathchair():
    """A Bath chair: wicker on three wheels, with a folded hood. Nobody ever came for it."""
    p = Piece('bathchair'); cane = rgb('#a07a44'); n = 14; r = random.Random(2)
    plan_ = [(-.30, -.62), (-.32, -.30), (-.33, 0), (-.31, .24), (-.20, .38), (0, .43), (.20, .38), (.31, .24), (.33, 0), (.32, -.30), (.30, -.62)]; high = [.62, .70, .82, 1.02, 1.16, 1.20, 1.16, 1.02, .82, .70, .62]
    for side in (1, 0):
        rows = []
        for v in range(6):
            f = v / 5; rows.append(p.add([(x * (.80 + .20 * f ** .6) * (1 if side else .94), y * (.86 + .14 * f) * (1 if side else .94), .34 + (h - .34) * f) for (x, y), h in zip(plan_, high)], [cane * (1.15 if (i + v) % 2 else .70) * (1 if side else .62) for i in range(11)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(10): q = (a + i, a + i + 1, b + i + 1, b + i); p.tie(q[::-1] if side else q)
    p.pipe([(x * 1.01, y * 1.01, h + .01) for (x, y), h in zip(plan_, high)], .026, cane * 1.3, 5)
    p.sweep([(-.26, -.60), (.26, -.60), (.28, .22), (.12, .34), (-.12, .34), (-.28, .22)], [(0, .30, .6), (0, .50, 1.0), (-.02, .55, 1.5), (-.08, .56, 1.2)], WINE * 1.35, cap=1.0); p.box((.56, .05, .30), (0, -.62, .42), cane * .9, 'B'); p.box((.44, .34, .03), (0, -.86, .26), WOOD * 1.2, '')
    for k in range(4):  # the hood, folded back
        a = math.radians(38 + 13 * k); q = [(.335 * math.cos(t), .20 + .52 * math.sin(t) * math.cos(a), 1.02 + .55 * math.sin(t) * math.sin(a)) for t in (PI * i / 8 for i in range(9))]
        if k: [(p.face([old[i], old[i + 1], q[i + 1], q[i]], IRON * (1.5 if k % 2 else 1.0)), p.face([q[i], q[i + 1], old[i + 1], old[i]], IRON * 1.0)) for i in range(8)]
        old = q
    p.pipe([(x, y, z) for x, y, z in old], .014, IRON * 1.6, 4)
    def wheel(x, y, rad, m):
        with p.moved((x, y, rad), (0, 90, 0)):
            hoop(p, rad - .02, .020, IRON * 1.5, m, 4); p.turn([(0, -.05), (.045, -.04, 1.2), (.045, .04, 1.0), (0, .05, 1.4)], GILT, 7)
            for k in range(m // 2): a = k / (m // 2) * math.tau; p.pipe([(.03 * math.cos(a), .03 * math.sin(a), 0), ((rad - .03) * math.cos(a), (rad - .03) * math.sin(a), 0)], .008, WOOD * 1.5, 3)
    for s in (-1, 1): wheel(s * .43, .12, .42, 18)
    wheel(0, -1.02, .19, 12); p.pipe([(-.43, .12, .42), (.43, .12, .42)], .02, IRON * 1.5, 5)
    for s in (-1, 1): p.pipe([(s * .05, -1.02, .19), (s * .05, -1.0, .42), (s * .16, -.62, .36)], .014, IRON * 1.6, 4)
    p.pipe([(0, -1.0, .42), (0, -.96, .66), (.02, -.60, .92), (.02, -.34, .96)], .014, BRASS, 5); p.pipe([(-.08, -.33, .96), (.12, -.33, .96)], .018, WOOD * 1.4, 5)
    for s in (-1, 1): p.pipe([(s * .20, .40, 1.06), (s * .20, .62, 1.10)], .014, IRON * 1.6, 4)
    p.pipe([(-.24, .62, 1.10), (.24, .62, 1.10)], .018, WOOD * 1.4, 5)
    with p.moved((.02, -.30, .565), (0, 0, 8)): p.box((.42, .30, .06), (0, 0, .03), CLOTH * .95, 'D'); p.box((.425, .05, .062), (0, .06, .031), CORAL, 'D'); p.box((.425, .05, .062), (0, -.06, .031), CORAL, 'D')
    return done(p, .3, .32, grime=.35)


def bench(p):
    """Slatted teak on iron feet, with towels."""
    for k in range(5): p.box((2.0, .075, .03), (0, -.18 + .09 * k, .46), WOOD * (1.5 if k % 2 else 1.25), '')
    for k in range(3): p.box((2.0, .03, .075), (0, .24 + .02 * k, .62 + .11 * k), WOOD * 1.35, '')
    for x in (-.85, .85): p.pipe([(x, -.24, 0), (x, -.20, .25), (x, -.10, .44), (x, .20, .44), (x, .29, .92)], .022, IRONP * .8, 5); p.pipe([(x, .26, 0), (x, .20, .22), (x, .12, .44)], .022, IRONP * .8, 5); p.pipe([(x, -.22, .44), (x, -.24, .66), (x, .22, .70)], .018, IRONP * .8, 4)
    for k in range(4):
        with p.moved((-.55, .0, .475 + .058 * k), (0, 0, (3, -4, 2, 6)[k])): p.box((.40, .30, .055), (0, 0, .0275), CLOTH * (1 if k % 2 else .85), 'D'); p.box((.405, .045, .057), (0, .02, .0285), CORAL, 'D')


def float_():
    """One cork of a lane rope, with its bit of rope."""
    p = Piece('float'); w = CORAL * 1.1
    with p.moved(rot=(0, 90, 90)): p.turn([(.02, -.14, .8), (.055, -.10, 1.0), (.065, 0, 1.2), (.055, .10, 1.0), (.02, .14, .8)], w, 6)
    p.pipe([(0, -.235, 0), (0, .235, 0)], .010, CLOTH * .7, 3)
    return done(p, .1, .7, grime=.2, stand=False)


def drift():
    """Things that float, and go round together so slowly that you ask yourself whether they do. The hub is node "eddy"."""
    p = Piece('drift_part')
    with p.moved((1.15, .1, .02), (4, 3, 0)):  # a life ring
        n = 20; ring = lambda a, b: [((.34 + a) * math.cos(k / n * math.tau), (.34 + a) * math.sin(k / n * math.tau), b) for k in range(n)]; prof = [(-.09, 0), (-.06, .06), (0, .085), (.06, .06), (.09, 0), (.06, -.05)]
        for (a, b), (c, d) in zip(prof, prof[1:]):
            q, s = ring(a, b), ring(c, d); [aim(p, [q[k], q[(k + 1) % n], s[(k + 1) % n], s[k]], (CORAL if k % 5 == 0 else CLOTH * .95) * (1.1 if b > .03 or d > .03 else .7), (.0, 0, 9)) if b >= 0 else None for k in range(n)]
    with p.moved((-.85, .75, .0), (-6, 4, 20)): p.turn([(.21, .01, .8), (.215, .03, 1.3), (.112, .035, .9), (.108, .13, 1.0), (.10, .145, 1.3), (0, .15, 1.2)], rgb('#c2a566'), 14); p.turn([(.114, .04, 1), (.111, .09, 1.1)], WINE * 1.2, 14)
    with p.moved((-.55, -1.05, -.02), (3, -5, 200)), scaled(p, 1.7): lp.boat_(p, random.Random(3))
    with p.moved((.25, 1.15, .0), (5, 0, 0)): p.turn([(.135, -.01, .7), (.14, .03, 1.0), (.115, .10, 1.2), (.06, .145, 1.3), (0, .155, 1.3)], CLOTH, 12); [p.turn([(q, z, 1), (q * .97, z + .022, 1.1)], CORAL, 12) for q, z in ((.1425, .025), (.121, .085))]
    return done(p, .2, .5, grime=.15, stand=False)


def moonclock(p, R_=.80):
    """The clock over the way out. Its little window shows the moon of the day; today it shows nothing. In wall coordinates."""
    n = 28; ring = [(R_ * math.cos(a), R_ * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    p.sweep(ring, [(.10, -.02, .6), (.10, .05, 1.0), (.05, .10, 1.6), (0, .08, .9), (-.03, .05, 1.4), (-.04, .035, .7)], GILT, cap=False); p.mat = 'glow-dial'; p.face([(x * .955, y * .955, .036) for x, y in ring], PAPER, False); p.mat = 'walnut'
    for k in range(12): a = k / 12 * math.tau; c, s = math.cos(a), math.sin(a); w, r0 = (.030, .54) if k % 3 == 0 else (.015, .60); p.face([(r0 * c + s * w, r0 * s - c * w, .039), (.70 * c + s * w, .70 * s - c * w, .039), (.70 * c - s * w, .70 * s + c * w, .039), (r0 * c - s * w, r0 * s + c * w, .039)], BLACK, False) if k != 9 else None
    half = [(.36 * math.cos(a), -.30 + .30 * math.sin(a), .040) for a in (k / 12 * PI for k in range(13))]; p.face(half, SKYC * .8, False); p.sweep([q[:2] for q in half], [(.02, .038), (.02, .055, 1.3), (-.01, .050, 1.5)], GILT, cap=False)
    p.face([(.02 + .135 * math.cos(a), -.155 + .135 * math.sin(a), .043) for a in (k / 14 * math.tau for k in range(14))], BLACK * .4, False)
    for x, y in ((-.24, -.20), (-.20, -.10), (.22, -.19), (.25, -.11)): p.face([(x + .022 * math.cos(a), y + .022 * math.sin(a), .043) for a in (k / 4 * math.tau for k in range(4))], GILT * 1.4, False)
    for a, long, w in ((math.radians(63), .44, .032), (math.radians(174), .64, .022)): c, s = math.cos(a), math.sin(a); p.face([(u * c - v * s, u * s + v * c, .062) for u, v in ((-.10, -w), (long * .7, -w * .8), (long, 0), (long * .7, w * .8), (-.10, w))], BLACK, False)
    p.face([(.05 * math.cos(a), .05 * math.sin(a), .066) for a in (k / 8 * math.tau for k in range(8))], GILT, False)


def weigher(p):
    """A penny weighing machine. Nobody stands on it, and it does not show nothing."""
    p.sweep(rect(.62, .74, 0, -.05), [(0, 0, .6), (0, .07, 1.0), (-.02, .10, 1.4), (-.05, .11, 1.1)], CORAL * .9, cap=.8); p.box((.40, .34, .02), (0, -.20, .125), IRON * 2.2, 'D')
    for k in range(6): p.box((.36, .02, .008), (0, -.32 + .05 * k, .138), IRON * 1.2, 'D')
    p.sweep(rect(.30, .22, 0, .16), [(.02, .11, .7), (.02, .30), (0, .34, 1.4), (-.02, .36), (-.045, .95), (-.03, 1.20), (.02, 1.26, 1.4)], CORAL * 1.0, cap=1.0)
    with p.moved((0, .05, 1.58)), p.wall():
        n = 24; ring = [(.33 * math.cos(k / n * math.tau), .33 * math.sin(k / n * math.tau)) for k in range(n)]; p.sweep(ring, [(.02, -.20, .5), (.03, 0, .8), (.03, .04, 1.2), (0, .06, 1.6), (-.03, .03, .8)], GILT, cap=False); p.face([(x * .92, y * .92, .032) for x, y in ring], PAPER * 1.05, False)
        p.face([(x, y, -.20) for x, y in ring[::-1]], CORAL * .5)
        for k in range(20): a = math.radians(-50 + 280 * k / 19); c, s = math.cos(a), math.sin(a); q = .20 if k % 5 == 0 else .235; p.face([(q * c + s * .005, q * s - c * .005, .034), (.27 * c + s * .005, .27 * s - c * .005, .034), (.27 * c - s * .005, .27 * s + c * .005, .034), (q * c - s * .005, q * s + c * .005, .034)], BLACK, False)
        a = math.radians(122); c, s = math.cos(a), math.sin(a); p.face([(u * c - v * s, u * s + v * c, .040) for u, v in ((-.06, -.012), (.25, 0), (-.06, .012))], CORAL * 1.3, False)
    with p.moved((0, .04, 1.95)): p.turn([(.10, 0, .8), (.04, .04), (.07, .10, 1.4), (0, .16, 1.5)], GILT, 8)


def bucket(p, tone):
    p.turn([(.13, 0, .7), (.135, .02, 1.2), (.17, .27, 1.0), (.18, .285, 1.6), (.165, .28, .6), (.13, .05, .3), (0, .05, .3)], tone, 14); p.pipe([(-.175, 0, .26), (-.16, -.08, .10), (0, -.21, .05), (.16, -.08, .10), (.175, 0, .26)], .008, tone * 1.3, 4)


def things():
    """Clock, weighing machine, the bucket of the one who has been fishing for stars, towels on hot rails. In the room's own frame."""
    p = Piece('things'); r = random.Random(8)
    with p.moved((0, L - F - .06, 5.86)), p.wall(): moonclock(p)
    p.mat = 'walnut'
    with p.moved((-10.18, 29.6, 0), (0, 0, 90)): weigher(p)
    for x, d, turn in BENCHES:
        with p.moved((x, d, 0), (0, 0, turn)): bench(p)
    # A piece of the roof, bent, and splinters of its glass.
    with p.moved((4.55, 7.55, -.62), (62, 9, 28)):
        q = lambda x, y: (x, y, .10 * math.sin(x * 1.9) - .09 * y * y)
        for x in (-.8, 0, .8): p.pipe([q(x, y) for y in (-.95, -.4, .2, .8, 1.25 + .18 * math.sin(x * 5))], .024, IRONP, 4)
        for y in (-.80, 0, .80): p.pipe([q(x, y) for x in (-1.05 - .1 * y, -.4, .3, .95)], .022, IRONP * .95, 4)
        for u, v, pts in ((-.8, -.8, ((0, 0), (.8, 0), (.45, .3), (0, .55))), (0, 0, ((0, 0), (.8, 0), (.8, .5), (.5, .25), (0, .35))), (-.8, 0, ((0, .8), (0, .3), (.35, .8)))):
            f = [q(u + a, v + b) for a, b in pts]; p.face(f, GLASS_ * 2.2, False); p.face(f[::-1], GLASS_ * 2.2, False)
    for k in range(17):
        a, q = r.uniform(-.9, .9), r.uniform(.05, .13); x, d = r.uniform(6.2, 8.2), r.uniform(7.6, 12.2); p.face([(x + q * math.cos(b), d + q * 1.4 * math.sin(b), .013) for b in (a, a + r.uniform(1.6, 2.4), a + r.uniform(3.2, 4.6))], rgb('#7fa6a4') * r.uniform(.5, 1.0), False)
    with p.moved((-4.72, 14.93, 1.2185)):
        with scaled(p, 1.15): lp.hat(p, 'top', IRON * 2.2, 16)   # somebody took his hat off first
    # Fishing for stars: a bucket, a long net.
    x, d = BUCKET
    with p.moved((x, d, 0)): bucket(p, rgb('#7b8a88')); p.mat = 'glow-star'; [five_at(p, *q) for q in ((-.04, .03, .20, 20, 25, .13), (.06, -.03, .24, -28, 80, .13), (.0, .06, .27, 35, 160, .12))]; p.mat = 'walnut'
    with p.moved((x + .42, d + .04, 0)): p.mat = 'glow-star'; five(p, 0, 0, .03, .15, .04); p.mat = 'walnut'
    a, b = Vector((x - 1.55, d + .24, .05)), Vector((x + .55, K0 + .30, .20)); p.pipe([a, b], .016, WOOD * 1.6, 5); u = (b - a).normalized(); c = b + u * .24
    with p.moved(tuple(c), (0, 0, math.degrees(math.atan2(u.y, u.x)))):
        hoop(p, .24, .012, BRASS, 12, 4); q = [ringof(rr, 12, z) for rr, z in ((.23, 0), (.17, -.05), (.05, -.065))]
        for k in range(12):
            for j in range(2): p.face([q[j][k], q[j][(k + 1) % 12], q[j + 1][(k + 1) % 12], q[j + 1][k]], CLOTH * (.7 if (k + j) % 2 else .35), False)
    # Hot rails with towels, both sides.
    for x, d, turn in ((-IN, 2.0, 90), (IN, 30.0, -90)):
        with p.moved((x, d, 0), (0, 0, turn)):
            for s in (-1, 1): p.pipe([(s * .72, -.16, 0), (s * .72, -.16, 1.30)], .022, BRASS * 1.1, 6); p.pipe([(s * .72, -.16, 1.1), (s * .72, 0, 1.1)], .016, BRASS, 4); p.pipe([(s * .72, -.16, .10), (s * .72, 0, .10)], .016, BRASS, 4)
            for z in (.18, .55, .92, 1.28): p.pipe([(-.72, -.16, z), (.72, -.16, z)], .018, BRASS * 1.1, 6)
            with p.wall((0, -.15, 0)): towel(p, -.38, 1.28, .48, .80); towel(p, .20, .92, .44, .60, CLOTH * .85); towel(p, .42, 1.28, .36, .42, CLOTH * .95)
    # A lamplighter's pole and a long wet coat on the wall beside the wardrobe.
    with p.moved((IN, 15.62, 0), (0, 0, -90)):
        with p.wall((0, -.02, 0)):
            p.box((.30, .10, .03), (0, 1.86, .015), WOOD * 1.3, 'B'); p.pipe([(0, 1.86, .03), (0, 1.84, .10), (0, 1.90, .12)], .011, BRASS, 4)
            rows = [[(w * math.sin(a), y, .03 + dep * math.cos(a)) for a in (PI * (k / 8 - .5) for k in range(9))] for y, w, dep in ((.52, .33, .15), (.95, .27, .14), (1.40, .23, .13), (1.66, .21, .12), (1.80, .07, .08))]
            for low, up in zip(rows, rows[1:]):
                for i in range(8): p.face([low[i], low[i + 1], up[i + 1], up[i]], rgb('#22303a') * (1.5 if i % 2 else .8))
            p.face([(-.05, 1.62, .165), (.05, 1.62, .165), (.02, 1.78, .12), (-.02, 1.78, .12)], BLACK, False)
            for k in range(4): p.face([(.05 + .016 * math.cos(a), 1.02 + .17 * k + .016 * math.sin(a), .182) for a in (j / 6 * math.tau for j in range(6))], BRASS * 1.4, False)
        puddle_(p, 0, -.24, .018, .36, 5, WET * 1.6, 16); p.pipe([(.42, -.30, .02), (.36, -.06, 2.55)], .016, WOOD * 1.7, 5); p.pipe([(.36, -.06, 2.52), (.355, -.05, 2.70), (.31, -.07, 2.72), (.31, -.08, 2.62)], .012, BRASS, 4)
    p.mat = 'walnut'
    for x, d, turn in ((-2.62, 27.9, 20), (6.7, 7.5, 75)):  # towels somebody let fall
        with p.moved((x, d, .02), (0, 0, turn)): q = [[(.62 * u + .04 * math.sin(v * 7 + u * 3), .40 * v, .015 + .045 * abs(math.sin(u * 5 + v * 4))) for u in (-.5, -.25, 0, .25, .5)] for v in (-.5, -.17, .17, .5)]; [p.face([q[j][i], q[j][i + 1], q[j + 1][i + 1], q[j + 1][i]], (CORAL if j == 1 else CLOTH) * (.9 if i % 2 else .7)) for j in range(3) for i in range(4)]
    return done(p, .3, .34, [((*BUCKET, .55), COLD * 1.2, .8, .9)], grime=.25, tiny=.006, area=.02)


def five_at(p, x, y, z, tilt, turn, s):
    with p.moved((x, y, z), (tilt, 0, turn)): five(p, 0, 0, 0, s, .035)


# ---------------------------------------------------------------- the plan
BUCKET = (-2.95, 4.42)
BENCHES = [(-4.4, F + .42, 180), (7.8, L - F - .42, 0)]
LIT = {(-1, 8), (-1, 20), (1, 4), (1, 24), (-1, 28), (1, 28)}   # the gas lamps that still burn
CHAIRS = [(-4.85, 4.10, 90), (4.75, 30.98, 90), (-8.9, 1.55, 118)]
PALMS = [(9.85, 1.10), (-3.55, 31.0), (3.45, 31.0), (-9.9, 30.9), (9.9, 28.62)]
LEFT, RIGHT = {1: 'W', 2: 'a', 3: 'b', 4: 'a', 5: 'b', 6: 'W'}, {1: 'b', 2: 'a', 3: 'W', 4: 'b', 5: 'a', 6: 'b'}


def stars():
    """Places on the bottom of the pool, no two alike."""
    r = random.Random(17); out = []
    while len(out) < 54:
        x, d = r.uniform(-PX + .35, PX - .35), P0 + 2.3 + (P1 - P0 - 2.8) * r.random() ** 1.15
        if math.dist((x, d), MOON) < 1.45 or any(math.dist((x, d), q[:2]) < .72 for q in out) or abs(x + 4.7) < .9 and 17.6 < d < 20.6: continue
        out.append((x, d, r.uniform(0, 360)))
    return out


def rope():
    """Two lane ropes. One runs straight; the moon has dragged the other one along and broken it."""
    out = [(-1.95, P0 + 2.35 + .47 * k, 0) for k in range(40)]
    line = curve([(1.72, P1 - .3), (1.78, 22), (1.62, 17), (1.75, 13.6), (2.6, 12.9), (3.5, 13.1)], 14); line = [Vector((q.x, q.y)) for q in line]; far, last = 0, line[0]
    for a, b in zip(line, line[1:]):
        far += (b - a).length
        if far >= .47: out.append((b.x, b.y, math.degrees(math.atan2(-(b - a).x, (b - a).y)))); far = 0
    line = [Vector((q.x, q.y)) for q in curve([(1.9, P0 + 2.4), (1.62, 7.3), (.95, 8.1), (.55, 9.2), (.95, 10.1)], 14)]; far = .47
    for a, b in zip(line, line[1:]):
        far += (b - a).length
        if far >= .47: out.append((b.x, b.y, math.degrees(math.atan2(-(b - a).x, (b - a).y)))); far = 0
    return out


def hinge():
    """Where the moon's door hangs, and which way it stands open."""
    M = frame3(); at = M @ Vector((-.73, 0, R * math.cos(DOOR) + .10)); a = Vector((math.sin(HATCH_AZ), math.cos(HATCH_AZ))); s = Vector((M.col[0].x, M.col[0].y)).normalized(); w = s * math.cos(math.radians(112)) + a * math.sin(math.radians(112))
    return MOON[0] + at.x, MOON[1] + at.y, MZ + at.z, math.degrees(math.atan2(w.y, w.x))


def footprint_of(x, d, turn):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); q = [(x + u * c - v * s, d + u * s + v * c) for u in (-.47, .47) for v in (-1.20, .62)]; xs, ds = zip(*q); return min(xs), max(xs), min(ds), max(ds)


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0.0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    T = F + .06; E = 11 - T
    for k in range(8):
        d = 2 + 4 * k; put('bay', -11, d, 90); put('bay', 11, d, -90); put('roof_hole' if k == 2 else 'roof', 0, d)
        for s in (-1, 1) if k else (): put('column', s * A, 4 * k, -90 * s); put('globes' if (s, 4 * k) in LIT else 'globes_out', s * A, 4 * k, -90 * s)
    put('endwall', 0, 0, 180); put('endwall', 0, L); put('ground', 0, 0); put('shaft', *MOON)
    for s in (-1, 1):
        for k in range(4): put('walk', s * (KX + IN) / 2, K0 + (K1 - K0) * (k + .5) / 4, 0 if (k + (s > 0)) % 2 else 180)
        for d in ((F + K0) / 2, (K1 + L - F) / 2): put('walk_end', s * IN / 2, d, 0 if s * (d - 16) > 0 else 180)
    block(-11, -E, 0, L); block(E, 11, 0, L)
    for d0, d1 in ((0, T), (L - T, L)):
        block(-E, -1.62, d0, d1); block(1.62, E, d0, d1)
        for s in (-1, 1):
            for x0, x1, o in ((1.81, 2.18, .14), (5.6, 6.1, .20)): a, b = sorted((s * x0, s * x1)); block(a, b, *((d1, d1 + o) if d0 == 0 else (d0 - o, d0)))
    block(-KX, KX, K0, K1)
    for x in (-A, A):
        for d in (4, 28): block(x - .20, x + .20, d - .20, d + .20)
    wardrobes = []
    for s, kinds in ((-1, LEFT), (1, RIGHT)):
        for k, kind in kinds.items():
            d = 2 + 4 * k
            if kind == 'W': wardrobes.append({'x': s * (E - .67), 'z': -d, 'rotY': -s * 1.5708})
            else: put('cubicles_' + kind, s * 11, d, -90 * s); a, b = sorted((s * (11 - CUB - .05), s * E)); block(a, b, d - 2, d + 2)
    wardrobes.sort(key=lambda w: -w['z'])
    dressers = [{'x': 7.5, 'z': -(T + .58), 'rotY': 3.14159}, {'x': -7.5, 'z': -(L - T - .58), 'rotY': 0.0}]
    # The pool.
    put('moon', *MOON, 0, MZ); put('diving', 0, 0); put('things', 0, 0)
    x, d, y, turn = hinge(); put('hatchdoor', x, d, turn, y, {'node': 'leaf', 'axis': 'y', 'speed': .55, 'swing': .16})
    put('chain', *MOON, 0, 7.90, {'node': 'hang', 'axis': 'x', 'speed': .7, 'swing': .035}); put('drift', *EDDY, 0, WATER, {'node': 'eddy', 'axis': 'y', 'speed': .055})
    for x, d, turn in stars(): put('star', x, d, turn, BED)
    for x, d, turn in rope(): put('float', x, d, turn, WATER + .012)
    # On the walks.
    for x, d, turn in CHAIRS: put('bathchair', x, d, turn)
    [block(*footprint_of(x, d, turn)) for x, d, turn in CHAIRS]
    block(-5.45, -3.35, T, F + .74); block(6.75, 8.85, L - F - .74, L - T)
    for k, (x, d) in enumerate(PALMS): put('palm', x, d, 67 * k); block(x - .26, x + .26, d - .26, d + .26)
    block(BUCKET[0] - .40, BUCKET[0] + .60, BUCKET[1] - .22, K0); block(-E, -9.75, 29.25, 29.95); block(-E, -E + .20, 1.2, 2.8)
    block(E - .20, E, 29.2, 30.8); block(E - .42, E, 15.12, 16.0)
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (2.7, 8.4, 2.95, '#bfe8de', 1.9, 21), (1.6, 8.2, -.7, '#58dccb', 1.6, 11), (0, 30.0, 3.1, '#ffbe70', 1.9, 14), (-6.3, 20.0, 3.0, '#ffb45c', 1.25, 13),
        (6.3, 24.0, 3.0, '#ffb45c', 1.1, 13), (-6.3, 8.0, 3.0, '#ffb45c', 1.15, 12), (6.25, 4.0, 3.0, '#ffb45c', 1.0, 11), (4.35, 11.95, .80, '#ffae58', 1.35, 4.2))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': -7.6, 'y': 2.05, 'z': -13.0}, 'lights': lights,
            'water': [{'x': 0, 'z': -(P0 + P1) / 2, 'width': 2 * PX, 'length': P1 - P0, 'y': WATER, 'color': '#0a2426'}]}, everything


EDDY = (-3.75, 11.6)


# ---------------------------------------------------------------- checks
over = lp.over


def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1.5))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * f, s['z'] + math.cos(s['rotY']) * f) for spots, f in ((layout['wardrobes'], 1.35), (layout['dressers'], 1.2)) for s in spots]
    report = {'exit reached': reached(0, -L + 1), 'fronts of wardrobes and dressers reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    clear = []
    for spots, deep, wide, need in ((layout['wardrobes'], .65, 1.0, 1.4), (layout['dressers'], .525, 1.1, 1.3)):
        for s in spots: f = deep + need / 2; zone = lib.box_of({'x': s['x'] + math.sin(s['rotY']) * f, 'z': s['z'] + math.cos(s['rotY']) * f, 'rotY': s['rotY']}, wide, need / 2 - .01); clear.append(sum(over(b, zone) for b in boxes))
    report['colliders in front of them'] = clear
    wide = flood(room >= .99, lib.cell(0, -2.5)); spots = np.argwhere(wide); report['exit reached on 2.2 m wide ways'] = bool(wide[lib.cell(0, -L + 2)])
    for side in (-1, 1):
        lane = []
        for d in np.arange(K0, K1, .1): xs = [min(abs(b['minX']), abs(b['maxX'])) for b in boxes if side * (b['minX'] + b['maxX']) > 0 and b['minZ'] < -d < b['maxZ'] and min(abs(b['minX']), abs(b['maxX'])) > KX - .01]; lane.append(min(xs) - KX)
        report[f'narrowest place of the {"left" if side < 0 else "right"} walk (m)'] = round(float(min(lane)), 2); must(min(lane) >= 2.6, 'walk too narrow')
    ways = {}
    for d in (9, 16, 24):
        for side in (-1, 1): shut = boxes + [{'minX': min(0, side * 11), 'maxX': max(0, side * 11), 'minZ': -d - .3, 'maxZ': -d + .3}]; ways[f'{d} m, {"left" if side < 0 else "right"} half shut'] = bool(flood(lib.grid(shut) >= .4, lib.cell(0, -2))[lib.cell(0, -L + 1)])
    report['another way round'] = ways
    # How far is the nearest wardrobe, along the ways?
    far = np.full(room.shape, 9e9); heap = []
    for f in fronts[:len(layout['wardrobes'])]: c = lib.cell(*f); far[c] = 0; heapq.heappush(heap, (0, c))
    while heap:
        q, (i, j) = heapq.heappop(heap)
        if q > far[i, j]: continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                n = (i + a, j + b)
                if (a or b) and 0 <= n[0] < room.shape[0] and 0 <= n[1] < room.shape[1] and seen[n] and q + math.hypot(a, b) * STEP < far[n]: far[n] = q + math.hypot(a, b) * STEP; heapq.heappush(heap, (far[n], n))
    k = int(np.argmax(np.where(seen, far, 0))); c = np.unravel_index(k, room.shape); report['longest way to a wardrobe (m)'] = (round(float(far[c]), 1), lib.spot_of(c)); report['mean way to a wardrobe (m)'] = round(float(far[seen].mean()), 1)
    lost_, where, ij = 0, None, np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = (room >= .4) & seen & ~near; begin = max(np.argwhere(open_ & wide).tolist(), key=lambda q: min(np.hypot(*(np.array(q) - c)) * STEP, 6)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut) and len(cut) < .5 * open_.sum():
            q = float(np.hypot(*(cut - c).T).max()) * STEP - 1.15
            if q > lost_: lost_, where = q, lib.spot_of(c)
    report['deepest dead end (m)'] = (round(lost_, 2), where)
    report['colliders in the door zones'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.321}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .321, 'maxZ': -L + 4})]
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]; report['colliders overlapping'] = len(clash); report['colliders'] = len(layout['colliders'])
    wet = sum(1 for c in np.argwhere(seen) for x, z in [lib.spot_of(c)] if abs(x) < PX and P0 < -z < P1); report['spots over the water people can reach'] = wet
    e = layout['eyes']; report['free round the eyes (m)'] = round(float(clearance(e['x'], e['z'], boxes)), 2)
    must(report['exit reached'] and all(report['fronts of wardrobes and dressers reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'], 'narrow'); must(all(ways.values()), 'only one way'); must(lost_ <= 5, 'dead end'); must(not wet, 'people in the water')
    must(not any(report['colliders in the door zones']) and not clash, 'colliders'); must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4 and len(layout['wardrobes']) == 3 and len(layout['dressers']) == 2, 'counts')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)


def check_world(layout, by_name, child):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] if s['piece'] != 'shaft'] + [(s['piece'] + '/' + s['node'], child[s['piece']].data, spin(s)) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -11.001 or high[0] > 11.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < WATER - 1.6 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none', '| lowest point', round(float(pts[:, 2].min()), 3)); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .72, 4, .035, 4.1), 'exit zone': within(-1.79, 1.79, L - 4, L - .72, .035, 4.1), 'casings': within(-1.59, 1.59, F + .01, .72, .035, 4.1) + within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1), 'openings': within(-1.19, 1.19, -1, .25, .035, 3.49) + within(-1.19, 1.19, L - .25, L + 1, .035, 3.49),
             "Rush's line, 3 m wide, 0.4 to 3.4 m high": within(-1.5, 1.5, .5, L - .5, .4, 3.4)}
    for i, s in enumerate(layout['wardrobes']): q = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 3.45)
    for i, s in enumerate(layout['dressers']): q = lib.box_of(s, 1.1, .525); zones[f'dresser {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 1.24)
    e = layout['eyes']; zones['room for the eyes, 1.9 m'] = within(e['x'] - .95, e['x'] + .95, -e['z'] - .95, -e['z'] + .95, e['y'] - .95, e['y'] + .95)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    boxes = np.array([(c['minX'], c['maxX'], -c['maxZ'], -c['minZ']) for c in layout['colliders']]); q = np.concatenate([corner.mean(1), pts]); names = np.empty(len(pts), object); names[tris.ravel()] = np.repeat(owner, 3); who = np.concatenate([owner, names.astype(str)])
    band = (q[:, 2] > .13) & (q[:, 2] < 1.85) & ~((who == 'palm') & (q[:, 2] > .45)) & ~((abs(q[:, 0]) < 1.82) & ((q[:, 1] < F + .20) | (q[:, 1] > L - F - .20))); gap = np.full(len(q), 9.0)
    for x0, x1, d0, d1 in boxes: gap = np.minimum(gap, np.hypot(np.maximum(np.maximum(x0 - q[:, 0], q[:, 0] - x1), 0), np.maximum(np.maximum(d0 - q[:, 1], q[:, 1] - d1), 0)))
    proud = {}
    for n, g, v in zip(who[band], gap[band], q[band]):
        if g > proud.get(n, (.06,))[0]: proud[n] = (round(float(g), 2), v.round(2).tolist())
    print('CHECK what stands out of its colliders by more than 6 cm, 0.13 to 1.85 m high:', proud or 'nothing'); must(not proud, 'things on the way without a collider')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); n, golden, leaks, total = 4000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in STAND:
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0; u, v = abs(x + d.x * q), 1.7 + d.z * q
                    if not (u <= 1.22 and v <= 3.52): first = tree.ray_cast(Vector((x, y, 1.7)), d); leaks.append([round(v, 2) for v in (x, y, *d)] + ([str(owner[first[2]])] + [round(v, 2) for v in first[0]] if first[0] else ['free']))
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, *leaks[:12], sep='\n   ' if leaks else ' ')
    for s in layout['moving']:
        part = child[s['piece']]; base = spin(s); centre = base.translation; hits, lowest = set(), 9
        trees = [(q, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for q, m, mm in items if '/' not in q and q not in ('bay', 'endwall', 'cubicles_a', 'cubicles_b', 'column', s['piece']) and ((mm.translation - centre).length < 9 or q in ('ground', 'things', 'diving'))]
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 24 * math.tau for k in range(24)]):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]
            q = [base @ turn @ v.co for v in part.data.vertices]; lowest = min(lowest, min(v.z for v in q)); own = BVHTree.FromPolygons(q, [tuple(f.vertices) for f in part.data.polygons]); hits |= {m for m, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(lowest, 3))
    for at in ((0, 1.2, 1.7), (-3, 3, 1.7), (3, 3.5, 1.7), (-7.6, 12, 1.7), (7.6, 12, 1.7), (7.6, 22, 1.7)):
        q = [tree.ray_cast(Vector(at), (Vector((x, L - .3, h)) - Vector(at)).normalized()) for x in np.linspace(-1.1, 1.1, 7) for h in np.linspace(.2, 3.4, 9)]; print(f'CHECK exit door seen from x {at[0]}, d {at[1]}: {round(100 * sum(h[0] is None or h[0].y > L - .7 for h in q) / len(q))} %')


STAND = ((0, 1.2), (0, 2.5), (0, 4.2), (-4, 1.6), (4, 2.2), (-8.0, 3.4), (8.5, 2.6), (-7.6, 6), (-7.6, 10), (-6.6, 13), (-7.6, 18), (-7.6, 23), (-6.6, 26), (7.6, 6), (6.6, 9.8), (7.6, 12), (7.6, 16), (6.6, 21), (7.6, 26), (-8, 29), (8, 28.6), (0, 28), (0, 30.8), (-3, 29.6))


def trim(layout, by_name, boxes, keep, rays=500000):
    """Takes away the faces that no player can see; whatever any of many thousand looks through the room meets stays (from lowerlobby_room.py)."""
    room = lib.grid(boxes); cells = np.argwhere(flood(room >= .4, lib.cell(0, -1))); k = np.random.default_rng(5); eyes = np.array([(*(lambda q: (q[0], -q[1]))(lib.spot_of(c)), h) for c in cells for h in (1.2, 1.7, 2.1)])
    pts, faces, owner = [], [], []
    for s in layout['placements']:
        if s['piece'] == 'shaft': continue
        m, mesh = spin(s), by_name[s['piece']].data; first = len(pts); pts += [m @ v.co for v in mesh.vertices]; faces += [tuple(first + i for i in f.vertices) for f in mesh.polygons]; owner += [(s['piece'], f.index) for f in mesh.polygons]
    tree = BVHTree.FromPolygons(pts, faces); guard = {}; way = k.normal(size=(rays, 3)); way /= np.sqrt((way ** 2).sum(1, keepdims=True)); at = eyes[k.integers(0, len(eyes), rays)] + np.concatenate([k.uniform(-.12, .12, (rays, 2)), np.zeros((rays, 1))], 1)
    for a, w in zip(at.tolist(), way.tolist()):
        a, w = Vector(a), Vector(w)
        for _ in range(12):
            hit, normal, index, _d = tree.ray_cast(a, w)
            if hit is None: break
            if normal.dot(w) < 0: name, i = owner[index]; guard.setdefault(name, set()).add(i); break
            a = hit + w * .001
    before = after = 0
    for name, obj in by_name.items():
        if name in keep or not obj.data: continue
        mesh = obj.data; copies = [np.array(spin(s)) for s in layout['placements'] + layout['moving'] if s['piece'] == name]; co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); co = co.reshape(-1, 3); gone = []; near = [eyes[np.argsort(np.hypot(eyes[:, 0] - m[0, 3], eyes[:, 1] - m[1, 3]))[:2400]] for m in copies]
        for f in mesh.polygons:
            if f.index in guard.get(name, ()): continue
            corners, seen = co[list(f.vertices)], False; tries = int(70 + 330 * min(1, f.area / .1)) // len(copies) + 12
            for m, close in zip(copies, near):
                q = corners @ m[:3, :3].T + m[:3, 3]; nrm = m[:3, :3] @ np.array(f.normal); mid = q.mean(0); look = np.concatenate([close[k.integers(0, len(close), tries)], eyes[k.integers(0, len(eyes), tries // 2)]])
                mix = k.random((len(look), len(q))) ** 2; mix /= mix.sum(1, keepdims=True); a = (mix @ q) * .94 + mid * .06 + nrm * .004; w = look - a; far = np.sqrt((w ** 2).sum(1)); ok = w @ nrm > .01 * far
                seen = any(tree.ray_cast(Vector(u), Vector(v / d), d)[0] is None for u, v, d in zip(a[ok], w[ok], far[ok]))
                if seen: break
            if not seen: gone.append(f.index)
        before += len(mesh.polygons); after += len(mesh.polygons) - len(gone); bm = bmesh.new(); bm.from_mesh(mesh); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(mesh); bm.free(); mesh.update()
    print('CHECK faces nobody can see: took away', before - after, 'of', before)


def materials():
    white = '#ffffff'
    lib.MATS = {'walnut': material('matte', white, .62), 'tile': material('tile', white, .24), 'brass': material('brass', white, .30, .40), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070'), 'glow-dial': material('glow-dial', '#c9a468', .5, emit='#b98a48'),
                'glow-night': material('glow-night', '#13242e', .25, emit='#10222c'), 'glow-pearl': material('glow-pearl', '#7c877d', .35, emit='#8b998c'), 'glow-haze': material('glow-haze', '#5f6d66', .35, emit='#5a6b64'), 'glow-mare': material('glow-mare', '#3d4b48', .35, emit='#31413f'), 'glow-star': material('glow-star', '#ffdc9a', .4, emit='#ffd48a'),
                'glow-shaft': material('glow-shaft', '#b9dcd2', 1, emit='#6f9a90')}
    lib.MATS['glow-shaft'].use_backface_culling = False; lib.MATS['glow-shaft'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .045; lib.MATS['glow-shaft'].surface_render_method = 'BLENDED'


def main():
    start(1); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD = WOOD, DARK, EDGE, BRASS
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    materials()
    twos = {'chain': (chain(), 'hang'), 'hatchdoor': (hatchdoor(), 'leaf'), 'drift': (drift(), 'eddy')}
    pieces = [ground(), walk('walk', IN - KX, (K1 - K0) / 4, 12, 14, 'x'), walk('walk_end', IN, K0 - F, 27, 11, 'y'), bay(), column(), globes('globes', True), globes('globes_out', False), shaft(), roof('roof'), roof('roof_hole', True), endwall(), moon(), star(), float_(), cubicles('cubicles_a', 'cad', 1), cubicles('cubicles_b', 'dhc', 5), diving(), bathchair(), palm(), things()]
    child = {}
    for name, (part, node) in twos.items():
        root, e = bpy.data.objects.new(name, None), bpy.data.objects.new(node, None); [bpy.context.scene.collection.objects.link(o) for o in (root, e)]; e.parent = root; part.parent = e; child[name] = part; pieces.append(root)
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if os.environ.get('TRIM', '1') == '1': trim(layout, by_name, boxes, ('walk', 'walk_end', 'globes', 'globes_out', 'shaft', 'bay', 'column', 'roof', 'roof_hole', 'moon', 'star', 'float', 'palm', 'chain', 'hatchdoor', 'drift'))
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True); out = os.path.join(DRAFT, 'bath.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    vk.pack(out); used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [child.get(o.name, o)]; t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {sum(len(q.data.vertices) for q in parts)} corners')
    calls += len(layout['water']); mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls with the water, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    br.check_file(out, layout); check_world(layout, by_name, child)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    with open(os.path.join(DRAFT, 'bath-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    if not BAD:
        for name in ('bath.glb', 'bath-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", child.get(s['piece'], by_name[s['piece']]).data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'bath.blend'), compress=True)


if __name__ == '__main__':
    main()
