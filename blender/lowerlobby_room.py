"""The Lower Reception: the lobby once more, under the ground, by somebody who only remembered it. Run with

    blender --background --factory-startup --threads 3 --python blender/lowerlobby_room.py

Built on lobby_room.py (its plan, its curves, its checks) and vault_kit.py (brick, limestone, casks, candles). Conventions as
in the lobby: metres, Z up, front toward -Y (= +Z in the game), plan positions are (x, d), d = distance from the lift = -z;
inside `p.wall()` coordinates are (x right, y up, z toward the viewer). PLAN_ONLY=1 checks the plan only, TRIM=0 leaves
the unseen faces in.

What was panelled upstairs is painted on brick here. The light comes out of the keyhole in the floor: down there stands the
real lobby, small and complete, and somebody on its emblem looks up. Eighteen pairs of shoes stand on the gallery upstairs.
Here are the feet.
"""
import json
import os
import shutil
import struct
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vault_kit as vk
import lobby_room as lob
from lobby_room import *
from vault_kit import ASH, BRICK, BURNT, DUST, FE, LIME, LINEN_, MORTAR, OAK, OLD, RUST, STRAW, WASH, WAX, Kit, blend, clay

W, L, H = lib.W, lib.L, lib.H = 24.0, 26.0, 6.6
STEP = lib.STEP = .25
rng = vk.rng
DRAFT = os.path.join(tempfile.gettempdir(), 'lowerlobby-room-draft')
# Paint, as it was mixed down here: brick dust, soot, lime, verdigris.
RED, OCHRE, TIMBER, SOOT = rgb('#7c1f20'), rgb('#c48f3c'), rgb('#4a2418'), rgb('#1c1411')
SKY, GRASS, CHALK = rgb('#33567c'), rgb('#2c5a42'), rgb('#d4c6a2')
COPPER, VERDI, EARTH, SLAB, SLATE = rgb('#a8623c'), rgb('#4f8a70'), rgb('#3a2a1c'), rgb('#7d7060'), rgb('#4c443c')
BOTTLE, BROWNGLASS = rgb('#3c6a40'), rgb('#6a4420')
FACE = 8.85                                    # the arcade's face toward the hall
AV, SPRING, RISE_ = 8.9, 4.95, 1.55            # the great vault: half its width, where it begins, its rise
HOLE = 1.50                                    # length of the keyhole in the floor
DEEP_ = 1.45                                   # and how far down it goes
PASS, PS, PR = 2.50, 3.57, .95                 # the way to the exit under the stairs: half width, springing and rise of its arch
CLOCK_Y = 5.49


class P(Kit):
    """A piece in the lobby's own axes; everything of vault_kit works inside `p.wall()`."""
    def __init__(self, name, seed=1): super().__init__(name, seed); self.at = Matrix()


# ---------------------------------------------------------------- brick and brush
def vy(x): return SPRING + RISE_ * (1 - min(1, abs(x) / AV) ** 2.4)
_x = np.linspace(-AV, AV, 1601); _z = np.array([vy(q) for q in _x]); _s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_x), np.diff(_z)))]); S_ = float(_s[-1]) / 2; _s -= S_


def onvault(p, first):
    """Bends flat work (x = along the room, y = across it, z = toward the viewer) under the great vault."""
    for i in range(first, len(p.points)):
        q = p.points[i]; x = float(np.interp(q.y, _s, _x)); e = .02; k = (vy(x + e) - vy(x - e)) / (2 * e); n = math.hypot(k, 1); p.points[i] = Vector((x + k / n * q.z, q.x, vy(x) - q.z / n))


def brickwork(p, spans, y0, y1, paint=None, w=.48, h=.18, z=0.0, seed=0.0, g=.011, bed=True, top=None, low=None, lost=.10, hide=None, wide=0.0):
    """Courses in bond over mortar. `paint(x, y)` gives the colour somebody brushed over them and how much of it is left."""
    n = max(1, round((y1 - y0) / h)); h = (y1 - y0) / n; held = None; here = spans if callable(spans) else (lambda y: [spans])
    def flush():
        for i, (u, v) in enumerate(held[2]):
            u, v = u - wide * (i == 0), v + wide * (i == len(held[2]) - 1); m = max(1, round((v - u) / 1.5))
            for k in range(m):
                a, b = u + (v - u) * k / m, u + (v - u) * (k + 1) / m; t = []
                for x, y in ((a, held[0]), (b, held[0]), (b, held[1]), (a, held[1])): c, s = paint(x, y) if paint else (MORTAR, 0); t.append(blend(MORTAR * .42, c * .7, min(.7, max(0, s))))
                quad(p, a, b, held[0], held[1], z - .013, t, False)
    for j in range(n):
        y = y0 + j * h; parts = here(y + h / 2); off = .5 * (j % 2)
        if bed:
            if held and len(held[2]) == len(parts) and y + h - held[0] < 1.3 and all(abs(a - c) + abs(b - d) < .01 for (a, b), (c, d) in zip(held[2], parts)): held[1] = y + h
            else:
                if held: flush()
                held = [y, y + h, parts]
        for a0, b0 in parts:
            for i in range(math.floor(a0 / w - off), math.ceil(b0 / w) + 1):
                a, b = max(a0, (i + off) * w), min(b0, (i + 1 + off) * w)
                if b - a < .06 or top and y + h * .55 > min(top(a), top(b)) or low and y + h * .5 < min(low(a), low(b)) or hide and hide((a + b) / 2, y): continue
                t = clay((a + b) / 2, y, seed); bare = rng.random() < lost; e = rng.uniform(-.003, .003); q = [(a + g, y + g), (b - g, y + g), (b - g, y + h - g), (a + g, y + h - g)]; tones = []
                for (u, v), f in zip(q, (.80, .86, 1.16, 1.08)):
                    c, s = paint(u, v) if paint else (t, 0); tones.append(blend(t * f, c * f * rng.uniform(.92, 1.08), min(.93, max(0, s * (.25 if bare else 1)))))
                p.face([(q[0][0], q[0][1], z + e), (q[1][0], q[1][1], z), (q[2][0], q[2][1], z + e), (q[3][0], q[3][1], z)], tones)
    if bed: flush()


def arched(half, sp, r, X, k=.10):
    """The stretches of a wall at height y beside and over an arch."""
    def spans(y):
        e = half + k if y < sp else (half + k) * math.sqrt(max(0, 1 - ((y - sp) / (r + k)) ** 2))
        return [(-X, -e), (e, X)] if e > .03 else [(-X, X)]
    return spans


def voussoirs(p, sp, rx, ry, deep, z1, z2, n, tone, skip=(), g=.035):
    """Stones or bricks on edge round an arch, with a closed bed behind them: front at z1, underside back to z2."""
    q = lambda a, o, z: ((rx + o) * math.cos(a), sp + (ry + o) * math.sin(a), z); k0 = [PI * k / n for k in range(n + 1)]
    first = p.add([q(a, o, z) for o, z in ((deep * .95, z1 - .012), (.016, z1 - .012), (.016, z2)) for a in k0], [MORTAR * f for f in (.5, .5, .2) for a in k0], False)
    for i in (0, 1):
        for k in range(n): a = first + i * (n + 1) + k; p.tie((a, a + 1, a + n + 2, a + n + 1))
    for k in range(n):
        if k in skip: continue
        u, v = PI * (k + g) / n, PI * (k + 1 - g) / n; t = tone(*q((u + v) / 2, 0, 0)[:2]); d = deep * rng.uniform(.93, 1.0)
        p.face([q(u, 0, z1), q(u, d, z1), q(v, d, z1), q(v, 0, z1)], [t * f for f in (.85, 1.08, 1.12, .9)]); p.face([q(u, 0, z1), q(v, 0, z1), q(v, 0, z2), q(u, 0, z2)], [t * f for f in (1.0, 1.0, .55, .55)])


def left_over(x, y, s=0, much=.76): return much + 1.25 * fuzz(x * .55, y * .6, s + 4)


def brush(p, path, w, tone, z=.009, ends=.55):
    """One stroke of a wide brush: uneven, thinner where it begins and ends."""
    pts = [Vector(q) for q in path]; row = []; tones = []
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = Vector((-d.y, d.x)); k = w / 2 * rng.uniform(.7, 1.25) * (ends if i in (0, len(pts) - 1) else 1); q = q + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1))) * w * .14; t = tone * rng.uniform(.72, 1.2)
        for o, f in ((-k, .9), (k, 1.1)): row.append((q.x + n.x * o, q.y + n.y * o, z)); tones.append(t * f)
    a = p.add(row, tones, False)
    for i in range(len(pts) - 1): p.tie((a + 2 * i, a + 2 * i + 2, a + 2 * i + 3, a + 2 * i + 1))


def line(p, a, b, w, tone, z=.009, n=2): brush(p, [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)], w, tone, z)


def outline(p, x0, x1, y0, y1, w, tone, z=.009, slip=.03):
    j = lambda: rng.uniform(-slip, slip)
    for a, b in (((x0 - .02, y0 + j()), (x1 + .03, y0 + j())), ((x1 + j(), y0 - .03), (x1 + j(), y1 + .02)), ((x1 + .02, y1 + j()), (x0 - .03, y1 + j())), ((x0 + j(), y1 + .03), (x0 + j(), y0 - .02))): line(p, a, b, w, tone, z, 1 if math.dist(a, b) < 1.6 else 2)


def sprig(p, x, y, s, tone, z=.010):
    """What was a woven fleuron upstairs: three dabs of the brush."""
    for a, b in (((0, -.26), (0, .30)), ((-.02, -.12), (-.17, .14)), ((.02, -.12), (.17, .14))): line(p, (x + a[0] * s, y + a[1] * s), (x + b[0] * s, y + b[1] * s), .085 * s, tone, z, 1)


def star(p, x, y, r, tone, z=.012):
    pts = []
    for k in range(16): a = k / 16 * math.tau + rng.uniform(-.05, .05); q = r * (rng.uniform(.8, 1.12) if k % 2 == 0 else .34); pts.append((x + q * math.cos(a), y + q * math.sin(a), z))
    p.face(pts, [tone * rng.uniform(.75, 1.2) for _ in pts], False)


def painted_rail(p, x0, x1, y=4.15, h=.72, step=.285, z=.010, gaps=.12, runs=.22):
    """The balustrade of the gallery, from memory, in limewash."""
    line(p, (x0, y), (x1, y), .085, CHALK * .75, z, 5)
    line(p, (x0, y + h), (x1, y + h), .10, OCHRE * .8, z, 5); n = max(1, round((x1 - x0) / step))
    for k in range(n):
        x = x0 + (k + .5) * (x1 - x0) / n + rng.uniform(-.02, .02); gone = rng.random()
        if gone < gaps * .5: continue
        rows = [(0, .036), (.12, .020), (.34, .062), (.62, .020), (1, .040)]; rows = rows[:3] if gone < gaps else rows; t = CHALK * rng.uniform(.55, 1.0); lean = rng.uniform(-.025, .025); q = []
        for v, e in rows: e *= rng.uniform(.8, 1.2); q += [(x + lean * v - e, y + .05 + v * (h - .11), z), (x + lean * v + e, y + .05 + v * (h - .11), z)]
        a = p.add(q, [t * rng.uniform(.8, 1.15) for _ in q], False)
        for i in range(len(rows) - 1): p.tie((a + 2 * i, a + 2 * i + 1, a + 2 * i + 3, a + 2 * i + 2))
        if rng.random() < runs: line(p, (x, y), (x + .01, y - rng.uniform(.18, .55)), .022, t * .8, z, 1)   # it has run


def done(p, reach=.40, floor=.32, lamps=(), grime=.5, stand=True, tiny=.004, area=.012): return lob.done(p, reach, floor, lamps, grime, stand, tiny, area)
def ring_of(r, n, z=0.0, a0=0.0): return [(r * math.cos(a0 + k / n * math.tau), r * math.sin(a0 + k / n * math.tau), z) for k in range(n)]


def annulus(p, a, b, tone, ao=False):
    """Between two closed lines of the same number of points, the outer one first."""
    n = len(a); f = p.add(a + b, [tone(k, i) for i in (0, 1) for k in range(n)] if callable(tone) else [tone] * 2 * n, ao)
    for k in range(n): j = (k + 1) % n; p.tie((f + k, f + j, f + n + j, f + n + k))


def flames(p, x, y, z, r, h, lit=1.3, sides=5, drips=1):
    """A candle in the lobby's axes (z up)."""
    with p.moved((x, y, z)), p.wall(): vk.candle(p, 0, 0, 0, r, h, lit, sides, drips)


# ---------------------------------------------------------------- the shell
def lower_paint(x, y, w=B / 3):
    """The panelled dado and the wine-red silk of the ground floor, in four pots of paint."""
    u = abs((x / w + .5) % 1 - .5) * w; s = left_over(x, y)
    if y < .20: return SOOT, .75 * s
    if y < 1.08: return TIMBER * (1.25 if abs(u - w / 2) > .13 and .30 < y < .98 else .8), .85 * s
    if y < 1.26: return OCHRE * .55, .8 * s
    if y < 3.50: return (RED if u < w / 2 - .14 else TIMBER), s
    return TIMBER * .9, .8 * s


def bay():
    """One bay of the walls under the gallery: brick, and on it everything that is mahogany and silk upstairs."""
    p = P('bay', 21); a, b, w = -B / 2 - .004, B / 2 + .004, B / 3
    with p.wall((0, -F, 0)):
        brickwork(p, (a, b), 0, 3.96, lower_paint, .59, .22, wide=.02)
        for k in range(3):
            x = (k - 1) * w; outline(p, x - w / 2 + .15, x + w / 2 - .15, 1.42, 3.38, .050, OCHRE * .85); outline(p, x - w / 2 + .14, x + w / 2 - .14, .32, .96, .035, OCHRE * .45)
            for u, v in ((0, 2.95), (-.22, 2.42), (.22, 2.42), (0, 1.88)):
                if rng.random() > .14: sprig(p, x + u, v, .95, OCHRE * .55)
        line(p, (a + .04, 1.17), (b - .04, 1.17), .06, OCHRE * .8, .010, 5)
        line(p, (.4, 1.42), (.41, .98), .025, OCHRE * .7, .010, 1)
    return done(p)


def pier():
    """Square brick, thick as two men. The marble column is painted on, once on every side."""
    p = P('pier', 22); e = .38
    p.sweep(rect(2 * e, 2 * e), [(.045, 0, .55), (.045, .30, .9), (.02, .34, 1.4), (.02, .46, 1.0), (-.012, .49, 1.45)], LIME * .78, cap=False)
    p.sweep(rect(2 * e, 2 * e), [(-.02, 2.44, .5), (.03, 2.47, .8), (.03, 2.56, 1.0), (.07, 2.61, 1.3), (.07, 2.70, 1.0), (-.03, 2.72, 1.3)], LIME * .92, cap=1.0)
    for k in range(4):
        with p.moved(rot=(0, 0, 90 * k)), p.wall((0, -e, 0)):
            brickwork(p, (-e, e), .47, 2.46, lambda x, y: (CHALK * .8, .35 * left_over(x, y, k) if abs(x) < .24 else 0), .46, .22, seed=k, lost=.2); quad(p, -e, e, .44, 2.48, -.02, MORTAR * .4, False)
            a = p.add([(s * e_ + rng.uniform(-.012, .012), y, .007) for y, e_ in ((.70, .185), (1.15, .180), (1.65, .165), (2.17, .145)) for s in (-1, 1)], [CHALK * f * rng.uniform(.85, 1.1) for f in (.86, .46, .92, .50, .84, .44, .74, .40)], False); [p.tie((a + 2 * i, a + 2 * i + 1, a + 2 * i + 3, a + 2 * i + 2)) for i in range(3)]
            for x, w, t in ((-.085, .024, SLATE * .9), (0, .022, SLATE * .8), (.085, .030, SLATE * .6)): line(p, (x, .74), (x * .84, 2.10), w, t, .010, 2)
            for y, w, t in ((.62, .46, CHALK * .75), (.70, .40, CHALK * .5), (2.19, .38, OCHRE * .75), (2.30, .50, CHALK * .75)): brush(p, [(-w / 2, y), (w / 2, y + rng.uniform(-.015, .015))], .080, t, .012, 1)
    return done(p, grime=.6)


def arcade():
    """What was the gallery: a brick arch between two piers, the balustrade brushed on the wall over it, the low vault behind. Origin on the boundary."""
    p = P('arcade', 23); y = -(12 - FACE); back = y + .70; half, sp, r = B / 2 - .38, 2.70, .85; X = B / 2 + .003
    with p.wall((0, y, 0)):
        def paint(x, v): return (TIMBER, .85 * left_over(x, v, 2)) if 3.62 < v < 4.02 else (GRASS * .55, .8 * left_over(x, v, 5)) if v > 4.1 else (RED, .35 * left_over(x, v, 7))
        brickwork(p, arched(half, sp, r, X), sp, SPRING + .02, paint, .59, .225, seed=3, wide=.02)
        voussoirs(p, sp, half, r, .27, .045, -.70, 17, lambda x, v: clay(x, v, 5) * 1.12); p.sweep([(-.10, sp + r - .03), (.10, sp + r - .03), (.15, sp + r + .34), (-.15, sp + r + .34)], [(0, 0), (0, .07, 1.0), (-.016, .085, 1.5)], LIME, cap=1.05)
        for k in range(9): lob.kite(p, -X + (k + .5) * 2 * X / 9, 3.83, .010, .10 * rng.uniform(.7, 1.1), .065 * rng.uniform(.7, 1.2), OCHRE * rng.uniform(.5, .85))
        painted_rail(p, -X + .06, X - .06)
    p.sweep([(-X, y), (X, y)], [(0, 3.99, .6), (.05, 4.02, .8), (.05, 4.09, 1.2), (.01, 4.12, 1.4), (0, 4.12)], LIME * .85, False); p.sweep([(-X, y), (X, y)], [(0, 4.90, .6), (.06, 4.93, .9), (.06, 4.99, 1.2)], LIME * .85, False)
    with p.moved(rot=(0, 0, 180)), p.wall((0, -back, 0)):  # its other side
        c = [(half * math.cos(a), sp + r * math.sin(a), 0) for a in (k / 8 * PI for k in range(9))]
        for s in (0, 4): q = c[s:s + 5]; o = [(X, sp, 0), (X, 3.95, 0), (0, 3.95, 0)] if s == 0 else [(0, 3.95, 0), (-X, 3.95, 0), (-X, sp, 0)]; f = (o + q[::-1])[::-1]; aim(p, f, [blend(BRICK * .5, MORTAR * .5, .3 + .5 * fuzz(u, v, 3)) for u, v, _ in f], (0, 3, 9))
    # The low vault over the aisle, along it.
    n = 8; m = 6; mid, wide = (back - F) / 2, (-back - F) / 2; sec = lambda t: (mid + wide * t, 3.56 + .34 * (1 - t * t))
    aim(p, [(-X - .02, back - .04, 3.54), (X + .02, back - .04, 3.54), (X + .02, mid, 3.97), (-X - .02, mid, 3.97)], MORTAR * .35, (0, mid, 0), False); aim(p, [(-X - .02, -F + .02, 3.54), (X + .02, -F + .02, 3.54), (X + .02, mid, 3.97), (-X - .02, mid, 3.97)], MORTAR * .35, (0, mid, 0), False)
    for i in range(n):
        (a, u), (b, v) = sec(-1 + 2 * i / n), sec(-1 + 2 * (i + 1) / n)
        for k in range(-1, m + 1):
            c, d = max(-X, -X + (k + .5 * (i % 2)) * 2 * X / m + .012), min(X, -X + (k + 1 + .5 * (i % 2)) * 2 * X / m - .012)
            if d - c > .08: t = clay(c, i, 6); aim(p, [(c, a + .010, u), (d, a + .010, u), (d, b - .010, v), (c, b - .010, v)], [blend(t * f, TIMBER, .45 * left_over(c, i * .3, 8)) for f in (.9, 1.1, 1.05, .9)], (0, mid, 0))
    return done(p, stand=False)


def coffers(u, v, q=S_ / 2):
    """(along, across): painted beams, plaster and silk of the ceiling upstairs."""
    m = min(q / 2 - abs((v + S_) % q - q / 2), B / 2 - abs(u)); s = left_over(v * .7, u * .7, 9, .84)
    return (TIMBER * .9, s) if m < .34 else (DUST * .75, .8 * s) if m < .66 else (RED * .82, s)


def vault(name='vault', rose=False):
    """One bay of the great vault. With `rose`: half of the dome of coloured glass, brushed onto the brick; two of them make the whole."""
    p = P(name, 25 + rose); q = S_ / 2; R = 3.72
    def colour(u, v):
        if rose:
            r, a = math.hypot(B / 2 - u, v), math.atan2(v, B / 2 - u) / math.tau * 26; k = math.floor(a); s = left_over(v * .8, u * .8, 11, .92)
            if r < R: return (OCHRE * .9 if r > 3.42 else ((GRASS, SKY * 1.1)[k % 2] if r > 2.52 else (OCHRE * .5, SKY * .95, SKY * 1.15)[k % 3] if r > 1.62 else (RED * 1.1, SKY)[k % 2] if r > .8 else OCHRE)), s
        return coffers(u, v)
    brickwork(p, (-B / 2, B / 2), -S_, S_, colour, B / 6 if rose else B / 5, .30 if rose else .36, wide=.02, seed=8, lost=.05 if rose else .08)
    for k in range(4):
        x = -S_ + (k + .5) * q
        if rose and k in (1, 2): continue
        outline(p, -B / 2 + .34, B / 2 - .34, x - q / 2 + .34, x + q / 2 - .34, .055, OCHRE * .55, .010, .05); outline(p, -B / 2 + .66, B / 2 - .66, x - q / 2 + .66, x + q / 2 - .66, .070, OCHRE * .85, .010, .05); star(p, 0, x, .74, OCHRE * 1.0)
    if rose:
        at = lambda r, a: (B / 2 - r * math.cos(a), r * math.sin(a))
        for r, w, t in ((R - .13, .15, OCHRE * 1.1), (2.52, .06, OCHRE * .7), (1.62, .06, OCHRE * .7), (.8, .07, OCHRE * .7)): n = max(5, round(r * 4)); brush(p, [at(r + rng.uniform(-.03, .03), -PI / 2 + PI * i / n) for i in range(n + 1)][::-1], w, t, .012, 1)
        for i in range(13): a = -PI / 2 + PI * (i + .5) / 13; r1 = R - .2 if rng.random() > .2 else 2.6; line(p, at(.8, a), at(r1, a + rng.uniform(-.03, .03)), .055, OCHRE * .65, .012, 3)
        for k in range(5): a = rng.uniform(-1.4, 1.4); r = rng.uniform(1, 3.2); x, y = at(r, a); line(p, (x, y), (x + .02, y + rng.uniform(.3, .7)), .03, SKY * .9, .013, 1)
    onvault(p, 0)
    return done(p, .3, .5, grime=.35, stand=False)


def rib():
    """An arch of limestone under the vault, on two corbels."""
    p = P('rib', 27); n = 24; w = .22; first = len(p.points); e = S_ - .10
    for k in range(n):
        a, b = -e + 2 * e * (k + .02) / n, -e + 2 * e * (k + .98) / n; t = vk.lime(k * .9, 0, 3) * .78; o = .34 if k in (n // 2 - 1, n // 2) else .29
        quad(p, -w, w, a, b, o, [t * f for f in (.85, .85, .95, .95)])
        for s in (-1, 1): q = [(s * w, a, o), (s * w, a, -.02), (s * w, b, -.02), (s * w, b, o)]; p.face(q if s > 0 else q[::-1], [t * f for f in (1.1, .75, .75, 1.1)])
    onvault(p, first)
    for s in (-1, 1): p.sweep(rect(.44, .50, s * 8.64, 0), [(-.19, 4.16, .5), (-.12, 4.22, .9), (-.02, 4.50, 1.0), (.03, 4.56, 1.4), (.03, 4.68, 1.0), (-.03, 4.72, 1.4), (-.03, 4.94, 1.0)], LIME * .85, cap=1)
    return done(p, .3, .4, stand=False)


def liftwall(high=4.5):
    """The wall behind you. In its middle the flat bed for the lift's own front; over it the gilt sun of the lobby, brushed on with ochre."""
    p = P('liftwall', 28); X = AV + .02
    with p.wall((0, -.015, 0)):
        for spans, y0, y1 in ((lambda y: [(-2.70, -.86), (.86, 2.70)], 0, 2.76), (lambda y: [(-2.70, 2.70)], 2.76, high)): brickwork(p, spans, y0, y1, lambda x, y: (GRASS * .8 if abs(x) > 1.8 else SOOT, .7 * left_over(x, y, 3)), .62, .24, z=0, hide=lambda x, y: abs(x) < 1.6 and y < 4.0)
        for s in (-1, 1): outline(p, *sorted((s * 1.90, s * 2.44)), .34, high - .3, .03, OCHRE * .8, .004, .012)
    for s in (-1, 1):  # hewn stone at both sides of it
        x = s * (2.6 + XC) / 2; w = XC - 2.6
        p.sweep([(x - w / 2, 0), (x - w / 2, -.38), (x + w / 2, -.38), (x + w / 2, 0)], [(0, 0, .5), (0, .36, .9), (-.03, .39, 1.4), (-.03, 2.30, .95), (-.035, 2.32, .5), (-.03, 2.34, 1.0), (-.03, 4.20), (0, 4.28, 1.4), (0, high, 1.1)], LIME * .8, False)
        with p.wall((0, -.008, 0)): quad(p, *sorted((s * 2.6, s * (XC + .1))), 0, high + .2, 0, SOOT, False)
        with p.wall((x, -.35, 0)): line(p, (0, .75), (0, 3.95), .20, RED * .8, .010, 4); outline(p, -.19, .19, .62, 4.05, .03, OCHRE * .8, .011, .01)
    p.face([(-XC, -.01, high), (XC, -.01, high), (XC, -.40, high), (-XC, -.40, high)], LIME * .35)
    with p.wall((0, -F, 0)):
        def paint(x, y): return (TIMBER, .8 * left_over(x, y, 1)) if y < 4.03 else (GRASS * .55, .85 * left_over(x, y, 6))
        brickwork(p, lambda y: [(-X, -XC + .1), (XC - .1, X)] if y < high + .12 else [(-X, X)], 3.94, 6.52, paint, .80, .285, top=lambda x: vy(x) + .15, bed=False)
        us = np.linspace(-X, X, 25)
        for a, b in zip(us, us[1:]): lo = high + .002 if abs(a + b) / 2 < XC - .1 else 3.94; p.face([(a, lo, -.013), (b, lo, -.013), (b, min(6.59, vy(b) + .12), -.013), (a, min(6.59, vy(a) + .12), -.013)], MORTAR * .30, False)
        for s in (-1, 1): painted_rail(p, *sorted((s * (XC + .3), s * (X - .1))))
        z = high + .16   # the sun
        for k in range(15):
            a = (k + .5) / 15 * PI; far = (1.55 if k % 2 == 0 else 1.15) * rng.uniform(.86, 1.08)
            if k in (3, 10): far *= .5
            line(p, (.44 * math.cos(a), z + .44 * math.sin(a)), (far * math.cos(a), z + far * .92 * math.sin(a)), .15 if k % 2 == 0 else .10, OCHRE * (.95 if k % 2 == 0 else .55), .010, 2)
        brush(p, [(.36 * math.cos(k / 10 * PI), z + .34 * math.sin(k / 10 * PI)) for k in range(11)], .10, OCHRE * 1.1, .012); lob.hole(p, 0, z + .13, .012, .22)
    p.sweep([(-X, -F), (-XC, -F)], [(0, 3.99, .6), (.05, 4.02, .8), (.05, 4.09, 1.2), (0, 4.12, 1.4)], LIME * .85, False); p.sweep([(XC, -F), (X, -F)], [(0, 3.99, .6), (.05, 4.02, .8), (.05, 4.09, 1.2), (0, 4.12, 1.4)], LIME * .85, False)
    p.sweep([(-XC, 0), (XC, 0)], [(.40, high, .6), (.44, high + .03, 1.3), (.44, high + .12, 1.0), (F, high + .15, 1.4)], LIME * .85, False)
    return done(p, .35, .35, area=.03)


# ---------------------------------------------------------------- floor
def flags(p, x0, x1, y0, y1, nx, ny, r, skip=None):
    """The inlaid marble of the lobby, in worn flagstones, with a dark brick at every corner."""
    w, d, c = (x1 - x0) / nx, (y1 - y0) / ny, .15; g = .010
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + .5) * w, y0 + (j + .5) * d
            if skip and skip(x, y): continue
            quad(p, x - w / 2, x + w / 2, y - d / 2, y + d / 2, .001, SOOT * .8, False)
            t = (SLAB * .92 if (i + j) % 2 else SLATE * .95) * r.uniform(.80, 1.12); a, b = w / 2 - g, d / 2 - g; e = lambda: r.uniform(-.022, .016)
            if r.random() < .05: t = blend(t, RED, .4)
            pts = [(-a + c + e(), -b), (a - c + e(), -b), (a, -b + c + e()), (a, b - c + e()), (a - c + e(), b), (-a + c + e(), b), (-a, b - c + e()), (-a, -b + c + e())]
            f = p.add([(x + u, y + v, .006) for u, v in pts], [t * (1 + .5 * fuzz((x + u) * 1.3, (y + v) * 1.3, 3)) * r.uniform(.88, 1.1) for u, v in pts], False); p.tie(range(f, f + 8), False)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    if r.random() < .10: continue
                    q = [(x + sx * a, y + sy * b, .006), (x + sx * (a - c + .025), y + sy * b, .006), (x + sx * a, y + sy * (b - c + .025), .006)]; p.face(q if sx * sy > 0 else [q[0], q[2], q[1]], clay(x, y, 1) * .42, False)


def floor():
    p = P('floor', 31); flags(p, -2, 2, -L / 12, L / 12, 5, 5, random.Random(8)); return done(p, .1, 1, grime=.45)


def keyline(s=HOLE, out=0.0):
    """The keyhole's outline, counter-clockwise from the left end of its foot."""
    return [(-.20 * s - out, -.54 * s - out), (.20 * s + out, -.54 * s - out)] + [((.24 * s + out) * math.cos(a), .22 * s + (.24 * s + out) * math.sin(a)) for a in (math.radians(k) for k in range(-50, 231, 20))]


def reach_of(c, s, pts):
    """How far the outline is from the middle in the direction (c, s)."""
    best = 0
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        ex, ey = bx - ax, by - ay; det = c * -ey + s * ex
        if abs(det) < 1e-9: continue
        t, q = (ax * -ey + ay * ex) / det, (c * ay - s * ax) / det
        if t > 0 and -1e-6 <= q <= 1 + 1e-6: best = max(best, t)
    return best


def bottle_end(p, x, y, r, z, kind):
    """The foot of a bottle, set into the floor; the light below comes through it."""
    f = rng.uniform(0, 1); old = p.mat; p.mat = 'walnut'
    if r > .07: p.face([(x + r * 1.22 * math.cos(f + k / 6 * math.tau), y + r * 1.22 * math.sin(f + k / 6 * math.tau), z) for k in range(6)], SOOT * .8, False)
    if kind == 'dead': p.face([(x + r * math.cos(f + k / 6 * math.tau), y + r * math.sin(f + k / 6 * math.tau), z + .003) for k in range(6)], BOTTLE * .5, False)
    else: p.mat = kind; p.face([(x + r * math.cos(f + k / 6 * math.tau), y + r * math.sin(f + k / 6 * math.tau), z + .003) for k in range(6)], PAPER, False)
    p.mat = old


def ground():
    """The emblem of broken bottles and brick, the hole in its middle, and what is down there. In the room's own frame."""
    p = P('ground', 33); r = random.Random(4); R = MEDR
    flags(p, -4, 4, L / 6, L / 3, 10, 5, random.Random(5), lambda x, y: math.hypot(x, y - MED) < 1.55)
    with p.moved((0, MED, 0)):
        n = 32; key = keyline(); wave = lambda q, z: [(q * (1 + .012 * math.sin(5 * k)) * math.cos(k / n * math.tau), q * (1 + .012 * math.sin(5 * k)) * math.sin(k / n * math.tau), z) for k in range(n)]
        annulus(p, wave(R, .009), wave(R - .09, .011), lambda k, i: OCHRE * .45 * r.uniform(.6, 1.2)); annulus(p, wave(R - .09, .010), wave(R - .43, .010), lambda k, i: GRASS * .42 * r.uniform(.6, 1.4)); annulus(p, wave(R - .43, .011), wave(R - .50, .011), lambda k, i: OCHRE * .45 * r.uniform(.6, 1.2))
        annulus(p, wave(R - .50, .009), wave(.93, .009), lambda k, i: SOOT * 1.4)
        for q0, q1, m in ((1.95, 1.46, 17), (1.44, .95, 12)):  # broken plates and paving
            for k in range(m): a, b = (k + r.uniform(.02, .10)) / m * math.tau, (k + 1 - r.uniform(.02, .10)) / m * math.tau; t = blend(CHALK, SLAB, r.uniform(.2, .9)) * r.uniform(.34, .60); u = lambda q, s: (q * math.cos(s), q * math.sin(s), .012); p.face([u(q1, a), u(q0 - r.uniform(0, .07), a), u(q0 - r.uniform(0, .05), b), u(q1 + r.uniform(0, .06), b)], [t * r.uniform(.8, 1.2) for _ in range(4)], False)
        annulus(p, wave(.95, .013), wave(.88, .013), lambda k, i: OCHRE * .5 * r.uniform(.7, 1.2))
        inner = [(q * math.cos(a), q * math.sin(a), .012) for a, q in ((k / n * math.tau, reach_of(math.cos(k / n * math.tau), math.sin(k / n * math.tau), keyline(HOLE, .05))) for k in range(n))]; annulus(p, wave(.88, .012), inner, lambda k, i: RED * r.uniform(.55, .95))
        rays = 7   # upstairs there are eight
        for k in range(rays):
            a = (k + .25) / rays * math.tau + r.uniform(-.06, .06); c, s = math.cos(a), math.sin(a); t = (GRASS * .7, RED * .8)[k % 2]; at = lambda u, v, z=.015: (u * c - v * s, u * s + v * c, z)
            for w in (-1, 1): f = [at(.90, 0), at(.98, w * .33), at(2.02, w * .02)]; p.face(f if w < 0 else f[::-1], t * (1.0 if w > 0 else .6), False)
            kind = 'glow-glass' if k % 2 == 0 else 'glow-dial'
            for u, vs, e in ((1.06, (-.155, 0, .155), .062), (1.21, (-.085, .085), .064), (1.37, (-.075, .075), .058), (1.52, (0,), .066), (1.68, (0,), .055), (1.82, (0,), .042)):
                for v in vs: bottle_end(p, *at(u, v)[:2], e, .017, 'dead' if r.random() < .16 else kind)
        for k in range(18): a = (k + .5) / 18 * math.tau; bottle_end(p, (R - .26) * math.cos(a), (R - .26) * math.sin(a), .080, .013, 'dead' if k in (4, 11) else 'glow-dial' if k % 2 else 'glow-glass')
        # Kerb, grate, shaft, chamber.
        iron = blend(FE, RUST, .4) * .8; p.sweep(key, [(.155, .008, .5), (.145, .085, .9), (.115, .105, 1.3), (.015, .105, 1.5), (0, .090, .9), (0, -.02, .6)], LIME * .62, True)
        for y in (-.62, -.38, -.14, .12, .38, .60): e = min(reach_of(1, 0, [(a, b - y) for a, b in key]), .5) + .03; p.pipe([(-e, y, .072), (e, y, .072)], .014, iron, 4)
        for x in (-.12, .12): p.pipe([(x, -.84, .060), (x, .70, .060)], .012, iron * .9, 4)
        p.mat = 'glow-dial'
        for (ax, ay), (bx, by) in zip(key, key[1:] + key[:1]): aim(p, [(ax, ay, -.02), (bx, by, -.02), (bx, by, -.30), (ax, ay, -.30)], PAPER, (0, 0, -.1), False)
        p.mat = 'walnut'; x0, x1, y0, y1 = -.86, .86, -.98, 1.16; hot = [EARTH * .5, EARTH * .5, RED * .35, RED * .35]
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): aim(p, [(*a, -DEEP_), (*b, -DEEP_), (*b, -.29), (*a, -.29)], hot[::-1], (0, .1, -.9), False)
        p.face([(x0, y0, -DEEP_), (x1, y0, -DEEP_), (x1, y1, -DEEP_), (x0, y1, -DEEP_)], SOOT * 2, False)
        first = len(p.tones)
        with scaled(p, .057, (0, -7.6 * .057, -DEEP_ + .002)): small_lobby(p)
        p.tones[first:] = [t * .50 for t in p.tones[first:]]
    return done(p, .1, 1, [], grime=.15, stand=False)


def small_lobby(p):
    """The lobby as it is upstairs, true in every detail, seventeen times smaller; on its emblem somebody who looks up. In the lobby's own metres (x, d, height)."""
    up = (0, 13, 60); inside = (0, 13, 4); g = GILT * 1.5; wine = WINE * 1.8
    for i in range(6):
        for j in range(6): quad(p, -12 + 4 * i, -8 + 4 * i, L / 6 * j, L / 6 * (j + 1), .02, MARBLE * (.95 if (i + j) % 2 else .60), False)
    quad(p, -1.5, 1.5, .5, 25.8, .10, g * .8, False); quad(p, -1.2, 1.2, .5, 25.8, .16, wine, False)
    for q, z, t in ((2.6, .2, GREEN * 2), (2.2, .26, MARBLE * 1.1), (.95, .32, wine)): p.face([(x, 7.6 + y, z) for x, y, _ in ring_of(q, 14)], t, False)
    p.mat = 'glow-dial'; hole(p, 0, 7.6, .40, 1.4, PAPER); p.mat = 'walnut'
    for lo, hi, t in ((0, 4.1, WINE * 1.5), (4.1, 4.7, g * .8), (4.7, 7.6, GREEN * 1.7), (7.6, 8.0, g * .7)):
        for a, b in (((-12, 0), (12, 0)), ((12, 0), (12, 26)), ((12, 26), (-12, 26)), ((-12, 26), (-12, 0))): aim(p, [(*a, lo), (*b, lo), (*b, hi), (*a, hi)], t, inside, False)
    for s in (-1, 1):
        a, b = sorted((s * 9.2, s * 12)); quad(p, a, b, 0, 17.2, 4.5, WOOD * 2, False); aim(p, [(s * 9.2, 0, 4.1), (s * 9.2, 17.2, 4.1), (s * 9.2, 17.2, 5.4), (s * 9.2, 0, 5.4)], g * .75, (0, 9, 5), False)
        for k in range(1, 5):
            with p.moved((s * 9.2, F + k * B, 0)): p.turn([(.42, 0, .8), (.36, 4.2, 1.3)], MARBLE * 1.2, 5)
        ts = [PI / 2 * k / 7 for k in range(8)]
        for u, v in zip(ts, ts[1:]):
            q = [(s * x, y + L, z) for (x, y), z in ((INNER.at(u), climb(u)), (OUTER.at(u), climb(u)), (OUTER.at(v), climb(v)), (INNER.at(v), climb(v)))]; aim(p, q, [wine, wine, wine * .7, wine * .7], up, False); aim(p, [(*q[0][:2], 0), (*q[3][:2], 0), (*q[3][:2], q[3][2] + .8), (*q[0][:2], q[0][2] + .8)], WOOD * 1.9, (0, 14, 2), False)
        p.mat = 'glow-dial'; p.stud(s * 7.0, 17.1, 2.3, .34, PAPER, 1); p.mat = 'walnut'
    quad(p, -2.9, 2.9, 22.6, 26, 4.5, WOOD * 2, False); aim(p, [(-2.9, 22.6, 4.0), (2.9, 22.6, 4.0), (2.9, 22.6, 5.4), (-2.9, 22.6, 5.4)], g * .75, (0, 9, 5), False)
    p.mat = 'glow-dial'; aim(p, [(-1.1, 25.8, 0), (1.1, 25.8, 0), (1.1, 25.8, 3.4), (-1.1, 25.8, 3.4)], PAPER, (0, 9, 2), False); aim(p, [(.95 * math.cos(a), 22.5, 5.3 + .95 * math.sin(a)) for a in (k / 10 * math.tau for k in range(10))], PAPER, (0, 0, 5.3), False); p.mat = 'walnut'
    spot = lambda q, z: (DESK[0] + q[1], DESK[1] - q[0], z)
    for k in range(6):
        u, v = (RADIUS * WING * (q / 3 - 1) for q in (k, k + 1)); a, b, c, d = on(u)[:2], on(v)[:2], on(v, -DEEP)[:2], on(u, -DEEP)[:2]; aim(p, [spot(q, 1.1) for q in (a, b, c, d)], LEATHER * 2, up, False); aim(p, [spot(a, 0), spot(b, 0), spot(b, 1.1), spot(a, 1.1)], WOOD * 2.2, (0, 11, 2), False)
    aim(p, [(11.8, 8.9, 1.0), (11.8, 12.8, 1.0), (11.8, 12.8, 3.6), (11.8, 8.9, 3.6)], g, inside, False)
    with p.moved((-5.2, 8.5, 0)): p.turn([(1.25, 0, .6), (1.25, .5, 1.3), (.6, .5, .8), (.45, 1.1, 1.4), (0, 1.1)], wine, 9); [p.face([(0, 0, 2.2), (1.2 * math.cos(a), 1.2 * math.sin(a), 1.7), (1.1 * math.cos(a + .6), 1.1 * math.sin(a + .6), 2.0)], LEAF * 2.2, False) for a in (k * 1.05 for k in range(6))]
    p.mat = 'glow-dial'; aim(p, [(-11.5, 6.0, .1), (-11.5, 7.3, .1), (-11.5, 7.3, 1.1), (-11.5, 6.0, 1.1)], PAPER, inside, False)
    for x in (-1.3, 0, 1.3):
        for s in (-1, 1): p.stud(x, 13 + s * .6, 5.2, .26, PAPER, 1.4)
    p.mat = 'walnut'; p.pipe([(-2.4, 13, 5.9), (2.8, 13, 5.9)], .16, g * 1.3, 4); p.pipe([(-2.9 + .8 * math.cos(a), 13 + .0, 5.9 + .8 * math.sin(a)) for a in (k / 8 * math.tau for k in range(9))], .13, g * 1.3, 3); p.box((.8, .16, 1.0), (2.2, 13, 5.4), g * 1.2)
    with p.moved((.2, 5.2, .1)): p.turn([(.52, 0, .5), (.40, 1.0, 1.0), (.50, 1.75, 1.2), (.14, 2.05, .8)], rgb('#20242c') * 1.4, 7); p.turn([(.14, 2.0, .7), (.34, 2.25, 1.0), (.30, 2.52, 1.2), (0, 2.66, 1.3)], rgb('#d8c0a0'), 7); p.stud(-.12, -.08, 2.60, .06, BLACK, .3); p.stud(.12, -.08, 2.60, .06, BLACK, .3)


RUN = 2.227


def runner():
    """The red carpet, laid in brick. Its sprays point the wrong way: back to the lift."""
    p = P('runner', 35); a = RUN / 2; quad(p, -1.38, 1.38, -a, a, .004, SOOT * 1.1, False)
    for s in (-1, 1):
        for x0, x1, t, n in ((1.38, 1.27, CHALK * .42, 4), (1.25, 1.17, SOOT * 2, 1)):
            u, v = sorted((s * x0, s * x1))
            for k in range(n): quad(p, u + .004, v - .004, -a + 2 * a * k / n + .006, -a + 2 * a * (k + 1) / n - .006, .012 + rng.uniform(0, .004), t * rng.uniform(.75, 1.2), False)
    n, w = 11, 2.32 / 6; h = 2 * a / n
    for j in range(n):
        for i in range(-1, 6):
            u, v = max(-1.16, -1.16 + (i + .5 * (j % 2)) * w), min(1.16, -1.16 + (i + 1 + .5 * (j % 2)) * w)
            if v - u > .05: t = blend(clay(i, j, 2) * .75, RED, .72) * rng.uniform(.75, 1.15); quad(p, u + .007, v - .007, -a + j * h + .007, -a + (j + 1) * h - .007, .014 + rng.uniform(-.003, .003), [t * f for f in (.85, 1.1, 1.0, .9)], False)
    for y in (-RUN / 4, RUN / 4):
        for s in (-1, 1): p.face([(0, y - .36, .020), (s * .30, y + .04, .020), (s * .13, y + .08, .020), (0, y - .14, .020)][::s], OCHRE * .42 * rng.uniform(.8, 1.2), False)
        lob.kite(p, 0, y + .16, .020, .08, .13, OCHRE * .5)
    return done(p, .1, 1, grime=.55)


def feet():
    """Where somebody stands barefoot in the white dust: only the prints. Toes to -Y."""
    p = P('feet', 36)
    for s in (-1, 1):
        with p.moved((s * .125, 0, .0245), (0, 0, s * 7)), scaled(p, 1.22):
            sole = [(.030, .125), (.012, .150), (-.018, .148), (-.036, .118), (-.034, .06), (-.026, .0), (-.046, -.062), (-.030, -.098), (.012, -.108), (.044, -.088), (.050, -.045), (.030, .01), (.028, .06)]; t = CHALK * .95
            f = p.add([(s * x, y, 0) for x, y in sole], [t * rng.uniform(.7, 1.1) for _ in sole], False); p.tie(range(f, f + len(sole)) if s > 0 else reversed(range(f, f + len(sole))), False)
            for k, (x, y, q) in enumerate(((-.036, -.128, .019), (-.012, -.141, .014), (.010, -.138, .013), (.030, -.127, .012), (.047, -.110, .010))): p.face([(s * x + q * math.cos(a), y + q * 1.2 * math.sin(a), 0) for a in (i / 5 * math.tau for i in range(5))], t * rng.uniform(.75, 1.1), False)
    return done(p, .1, 1, grime=.1)


# ---------------------------------------------------------------- the stairs
def flight(p):
    """The right-hand flight. It climbs as it does upstairs, and ends in the wall."""
    mix = lambda f, t, z: (INNER.at(t)[0] * (1 - f) + OUTER.at(t)[0] * f, INNER.at(t)[1] * (1 - f) + OUTER.at(t)[1] * f, z); n = len(RISERS)
    for k, t in enumerate(RISERS):
        z = (k + 1) * lob.RISE; w = OAK * rng.uniform(.75, 1.1)
        for f0, f1, tone in ((0, .15, w), (.15, .85, RED * rng.uniform(.8, 1.1)), (.85, 1, w)): aim(p, [mix(f0, t, z - lob.RISE), mix(f1, t, z - lob.RISE), mix(f1, t, z), mix(f0, t, z)], [tone * .6, tone * .6, tone * 1.45, tone * 1.45], (CX + 4, D0 - L - 9, z))
        if k < n - 1: u = RISERS[k + 1]; aim(p, [mix(0, t, z), mix(1, t, z), mix(1, u, z), mix(0, u, z)], [w * 1.2, w * 1.2, w * .55, w * .55], (0, 0, 99))
    m = 14; low = .30
    rail(p, even(INNER, m, 0, climb), [(0, -low, .6), (.035, -low + .02, 1.2), (.035, .09, 1.0), (.02, .11, 1.5), (-.075, .11, 1.1), (-.075, -.10, .6)], OLD * 1.5)
    p.pipe(even(INNER, m, -.015, lambda t: climb(t) + .93), .036, COPPER * .9, 6)
    for k in (0, 5, 10): t = INNER.t(INNER.long * k / m); p.pipe([(*INNER.at(t, -.015), climb(t) + .1), (*INNER.at(t, -.015), climb(t) + .93)], .024, COPPER * .7, 5)
    first = len(p.points); high = lambda u: climb(INNER.t(min(INNER.long, max(0, u)))) - low
    with p.wall():
        k_ = INNER.long / 8
        def paint(x, y): a = abs((x / k_) % 1 - .5) * k_; s = left_over(x, y, 2); return (TIMBER * .8 if y < .25 else (RED if y > 1.2 else TIMBER * 1.3) if a < k_ / 2 - .12 and y < high(x) - .14 and not 1.02 < y < 1.2 else TIMBER, s)
        brickwork(p, (0, INNER.long), 0, 4.2, paint, .62, .24, seed=5, bed=False, top=high)
        for k in range(14): a, b = INNER.long * k / 14, INNER.long * (k + 1) / 14; p.face([(a, 0, -.013), (b, 0, -.013), (b, high(b), -.013), (a, high(a), -.013)], MORTAR * .3, False)
        for k in range(8):
            a, b = k * k_ + .11, (k + 1) * k_ - .11; ha, hb = high(a) - .15, high(b) - .15
            if hb > .62: outline(p, a, b, .34, min(1.0, hb), .035, OCHRE * .45)
            if hb > 1.7:
                for u, v in (((a, 1.26), (b, 1.26)), ((b, 1.26), (b, hb)), ((b, hb), (a, ha)), ((a, ha), (a, 1.26))): line(p, u, v, .045, OCHRE * .8)
                if hb > 2.2: sprig(p, (a + b) / 2, (1.26 + hb) / 2, 1.1, OCHRE * .55)
    bend(p, first, INNER)
    # The wall beside the flight, up to the vault.
    first = len(p.points); base = lambda u: climb(OUTER.t(min(OUTER.long, max(0, u)))); over_ = lambda u: vy(OUTER.at(OUTER.t(min(OUTER.long, max(0, u))))[0])
    with p.wall():
        def paint(x, y): s = left_over(x, y, 7); return (TIMBER * 1.1, s) if y < base(x) + .95 else (OCHRE * .55, .8 * s) if y < base(x) + 1.10 else (RED, s) if y < 3.6 else (TIMBER, .9 * s) if y < 4.05 else (GRASS * .55, .9 * s)
        brickwork(p, (0, OUTER.long), 0, 6.5, paint, .74, .275, seed=6, bed=False, top=lambda u: over_(u) + .13, low=lambda u: base(u) - .30)
        for k in range(18): a, b = OUTER.long * k / 18, OUTER.long * (k + 1) / 18; p.face([(a, max(0, base(a) - .4), -.013), (b, max(0, base(b) - .4), -.013), (b, over_(b) + .14, -.013), (a, over_(a) + .14, -.013)], MORTAR * .3, False)
        u0 = next(q for q in np.linspace(0, OUTER.long, 200) if base(q) + .15 < 4.1); painted_rail(p, float(u0), OUTER.long - .1); line(p, (float(u0) + .3, 3.62), (OUTER.long - .05, 3.62), .07, OCHRE * .7, .010, 7)
        for q in (1.75, 3.55):  # two oval frames, brushed; nobody remembered who hung in them
            x, y = OUTER.long - q, base(OUTER.long - q) + 1.78; ring_ = [(x + .32 * math.cos(a), y + .42 * math.sin(a)) for a in (k / 12 * math.tau for k in range(13))]; p.face([(a, b, .008) for a, b in ring_[:-1]], SOOT * 1.6, False); brush(p, ring_, .085, OCHRE, .011, 1); brush(p, [(x - .13, y - .30), (x - .06, y - .12), (x, y + .10)], .15, SLATE * .8, .012)
    bend(p, first, OUTER)
    aim(p, [(8.79, D0 - L + .012, 2.6), (9.27, D0 - L + .012, 2.6), (9.27, D0 - L + .012, 5.0), (8.79, D0 - L + .012, 5.0)], [BRICK * .5] * 2 + [TIMBER] * 2, (9, 0, 4))
    p.face([(8.80, D0 - L - .02, SPRING), (8.80, D0 - L + 2.75, SPRING), (9.26, D0 - L + 2.75, SPRING), (9.26, D0 - L - .02, SPRING)], LIME * .5)


def newel(p, x, y):
    """A post from a cellar door; on it, instead of the globe, a carboy with a candle inside."""
    with p.moved((x, y, 0)):
        p.sweep(rect(.36, .36), [(.03, 0, .5), (.03, .20, .9), (0, .23, 1.4), (0, 1.12, 1.0), (.04, 1.16, 1.3), (.04, 1.26, 1.1), (-.03, 1.28, 1.4)], OLD * 1.5, cap=1.2)
        with p.wall((0, -.18, 0)): lob.hole(p, 0, .72, .004, .28, SOOT); [p.stud(q, v, .0, .022, FE * 1.4) for q in (-.13, .13) for v in (.32, 1.02)]
        p.turn([(.135, 1.28, .6), (.15, 1.31, 1.0), (.15, 1.36, 1.3), (.10, 1.40, .8)], STRAW * .5, 9); p.mat = 'glow-dial'; p.turn([(.10, 1.38), (.185, 1.48), (.205, 1.60), (.16, 1.73), (.065, 1.82), (.045, 1.88)], PAPER, 10); p.mat = 'walnut'; p.turn([(.050, 1.87, .8), (.060, 1.90, 1.4), (.035, 1.905, .8), (.030, 1.97, 1.2), (0, 1.975, 1.4)], rgb('#a8855a') * .8, 7)


def stairgate():
    """Shuts either flight: cellar bars, the head of a cask for a lock. Origin on the floor."""
    p = P('stairgate', 41); half = GATE[1]; iron = blend(FE, RUST, .45)
    with p.wall():
        for x in (-half + .03, half - .03): p.box((.07, 2.05, .07), (x, 1.025, .02), OLD * 1.5, 'BD')
        for y in (.16, 1.90): p.box((2 * half, .055, .03), (0, y, .02), iron * 1.1, 'BLR')
        for k in range(9): x = half * (-1 + (2 * k + 1) / 9); h = 2.12 + .12 * math.sin(k * 2.1); p.pipe([(x + .02 * math.sin(k * 5), .05, .015), (x, 1.1, .015), (x + .03 * math.sin(k * 3), h, .015)], .016, iron * rng.uniform(.8, 1.3), 4)
        with p.moved((0, 1.40, .03)):
            p.turn([(.43, 0, .6), (.45, .02, .9), (.45, .09, 1.2), (.425, .10, 1.5), (.415, .08, .8)], iron * 1.2, 16); vk.planks(p, .42, .080, OAK * 1.0, 5); lob.hole(p, 0, .01, .084, .54, SOOT * .4); brush(p, [(.33 * math.cos(a), .33 * math.sin(a)) for a in (k / 14 * math.tau for k in range(15))], .05, OCHRE * .9, .084, 1)
    return done(p, .3, .35)


def baluster():
    """Two bottles, mouth to mouth: from a distance exactly a turned baluster."""
    p = P('baluster', 42); p.mat = 'brass'; p.turn([(.040, 0, .5), (.043, .03, .9), (.043, .20, 1.2), (.015, .31, 1.6), (.015, .43, .8), (.043, .55, 1.2), (.043, .76, 1.0), (.040, .79, 1.5)], BOTTLE * .9, 6); return done(p, .15, .6, grime=.2)


def grandstair():
    """Everything at the exit's end. Origin on the floor, in the middle of the back boundary."""
    p = P('grandstair', 43); y = D0 - L; flight(p); newel(p, GX - WIDE, y)
    with p.moved(((GX + 12 - F) / 2, y, 0)), p.wall(): w = (12 - F - GX) / 2 + .01; brickwork(p, (-w, w), 0, 3.96, lambda a, b: lower_paint(a, b, w), .62, .24, seed=4, wide=.03)
    mirror_x(p, 0, 0)
    y0, back = D1 - L, -F; X = CX + .02
    with p.wall((0, y0, 0)):
        def paint(x, v): s = left_over(x, v, 12); return (TIMBER, s) if v < 1.1 else (RED, .85 * s) if v < 3.6 and abs(x) > PASS else (TIMBER, .9 * s) if v < 4.45 else (GRASS * .5, .9 * s)
        brickwork(p, arched(PASS, PS, PR, X, .15), 0, 6.58, paint, .68, .26, seed=9); voussoirs(p, PS, PASS, PR, .28, .05, -.35, 21, lambda a, b: vk.lime(a * 2, b, 4) * .85)
        for s in (-1, 1): [vk.stone(p, *sorted((s * PASS, s * (PASS + (.17 if j % 2 else .30)))), PS * j / 9 + .006, PS * (j + 1) / 9 - .006, -.02, .05, vk.lime(j, s, 3) * .85) for j in range(9)]; quad(p, *sorted((s * PASS, s * (PASS + .12))), 0, PS + .02, -.013, SOOT, False)
        for s in (-1, 1): painted_rail(p, *sorted((s * .98, s * 2.84)), 4.80, .72, runs=0)
    with p.moved((0, y0 - .06, CLOCK_Y)), p.wall(): face_of_clock(p)
    for s in (-1, 1):  # the sides of the passage, and the wall in which the stairs end, with a door that is only paint
        with p.moved((s * PASS, (y0 + back) / 2, 0), (0, 0, -90 * s)), p.wall(): d = (back - y0) / 2; brickwork(p, (-d - .03, d + .03), 0, 3.62, lambda a, b: lower_paint(a, b, d), .78, .28, seed=s)
        with p.moved((s * X, y0 + 1.1, 0), (0, 0, 90 * s)), p.wall():
            brickwork(p, (-1.12, 1.24), 4.30, 6.52, lambda a, b: (GRASS * .6, .9 * left_over(a, b, 3)), .80, .28, seed=2 + s, lost=.05); outline(p, -.46, .46, 4.56, 6.05, .10, OCHRE * .8); [outline(p, x - .15, x + .15, 4.75, 5.85, .04, CHALK * .7) for x in (-.20, .20)]; p.mat = 'walnut'
            with p.moved((.36, 5.35, .0)): p.turn([(.040, 0), (.018, .03, .8), (.042, .07, 1.3), (0, .095, 1.6)], BRASS, 7)
    m = 10; arc = [(PASS * math.cos(PI * k / m), PS + PR * math.sin(PI * k / m)) for k in range(m + 1)]
    for (a, u), (b, v) in zip(arc, arc[1:]): aim(p, [(a, y0 + .27, u + .022), (b, y0 + .27, v + .022), (b, back + .03, v + .022), (a, back + .03, u + .022)], [blend(BRICK * .7, OCHRE, .3)] * 2 + [blend(BRICK * 1.0, OCHRE, .4)] * 2, (0, -1.7, 1))
    with p.wall((0, back, 0)):  # round the exit
        def round_(v): e = PASS + .02 if v < PS else (PASS + .02) * math.sqrt(max(.0001, 1 - ((v - PS) / (PR + .02)) ** 2)); return [(-e, -1.2), (1.2, e)] if v < 3.5 else [(-e, e)]
        brickwork(p, round_, 0, 3.5, lambda a, b: (RED if b > 1.1 else TIMBER, .9 * left_over(a, b, 3)), .62, .25, seed=7, hide=lambda a, b: abs(a) < 1.5); brickwork(p, lambda v: [(-PASS * math.sqrt(max(.0001, 1 - ((v - .12 - PS) / PR) ** 2)), PASS * math.sqrt(max(.0001, 1 - ((v - .12 - PS) / PR) ** 2)))], 3.5, PS + PR, lambda a, b: (TIMBER, .8), .62, .24, seed=7)
        quad(p, -PASS - .1, PASS + .1, 3.5, PS + PR + .06, -.016, SOOT, False)
        for s in (-1, 1): quad(p, *sorted((s * 1.2, s * (PASS + .06))), 0, 3.52, -.018, SOOT, False)
        for s in (-1, 1): p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], SOOT * 1.5)
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], SOOT)
    lamps = [((s * (GX - WIDE), y - .25, 1.7), WARM, .7, 2.2) for s in (-1, 1)] + [((0, y0 - .9, CLOCK_Y), WARM, .5, 2.4)] + [((s * 2.0, -1.8, 2.5), WARM, .7, 2.8) for s in (-1, 1)]
    return done(p, .40, .30, lamps, grime=.4, tiny=.005, area=.045)


def face_of_clock(p, R=.67):
    """The hotel's clock: the head of a cask, staves for rays, linen for glass. It has thirteen hours."""
    for k in range(17): a = (k + .5) / 17 * math.tau; far = R + (.27 if k % 2 else .16) * (1 if math.sin(a) > -.4 else .4) * rng.uniform(.8, 1.15); c, s = math.cos(a), math.sin(a); w = .05; p.face([(c * u - s * v, s * u + c * v, .02 + .02 * (v > 0)) for u, v in ((R - .03, -w), (far, -w * .8), (far, w * .8), (R - .03, w))], OAK * rng.uniform(.7, 1.3))
    p.turn([(R + .005, 0, .6), (R + .015, .02, .8), (R + .015, .09, 1.2), (R - .02, .10, 1.6), (R - .05, .07, .8)], blend(FE, RUST, .3) * 1.4, 26)
    p.mat = 'glow-dial'; p.face([(x, y, .060) for x, y, _ in ring_of(R - .04, 26)], PAPER, False); p.mat = 'walnut'
    for k in range(13): a = PI / 2 + k / 13 * math.tau; line(p, (.47 * math.cos(a), .47 * math.sin(a)), (.60 * math.cos(a), .60 * math.sin(a)), .045 if k else .08, SOOT, .064, 1)


def clock():
    """Only its hand, which runs backwards. Origin in the middle of the dial; the hand is node "hand"."""
    p = P('clock', 44); p.mat = 'walnut'
    with p.wall(): p.turn([(.10, 0, .7), (.09, .016, 1.2), (0, .018, 1.0)], blend(FE, RUST, .5) * 1.4, 10)
    q = P('clock_hand', 45)
    with q.wall(): line(q, (0, -.14), (0, .54), .050, SOOT * .7, .0, 4); q.face([(-.075, .30, .002), (0, .23, .002), (.075, .30, .002), (0, .60, .002)], SOOT * .7, False); q.turn([(.036, .003, .8), (.026, .016, 1.4), (0, .02, 1.6)], BRASS, 7)
    return done(p, .1, 1, grime=0, stand=False), done(q, .1, 1, grime=0, stand=False)


# ---------------------------------------------------------------- the key
HANG = -.12


def keylight():
    """The great key of the lobby, forged from what lies about in a cellar: hoops, a drain, a plate. It hangs askew. Node "sway"."""
    b = P('keylight', 51); iron = blend(FE, RUST, .30) * 1.25; b.turn([(.05, -.20, .7), (.07, -.16, 1.2), (.20, -.10, .9), (.24, -.05, 1.3), (.24, .06, 1.0)], iron, 10)
    p = P('keylight_key', 52); K = -1.58; tilt = math.radians(9.5); gold = lambda a, b=0: blend(RUST * 1.1, OCHRE * 1.05, .62 + .9 * fuzz(a * .8, b * 1.7, 5)); c, s = math.cos(tilt), math.sin(tilt); at = lambda x, y=0.0: (x * c + y * s, -x * s + y * c)
    for x in (-1.45, 1.35):
        u, v = at(x, .15); v += K; long = math.hypot(u, v + .05)
        with p.moved((0, 0, -.05), (0, math.degrees(math.atan2(-u, -v - .05)), 0)): dr.links(p, 0, 0, 0, -long, iron * .9, .045, .20)
    with p.wall((0, 0, K)), p.moved(rot=(0, 0, -math.degrees(tilt))):
        with p.moved(rot=(0, 90, 0)): first = len(p.tones); p.turn([(0, -1.50), (.19, -1.48, 1.3), (.19, -1.38, 1.1), (.125, -1.36, .7), (.120, -.92, 1.0), (.120, -.52, 1.0), (.165, -.50, 1.4), (.165, -.40, 1.0), (.120, -.38, .7), (.120, .12, 1.0), (.120, .62, 1.0), (.165, .64, 1.4), (.165, .74, 1.0), (.115, .76, .7), (.115, 1.5, .95), (.115, 2.46, 1.0), (.15, 2.48, 1.4), (.15, 2.60, 1.1), (0, 2.62, 1.2)], np.ones(3), 9); p.tones[first:] = [t * gold(i // 9, i % 9 // 3) for i, t in enumerate(p.tones[first:])]
        for k, (x, y) in enumerate(((-2.34 - .43, 0), (-2.34 + .43, 0), (-2.34, .43), (-2.34, -.43))):   # the bow: four hoops off a cart, bound together
            z = .035 * (k - 1.5); q = 18; a = p.add([(x + (.47 + .062 * math.cos(v)) * math.cos(u), y + (.47 + .062 * math.cos(v)) * math.sin(u), z + .062 * math.sin(v)) for u in (i / q * math.tau for i in range(q)) for v in (j / 6 * math.tau for j in range(6))], [gold(i, k) * (1.0 + .3 * math.sin(i / q * math.tau)) for i in range(q) for j in range(6)])
            for i in range(q):
                for j in range(6): p.tie((a + i * 6 + j, a + (i + 1) % q * 6 + j, a + (i + 1) % q * 6 + (j + 1) % 6, a + i * 6 + (j + 1) % 6))
        for turn in (0, 180):
            with p.moved((-2.34, 0, 0), (0, turn, 0)): p.turn([(.36, 0, .8), (.36, .075, 1.0), (.33, .09, 1.5), (.32, .06, .7)], gold(2), 14); vk.planks(p, .33, .060, OAK * 1.3, 4); lob.hole(p, 0, .01, .066, .46, SOOT * .4)
        bit = [(1.56, -.05), (2.40, -.05), (2.40, -.36), (2.22, -.36), (2.22, -.50), (2.40, -.50), (2.40, -1.02), (2.10, -1.02), (2.10, -.82), (1.88, -.82), (1.88, -1.02), (1.56, -1.02), (1.56, -.64), (1.72, -.64), (1.72, -.46), (1.56, -.46)]
        with p.moved((0, 0, -.05)): p.plate(bit, .10, gold(1) * 1.0, True)
        for x, y in ((1.64, -.14), (2.32, -.14), (1.64, -.94), (2.32, -.94), (2.0, -.40)): p.stud(x, y, .05, .030, iron * 1.8)
    lamps = []; r = random.Random(6)
    for k, x in enumerate((-1.22, -.86, -.20, .12, .46, 1.02, 1.34, 1.72, 2.12, -2.77)):   # candles stand upright whatever the key does
        u, v = at(x, .125 if x > -2 else .52 + (.44 if x == -2.34 else 0)); q = r.uniform(.10, .26)
        with p.moved((u, 0, K + v)):
            p.turn([(.020, -.02, .8), (.070, .012, 1.2), (.064, .024, 1.5), (.0, .016, .8)], iron, 5); flames(p, 0, 0, .012, .034, q, 1.7, 5, 0)
            for a, e in ((-1.4, .07),): p.pipe([(e * math.cos(a), e * math.sin(a), .02), (e * 1.15 * math.cos(a), e * 1.15 * math.sin(a), -.06), (e * 1.1 * math.cos(a), e * 1.1 * math.sin(a), -r.uniform(.20, .52))], lambda t: .017 * (1.05 - t), WAX * .9, 3)
        lamps.append(((u, 0, K + v + q + .15), WARM, .22, 1.3))
    return done(b, .3, .5, grime=.2, stand=False), done(p, .3, .5, lamps, grime=.3, stand=False, tiny=.006)


# ---------------------------------------------------------------- the entrance
def entrance():
    """The revolving door: staves for the drum, four cellar doors for the wings; behind them the ground. Node "wings"."""
    p = P('entrance', 55); r = random.Random(12); h = 2.56; X = B / 2 + .004; arcp = lambda a, R=RD, z=0.0: (R * math.sin(math.radians(a)), DRUM - R * math.cos(math.radians(a)), z)
    rows = []   # the earth
    for j in range(8):
        z = 3.62 * j / 7; rows.append([(-X + 2 * X * i / 12, -.10 - (.10 + .30 * max(0, fuzz(i * .7, j * .8, 2)) + .55 * max(0, 1 - z / .9) * (.5 + .5 * math.cos((i - 6) / 6 * PI)) * .5) * (0 if i in (0, 12) else 1), z) for i in range(13)])
    p.grid(rows, lambda j, i: blend(EARTH, rgb('#54402a'), .5 + fuzz(i, j, 5)) * (.55 + .09 * j) * r.uniform(.75, 1.25))
    for k in range(13): x, z = r.uniform(-1.9, 1.9), r.uniform(.5, 3.3); w = r.uniform(.07, .17); aimed = [(x + w * r.uniform(.8, 1.2) * math.cos(a), -.27, z + w * .7 * math.sin(a)) for a in (i / 6 * math.tau for i in range(6))]; t = SLAB * r.uniform(.4, .8); [p.face([aimed[i], aimed[(i + 1) % 6], (x, -.42, z + .02)], t * (1.2 if i in (0, 1, 2) else .6)) for i in range(6)]
    for k in range(9): x = r.uniform(-1.6, 1.6); y = -.30; p.pipe([(x, y, 3.55), (x + r.uniform(-.2, .2), y - .16, 2.9), (x + r.uniform(-.4, .4), y - .10, 2.2), (x + r.uniform(-.6, .6), y - .22, r.uniform(1.2, 1.9))], lambda t: .034 * (1.1 - t), rgb('#6a4c30') * r.uniform(.6, 1.1), 4)
    for s in (-1, 1):  # what is left of the wall beside the hole
        a, b = sorted((s * (X + .002), s * 1.42))
        with p.wall((0, -F, 0)): brickwork(p, (a, b), 0, 3.6, lower_paint, .47, .20, seed=s, bed=False, top=None); [quad(p, *sorted((s * 1.42, s * (1.42 - r.uniform(.05, .30)))), .20 * j + .011, .20 * (j + 1) - .011, .0, clay(j, s) * .8) for j in range(1, 18) if r.random() < .6]; quad(p, a, b, 0, 3.62, -.013, MORTAR * .35, False)
        for k in range(8):  # staves
            u, v = s * (50 + 10 * k + .4), s * (50 + 10 * k + 9.6); t = OAK * r.uniform(.5, .95); top = h - .06 - (r.uniform(.1, .7) if k in (2, 5) else 0)
            for q, eye in ((RD + .02, (s * 9, DRUM, 1.2)), (RD - .01, (0, DRUM, 1.2))): aim(p, [arcp(u, q, 0), arcp(v, q, 0), arcp(v, q, top), arcp(u, q, top)], [t * .7, t * .7, t * 1.2, t * 1.2] if q > RD else [t * .4] * 2 + [t * .7] * 2, eye)
        for z in (.45, 1.30, 2.15): p.pipe([arcp(s * a, RD + .025, z) for a in range(50, 131, 16)], .020, blend(FE, RUST, .5), 4)
    ring = [arcp(a)[:2] for a in range(-50, 51, 20)]; p.sweep(ring, [(-.12, h - .02, .5), (.03, h - .02, .7), (.05, h + .02, 1.3), (.05, h + .20, 1.0), (.02, h + .23, 1.4), (-.12, h + .23, 1.2)], OAK * .8, False); p.sweep(ring, [(.052, h + .05), (.060, h + .06, .8), (.060, h + .13, 1.2), (.05, h + .14, 1.4)], blend(FE, RUST, .4), False)
    with p.moved((0, DRUM, h - .02), (180, 0, 0)): p.face(ring_of(RD, 18), SOOT * 1.3, False)
    with p.moved((0, DRUM, h + .21)): p.face(ring_of(RD, 18), OAK * .5, False)
    for s in (-1, 1): x, y, _ = arcp(s * 50); p.pipe([(x, y, 0), (x, y, h)], .055, COPPER * .6, 6)
    # The fanlight: a half head of a cask, with panes of paint.
    with p.wall((0, DRUM - RD + .10, 0)):
        n = 10; q = lambda f, k, z=.03: (f * 1.18 * math.cos(k / n * PI), h + .24 + f * .60 * math.sin(k / n * PI), z)
        for k in range(n): p.face([q(.36, k), q(.97, k), q(.97, k + 1), q(.36, k + 1)], (SKY * .9, SKY * 1.2, OCHRE * .8, GRASS)[(k * 3) % 4] * r.uniform(.7, 1.1), False)
        p.face([q(.36, k) for k in range(n + 1)], RED, False); brush(p, [q(.98, k)[:2] for k in range(n + 1)], .085, OCHRE * .9, .036, 1); [line(p, q(.36, k)[:2], q(.95, k)[:2], .035, OCHRE * .6, .036, 1) for k in range(1, n)]
        for k in range(16): x, y = r.uniform(-.95, .95), h + .24 + r.uniform(.15, .42); line(p, (x, y), (x - .015, y - r.uniform(.08, .2)), .012, CHALK * .7, .038, 1)
    # Painted windows at both sides, and the rain in them.
    # Earth that has come in, and the luggage in it.
    rows = []; m = 14
    for i, q in enumerate((0, .30, .62, .88, 1.0)):
        rows.append([(1.62 * q * math.cos(a) * (1 + .10 * math.sin(3 * a + i)), -3.55 - 1.0 * q * math.sin(a) * (1 + .12 * math.sin(4 * a)) + .30 * q * abs(math.cos(a)), max(0, .52 * (1 - q ** 1.5) * (1 + .4 * fuzz(3 * a, q * 3, 8)))) for a in (-.35 + (PI + .7) * k / m for k in range(m + 1))])
    p.grid(rows, lambda i, j: blend(EARTH, rgb('#5a452e'), .5 + fuzz(j, i, 3)) * r.uniform(.6, 1.1))
    old = lob.BAGS
    for x, y, z, rot, w, d, t, c in ((-.62, -3.95, .16, (24, -14, 20), .80, .50, .24, 2), (.50, -3.85, .24, (-18, 10, -28), .70, .44, .20, 1), (1.02, -4.12, .03, (6, 22, 55), .60, .40, .19, 3)):
        with p.moved((x, y, z), rot): lp.bag(p, w, d, t, old[c] * .85, True)
    with p.moved((-.05, -4.05, .30), (-30, 25, 0)): lp.umbrella(p, FE * .8, .90, 5, r)
    w = P('entrance_wings', 56); e = 1.22
    for k in range(4):
        with w.moved(rot=(0, 0, 90 * k + 22)):
            for i in range(4): a, b = .06 + (e - .06) * i / 4 + .006, .06 + (e - .06) * (i + 1) / 4 - .006; t = OAK * rng.uniform(.6, 1.1); hi = 2.42 - rng.uniform(0, .12); w.box((b - a, .034, hi - .05), ((a + b) / 2, 0, (hi + .05) / 2), t, 'LRD' if 0 < i < 3 else 'D')
            for s in (-1, 1):
                for z in (.35, 1.85): w.box((e - .10, .022, .14), (e / 2 + .02, s * .028, z), OLD * 1.4, 'LR' + ('B' if s < 0 else 'F'))
                with w.moved((.62, s * .030, 1.10), (0, 0, 0 if s < 0 else 180)), w.wall(): lob.hole(w, 0, 0, .0, .34, SOOT * .6)
    w.turn([(.055, .01, .6), (.055, 2.46, 1.1)], COPPER * .7, 8)
    return done(p, .45, .28, grime=.4, stand=True, tiny=.006, area=.030), done(w, .25, .45, grime=.4)


# ---------------------------------------------------------------- the desk
def desk():
    """The front desk, from the same curve: wine crates and staves, casks at both ends, a cellar door sawn up for its top."""
    p = P('desk', 61); r = random.Random(3); n = 9; long = 2 * RADIUS * WING * .93; w = long / n; s0 = -long / 2; Z = lob.TOP
    def slats(a, h, m, tone, deep=.02):
        quad(p, -a / 2, a / 2, 0, h, 0, SOOT, False)
        for j in range(m): quad(p, -a / 2 + r.uniform(0, .01), a / 2 - r.uniform(0, .01), h * j / m + .010, h * (j + 1) / m - .010, deep, [tone * r.uniform(.75, 1.2) for _ in range(4)])
    for k in range(n):
        x, y, turn = on(s0 + (k + .5) * w, -.02); t = OAK * r.uniform(.75, 1.15)
        with p.moved((x, y, 0), (0, 0, turn)), p.wall():
            if k in (2, 6):  # a row of staves
                for j in range(5): a = -w / 2 + .03 + (w - .06) * (j + .5) / 5; e = (w - .06) / 10 - .005; q = OAK * r.uniform(.8, 1.4) * .9; p.grid([[(a - e * f, v, o), (a + e * f, v, o)] for v, o, f in ((.02, .02, .8), (.35, .065, 1), (.70, .065, 1), (1.02, .02, .8))], lambda i, j_, q=q: q * (.7, 1.1, 1.2, .8)[i])
                for v in (.20, .80): p.box((w - .05, .055, .02), (0, v, .070), blend(FE, RUST, .4) * 1.2, 'BLR')
            else:
                hs = (.54, .47) if k % 2 else (.34, .34, .33); v = 0
                for h in hs:
                    with p.moved((0, v, 0)):
                        slats(w - .04, h - .015, 3, t * r.uniform(.8, 1.15)); [p.box((.055, h - .02, .02), (q * (w / 2 - .055), (h - .015) / 2, .030), t * 1.1, 'BTD') for q in (-1, 1)]
                    v += h
                if k in (1, 4, 7): lob.hole(p, 0, .50, .042, .56, SOOT * .5); brush(p, [(.24 * math.cos(a), .52 + .36 * math.sin(a)) for a in (i / 12 * math.tau for i in range(13))], .045, OCHRE * .9, .043, 1)
                else: q = .62; [line(p, a, b, .035, OCHRE * .7, .034, 1) for a, b in (((0, .28), (.15, .52)), ((.15, .52), (0, .78)), ((0, .78), (-.15, .52)), ((-.15, .52), (0, .28)))]
    for k in range(n + 1):
        x, y, turn = on(s0 + k * w, -.02)
        with p.moved((x, y, 0), (0, 0, turn)), p.wall(): p.box((.085, Z - .06, .045), (0, (Z - .06) / 2, .025), OLD * r.uniform(1.2, 1.8), 'BTD')
    m = 15   # the top: planks, not two alike
    for k in range(m):
        a, b = s0 + long * k / m + .004, s0 + long * (k + 1) / m - .004; f, g = .075 + r.uniform(-.03, .02), -DEEP - .02 - r.uniform(-.03, .03); t = OAK * r.uniform(.75, 1.25); q = lambda s, o, z: (*on(s, o)[:2], z)
        p.face([q(a, f, Z), q(b, f, Z), q(b, g, Z), q(a, g, Z)], [t * r.uniform(.9, 1.15) for _ in range(4)]); p.face([q(a, f, Z - .055), q(b, f, Z - .055), q(b, f, Z), q(a, f, Z)], [t * .8, t * .8, t * 1.5, t * 1.5]); p.face([q(b, g, Z - .055), q(a, g, Z - .055), q(a, g, Z), q(b, g, Z)], t); p.face([q(b, f, Z - .055), q(a, f, Z - .055), q(a, g, Z - .055), q(b, g, Z - .055)], SOOT)
    for k in range(6):  # behind it
        x, y, turn = on(s0 + (k + .5) * long / 6, -DEEP)
        with p.moved((x, y, 0), (0, 0, turn + 180)), p.wall((0, .02, 0)): slats(long / 6 * .84 - .02, .98, 4, OLD * 1.4)
    for s in (-1, 1):
        x, y, turn = on(s * RADIUS * WING * 1.02, -DEEP / 2)
        with p.moved((x, y, 0)): vk.cask(p, .43, 1.06, OAK * .9, 11, (.12, .30, .70, .88), 5)
    def spot(s, out=-.38, turn=0): x, y, t = on(s, out); return p.moved((x, y, Z), (0, 0, t + turn))
    with spot(0, -.20):  # the bell: a tin cup and a nail
        p.turn([(.050, 0, .8), (.056, .004, 1.3), (.046, .085, 1.1), (.040, .092, 1.5), (0, .092, 1.2)], vk.SILVER * .7, 10); p.pipe([(0, 0, .09), (0, 0, .125)], .006, FE, 4)
    with spot(-.86, -.36, -4), p.moved((0, .02, .03), (12, 0, 0)):  # the guest book: slate, and on both leaves the same line, again and again
        for s in (-1, 1):
            p.box((.29, .40, .022), (s * .152, 0, 0), OLD * 1.4, 'D'); p.face([(s * .152 + a * .125, b * .175, .0125) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], SLATE * .5, False)
            for j in range(8): y = .150 - j * .042; x = s * .152 - .10; p.face([(x, y, .014), (x + .125, y + .004, .014), (x + .125, y + .012, .014), (x, y + .010, .014)], CHALK * .8, False); p.face([(x + .145, y, .014), (x + .185, y, .014), (x + .185, y + .009, .014), (x + .145, y + .009, .014)], CHALK * .8, False)
    for s in (-2.45, 2.45):  # lamps: a candle under half a green bottle
        with spot(s, -.38):
            vk_iron = blend(FE, RUST, .3); p.turn([(.11, 0, .7), (.115, .02, 1.3), (.03, .04, .9), (.022, .26, 1.1), (.05, .28, 1.4), (0, .285, 1.0)], vk_iron * 1.3, 9); flames(p, 0, 0, .28, .024, .07, .9, 5, 0)
            p.mat = 'glow-glass'; p.turn([(.185, .40), (.190, .43), (.165, .54), (.075, .63), (.045, .70), (.050, .76)], PAPER, 12); p.mat = 'walnut'
            for a in (.4, 2.5, 4.6): p.pipe([(.04 * math.cos(a), .04 * math.sin(a), .27), (.17 * math.cos(a), .17 * math.sin(a), .44)], .006, vk_iron, 3)
    with spot(1.30, -.42, 12):  # the telephone: two tins and a string
        for x, y, rot in ((0, 0, (0, 0, 0)), (.26, -.10, (90, 0, 40))):
            with p.moved((x, y, .0 if not x else .045), rot): p.turn([(.045, 0, .8), (.045, .10, 1.2), (.040, .10, .6), (.038, .02, .3), (0, .02, .3)], vk.SILVER * .6, 9)
        p.pipe([(0, 0, .02), (.03, -.07, .012), (.12, -.12, .008), (.20, -.02, .010), (.25, -.06, .04)], .004, STRAW, 3)
    with spot(1.95, -.34, 6): flames(p, 0, 0, 0, .032, .10, 1.2, 6, 2); flames(p, .09, .03, 0, .026, .05, 0, 6, 1)
    with spot(-1.72, -.44):  # roses: wire and rag
        p.turn([(.040, 0, .6), (.045, .01, .8), (.045, .15, 1.2), (.016, .22, 1.5), (.018, .30, 1.2)], BROWNGLASS * 1.3, 8); p.mat = 'walnut'
        for k in range(3): a = k * 2.1; c, s = math.cos(a), math.sin(a); p.pipe([(0, 0, .28), (.05 * c, .05 * s, .40), (.10 * c, .10 * s, .46 + .04 * k)], .004, FE, 3); q = p.moved((.10 * c, .10 * s, .45 + .04 * k), (25 * s, -25 * c, 0)); q.__enter__(); p.turn([(.008, 0), (.036, .02, 1.2), (.030, .05, 1.5), (0, .035, .4)], RED * 1.1, 6); q.__exit__()
    lamps = [((*on(s, -.38)[:2], Z + .36), np.array([1.4, 1.0, .45]), 1.0, 1.5) for s in (-2.45, 1.95, 2.45)]
    return done(p, .4, .3, lamps, grime=.45, tiny=.005, area=.030)


def rack():
    """The keys of the house: sixty holes in wine crates, and in every hole a bent nail. In one hangs the key that is missing upstairs."""
    p = P('rack', 63); r = random.Random(9); w, hh = .325, .355; nx, ny = HOLES; half = nx * w / 2; z0 = 1.22; z1 = z0 + ny * hh; back, face_ = -F - .02, -F - .30; lit, dim = OAK * .85, OLD * .5
    with p.wall((0, -F, 0)): brickwork(p, (-B / 2 - .006, B / 2 + .006), 0, 3.6, lower_paint, .59, .22, seed=2, wide=.02)
    for x in (-1.36, 0, 1.36):  # casks, on their sides
        with p.moved((x, -F - .02, .60)), p.wall(): vk.cask(p, .46, .42, OAK * r.uniform(.75, 1.0), 11, (.86,), 5)
        for s in (-1, 1): p.box((.16, .36, .20), (x + s * .38, -F - .20, .10), OLD * 1.3, 'BD')
    p.box((2 * half + .30, .40, .05), (0, -F - .20, z0 - .055), OAK * 1.0, 'B')
    p.face([(-half, back, z0), (half, back, z0), (half, back, z1), (-half, back, z1)], SOOT * 1.1, False)
    for k in range(nx + 1):
        x, e = -half + k * w + (r.uniform(-.012, .012) if 0 < k < nx else 0), .016 if k % 3 else .030
        for s in (-1, 1):
            if (k, s) in ((0, -1), (nx, 1)): q = [(x + s * e, face_, z0 - .03), (x + s * e, -F, z0 - .03), (x + s * e, -F, z1 + .02), (x + s * e, face_, z1 + .02)]; p.face(q if s > 0 else q[::-1], lit * .8); continue
            q, t = [(x + s * e, face_, z0), (x + s * e, back, z0), (x + s * e, back, z1), (x + s * e, face_, z1)], [lit, dim, dim, lit]; p.face(q if s > 0 else q[::-1], t if s > 0 else t[::-1], False)
        p.face([(x - e, face_, z0 - .03), (x + e, face_, z0 - .03), (x + e, face_, z1 + r.uniform(0, .04)), (x - e, face_, z1 + r.uniform(0, .04))], OAK * r.uniform(.9, 1.3))
    for k in range(ny + 1):
        z = z0 + k * hh; e = .016
        for i in range(4):
            a, b = -half + 2 * half * i / 4, -half + 2 * half * (i + 1) / 4; d = r.uniform(-.008, .008); t = OAK * r.uniform(.8, 1.35); p.face([(a, face_ - .005, z - e + d), (b, face_ - .005, z - e), (b, face_ - .005, z + e), (a, face_ - .005, z + e + d)], t, False)
        if k < ny: p.face([(-half, face_ - .005, z + e), (half, face_ - .005, z + e), (half, back, z + e), (-half, back, z + e)], [lit * 1.1, lit * 1.1, dim, dim], False)
        if k: p.face([(-half, back, z - e), (half, back, z - e), (half, face_ - .005, z - e), (-half, face_ - .005, z - e)], [dim * .7, dim * .7, lit * .6, lit * .6], False)
    p.face([(-half - .05, face_, z1 + .03), (half + .05, face_, z1 + .03), (half + .05, -F, z1 + .03), (-half - .05, -F, z1 + .03)], OAK * .8)
    with p.wall((0, face_ - .008, 0)):
        for i in range(nx):
            for j in range(ny):
                x, y = -half + (i + .5) * w, z0 + (j + 1) * hh - .024
                if (i, j) == (4, 2): p.mat = 'brass'; roomkey(p, x, y, .012, 0, 1.75, BRASS * 1.7); p.mat = 'walnut'; p.face([(x - .030, y - .345, .010), (x + .030, y - .345, .010), (x, y - .27, .010)], WINE * 2.2, False); continue
                t = blend(FE, RUST, r.random()) * r.uniform(.9, 1.5); a = r.uniform(-7, 7); s = r.uniform(.85, 1.15)
                with p.moved((x, y, .006), (0, 0, a)), scaled(p, s): p.face([(-.034, -.030, 0), (-.007, -.073, 0), (-.007, -.215, 0), (.040, -.212, 0), (.008, -.196, 0), (.007, -.073, 0), (.032, -.030, 0), (0, 0, 0)], t, False)
        q = z1 + .02; p.sweep([(-.62, q), (.62, q), (.50, q + .16), (.20, q + .30), (-.20, q + .30), (-.50, q + .16)], [(0, 0), (0, .05, 1.1), (-.015, .06, 1.5)], OAK * .9, cap=1.0); lob.hole(p, 0, q + .13, .064, .20, SOOT * .5)
    for x, h in ((-1.6, .30), (-1.45, .27), (1.32, .31), (1.62, .29)):
        with p.moved((x, -F - .15, z1 + .03)), p.wall(): vk.bottle(p, 0, 0, 0, h, vk.glassy(r.randrange(5)))
    flames(p, -1.05, -F - .16, z1 + .03, .030, .08, 1.2, 6, 1); flames(p, 1.02, -F - .16, z1 + .03, .030, .12, 1.2, 6, 1)
    return done(p, .3, .4, [((x, -1.2, 2.6), WARM, .55, 2.4) for x in (-1.2, 1.2)] + [((x, -F - .2, z1 + .25), WARM, .7, 1.0) for x in (-1.05, 1.02)], grime=.4)


def clerk():
    """Upstairs nobody stands behind the desk. That is one of the things that were remembered wrong. A porter's coat on a broom, gloves, a sack with a keyhole. The head is node "head"."""
    p = P('clerk', 65); r = random.Random(2); coat = blend(WINE, DUST, .10) * .66; n = 14
    with p.wall(): vk.bucket(p, 0, 0, 0, .19, .27, OAK * .8, up=False)
    p.pipe([(0, 0, .10), (0, 0, 1.55)], .021, OAK * 1.1, 6); p.pipe([(-.23, 0, 1.43), (.23, 0, 1.43)], .020, OAK, 5)
    rows = []
    for i, (z, a, b, t) in enumerate(((.50, .29, .20, .6), (.54, .30, .21, .9), (.80, .245, .17, 1.0), (1.02, .205, .145, .95), (1.24, .245, .165, 1.1), (1.40, .255, .145, 1.25), (1.485, .17, .115, 1.3), (1.53, .085, .080, 1.1), (1.58, .082, .078, 1.5))):
        rows.append(p.add([(a * math.cos(q) * (1 + (.05 if i < 4 else .015) * math.sin(k * 2.6 + i * .3)), b * math.sin(q) * (1 + (.07 if i < 4 else .02) * math.sin(k * 2.6 + i * .3)), z) for k, q in ((k, k / n * math.tau) for k in range(n))], [coat * t * (1.25 if k % 2 else .75) if i < 8 else OCHRE * .7 for k in range(n)]))
    for a, b in zip(rows, rows[1:]):
        for k in range(n): j = (k + 1) % n; p.tie((a + k, a + j, b + j, b + k))
    with p.wall():
        for y, z in ((.72, .185), (.90, .160), (1.08, .155), (1.26, .170), (1.40, .150)):
            for s in (-1, 1): p.stud(s * .062, y, z, .015, BRASS * 1.5)
    for s in (-1, 1):
        vk.limb(p, [(s * .19, 0, 1.475, .030), (s * .245, -.005, 1.425, .066), (s * .300, -.02, 1.31, .070), (s * .315, -.10, 1.15, .064), (s * .27, -.27, 1.13, .056), (s * .215, -.43, 1.135, .052)], coat * 1.05, 8, .05); p.pipe([(s * .222, -.40, 1.134), (s * .212, -.44, 1.135)], .058, OCHRE * .7, 8)
        with p.moved((s * .205, -.42, 1.098), (6, 0, s * 5)): lp.glove(p, LINEN_ * 1.25, 1.02)
        for k in range(4): p.pipe([(s * .21, -.43, 1.135), (s * (.19 + .02 * k), -.50 - .02 * k, 1.14 + .02 * (k % 2))], .003, STRAW, 3)
    q = P('clerk_head', 66); m = 14; sack = rgb('#a08a66') * .95
    with q.moved(rot=(0, 0, 48)), q.moved(rot=(-4, 5, 0)):   # it looks to the lift
        rows = []
        for i, (z, a, b, t) in enumerate(((-.02, .085, .080, .7), (.035, .062, .058, .5), (.075, .100, .100, .9), (.15, .140, .138, 1.05), (.235, .142, .140, 1.15), (.31, .120, .118, 1.15), (.345, .06, .06, 1.0))):
            rows.append(q.add([(a * math.cos(u) * (1 + .035 * math.sin(k * 2.2 + i)), b * math.sin(u) * (1 + .03 * math.sin(k * 2.7 + i)), z) for k, u in ((k, k / m * math.tau) for k in range(m))], [sack * t * r.uniform(.86, 1.10) for _ in range(m)]))
        for a, b in zip(rows, rows[1:]):
            for k in range(m): j = (k + 1) % m; q.tie((a + k, a + j, b + j, b + k))
        q.pipe([(.068 * math.cos(a), .066 * math.sin(a), .033 + .004 * math.sin(3 * a)) for a in (k / 9 * math.tau for k in range(10))], .011, STRAW * .8, 4); q.pipe([(.05, -.055, .03), (.07, -.09, -.05), (.06, -.10, -.14)], .008, STRAW * .8, 3)
        with q.wall((0, -.1445, .205)): lob.hole(q, 0, -.012, 0, .205, SOOT * .25)
        with q.moved((.012, 0, .285), (5, 8, 0)): q.turn([(.134, .0, .6), (.140, .012, .9), (.138, .085, 1.2), (.128, .095, 1.5), (0, .10, 1.0)], blend(WINE, DUST, .10) * .75, 12); q.turn([(.1415, .014), (.1425, .018, 1.2), (.1420, .044, 1.5), (.1405, .046, 1.0)], OCHRE * .7, 12)
    return done(p, .3, .35, grime=.4), done(q, .2, .45, grime=.25, stand=False)


# ---------------------------------------------------------------- the rest of the furniture
def sack(p, x, y, z, turn, a, b, h, tone, seed, sunk=0.0):
    """A sack of straw on its side, tied at one end. Wine has run into it. `sunk`: how deep somebody has sat in it."""
    k = random.Random(seed); m = 10; body = ((-1.0, .30), (-.80, .82), (-.35, 1.0), (.20, 1.03), (.62, .90), (.86, .60), (.96, .17), (1.12, .25))
    with p.moved((x, y, z), (0, 0, turn)):
        rows = []
        for t, s in body:
            ring = []; tones = []
            for i in range(m):
                q = i / m * math.tau; up = math.sin(q); fold = 1 + (.10 if t > .5 else .045) * math.sin(3 * q + seed + 4 * t) + k.uniform(-.035, .035); u = h * .50 + h * .50 * s * up * (1.0 if up > 0 else .96) * fold
                u -= sunk * max(0, up) * math.exp(-(t / .5) ** 2); ring.append((a * t, b * s * math.cos(q) * fold * (1.12 if up < 0 else 1), max(.008, u if s > .3 else h * .42 + h * .5 * s * up)))
                c = blend(tone, LINEN_ * .42, .6) if i in (1, 4) and abs(t) < .9 else tone; tones.append(c * (.42 + .40 * (1 + up)) * (1.12 if math.sin(3 * q + seed + 4 * t) > 0 else .86) * (.55 if s < .4 else 1) * (1 + .5 * fuzz(a * t * 2 + seed * 3, q, 5)))
            rows.append(p.add(ring, tones))
        for u, v in zip(rows, rows[1:]):
            for i in range(m): j = (i + 1) % m; p.tie((u + i, v + i, v + j, u + j)[::-1])
        p.tie(range(rows[0], rows[0] + m)); p.tie(reversed(range(rows[-1], rows[-1] + m)))


def settee(p):
    """The round settee of red plush: sacks that wine has run over, round a cask. Somebody has sat on one of them for a long time."""
    vk.cask(p, .54, .98, OAK * .8, 12, (.30, .88), 5); r = random.Random(7); plush = rgb('#5e1c1c')
    for k in range(8): a = k / 8 * math.tau + .2; sack(p, .82 * math.cos(a), .82 * math.sin(a), 0, math.degrees(a) + r.uniform(-5, 5), .40, .36, .47 if k % 3 else .42, plush * r.uniform(.8, 1.2), k, .16 if k == 6 else .02)
    for k in range(5): a = k / 5 * math.tau + .45; sack(p, .60 * math.cos(a), .60 * math.sin(a), .40, math.degrees(a) + 90 + r.uniform(-9, 9), .33, .19, .42, plush * r.uniform(.7, 1.05), k + 20)

def palm():
    """The parlour palm: copper pipe, hammered flat at the ends. 1.6 m."""
    p = P('palm', 71); r = random.Random(11); p.mat = 'brass'
    with p.wall(): vk.bucket(p, 0, 0, 0, .25, .32, OAK * .7, up=False)
    p.mat = 'brass'; p.mats = ['brass'] * len(p.mats)
    for k in range(8):
        a = k * 2.4 + r.uniform(-.2, .2); c, s = math.cos(a), math.sin(a); long, up = r.uniform(.68, 1.0), r.uniform(.80, 1.28); tone = blend(COPPER * .75, VERDI, r.uniform(.25, .9)); m = 4
        q = lambda t: Vector((c * long * t ** 1.35, s * long * t ** 1.35, .20 + up * math.sin(t * 2.35) / .95)); side = Vector((-s, c, 0)); knee = q(.42)
        p.pipe([Vector((c * .06, s * .06, .16)), q(.16), knee, q(.72), q(1)], lambda t: .017 * (1 - .55 * t), COPPER * .8, 4)
        for j in range(m):
            t = .34 + .64 * j / (m - 1); at, on_ = q(t), (q(min(1, t + .04)) - q(t - .04)).normalized(); wide = .36 * math.sin(PI * min(1, .30 + .66 * (j / (m - 1)))) + .07
            for w in (-1, 1):
                tip = at + side * w * wide * .86 + on_ * wide * .62 - Vector((0, 0, wide * .36)); mid = at.lerp(tip, .62); e = on_ * .034; f = [tuple(at), tuple(mid - e), tuple(tip), tuple(mid + e)]; f = f if w < 0 else f[::-1]
                p.face(f, [tone * u for u in (.6, 1.0, 1.5, 1.2)], False); p.face(f[::-1], [tone * u * .6 for u in (1.2, 1.5, 1.0, .6)], False)
    return done(p, .3, .5, grime=.3, tiny=.02)


def tub():
    """The armchair: a cask with a piece sawn out, a sack on the seat."""
    p = P('tub', 72); n = 14; iron = blend(FE, RUST, .4)
    for k in range(n):
        a = (k + .5) / n * math.tau; e = PI / n * .93; front = math.cos(a + PI / 2); top = .44 if front > .5 else .70 if front > -.05 else 1.02 + .06 * math.sin(k * 7); t = OAK * rng.uniform(.65, 1.05); q = lambda s, r_, z: (r_ * math.cos(a + s * e), r_ * math.sin(a + s * e), z)
        rows = [(.35, 0), (.42, .40), (.42 if top > .6 else .415, top)]
        for (u, y0), (v, y1) in zip(rows, rows[1:]): p.face([q(-1, u, y0), q(1, u, y0), q(1, v, y1), q(-1, v, y1)], [t * .75, t * .75, t * 1.1, t * 1.1])
        if top > .5: p.face([q(1, .39, .38), q(-1, .39, .38), q(-1, .39, top), q(1, .39, top)], [t * .45, t * .45, t * .85, t * .85])
        p.face([q(-1, .42, top), q(1, .42, top), q(1, .39, top), q(-1, .39, top)], t * 1.5)
    for r_, z in ((.372, .10), (.424, .33)): p.turn([(r_, z, .8), (r_ + .012, z + .003, .9), (r_ + .012, z + .05, 1.4), (r_, z + .053, 1.5)], iron, n)
    p.face(ring_of(.40, 12, .39), SOOT, False); sack(p, 0, -.02, .35, 8, .33, .33, .20, GRASS * .9, 5, .04)
    return done(p, .35, .35, grime=.5)


def fireplace():
    """The chimney piece. The fire in it is painted on the bricks; somebody has set candles before it. Origin on the boundary."""
    p = P('fireplace', 73); r = random.Random(3); b = -F - .34
    with p.wall((0, -F, 0)):
        for s in (-1, 1): brickwork(p, tuple(sorted((s * 1.52, s * (B / 2 + .006)))), 0, 3.6, lower_paint, .59, .22, seed=s, wide=.02)
    for s in (-1, 1):
        with p.moved((s * 1.54, (b - F) / 2, 0), (0, 0, 90 * s)), p.wall(): brickwork(p, (-.17, .17), 0, 3.7, lambda x, y: (TIMBER, .8), .34, .24, seed=s)
    with p.wall((0, b, 0)):
        spans = lambda y: [(-1.54, -.66), (.66, 1.54)] if y < 1.10 else [(-1.54, 1.54)]
        brickwork(p, spans, 0, 3.7, lambda x, y: (CHALK * .6, .55 * left_over(x, y, 4)) if y < 1.5 else (TIMBER if abs(x) > 1.0 or y > 3.5 else RED, .85 * left_over(x, y, 2)), .59, .22, seed=6)
        voussoirs(p, .78, .62, .34, .20, .04, -.14, 11, lambda x, y: clay(x, y) * .8); [aim(p, [(s * .62, 0, .03), (s * .62, 0, -.14), (s * .62, .80, -.14), (s * .62, .80, .03)], SOOT * 1.6, (0, .5, 0)) for s in (-1, 1)]
        quad(p, -.72, .72, 0, 1.25, -.13, [SOOT * 1.2, SOOT * 1.2, SOOT * .6, SOOT * .6], False)
        for x, h, t, w in ((-.36, .46, RED * 1.1, .16), (-.20, .72, rgb('#b8491e'), .20), (.0, .86, rgb('#c4561f'), .24), (.20, .66, rgb('#b8491e'), .20), (.38, .50, RED * 1.2, .15), (-.10, .52, OCHRE * 1.1, .13), (.12, .56, OCHRE * 1.1, .13), (.01, .34, CHALK * .9, .09)): brush(p, [(x, .06), (x + .04, .08 + h * .35), (x - .03, .08 + h * .7), (x + .02, .08 + h)], w, t * .55, -.122 + .004 * (w < .15), .18)
        for x in (-1.02, 1.02): p.box((.24, 1.44, .16), (x, .72, .08), OLD * 1.3, 'BTD'); line(p, (x, .15), (x, 1.32), .10, CHALK * .7, .166, 3)
        p.box((3.10, .09, .34), (0, 1.50, .17), OAK * 1.0, 'B')
        x0, x1, y0, y1 = -.86, .86, 1.98, 3.20   # the house, and under it the house
        quad(p, x0, x1, y0, y1, .012, [EARTH * .7, EARTH * .7, SKY * .4, SKY * .4], False); quad(p, x0, x1, y0, 2.58, .014, EARTH * .55, False)
        for f in (1, -1):
            for w, h, x, t in ((1.1, .30, 0, SLAB * .55), (.26, .48, -.06, SLAB * .75)): quad(p, x - w / 2, x + w / 2, *sorted((2.58, 2.58 + f * h)), .017, t * (1 if f > 0 else .8), False)
            q = [(-.60, 2.58 + f * .30, .018), (.60, 2.58 + f * .30, .018), (.42, 2.58 + f * .42, .018), (-.42, 2.58 + f * .42, .018)]; p.face(q[::f], TIMBER, False)
            for i in range(7):
                for j in range(2): x, y = -.47 + i * .155, 2.58 + f * (.08 + .12 * j); lit = (i, j) == (5, 1) if f > 0 else (i, j) != (5, 1); quad(p, x - .022, x + .022, y - .03, y + .03, .019, OCHRE * 1.3 if lit else SOOT, False)
        for a, c in (((x0 - .04, y0), (x1 + .04, y0)), ((x1, y0), (x1, y1)), ((x1 + .04, y1), (x0 - .04, y1)), ((x0, y1), (x0, y0))): mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2); p.box((abs(a[0] - c[0]) + .10, abs(a[1] - c[1]) + .10, .05), (*mid, .03), OAK * r.uniform(.7, 1.2), 'B')
        for x in (-1.26, 1.26): line(p, (x, 1.75), (x, 3.35), .16, OCHRE * .5, .010, 4); sprig(p, x, 2.6, 1.0, CHALK * .7, .013)
    lamps = []
    for x, y, h in ((-.40, b - .16, .10), (-.16, b - .26, .16), (.10, b - .18, .07), (.30, b - .28, .12), (.52, b - .14, .20)): flames(p, x, y, .02, .034, h, 1.3, 6, 2); lamps.append(((x, y, h + .2), np.array([1.6, .8, .3]), .30, 1.2))
    p.box((1.9, .55, .02), (0, b - .27, .010), SLAB * .5, 'DB')
    for x, h in ((-1.25, .14), (-1.10, .08), (1.18, .11)): flames(p, x, b - .17, 1.546, .030, h, 1.2, 6, 2)
    with p.moved((.55, b - .16, 1.546)), p.wall(): vk.bottle(p, 0, 0, 0, .30, vk.glassy(1)); vk.bottle(p, .14, 0, .03, .27, vk.glassy(3))
    p.mats = [{'brass': 'walnut'}.get(q, q) for q in p.mats]; return done(p, .4, .3, lamps, grime=.45, tiny=.006, area=.030)


def sconce():
    """Two candle ends on a board, and the soot over them. Origin on the wall, at the height of the board."""
    p = P('sconce', 74)
    with p.wall(): brush(p, [(.0, .16), (-.01, .30), (.01, .40)], .17, blend(SOOT, BRICK, .22), .014, .35)
    p.box((.34, .15, .03), (0, -.085, 0), OAK * .9, 'B'); p.box((.03, .10, .12), (0, -.06, -.07), OLD * 1.2, 'BT')
    for x, h in ((-.08, .13), (.07, .07)): flames(p, x, -.09, .015, .028, h, 1.2, 6, 1)
    p.pipe([(.08, -.155, .015), (.085, -.165, -.05), (.083, -.163, -.14)], lambda t: .014 * (1.05 - t), WAX, 3)
    return done(p, .2, .6, [((0, -.12, .25), WARM, 1.0, .6)], grime=.2, stand=False)


def things():
    """The settee, the porter's trolley, the tall clock, a table. In the room's own frame."""
    p = P('things', 75); r = random.Random(15)
    with p.moved((*SETTEE, 0)): settee(p)
    with p.moved((*TROLLEY[:2], 0), (0, 0, TROLLEY[2])):  # a coal barrow under half a hoop, and the one suitcase that ever came down
        t = OLD * 1.5; p.sweep([(-.50, -.26), (.42, -.26), (.42, .26), (-.50, .26)], [(-.06, .24, .6), (.02, .52, 1.1), (-.01, .53, 1.6), (-.09, .27, .5)], t, cap=.6)
        for s in (-1, 1): p.pipe([(-.95, s * .24, .52), (-.45, s * .24, .36), (.50, s * .10, .22)], .024, OAK, 5); p.pipe([(-.42, s * .24, .36), (-.46, s * .26, .02)], .022, OAK * .8, 4)
        with p.moved((.56, .02, .19), (90, 0, 0)): p.turn([(0, -.02), (.17, -.025, .9), (.19, -.02, 1.3), (.19, .02, 1.0), (.17, .025, 1.2), (0, .02)], blend(FE, RUST, .4), 11)
        p.pipe([(-.04 + .50 * math.cos(a), 0, .50 + 1.36 * math.sin(a)) for a in (k / 12 * PI for k in range(13))], .020, blend(FE, OCHRE, .35) * 1.2, 6)
        with p.moved((-.05, 0, .47), (0, -5, 6)): lp.bag(p, .74, .46, .24, lob.BAGS[0], True)
        with p.moved((-.02, .02, 1.84)): p.turn([(.05, 0), (.05, .05, 1.3), (0, .10, 1.5)], BRASS, 7)
    with p.moved((*CLOCK, 0), (0, 0, -90)):  # the tall clock: a crate stood on end; its dial is chalk and has no hands
        p.sweep(rect(.58, .44), [(.02, 0, .5), (.02, .10, 1.0), (0, .12, 1.4), (0, 2.02, 1.0), (.05, 2.05, 1.3), (.05, 2.12, 1.0), (-.05, 2.20, 1.4)], OAK * .8, cap=1.0)
        with p.wall((0, -.22, 0)):
            for k in range(1, 4): p.box((.006, 1.86, .003), (-.29 + .145 * k, 1.07, .001), SOOT, 'BTDLR')
            p.face([(.20 * math.cos(a), 1.72 + .20 * math.sin(a), .008) for a in (k / 14 * math.tau for k in range(14))], CHALK * .9, False); brush(p, [(.20 * math.cos(a), 1.72 + .20 * math.sin(a)) for a in (k / 14 * math.tau for k in range(15))], .04, OCHRE * .8, .011, 1)
            for k in range(13): a = k / 13 * math.tau; line(p, (.12 * math.cos(a), 1.72 + .12 * math.sin(a)), (.165 * math.cos(a), 1.72 + .165 * math.sin(a)), .015, SOOT, .010, 1)
            quad(p, -.13, .13, .45, 1.30, .004, SOOT * .6, False); p.pipe([(0, 1.28, .012), (.02, .72, .012)], .006, FE, 3); p.face([(.02 + .06 * math.cos(a), .66 + .06 * math.sin(a), .016) for a in (k / 9 * math.tau for k in range(9))], blend(FE, RUST, .5) * 1.6, False)
    with p.moved((*TABLE, 0)): vk.cask(p, .27, .62, OAK * .9, 11, (.12, .85), 4); flames(p, .06, .05, .60, .036, .12, 1.3, 7, 2); q = p.moved((-.08, -.07, .605), (0, 0, 20)); q.__enter__(); p.turn([(.030, 0, .8), (.034, .07, 1.2), (.029, .07, .6), (0, .02, .3)], vk.SILVER * .6, 8); q.__exit__()
    # A mirror over the second chest: a frame, and in it the wall, washed grey.
    with p.moved((12 - F, F + 1.5 * B, 0), (0, 0, -90)), p.wall((0, -.02, 0)):
        q = arch(1.20, 1.62, 0, 1.66, 10, .50); p.face([(a, b, .012) for a, b in q], [blend(SLATE, vk.SILVER, .35) * (.6 + .5 * (b - 1.6) / 1.6) for a, b in q], False); brush(p, q + q[:1], .12, OCHRE * .85, .018, 1); line(p, (-.30, 1.9), (.10, 3.0), .10, CHALK * .55, .015, 3); line(p, (-.10, 1.85), (.24, 2.8), .04, CHALK * .5, .015, 3)
    return done(p, .3, .35, [((TABLE[0] + .06, TABLE[1] + .05, .95), WARM, .8, 1.3)], grime=.45, tiny=.006, area=.030)


# ---------------------------------------------------------------- the plan
CHAIRS = [(-8.55, FIRE - 1.12, 62), (-8.55, FIRE + 1.12, 118), (6.10, 3.15, 118), (7.95, 2.72, -150)]
TABLE = (7.05, 3.02)
PALMS = [(*SETTEE, .97), (8.2, 1.10, 0), (-8.2, 1.10, 0), (-8.45, 14.35, 0), (8.45, 14.55, 0)]
CLOCK = (12 - F - .26, 14.05)
CLERK = (7.62, DESK[1])
ROW = [(s, 10.75 + 1.2 * k) for k in range(9) for s in (-1, 1)]
GAP = (1, 13.15)        # his place in the row is free: he stands at the lift


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0.0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    mid = [F + (k + .5) * B for k in range(6)]; T = F + .06; E = 12 - T
    for i in range(6):
        for j in range(6):
            if not (i in (2, 3) and j == 1): put('floor', -10 + 4 * i, L / 12 + L / 6 * j, 180 * ((i + j) % 2))
    put('ground', 0, 0)
    for k in range(2): put('runner', 0, .62 + (k + .5) * RUN)
    for k in range(7): put('runner', 0, 10.08 + (k + .5) * RUN, 0)
    for k in range(6): put('vault_rose' if k in (2, 3) else 'vault', 0, mid[k], 180 if k in (1, 3, 5) else 0)
    for k in (1, 2, 4): put('rib', 0, F + k * B)
    for s, turn in ((-1, 90), (1, -90)):
        for k in ((0, 3) if s < 0 else (0, 1, 3)): put('bay', s * 12, mid[k], turn)
        for k in range(4): put('arcade', s * 12, mid[k], turn)
        for k in range(5): put('pier', s * GX, .475 if not k else F + k * B, 90 * (k % 4))
        for k in (0, 1): put('bay', s * (XC + (k + .5) * B), 0, 180)
        put('stairgate', s * GATE[0], D0 - .13)
    put('liftwall', 0, 0, 180); put('grandstair', 0, L)
    for k in range(29):
        u = INNER.long * (k + .5) / 29; t = INNER.t(u); x, y = INNER.at(t, -.015)
        for s in (-1, 1): put('baluster', s * x, y + L, 40 * k, climb(t) + .11)
    put('keylight', *DOME, 0, 6.50, {'node': 'sway', 'axis': 'y', 'speed': .32, 'swing': .16}); put('clock', 0, D1 - .13, 0, CLOCK_Y, {'node': 'hand', 'axis': 'z', 'speed': .22})
    block(-12, -E, 0, L); block(E, 12, 0, L)
    for s in (-1, 1):
        a, b = sorted((s * 2.6, s * XC)); block(a, b, 0, .42); a, b = sorted((s * XC, s * E)); block(a, b, 0, T)
        a, b = sorted((s * 1.62, s * (PASS - .01))); block(a, b, L - T, L)
        n = 10; ts = [k / n * PI / 2 for k in range(n + 1)]
        for t0, t1 in zip(ts, ts[1:]): a, b = sorted((s * (INNER.at((t0 + t1) / 2)[0] - .05), s * E)); block(a, b, INNER.at(t0)[1] + L, INNER.at(t1)[1] + L)
        a, b = sorted((s * (PASS - .01), s * E)); block(a, b, D1, L); a, b = sorted((s * (GX - WIDE - .20), s * 8.79)); block(a, b, D0 - .27, D0)
        for k in range(5): d0, d1 = (T + .001, .93) if not k else (F + k * B - .40, F + k * B + .40 if k < 4 else D0 - .001); block(*sorted((s * 8.79, s * 9.61)), d0, d1)
    block(-.58, .58, MED - 1.00, MED + .90)   # the kerb round the keyhole
    for x, d, turn, y in [(-12 + F, 3.95, 90, 2.15), (-12 + F, mid[3] - 1.75, 90, 2.15), (12 - F, mid[0] + .3, -90, 2.15), (12 - F, 15.15, -90, 2.15), (-(GX + 12 - F) / 2, D0, 0, 2.15)] + [(s * PASS, D1 + 1.45, -90 * s, 2.0) for s in (-1, 1)] + [(s * 5.4, F, 180, 2.15) for s in (-1, 1)] + [(s * (GX - .38), F + k * B, -90 * s, 2.0) for s in (-1, 1) for k in (2, 3)]: put('sconce', x, d, turn, y)
    put('entrance', -12, mid[2], 90, 0, {'node': 'wings', 'axis': 'y', 'speed': -.25}); block(-E, -9.62, mid[2] - B / 2 + .1, mid[2] + B / 2 - .1); block(-9.62, -8.40, mid[2] - 1.44, mid[2] + 1.44); block(-8.40, -7.55, mid[2] - 1.42, mid[2] + 1.42)
    put('desk', DESK[0], DESK[1], -90); put('rack', 12, mid[2], -90); block(12 - F - .50, E, mid[2] - 2.12, mid[2] + 2.12)
    x, y, _ = on(RADIUS * WING * 1.02, -DEEP / 2); ring = [Vector(q) for part in desk_line(-.09, 24) for q in part] + [Vector((s * x + .47 * math.cos(a), y + .47 * math.sin(a))) for s in (-1, 1) for a in (k / 16 * math.tau for k in range(16))]
    room = lambda q: (DESK[0] + q[1], DESK[1] - q[0]); path_ = [Vector(q) for part in desk_line(-.09, 24) for q in part]; dense = [room(a.lerp(b, t / 8)) for a, b in zip(path_, path_[1:] + path_[:1]) for t in range(8)] + [room(q) for q in ring]; lo, hi = min(q[1] for q in dense), max(q[1] for q in dense); n = 12
    for k in range(n): a, b = lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n; xs = [q for q, d in dense if a - .02 <= d <= b + .02]; block(min(xs), max(xs), a, b)
    put('clerk', *CLERK, -90, 0, {'node': 'head', 'axis': 'y', 'speed': .28, 'swing': .42}); block(7.30, CLERK[0] + .26, CLERK[1] - .32, CLERK[1] + .32)
    block(CLOCK[0] - .28, E, CLOCK[1] - .33, CLOCK[1] + .33)
    put('fireplace', -12, FIRE, 90); block(-E, -10.72, FIRE - 1.55, FIRE + 1.55)
    for x, d, turn in CHAIRS: put('tub', x, d, turn); block(x - .47, x + .47, d - .47, d + .47)
    x, d = SETTEE
    for u, a, b in ((.80, -1.28, -.90), (1.16, -.90, -.45), (1.28, -.45, .45), (1.16, .45, .90), (.80, .90, 1.28)): block(x - u, x + u, d + a, d + b)
    for k, (x, d, y) in enumerate(PALMS):
        put('palm', x, d, 67 * k, y)
        if not y: block(x - .28, x + .28, d - .28, d + .28)
    x, d, turn = TROLLEY; block(x - 1.0, x + .78, d - .66, d + .66); put('things', 0, 0); block(TABLE[0] - .30, TABLE[0] + .30, TABLE[1] - .30, TABLE[1] + .30)
    # Two rows of bare feet along the carpet, all turned to the lift. One pair has come nearer.
    for s, d in ROW:
        x = s * 1.92
        if (s, round(d, 2)) != GAP: put('feet', x, d, math.degrees(math.atan2(-x, d)))
    put('feet', .24, 1.02, 0)

    wardrobes = [{'x': -E + .67, 'z': -2.32, 'rotY': 1.5708}, {'x': 10.64, 'z': -(D0 - .72), 'rotY': 0.0}]
    dressers = [{'x': -E + .55, 'z': -15.45, 'rotY': 1.5708}, {'x': E - .55, 'z': -mid[1], 'rotY': -1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (0, MED, -.24, '#ffbe58', 1.5, 10), (0, 11.8, 3.55, '#ffb45a', 1.3, 18), (0, 23.7, 3.1, '#ffbe70', 1.65, 12), (7.9, 9.9, 2.85, '#ffb45a', 1.3, 12),
        (-10.3, round(FIRE, 2), 1.15, '#ff9442', 1.0, 8), (-9.4, 15.0, 2.7, '#ffb45a', 1.0, 9), (0, 20.0, 4.3, '#ffb866', 1.05, 11), (-10.9, round(MED + 3.28, 2), 1.9, '#7f9cd8', .95, 5))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -11.4}, 'lights': lights}, everything


# ---------------------------------------------------------------- checks
over = lp.over


def check_world(layout, by_name, child):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] + layout['moving']] + [(s['piece'] + '/' + s['node'], child[s['piece']][0].data, spin(s) @ Matrix.Translation(child[s['piece']][1])) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -12.001 or high[0] > 12.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < (-1.5 if name == 'ground' else -.002) or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        if name == 'ground': below = q[q[:, 2] < -.001]; print('CHECK below the floor: lowest point', round(float(low[2]), 3), '| x', below[:, 0].min().round(2), below[:, 0].max().round(2), '| z', (-below[:, 1]).min().round(2), (-below[:, 1]).max().round(2))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    b = lift_bounds(); print('CHECK the lift\'s front (x, y, d from-to):', b); top = b[3] + .3
    zones = {'before the lift, 4 x 5 m': within(-1.99, 1.99, .021, 5, .035, 4.2), 'bed of the lift (|x| < 2.6)': within(-2.59, 2.59, .021, 1.5, .03, top - .01), "lift's opening": within(-.859, .859, -1, 1.5, .03, 2.759), 'exit zone': within(-1.79, 1.79, L - 4, L - .48, .035, 4.1), 'exit casing': within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1), 'exit opening': within(-1.19, 1.19, L - .25, L + 1, .035, 3.49),
             'middle way, |x| < 1.2, but for the kerb': within(-1.2, 1.2, .5, MED - 1.0, .05, 3.6) + within(-1.2, 1.2, MED + .9, L - .5, .05, 3.6) + within(-1.2, 1.2, .5, L - .5, .125, 3.6)}
    for i, s in enumerate(layout['wardrobes']): q = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 3.45)
    for i, s in enumerate(layout['dressers']): q = lib.box_of(s, 1.1, .525); zones[f'dresser {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    # Does what stands between knee and head stay inside the colliders?
    boxes = np.array([(c['minX'], c['maxX'], -c['maxZ'], -c['minZ']) for c in layout['colliders']]); q = corner.mean(1); q = np.concatenate([q, pts]); who = np.concatenate([owner, np.repeat('', len(pts))]); names = np.empty(len(pts), object); names[tris.ravel()] = np.repeat(owner, 3); who[len(tris):] = names.astype(str)
    band = (q[:, 2] > .13) & (q[:, 2] < 1.85); gap = np.full(len(q), 9.0)
    for x0, x1, d0, d1 in boxes: gap = np.minimum(gap, np.hypot(np.maximum(np.maximum(x0 - q[:, 0], q[:, 0] - x1), 0), np.maximum(np.maximum(d0 - q[:, 1], q[:, 1] - d1), 0)))
    proud = {}
    for n, g, v in zip(who[band], gap[band], q[band]):
        if g > proud.get(n, (.06,))[0]: proud[n] = (round(float(g), 2), v.round(2).tolist())
    print('CHECK what stands out of its colliders by more than 6 cm, 0.13 to 1.85 m high:', proud or 'nothing')
    print('CHECK highest floor piece (m):', {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('floor', 'runner', 'feet')})
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); n, golden, leaks, total = 4000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in STAND:
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0; u, v = abs(x + d.x * q), 1.7 + d.z * q
                    if not (d.y > 0 and u <= 1.22 and v <= 3.52 or d.y < 0 and u <= .88 and v <= 2.78): first = tree.ray_cast(Vector((x, y, 1.7)), d); leaks.append([round(v, 2) for v in (x, y, *d)] + ([str(owner[first[2]])] + [round(v, 2) for v in first[0]] if first[0] else ['free']))
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, *leaks[:10], sep='\n   ' if leaks else ' ')
    for s in layout['moving']:
        part, at = child[s['piece']]; base = spin(s) @ Matrix.Translation(at); centre = base.translation; hits, lowest = set(), 9
        trees = [(q, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for q, m, mm in items if '/' not in q and q not in ('floor', 'baluster', 'runner', 'feet') and ((mm.translation - centre).length < 9)]
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 24 * math.tau for k in range(24)]):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]
            q = [base @ turn @ v.co for v in part.data.vertices]; lowest = min(lowest, min(v.z for v in q)); own = BVHTree.FromPolygons(q, [tuple(f.vertices) for f in part.data.polygons]); hits |= {m for m, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(lowest, 3))
    e = layout['eyes']; there = within(e['x'] - .95, e['x'] + .95, -e['z'] - .95, -e['z'] + .95, e['y'] - .95, e['y'] + .95); print('CHECK room for the eyes, 1.9 m cube:', there or 'free'); must(not there, 'eyes')
    pairs = [s for s in layout['placements'] if s['piece'] == 'feet']; print('CHECK feet:', len(pairs), 'pairs'); must(len(pairs) == 18, 'feet')


STAND = ((0, 1.2), (0, 2.5), (0, 6.2), (0, 8.9), (1.2, 7.6), (0, 13), (0, 17.5), (0, 20), (0, 22.6), (-1.2, 24), (1.2, 24.6), (0, 24.5), (-9.9, 1.0), (3, 1.2), (-3.4, 1.4), (-10.2, 8.4), (-10.0, 4.4), (-7, 2), (-7, 14.8), (10.5, 5.0), (10, 11), (10.4, 14.4), (5, 16.2), (-5, 16.4), (4.5, 19.5), (-4.4, 19.5), (7.4, 5.4), (-6.8, 8.7))


def trim(layout, by_name, boxes, keep, rays=700000):
    """Takes away the faces that no player can see, as in kitchen_room.drop_unseen, but whatever any of many thousand looks through the room meets stays: a crack must not become a hole."""
    room = lib.grid(boxes); cells = np.argwhere(flood(room >= .4, lib.cell(0, -1))); k = np.random.default_rng(5); eyes = np.array([(*(lambda q: (q[0], -q[1]))(lib.spot_of(c)), h) for c in cells for h in (1.2, 1.7, 2.1)])
    pts, faces, owner = [], [], []
    for s in layout['placements']:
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
        if name in keep: continue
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
    lib.MATS = {'walnut': material('matte', white, .82), 'brass': material('sheen', white, .30, .35), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070'), 'glow-dial': material('glow-dial', '#c9964a', .5, emit='#b9802f'), 'glow-glass': material('glow-glass', '#3f7a3a', .35, emit='#356a2c')}


def main():
    start(1); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD = WOOD, DARK, EDGE, BRASS
    layout, boxes = plan(); lob.check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    materials(); high = lift_bounds()[3] + .3; lob.BAGS = [c * .9 for c in lob.BAGS]
    key, door, time_, man = keylight(), entrance(), clock(), clerk()
    pieces = [floor(), ground(), runner(), feet(), bay(), pier(), arcade(), vault(), vault('vault_rose', True), rib(), liftwall(high), grandstair(), stairgate(), baluster(), desk(), rack(), palm(), tub(), fireplace(), sconce(), things(), key[0], door[0], time_[0], man[0]]
    child = {'keylight': (key[1], (0, 0, HANG)), 'entrance': (door[1], (0, DRUM, 0)), 'clock': (time_[1], (0, -.022, 0)), 'clerk': (man[1], (0, 0, 1.56))}
    for s in layout['moving']:
        root = s['piece']; e = bpy.data.objects.new(s['node'], None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = next(o for o in pieces if o.name == root), child[root][1]; child[root][0].parent = e
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if os.environ.get('TRIM', '1') == '1': trim(layout, by_name, boxes, ('floor', 'ground', 'runner', 'feet', 'bay', 'pier', 'vault', 'vault_rose', 'rib', 'baluster', 'sconce', 'keylight', 'palm', 'clock', 'clerk', 'tub'))
    slope = lob.under_steps(); bpy.context.view_layer.update(); join([by_name['grandstair'], slope], 'grandstair')
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True); out = os.path.join(DRAFT, 'lowerlobby.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    vk.pack(out); used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child[o.name][0]] if o.name in child else []); t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {sum(len(q.data.vertices) for q in parts)} corners')
    mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 95000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    br.check_file(out, layout); check_world(layout, by_name, child)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'lowerlobby-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('lowerlobby.glb', 'lowerlobby-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        if s['piece'] in child: part, at = child[s['piece']]; q = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", part.data); q.matrix_world = spin(s) @ Matrix.Translation(at); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'lowerlobby.blend'), compress=True)


if __name__ == '__main__':
    main()
