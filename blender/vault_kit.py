"""Kit of parts for the Vaults: the brick wine cellars under the hotel, first depth of the second floor.

    blender --background --factory-startup --threads 4 --python blender/vault_kit.py

Writes src/assets/rooms/vault.glb, checks it, dresses two sample halls (one plain, one with dividers and columns) in
scenes/vault-kit.blend and takes the pictures. SHOTS=entrance,left picks pictures (names in SHOTS_, SHOTS=none for none).
Original designs. Same conventions as hall_kit.py, whose builder is used here: GAME axes, x right, y up, z out of the wall into the hall.

One idea runs through all parts: the cellar has been under water once, up to LINE. Below it stone and brick are dark and green, at it lies a crust of salt.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hall_kit as hall
import service_kit as service
from hall_kit import *
from service_kit import BACK, DOWN, SIDE, UP, bolt, crate, disc, limb, sleeve

GLB = hall.GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'vault.glb')
BRICK, ASH, BURNT, MORTAR = rgb('#8a452b'), rgb('#a0664a'), rgb('#40271f'), rgb('#a8957a')
LIME, CLOUD, SLIME, SALT, WASH = rgb('#ab9b80'), rgb('#7d6e59'), rgb('#2b3026'), rgb('#cfc7b2'), rgb('#b5a78d')
OAK, OLD, FE, RUST = rgb('#7a5236'), rgb('#492f1f'), rgb('#4a4543'), rgb('#6a3a20')
WAX, WEB, COAL, DUST, STRAW, LINEN_ = rgb('#d2c096'), rgb('#8f8878'), rgb('#1b1b20'), rgb('#8d7f68'), rgb('#b0924e'), rgb('#b8ae98')
GLASS = [rgb('#2f5232'), rgb('#26402c'), rgb('#54331b'), rgb('#3c2618'), rgb('#33543f')]
LINE = .60
ROWS = [0, .30, LINE, .92, 1.22]


# ---------------------------------------------------------------- masonry
def wet(t, y):
    """What the old floods did to a colour at height y."""
    if y < LINE - .01: return blend(t, SLIME, .50) * .70
    return blend(t, SALT, .42 * max(0, 1 - (y - LINE) / .20)) if y < LINE + .20 else t


def lime(x, y, s=0.0): return blend(LIME, CLOUD, .45 + 1.1 * fuzz(x * .7, y * .9, s)) * rng.uniform(.80, 1.14)


def clay(x, y, s=0.0):
    if rng.random() < .08: return BURNT * rng.uniform(.9, 1.6)
    return blend(BRICK, ASH, .30 + 1.1 * fuzz(x * .8, y * 1.1, s + 3)) * rng.uniform(.68, 1.22)


def stone(p, x0, x1, y0, y1, z0, z1, tone, b=.016):
    """The face of a hewn block, its edges worn round."""
    j = lambda: b * rng.uniform(.6, 1.7)
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]; i = [(x0 + j(), y0 + j(), z1), (x1 - j(), y0 + j(), z1), (x1 - j(), y1 - j(), z1), (x0 + j(), y1 - j(), z1)]
    p.face(i, [wet(tone * t, q[1]) for t, q in zip((.86, .92, 1.10, 1.06), i)])
    e = p.add(a + i, [wet(tone * t, q[1]) for t, q in zip((.50, .55, 1.05, .95, .80, .85, 1.45, 1.35), a + i)])
    for k in range(4): l = (k + 1) % 4; p.tie((e + k, e + l, e + 4 + l, e + 4 + k))


def ashlar(p, x0, x1, rows, z0, z1, wide=1.0, s=0.0, g=.007):
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        n = max(1, round((x1 - x0) / wide)); step = (x1 - x0) / n
        cuts = [x0] + [x0 + step * (k + (.24 if j % 2 else -.20)) + rng.uniform(-.06, .06) for k in range(1, n)] + [x1]
        for u, v in zip(cuts, cuts[1:]): stone(p, u + g, v - g, a + g, b - g, z0, z1 + rng.uniform(-.008, .003), lime((u + v) / 2, a, s))


def bricks(p, spans, y0, y1, z, w=.29, h=.105, gone=None, wash=None, top=None, s=0.0, g=.010, floor=True):
    """Courses in bond over a bed of mortar. `spans(y)` tells where there is wall; `wash(x, y)` where lime still covers the brick."""
    n = round((y1 - y0) / h); h = (y1 - y0) / n; held = None
    def bed(r):  # pale mortar; where the wall was limewashed, the wash
        (a, b), parts = r
        for u, v in parts:
            cuts = [u] + ([q * .8 for q in range(math.ceil(u / .8 + .1), math.floor(v / .8 - .1) + 1)] if wash else []) + [v]
            for c, d in zip(cuts, cuts[1:]): quad(p, c, d, a, b, z - (.014 if not wash else .010), [wet(MORTAR * (.74 + .45 * fuzz(x, y, s)), y) if not wash else WASH * (.62 + .85 * fuzz(x * .9, y, s + 8) + .10 * fuzz(x * 5, y * .6, s)) for x, y in ((c, a), (d, a), (d, b), (c, b))], False)
    for j in range(n):
        y = y0 + j * h; m = y + h / 2; parts = spans(m); off = .5 * (j % 2)
        if held and len(held[1]) == len(parts) and y + h - held[0][0] < (.5 if wash else 1.3) and all(abs(a - c) + abs(b - d) < .15 for (a, b), (c, d) in zip(held[1], parts)): held = ((held[0][0], y + h), held[1])   # what is missing beside an arch lies behind its ring
        else:
            if held and floor: bed(held)
            held = ((y, y + h), parts)
        for a0, b0 in parts:
            for i in range(math.floor(a0 / w - off), math.ceil(b0 / w) + 1):
                a, b = max(a0, (i + off) * w), min(b0, (i + 1 + off) * w); x = (a + b) / 2
                if b - a < .045 or (top and m > top(x)) or (gone and gone(x, m)) or (wash and wash(x, m)): continue
                t = clay(x, m, s); e = rng.uniform(-.003, .003)
                p.face([(a + g, y + g, z + e), (b - g, y + g + e, z), (b - g, y + h - g, z), (a + g, y + h - g + e, z)], [wet(t * f, m) for f in (.78, .84, 1.16, 1.08)])
    if floor: bed(held)


def around(openings, X, k=.12):
    """The stretches of a wall at height y that arched openings (middle, half width, sill, springing, rise) leave standing."""
    def spans(y):
        parts = [(-X, X)]
        for cx, half, sill, sp, r in openings:
            if y < sill: continue
            e = half + k if y < sp else (half + k) * math.sqrt(max(0, 1 - ((y - sp) / (r + k)) ** 2))
            if e > .02: parts = [q for a, b in parts for q in ((a, min(b, cx - e)), (max(a, cx + e), b)) if q[1] - q[0] > .02]
        return parts
    return spans


def ring(p, cx, cy, rx, ry, deep, z0, z1, n, tone, z2=None, a0=0.0, a1=PI, skip=(), g=.035, edge=True):
    """Stones or bricks on edge round an arch: front at z1, outer edge back to z0, underside back to z2."""
    q = lambda a, o, z: (cx + (rx + o) * math.cos(a), cy + (ry + o) * math.sin(a), z)
    for k in range(n):
        if k in skip: continue
        u, v = a0 + (a1 - a0) * (k + g) / n, a0 + (a1 - a0) * (k + 1 - g) / n; t = tone(*q((u + v) / 2, 0, 0)[:2]); d = deep * rng.uniform(.93, 1.0)
        p.face([q(u, .010, z1), q(u, d, z1), q(v, d, z1), q(v, .010, z1)], [t * f for f in (.85, 1.08, 1.12, .9)])
        if edge: p.face([q(u, d, z1), q(u, d, z0), q(v, d, z0), q(v, d, z1)], t * 1.1)
        if z2 is not None: p.face([q(u, .010, z1), q(v, .010, z1), q(v, 0, z2), q(u, 0, z2)], [t * f for f in (1.0, 1.0, .6, .6)])
    bed = [a0 + (a1 - a0) * k / 8 for k in range(9)]
    for u, v in zip(bed, bed[1:]):
        if v - u > 1e-6: p.face([q(u, .012, z1 - .010), q(u, deep * .92, z1 - .010), q(v, deep * .92, z1 - .010), q(v, .012, z1 - .010)], MORTAR * .8)


def pier_block(p, w, d, y0, y1, t, b=.014, x=0, z=0):
    ring_ = lambda o, y: [(x - w / 2 - o, y, z), (x - w / 2 - o, y, z + d + o), (x + w / 2 + o, y, z + d + o), (x + w / 2 + o, y, z)]; rows = [(ring_(0, y0 + .004), .80), (ring_(0, y1 - b), 1.05), (ring_(-b, y1 - .004), 1.5)]
    for i in range(3): p.grid([[r[i], r[i + 1]] for r, _ in rows], lambda j, k: wet(t * rows[j][1], rows[0][0][0][1] + .01 if j == 0 else y1 - .02))


def shaft(p, w, d, y0, y1, t, b=.014):
    """One stone of a free-standing pier, in the frame it is called in (y up)."""
    t = np.asarray(t)
    for turn, (a, c) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        with p.moved(rot=(0, 90 * turn, 0)): p.grid([[(-a / 2, y0 + .004, c / 2), (a / 2, y0 + .004, c / 2)], [(-a / 2, y1 - b, c / 2), (a / 2, y1 - b, c / 2)], [(b - a / 2, y1 - .003, c / 2 - b), (a / 2 - b, y1 - .003, c / 2 - b)]], lambda i, j: t * (.80, 1.05, 1.5)[i])


# ---------------------------------------------------------------- small things
def flame(p, x, y, z, s=1.0): old = p.mat; p.mat = 'glow-lamp'; spindle(p, x, y, z, [(0, 0), (.020 * s, .026 * s), (.025 * s, .050 * s), (.012 * s, .105 * s), (0, .155 * s)], PAGE, 6); p.mat = old


def candle(p, x, y, z, r, h, lit=False, sides=5, drips=1):
    spindle(p, x, y, z, [(r * 1.7, 0, .8), (r * 1.05, .016, 1.05), (r * 1.05, h, 1.35), (0, h - .008, 1.2)], WAX, sides)
    for k in range(drips): a = 1.0 + k * 2.3; c, s = math.cos(a) * r, math.sin(a) * r; p.pipe([(x + c * .95, y + h, z + s * .95), (x + c * 1.15, y + h * (.25 + .2 * k), z + s * 1.15)], lambda t: r * (.20 + .20 * t), WAX * 1.1, 3)
    p.pipe([(x, y + h - .008, z), (x + .003, y + h + .018, z)], .003, BLACK, 3)
    if lit: flame(p, x, y + h + .008, z, lit)


def web(p, c, a, b, n=3, both=False, tone=WEB, w=.0028):
    """An old cobweb in the corner c between a and b."""
    c, a, b = Vector(c), Vector(a), Vector(b); up = (a - c).cross(b - c).normalized()
    def thread(u, v):
        s = (v - u).cross(up).normalized() * w; f = [u - s, v - s, v + s, u + s]; f = f if (f[1] - f[0]).cross(f[2] - f[0]).dot(up) > 0 else f[::-1]
        p.face(f, tone, False)
        if both: p.face(f[::-1], tone, False)
    rays = [c + (a.lerp(b, k / n) - c) * rng.uniform(.85, 1.1) for k in range(n + 1)]
    for r in rays: thread(c, r)
    for t in (.42, .68, .92):
        for u, v in zip(rays, rays[1:]): thread(c.lerp(u, t), c.lerp(v, t))


def glassy(k=None): return blend(rng.choice(GLASS) if k is None else GLASS[k], DUST, rng.choice((.05, .15, .30, .50)))


def bottle(p, x, y, z, h, tone, rot=(0, 0, 0), sides=6):
    old = p.mat; p.mat = 'brass'; r = h * .135
    spindle(p, x, y, z, [(r * .92, 0, .6), (r, h * .06, .8), (r, h * .56, 1.15), (r * .34, h * .74, 1.6), (r * .32, h * .92, .9), (r * .44, h * .93, 1.7), (r * .40, h, 1.4), (0, h, .8)], tone, sides, rot); p.mat = old


def butt(p, x, y, z, r, tone):
    """The foot of a lying bottle: dust on the rim, a dark hollow in the middle."""
    a = p.add([(x, y, z - r * .22)], [tone * .30], False); b = p.add([(x + r * math.cos(q), y + r * math.sin(q), z) for q in (k / 6 * math.tau + .5 for k in range(6))], [(tone * 1.15 + .010) * (1.0 + .75 * math.sin(k / 6 * math.tau + .5)) for k in range(6)], False)
    for k in range(6): p.tie((a, b + k, b + (k + 1) % 6))


def neck(p, x, y, z, r, tone):
    with p.moved((x, y, z)): p.turn([(r * .95, -.02, .7), (r * .40, .055, 1.3), (r * .36, .145, .9), (0, .150, 2.2)], tone, 5)


def cells(p, x0, x1, y0, y1, cols, rows, z, r=.075, fill=.84, depth=.16, wood=OAK, odd=None):
    """An oak rack seen from the front at the plane z: crossed boards in every cell, bottles lying between them."""
    w, h = (x1 - x0) / cols, (y1 - y0) / rows; t = .035
    quad(p, x0, x1, y0, y1, z - depth, BLACK * .5, False)
    for i in range(cols):
        for j in range(rows):
            cx, cy = x0 + (i + .5) * w, y0 + (j + .5) * h; long, lean = math.hypot(w, h) - .03, math.degrees(math.atan2(h, w))
            for k, s in enumerate((1, -1)):
                with p.moved((cx, cy, z - .012 - .004 * k), (0, 0, s * lean)): p.block(long, .026, depth * .6, 0, 0, -depth * .3, wood * rng.uniform(.75, 1.0), 'BLRD')
            p.mat = 'brass'; n = 0
            for way, (base, deep) in enumerate(((w, h / 2), (h, w / 2), (w, h / 2), (h, w / 2))):  # below, right, above, left
                for row in range(3):
                    d = r * (1.05 + 1.76 * row) + .02; free = base / 2 * (1 - d / deep) - r * 1.0 * math.hypot(1, base / 2 / deep)
                    if free < 0: break
                    m = int(2 * free / (2.02 * r) + .02) + 1
                    for k in range(m):
                        if rng.random() > fill * (1, .85, .72, .85)[way]: continue
                        q = (k - (m - 1) / 2) * 2.02 * r; x, y = [(cx + q, cy - h / 2 + d), (cx + w / 2 - d, cy + q), (cx + q, cy + h / 2 - d), (cx - w / 2 + d, cy + q)][way]; n += 1; tone = glassy()
                        if odd and (i, j, n) == odd: neck(p, x, y, z - .10, r, SHEET_ * 1.2)
                        elif rng.random() < .16: neck(p, x, y, z - .115, r, tone)
                        else: butt(p, x, y, z - .045 + rng.uniform(-.025, .012), r * .96, tone)
            p.mat = 'walnut'
    for i in range(cols + 1): p.block(.05, y1 - y0 + .04, depth, x0 + i * w, (y0 + y1) / 2, z - depth / 2 + .008, wood * rng.uniform(.85, 1.1), 'BTD')
    for j in range(rows + 1): p.block(x1 - x0 + .04, .042, depth, (x0 + x1) / 2, y0 + j * h, z - depth / 2 + .014, wood * rng.uniform(.95, 1.2), 'B')
SHEET_ = rgb('#c9c2ae')


def drum(p, rows, sides=12, stripe=.16, phase=0.0):
    """Coopered staves spun round the third axis: [(radius, along, colour)]."""
    first = [p.add([(r * math.cos(a), r * math.sin(a), z) for a in ((i + phase) / sides * math.tau for i in range(sides))], [t * (1 - stripe * (i % 2)) for i in range(sides)]) for r, z, t in rows]
    for a, b in zip(first, first[1:]):
        for i in range(sides): j = (i + 1) % sides; p.tie((a + i, a + j, b + j, b + i))


def cask(p, r, long, wood=OAK, sides=12, hoops=(.10, .28, .72, .90), head=5, lid=True, wide=.055):
    """A barrel along the third axis, its head at the far end."""
    R = lambda t: r * (1 - .17 * (2 * t - 1) ** 2); w = wide / long / 2; rows = [(R(0), 0, wood * .7)]; iron = blend(FE, RUST, .35)
    marks = sorted([(.5, None)] + [(q, 1) for q in hoops])
    for q, hoop in marks:
        if not hoop: rows.append((R(q), q * long, wood * 1.12)); continue
        rows += [(R(q - w), (q - w) * long, wood * .75), (R(q - w) + .011, (q - w) * long, iron * .9), (R(q + w) + .011, (q + w) * long, iron * 1.25), (R(q + w), (q + w) * long, wood * .75)]
    e = R(1); drum(p, rows + [(e, long, wood * 1.5), (e - .028, long, wood * 1.3), (e - .034, long - .035, wood * .35)], sides)
    if lid: planks(p, e - .030, long - .034, wood * .95, head)


def planks(p, r, z, tone, n=5, ao=True):
    """The round head of a cask, of n boards."""
    for k in range(n):
        a, b = -r + 2 * r * k / n + .002, -r + 2 * r * (k + 1) / n - .002; m = (a + b) / 2; y = lambda x: math.sqrt(max(0, r * r - x * x)); t = tone * rng.uniform(.75, 1.15)
        pts = [(a, -y(a)), (m, -y(m)), (b, -y(b)), (b, y(b)), (m, y(m)), (a, y(a))]; pts = [q for i, q in enumerate(pts) if math.dist(q, pts[i - 1]) > 1e-3]
        p.face([(x, v, z) for x, v in pts], [t * (.85 + .3 * (v > 0)) for x, v in pts], ao)


def shoe(p, x, y, z, turn, tone, s=1.0, tilt=0):
    """Somebody's good shoe."""
    with p.moved((x, y, z), (tilt, turn, 0)):
        rows = []
        for t, w, h in ((0, .030, .075), (.06, .036, .085), (.13, .034, .050), (.21, .043, .046), (.27, .026, .022)): q = (t - .13) * s; w, h = w * s, h * s; rows.append([(-w, .004, q), (-w * .95, h * .62, q), (-w * .4, h, q), (w * .4, h, q), (w * .95, h * .62, q), (w, .004, q)])
        p.grid(rows, lambda i, j: tone * (.5 if j in (0, 5) else 1.6 if j in (2, 3) else 1.0), flip=True)
        p.face(rows[0][::-1], tone * .7); p.face(rows[-1], tone * 1.2)
        p.face([(-.020 * s, .0865 * s, -.115 * s), (-.018 * s, .084 * s, -.050 * s), (.018 * s, .084 * s, -.050 * s), (.020 * s, .0865 * s, -.115 * s)], BLACK, False)


def strap(p, x, y, z, long, way=1, h=.040, tone=None):
    """A forged strap hinge ending in a leaf."""
    tone = FE * 1.0 if tone is None else tone; e = long
    line = [(0, -h), (e * .72, -h * .6), (e * .82, -h * 1.5), (e, 0), (e * .82, h * 1.5), (e * .72, h * .6), (0, h)]
    line = [(x + way * u, y + v) for u, v in line]; p.sweep(line if way > 0 else line[::-1], [(0, z), (-.005, z + .013, 1.5)], tone, cap=1.0)
    for k in range(4): p.stud(x + way * e * (.08 + .19 * k), y, z + .012, .013, tone * 1.5, .8)


def strands(p, x, y, z, rx, rz, n, tone=STRAW, up=.09):
    for _ in range(n):
        a, u, v, q = rng.uniform(0, math.tau), x + rng.uniform(-rx, rx), z + rng.uniform(-rz, rz), rng.uniform(.07, .15)
        f = [(u, y, v), (u + .012, y, v + .006), (u + q * math.cos(a), y + rng.uniform(0, up), v + q * .8 * math.sin(a))]; p.face(f if math.sin(a) < 0 else f[::-1], tone * rng.uniform(.55, 1.2), False)


# ---------------------------------------------------------------- walls
def panel_(name='panel', worn=False):
    """Blocks of limestone below, above them a blind arch of brick; behind the arch the wall was closed up later."""
    p = Kit(name, 23 if worn else 3); SP, R, D = 2.20, 1.08, .23
    holes = [(-.42, 1.98, .36, .27), (.62, 2.75, .22, .15)] if worn else []
    def gone(x, y): return any(((x - a) / r) ** 2 + ((y - b) / s) ** 2 < 1 + .45 * fuzz(x * 5, y * 7, 3) for a, b, r, s in holes)
    sheet(p, -1.5, 1.5, 0, 1.24, .054, 1, 2, lambda u, v: wet(MORTAR * .55, v * 1.24)); ashlar(p, -1.5, 1.5, ROWS, .054, .094, 1.25 if worn else 1.0, 5.0 * worn)
    for k in range(3):
        a, b = -1.5 + k + .004, -.5 + k - .004; t = lime(a, 1.3)
        if worn and k == 1: b -= .30
        p.run([(.090, 1.215, .5), (.116, 1.235, .7), (.118, 1.292, 1.1), (.105, 1.312, 1.7), (.010, 1.325, 1.3)], a, b, t, 'R' if worn and k == 1 else 'L' if worn and k == 2 else '')
    if worn: quad(p, .15, .55, 1.21, 1.32, .060, MORTAR * .5)
    inner, outer = around([], 1.16), around([(0, R, 0, SP, R)], 1.5)
    bricks(p, inner, 1.32, 3.32, .024, .36, .143, gone=lambda x, y: gone(x, y) or (y > SP and math.hypot(x, y - SP) > R + .13), s=2.0 + worn)
    bricks(p, lambda y: outer(max(y, SP)), SP - .10, 3.90, .068, .36, .143, s=7.0 + worn, floor=False)
    for s in (-1, 1): p.face([(s * 1.5, 0, 0), (s * 1.5, 0, .054), (s * 1.5, 3.94, .054), (s * 1.5, 3.94, 0)][::s], MORTAR * .5)   # its narrow ends
    arc = [((R + .10) * math.cos(a), SP + (R + .10) * math.sin(a)) for a in (k / 8 * PI for k in range(9))]
    for (a, b), (c, d) in zip(arc, arc[1:]): p.face([(a, b, .054), (a, 3.94, .054), (c, 3.94, .054), (c, d, .054)], MORTAR * .74, False)
    for s in (-1, 1): a, b = sorted((s * (R + .10), s * 1.5)); quad(p, a, b, SP - .1, 3.94, .054, MORTAR * .74, False)
    for s in (-1, 1):  # jambs of the arch, every other stone longer
        for k in range(2): a, b = sorted((s * R, s * 1.5)); stone(p, a, b, 1.33 + k * .43, 1.33 + (k + 1) * .43 - .008, .012, .094, lime(s * 2 + k, k, 4))
    ring(p, 0, SP, R, R, D, .060, .096, 15, lambda x, y: clay(x, y) * 1.08, .016, skip=(7,) + ((11, 12) if worn else ()), edge=False)
    t = lime(0, 3); p.sweep([(-.095, SP + R - .03), (.095, SP + R - .03), (.135, SP + R + .29), (-.135, SP + R + .29)], [(0, .02), (0, .108, 1.0), (-.014, .118, 1.5)], t, cap=1.1)
    if worn:
        for a, b, r, s in holes:  # what is behind the brick: nothing that gives light back
            p.face([(x, y, .0115) for x, y in oval(2.4 * r, 2.4 * s, 9, a, b)], BLACK * .35, False)
        for x, y, q in ((-.68, 1.93, 14), (-.20, 2.20, -20)):  # bricks about to follow
            with p.moved((x, y, .03), (0, 12, q)): stone(p, -.13, .13, -.045, .045, -.02, .050, clay(x, y))
        with p.moved((-.47, 1.742, .056), (0, 0, -4)): shoe(p, 0, 0, 0, 84, rgb('#5a3a28'), 1.1)   # walled in: a guest's shoe
        for x, q, y in ((-.62, 8, 0),):
            with p.moved((x, .028 + y, .100), (0, 0, q)): stone(p, -.12, .12, -.028, .030, -.04, .018, clay(x, 2), .008)
    return p.done(.30, .32, dirt=.8)


def half_turn(p, profile, tone, sides=10, x=0, z=0):
    a = [-PI / 2 + PI * k / sides for k in range(sides + 1)]
    p.grid([[(x + r * math.sin(q), y, z + r * math.cos(q)) for q in a] for r, y, *_ in profile], lambda i, j: tone * (profile[i][2] if len(profile[i]) > 2 else 1))


def sleeper(p, y, z, s, tone):
    """The mason's joke: a porter of stone, asleep on his feet, with the whole hotel on his cap."""
    n, rows, tones = 12, [], []
    for v in (-.10, 0, .08, .16, .22, .27, .32, .38, .45, .53, .575, .62, .70, .80, 1.0):
        half, deep = (float(np.interp(v, (-.10, 0, .10, .32, .6, .85, 1), q)) for q in ((.20, .42, .72, .93, 1.0, .98, .95), (.0, .13, .205, .225, .235, .225, .21))); row, tint = [], []
        for i in range(n + 1):
            a = (i / n - .5) * PI; u = half * math.sin(a); q = deep * math.cos(a); e = abs(abs(u) - .42)
            q += .085 * math.exp(-(u / .16) ** 2) * max(0, 1 - abs(v - .44) / .19) + .030 * math.exp(-((v - .70) / .05) ** 2) - .062 * math.exp(-(e / .22) ** 2 - ((v - .625) / .045) ** 2) + .016 * math.exp(-(e / .19) ** 2 - ((v - .575) / .030) ** 2)
            q += -.040 * math.exp(-(u / .38) ** 2 - ((v - .27) / .022) ** 2) + .018 * math.exp(-(u / .28) ** 2 - ((v - .32) / .03) ** 2) + .018 * math.exp(-(u / .26) ** 2 - ((v - .22) / .03) ** 2)
            row.append((u * .160 * s, y + (v - .5) * .44 * s, z + q * s)); tint.append(1 - .85 * math.exp(-(u / .42) ** 2 - ((v - .27) / .020) ** 2) - .80 * math.exp(-(e / .24) ** 2 - ((v - .535) / .026) ** 2) - .35 * math.exp(-(e / .24) ** 2 - ((v - .625) / .04) ** 2) + .30 * math.exp(-(u / .15) ** 2) * (.38 < v < .6))
        rows.append(row); tones.append(tint)
    p.grid(rows, lambda i, j: tone * tones[i][j])


def post():
    """A pier of limestone; its corbel sleeps."""
    p = Kit('post', 4)
    p.wrap([(0, 0), (0, 3.70)], .40, .185, MORTAR * .55)
    pier_block(p, .54, .275, 0, .30, lime(0, 0)); pier_block(p, .50, .250, .30, .46, lime(1, 0) * 1.05)
    for k, (a, b) in enumerate(zip((.46, .60, .92, 1.30, 1.66, 2.02, 2.42, 2.60), (.60, .92, 1.30, 1.66, 2.02, 2.42, 2.60, 2.95))): pier_block(p, .455 if k % 2 else .415, .222 if k % 2 else .208, a, b, lime(k * 3, a, 2))
    for y in (2.16,):  # an iron band with a ring in it
        p.wrap([(.004, y), (.014, y + .004, 1.3), (.014, y + .060, 1.0), (.004, y + .064, 1.6)], .455, .222, blend(FE, RUST, .4)); p.stud(0, y + .032, .236, .026, FE * 1.4, .9)
        p.pipe([(.058 * math.sin(a), y - .030 - .060 * math.cos(a), .252 + .016 * math.cos(a)) for a in (k / 7 * math.tau for k in range(9))], .009, FE * 1.2, 3)
    t = LIME * .98
    p.wrap([(0, 2.95), (.012, 2.965, .7), (.020, 2.99, 1.4), (.008, 3.015, .8), (.0, 3.06, .9)], .44, .215, t)
    p.wrap([(0, 3.03), (0, 3.70)], .42, .200, t * .75)
    with p.moved((0, 3.33, .150), (17, 0, 0)):  # he looks down at whoever comes by
        sleeper(p, 0, 0, .98, t * 1.12)
        half_turn(p, [(.146, .150, .5), (.168, .155, .8), (.168, .176, 1.4), (.158, .186, .6), (.166, .270, 1.05)], t, 10, 0, .045)
        for s in (-1, 1): p.pipe([(s * .146, .165, .09), (s * .170, .02, .10), (s * .142, -.12, .11)], .010, t * 1.2, 3)
    p.face([(-.27, 3.622, 0), (.27, 3.622, 0), (.27, 3.622, .437), (-.27, 3.622, .437)], t * .55)
    p.wrap([(-.01, 3.622, .5), (0, 3.65, 1.3), (0, 3.70, 1.0), (-.012, 3.715, 1.5), (-.10, 3.716, 1.2)], .56, .448, t)
    p.wrap([(0, 3.71), (0, 4.8)], .40, .22, t * .6)
    return p.done(.30, .30, dirt=.9)


def cornice_():
    p = Kit('cornice', 5); X, m = 1.625, 9
    p.run([(.06, 3.55, .5), (.112, 3.56, .7), (.112, 3.69, .8)], -X, X, LIME * .8)
    for k in range(m):  # a table of little corbels, like teeth
        c = -X + (k + .5) * 2 * X / m; t = lime(c, 9, 1) * (1.0 if k != 6 else .8)
        if k == 6: p.block(.15, .07, .06, c, 3.655, .14, t, 'BT'); continue   # one has broken off
        half = .078; side = [(.112, 3.50), (.150, 3.505), (.215, 3.56), (.262, 3.62), (.270, 3.695)]
        for s in (-1, 1): p.face([(c + s * half, y, z) for z, y in [(.112, 3.695)] + side][::-s], t * .8)
        for (z0, y0), (z1, y1), f in zip(side, side[1:], (.6, 1.0, 1.25, 1.35)): p.face([(c - half, y0, z0), (c + half, y0, z0), (c + half, y1, z1), (c - half, y1, z1)], t * f)
    p.face([(-X, 3.692, .11), (X, 3.692, .11), (X, 3.692, .30), (-X, 3.692, .30)], LIME * .45)
    for k in range(4):
        a, b = -X + k * X / 2 + .004, -X + (k + 1) * X / 2 - .004; t = lime(a, 5, 2)
        p.run([(.300, 3.690, .7), (.318, 3.708, .9), (.318, 3.775, 1.1), (.300, 3.800, 1.7), (.235, 3.806, 1.5)], a, b, t, 'LR')
    p.run([(.240, 3.79), (.240, 3.99), (.02, 4.32)], -X, X, MORTAR * .6)
    for j, ((z0, y0), (z1, y1)) in enumerate((((.246, 3.812), (.246, 3.892)), ((.246, 3.904), (.246, 3.985)), ((.240, 4.000), (.180, 4.092)), ((.172, 4.104), (.112, 4.196)))):
        for k in range(-1, 11):
            w = 2 * X / 10; a, b = max(-X, -X + (k + .5 * (j % 2)) * w) + .010, min(X, -X + (k + 1 + .5 * (j % 2)) * w) - .010
            if b - a > .05: t = clay(a, y0, 5); p.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], [t * .8, t * .85, t * 1.15, t * 1.1])
    web(p, (-1.05, 3.688, .112), (-.62, 3.60, .27), (-1.05, 3.40, .115), 2)
    return p.done(.30, .34, dirt=.8)


# ---------------------------------------------------------------- the vault
XB = 5.25
def under(x): return 3.72 + .58 * (1 - abs(x / XB) ** 2.4)
def crown_(x, z): return under(x) + .18 + .26 * (1 - min(1, abs(z) / 1.8) ** 2)


def beam_():
    """A flat rib of limestone from wall to wall, 3.72 m above the floor at its feet and 4.30 m in the middle, held together by an iron rod."""
    p = Kit('beam', 6); n = 17; cut = [-XB + 2 * XB * k / n for k in range(n + 1)]
    sec = [(-.225, .44), (-.225, .075), (-.155, 0), (.155, 0), (.225, .075), (.225, .44)]
    for k in range(n):
        a, b = cut[k], cut[k + 1]; t = lime(a, 0, 6) * (1 - .30 * math.exp(-(k - 8) ** 2 / 6)); steps = [a, (a + b) / 2, b] if k in (0, 1, n - 2, n - 1) else [a, b]
        for u, v in zip(steps, steps[1:]):
            for (z0, y0), (z1, y1), f in zip(sec, sec[1:], (.95, 1.3, .85, 1.3, .95)): p.face([(u, under(u) + y0, z0), (v, under(v) + y0, z0), (v, under(v) + y1, z1), (u, under(u) + y1, z1)], t * f)
        if k:
            for (z0, y0), (z1, y1) in zip(sec[1:4], sec[2:5]): o = Vector((0, -(z1 - z0), y1 - y0)).normalized() * .0025; p.face([(a - .013, under(a) + y0 + o.y, z0 + o.z), (a + .013, under(a) + y0 + o.y, z0 + o.z), (a + .013, under(a) + y1 + o.y, z1 + o.z), (a - .013, under(a) + y1 + o.y, z1 + o.z)], MORTAR * .7)
    y = under(0); t = LIME * 1.0   # the keystone hangs a little lower and carries the hotel's keyhole
    p.block(.52, .44, .464, 0, y + .16, 0, t, 'T')
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)): keyhole(p, 0, y + .14, .2315, .34, LIME * 1.25, BLACK)
    r, iron = 3.875, blend(FE, RUST, .45)
    p.pipe([(-4.72, r, 0), (-.22, r, 0)], .017, iron, 4); p.pipe([(.22, r, 0), (4.72, r, 0)], .017, iron, 4)
    sleeve(p, (0, r, 0), SIDE, .020, .46, iron * 1.2, 6, 1.9)
    for s in (-1, 1): sleeve(p, (s * 2.45, r, 0), SIDE, .017, .10, iron, 5, 1.9); p.pipe([(s * 2.45, r, 0), (s * 2.45, under(2.45) + .01, 0)], .010, iron, 3)
    web(p, (-4.05, r + .01, .01), (-3.0, r + .012, .01), (-3.55, under(3.55), .01), 3, True)
    p.pipe([(3.1, r + .02, 0), (3.12, r - .06, .03), (3.17, r - .10, .0), (3.21, r - .05, 0)], .006, iron, 3)   # a hook nobody took down
    return p.done(.35, .36, dirt=.8)


def ceiling_():
    """A shallow barrel of brick from rib to rib that also follows the ribs' curve: 3.90 m at the walls, 4.74 m in the middle."""
    p = Kit('ceiling', 8); m, n, Z = 12, 17, 1.5
    def soot(x, z): return (1 - .62 * math.exp(-(x / 1.1) ** 2 - (z / .55) ** 2)) * (.80 + .7 * fuzz(x * .45, z * .9, 3))
    xs = [-XB, -4.75, -4.1, -3.2, -2.1, -.8, .8, 2.1, 3.2, 4.1, 4.75, XB]; zs = (-1.8, -1.25, -.7, 0, .7, 1.25, 1.8); p.grid([[(x, crown_(x, z) + (.030 if abs(z) < 1.75 else 0), z) for x in xs] for z in zs], lambda j, i: MORTAR * .72 * soot(xs[i], zs[j]), False)
    out = {(3, 11), (3, 12), (4, 11), (8, 4)}
    for j in range(m):
        a, b = -Z + 2 * Z * (j + .05) / m, -Z + 2 * Z * (j + .95) / m
        for i in range(-1, n):
            w = 2 * XB / n; x0, x1 = max(-XB, -XB + (i + .5 * (j % 2)) * w) + .018, min(XB, -XB + (i + 1 + .5 * (j % 2)) * w) - .018
            if x1 - x0 < .08 or (j, i) in out: continue
            t = clay(x0, a * 2, 4); q = [(x0, a), (x1, a), (x1, b), (x0, b)]; p.face([(x, crown_(x, z), z) for x, z in q], [t * 1.12 * soot(x, z) * f for (x, z), f in zip(q, (.9, .95, 1.1, 1.05))])
    for j, i in out: w = 2 * XB / n; x, z = -XB + (i + .5 + .5 * (j % 2)) * w, -Z + (j + .5) * 2 * Z / m; p.face([(u, crown_(u, v) + .006, v) for u, v in ((x - w * .53, z - .14), (x + w * .53, z - .14), (x + w * .53, z + .14), (x - w * .53, z + .14))], BLACK * .8, False)
    for k in range(7):  # lime that has grown down through the joints
        x = 1.0 + k * .26 + rng.uniform(-.05, .05); z = .52 + .22 * math.sin(k * 1.3); l = rng.uniform(.05, .17)
        with p.moved((x, crown_(x, z) + .004, z), (90, 0, 0)): p.turn([(.020 + .06 * l, 0, .9), (.007 + .02 * l, l * .5, 1.1), (0, l, 1.4)], SALT * .8, 3)
    for x, z, l in ((2.12, -.72, .34), (2.28, -.80, .22), (1.98, -.66, .16), (-2.6, .86, .20)):  # and roots that have found the holes
        y = crown_(x, z); p.pipe([(x, y + .01, z), (x + .03, y - l * .4, z + .02), (x - .02, y - l * .75, z + .03), (x + .02, y - l, z + .02)], lambda t: .010 * (1.1 - t), rgb('#5a4632'), 3)
    return p.done(.45, .42, dirt=.6)


# ---------------------------------------------------------------- dividing walls
def crossing(p, F, openings, rows, wash, ledge):
    """Both faces of a wall 2 F thick with arched openings (middle, half width, sill, springing, rise, depth of the ring, stones in the ring)."""
    G = F + .028; spans = around([o[:5] for o in openings], XB)
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            for a, b in spans(.05):
                sheet(p, a, b, 0, ledge, F - .002, 1, 2, lambda u, v: wet(MORTAR * .55, v * ledge)); ashlar(p, a, b, rows, F - .002, G - .004, 1.45, 3.0 + turn)
                for q in around([o[:5] for o in openings], XB, .26)(ledge + .05):
                    if q[0] < a - .5 or q[1] > b + .5: continue
                    n = max(1, round((q[1] - q[0]) / 1.7))
                    for k in range(n): u, v = q[0] + (q[1] - q[0]) * k / n + .004, q[0] + (q[1] - q[0]) * (k + 1) / n - .004; p.run([(F, ledge - .015, .5), (F + .046, ledge + .008, .8), (F + .046, ledge + .060, 1.1), (F, ledge + .088, 1.6)], u, v, lime(u, 1))
            bricks(p, spans, ledge + .05, 4.55, F + .010, .42, .150, wash=lambda x, y: wash(x if not turn else -x + 3, y), top=lambda x: under(x) + .30, s=11.0 + turn)
            quad(p, -XB, XB, 4.55, 4.8, F - .004, MORTAR * .4)
            for cx, half, sill, sp, r, deep, n in openings:
                k = n // 2; ring(p, cx, sp, half, r, deep, F, G, n, lambda x, y: clay(x, y) * 1.1, -G if not turn else None, skip=(k,), edge=False)
                m = max(2, round((sp - sill) / (.45 if half > 1 else .62))); h = (sp - sill) / m
                for s in (-1, 1):
                    for j in range(m):
                        w = deep * (.80 if j % 2 else 1.18); a, b = sorted((cx + s * half, cx + s * (half + w))); t = lime(cx + s, j * 2.1, turn); y = sill + j * h; stone(p, a, b, y + .005, y + h - .005, F - .002, G, t, .012)
                        if turn: continue   # the reveal goes right through
                        with p.moved((cx + s * half, 0, 0), (0, -90 * s, 0)): quad(p, -G, G, y + .004, y + h - .004, 0, [wet(t * f, y + .02) for f in (.7, .7, .8, .8)])
                with p.moved((cx, sp + r, 0)):
                    w = deep * .36; p.sweep([(-w, -.035), (w, -.035), (w * 1.55, deep + .09), (-w * 1.55, deep + .09)], [(0, F - .01), (0, G + .004), (-.012, G + .012, 1.5)], LIME * rng.uniform(.95, 1.1), cap=1.05)
                    p.face([(-w, -.035, 0), (w, -.035, 0), (w, -.035, G), (-w, -.035, G)], LIME * .7)
    return G


def cross_plate(p, x, y, z, s=.20):
    """The iron cross at the end of a tie rod."""
    t = blend(FE, RUST, .35)
    for lean in (45, -45):
        with p.moved((x, y, z), (0, 0, lean)): p.sweep(rect(2.1 * s, .060), [(0, 0), (-.006, .010 if lean > 0 else .014, 1.5)], t, cap=1)
    p.stud(x, y, z + .012, .040, t * 1.4, .5)


def monogram(p, x, y, z, s, tone):
    """U and H, one through the other."""
    r = .062 * s
    p.pipe([(x - .34 * s, y + .5 * s, z), (x - .34 * s, y - .18 * s, z), (x - .20 * s, y - .42 * s, z), (x + .02 * s, y - .42 * s, z), (x + .14 * s, y - .18 * s, z), (x + .14 * s, y + .5 * s, z)], r, tone, 4)
    for a in (-.10, .38): p.pipe([(x + a * s, y - .5 * s, z + .004), (x + a * s, y + .34 * s, z + .004)], r, tone * 1.15, 4)
    p.pipe([(x - .10 * s, y - .06 * s, z + .004), (x + .38 * s, y - .06 * s, z + .004)], r * .8, tone * 1.15, 4)


def divider():
    p = Kit('divider', 101)
    wash = lambda x, y: y > 1.75 and fuzz(x * .50, y * .62, 4.4) + .08 * (abs(x) - 3.0) > -.19
    G = crossing(p, .30, [(0, 2.36, 0, 2.60, 1.24, .34, 21)], ROWS, wash, 1.22)
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            monogram(p, -.005, 4.045, .336, .26, LIME * 1.35)
            for s in (-1, 1): cross_plate(p, s * 3.86, 2.72, .316)
    return p.done(.40, .34, dirt=.8)


def divider_b():
    """Three arches. Nobody has walked through the side ones for a long time; two of the bars have been bent apart, from the far side."""
    p = Kit('divider_b', 102); side = 3.24, .80, 1.00, 2.34, .62
    wash = lambda x, y: y > 1.55 and fuzz(x * .55, y * .62, 9.4) > -.20 + .22 * (y < 2.9)
    crossing(p, .30, [(0, 1.73, 0, 2.46, 1.32, .32, 17)] + [(s * side[0], *side[1:], .22, 7) for s in (-1, 1)], [0, .30, LINE, .92], wash, .92)
    for s in (-1, 1):
        cx, half, sill, sp, r = s * side[0], *side[1:]
        p.face([(cx - half, sill, .30), (cx + half, sill, .30), (cx + half, sill, -.30), (cx - half, sill, -.30)], LIME * .9)
        for k in range(6):
            x = cx - half + (k + .5) * 2 * half / 6; top = sp + r * math.sqrt(max(0, 1 - ((x - cx) / half) ** 2)) + .03; bend = {2: -.10, 3: .115}.get(k, 0) if s > 0 else 0
            t = blend(FE, RUST, rng.uniform(.2, .6)); p.pipe([(x, sill - .01, 0), (x, 1.40, 0), (x + bend, 1.72, .02), (x + bend * .85, 1.95, 0), (x, 2.28, 0), (x, top, 0)] if bend else [(x, sill - .01, 0), (x, top, 0)], .018, t, 4)
        for y in (1.36, 2.32): p.block(2 * half + .04, .050, .022, cx, y, 0, blend(FE, RUST, .4) * 1.1, 'LR')
    candle(p, 3.55, 1.0, .17, .028, .11)
    return p.done(.40, .34, dirt=.8)


def screen():
    """Half an arch leans from the wall on a stone post; below it the bottles nobody ordered, from both sides."""
    p = Kit('screen', 103); D = .20; x0, x1 = .40, 2.90
    for y, h, w in zip((0, .30, LINE, 1.05, 1.60, 2.20, 2.75, 3.35, 3.95), (.30, .30, .45, .55, .60, .55, .60, .60, .85), (.42, .38, .36, .39, .36, .39, .36, .39, .36)):  # the pier at the wall
        with p.moved((w / 2, 0, 0)): shaft(p, w, 2 * D + .04 * (w - .36) / .03, y, y + h, wet(lime(w * 9, y), y + h / 2))
    for y, h, w in zip((0, .30, LINE, 1.0, 1.45, 1.90), (.30, .30, .40, .45, .45, .38), (.44, .37, .34, .37, .34, .37)):
        with p.moved((3.08, 0, 0)): shaft(p, w * .98, w * 1.05, y, y + h, wet(lime(w * 5, y, 2), y + h / 2))
    with p.stand(3.08, 0, 0): p.sweep(rect(.40, .42), [(-.04, 2.27, .5), (.018, 2.31, .8), (.018, 2.37, 1.2), (-.02, 2.40, 1.6)], LIME * 1.05, cap=1.3)
    n, rx, ry, d = 14, 2.55, 1.72, .27; q = lambda a, o, z: (.36 + (rx + o) * math.cos(a), 2.38 + (ry + o) * math.sin(a), z)
    for k in range(n):
        u, v = (k + .03) / n * PI / 2, (k + .97) / n * PI / 2; t = clay(k * .4, 3, 6) if k % 5 else lime(k, 3)
        for z, way in ((.15, 1), (-.15, -1)): p.face([q(u, 0, z), q(u, d, z), q(v, d, z), q(v, 0, z)][::way], [t * f for f in (.85, 1.1, 1.1, .85)][::way])
        p.face([q(u, 0, .15), q(v, 0, .15), q(v, 0, -.15), q(u, 0, -.15)], t * .75); p.face([q(u, d, -.15), q(v, d, -.15), q(v, d, .15), q(u, d, .15)][::-1], t * 1.25)
    for k in range(7):
        u, v = k / 7 * PI / 2, (k + 1) / 7 * PI / 2
        for z, way in ((.143, 1), (-.143, -1)): p.face([q(u, .01, z), q(u, d - .01, z), q(v, d - .01, z), q(v, .01, z)][::way], MORTAR * .75)
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)): a, b = (x0, x1) if not turn else (-x1, -x0); cells(p, a, b, .16, 2.14, 3, 3, .19, .080, .64, .17, odd=(1, 1, 4) if turn else None); p.run([(.20, 0), (.20, .13, .8), (.17, .15, 1.4)], a, b, OLD * .9)
    with p.stand((x0 + x1) / 2, 0, 0): p.sweep(rect(x1 - x0 + .02, .44), [(-.02, 2.15, .6), (.010, 2.165, .9), (.010, 2.20, 1.4)], OAK * 1.1, cap=1.1)
    for x, h, z, t in ((.75, .30, .04, 0), (.90, .28, -.06, 2), (2.35, .31, .02, 1)): bottle(p, x, 2.20, z, h, glassy(t))
    candle(p, 1.62, 2.20, .05, .034, .13); candle(p, 1.71, 2.20, .00, .026, .07)
    web(p, (.40, 4.02, .0), (.40, 3.50, .0), (1.0, 3.98, .0), 3, True)
    return p.done(.35, .30, dirt=.7)


def column_():
    """A squat pillar of brick between two courses of stone, bound with iron."""
    p = Kit('column', 104); w = .70; c = w / 2; b = .07
    plan_ = lambda q, k=.07: [(-q + k, -q), (q - k, -q), (q, k - q), (q, q - k), (q - k, q), (k - q, q), (-q, q - k), (-q, k - q)]
    with p.stand():
        for y0, y1, q in ((0, .30, .465), (.30, LINE, .430), (LINE, .92, .400)):
            t = lime(q * 20, y0); p.sweep(plan_(q, .09), [(0, y0 + .003, .55), (0, y1 - .014, 1.0), (-.016, y1 - .003, 1.45)], wet(t, (y0 + y1) / 2), cap=False)
            p.face([(x, y, y1 - .003) for x, y in plan_(q - .016, .09)], wet(t * 1.2, y1))
        p.sweep(plan_(c - .012), [(0, .90), (0, 3.36)], MORTAR * 1.2)
    n = 13; h = (3.34 - .93) / n
    for k in range(4):
        with p.moved(rot=(0, 90 * k, 0)):
            for j in range(n):
                y = .93 + j * h; cut = (-c + b, -.02, c - b) if (j + k) % 2 else (-c + b, -.17, .13, c - b)
                for u, v in zip(cut, cut[1:]):
                    if (k, j) in ((1, 9), (1, 10)) and u > -.05: continue
                    t = clay(u + k, y, 2); p.face([(u + .006, y + .010, c), (v - .006, y + .010, c), (v - .006, y + h - .010, c), (u + .006, y + h - .010, c)], [t * f for f in (.8, .85, 1.15, 1.1)])
        with p.moved(rot=(0, 90 * k + 45, 0)):
            e = (c - b + c) * math.sqrt(.5); g = b * math.sqrt(.5)
            for j in range(n // 3): y = .93 + 3 * j * h; t = clay(j, k, 3); quad(p, -g + .004, g - .004, y + .010, y + 3 * h - .010, e, [t * f for f in (.8, .8, 1.2, 1.2)])
    iron = blend(FE, RUST, .35)
    with p.stand():
        for y in (1.28, 2.92): p.sweep(plan_(c), [(.014, y), (.014, y + .072, 1.1)], iron)
        p.sweep(plan_(.40, .09), [(-.04, 3.335, .6), (.0, 3.385, 1.3), (-.02, 3.43, .8), (.06, 3.70, 1.1)], LIME * .95); p.sweep(rect(.94, .94), [(-.02, 3.69, .5), (0, 3.71, .9), (0, 3.80, 1.1), (-.03, 3.825, 1.6), (-.13, 3.83, 1.3)], LIME * 1.05); p.sweep(rect(.66, .66), [(0, 3.82), (0, 4.8)], LIME * .6)
    for k in range(4):
        with p.moved(rot=(0, 90 * k, 0)):
            p.stud(0, 1.317, c + .013, .024, iron * 1.6, .9); p.stud(0, 2.957, c + .013, .024, iron * 1.6, .9)
            with p.moved((0, 3.45, .385), (15, 0, 0)): shell(p, 0, 0, 0, .21, LIME * 1.15, 4, 66, 1.4)
    p.pipe([(.0, 2.95, c + .02), (.02, 2.86, c + .05), (.0, 2.80, c + .02)], .008, iron, 3)
    service.tag_key(p, .0, 2.86, c + .035, '13', GOLD * .8, -4)   # the key of a room upstairs
    return p.done(.35, .30, dirt=.8)


# ---------------------------------------------------------------- underfoot
def track():
    """Worn flags on both sides of a gutter of brick with an iron grating; goes on without a seam every 3.25 m."""
    p = Kit('track', 41); L_ = 1.625
    def lay(x0, x1, z0, z1, y, tone, ao=False): p.face([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], tone, ao)
    lay(-.40, .40, -L_, L_, .007, MORTAR * .32); lay(-.155, .155, -L_, L_, .009, rgb('#0b0f0d')); iron = blend(FE, RUST, .30)
    for s in (-1, 1):
        a, b = sorted((s * .150, s * .182)); lay(a, b, -L_, L_, .024, iron * 1.1)
        m = 24
        for k in range(m):
            z = -L_ + k * 2 * L_ / m; t = clay(s, z, 1) * .62; a, b = sorted((s * .190, s * .395)); y = .020 + rng.uniform(-.003, .002)
            lay(a, b, z + .010, z + 2 * L_ / m - .010, y, [t * f for f in (.9, 1.1, 1.1, .9)])
    for k in range(20): z = -L_ + (k + .5) * 2 * L_ / 20; t = iron * rng.uniform(.75, 1.2); lay(-.152, .152, z - .024, z + .024, .022, t)
    lay(-.012, .012, -L_, L_, .0230, iron * .95)
    with p.stand():
        for s in (-1, 1):
            for i, (a, b) in enumerate(((.405, .86), (.87, 1.36))):
                cuts = [-L_] + [-L_ + 2 * L_ * (k + (.0 if i else .45)) / (5 if i else 4) + rng.uniform(-.08, .08) for k in range(1 if i else 0, 5 if i else 4)] + [L_]
                for u, v in zip(cuts, cuts[1:]):
                    e = rng.uniform(-.10, .035) if i else rng.uniform(-.0, .0); t = blend(rgb('#6e6153'), rgb('#483f36'), .5 + fuzz(u * 2, s * 3 + i, 2)) * rng.uniform(.80, 1.15); x0, x1 = sorted((s * a, s * (b + e))); g = .007
                    p.sweep([(x0 + g, u + g), (x1 - g, u + g), (x1 - g + (.03 * s if i and s > 0 else 0), v - g), (x0 + g + (.03 * s if i and s < 0 else 0), v - g)], [(-.014, .019 + rng.uniform(-.004, .004), 1.5)], t, cap=1); q = p.points[-4:]; c = sum(q, Vector()) / 4; e = p.add([(0, 0, 0)] * 8, [t * 1.5] * 4 + [t * .5] * 4, False); p.points[e:e + 8] = q + [Vector((u.x + (.014 if u.x > c.x else -.014), u.y + (.014 if u.y > c.y else -.014), 0)) for u in q]
                    for k in range(4): l_ = (k + 1) % 4; p.tie((e + 4 + k, e + 4 + l_, e + l_, e + k))
    return seam_z(p.done(.12, .8, dirt=.5), L_)


def seam_z(obj, at):
    """Both ends of the floor strip get the same colours where they meet."""
    mesh = obj.data; col = mesh.color_attributes['Col'].data; ends = {}
    for v in mesh.vertices:
        if abs(abs(v.co.y) - at) < 1e-4: ends.setdefault((round(v.co.x, 3), round(v.co.z, 3)), []).append(v.index)
    for both in ends.values():
        mean = np.mean([col[i].color[:3] for i in both], 0)
        for i in both: col[i].color = (*mean, 1)
    return obj


def debris():
    p = Kit('debris', 42)
    for x, z, turn, w in ((-.30, .12, 20, .22), (-.05, .30, -50, .13), (.22, .06, 75, .23), (.05, -.22, 8, .21), (-.42, -.28, 40, .11), (.44, .34, -15, .12), (.40, -.36, 62, .20)):
        with p.stand(x, 0, z, (0, turn, 0)): p.sweep(rect(w, .105), [(0, 0, .5), (0, .036, .9), (-.007, .046, 1.4)], clay(x, z, 2), cap=1.05)
    for k in range(13):
        x, z, r = rng.gauss(0, .24), rng.gauss(0, .24), rng.uniform(.014, .036); x, z = max(-.56, min(.56, x)), max(-.56, min(.56, z))
        p.globe(x, r * .5, z, r, blend(MORTAR, ASH, rng.random()) * .9, 4, 2, .8)
    p.mat = 'brass'
    with p.stand(-.12, .024, -.06, (90, 35, 0)): p.turn([(.010, .0), (.011, .07, 1.4), (.022, .10), (.024, .16, 1.2)], GLASS[0] * 1.2, 6)   # the neck of a bottle and its splinters
    for k in range(9): x, z, a, r = rng.uniform(-.3, .2), rng.uniform(-.25, .2), rng.uniform(0, 6), rng.uniform(.015, .04); p.face([(x + r * math.cos(a + q), .004 + .012 * (q > 3), z - r * math.sin(a + q)) for q in (0, 2.0, 4.1)], GLASS[k % 2] * 1.6, False)
    p.mat = 'walnut'; strands(p, .1, .004, .1, .35, .3, 16, up=.02)
    for x, z in ((.30, .22), (-.22, .42)):
        with p.stand(x, .011, z, (90, 50 * x * 9, 0)): p.turn([(.011, -.02), (.012, .02, 1.2), (0, .021, 1.4)], rgb('#a8855a'), 5)
    return p.done(.15, .5, dirt=.5)


# ---------------------------------------------------------------- lamps
def lamp_hang():
    p = Kit('lamp_hang', 45); y, r, h = 3.44, .235, .44; iron = FE * 1.0
    for k in range(6):  # chain
        with p.moved((0, 4.745 - k * .094, 0), (0, 90 * (k % 2), 0)): p.pipe([(-.004, .054, 0), (.022, .034, 0), (.022, -.034, 0), (0, -.054, 0), (-.022, -.034, 0), (-.022, .034, 0), (.004, .054, 0)], .0085, iron, 3)
    with p.stand(0, y, 0):
        p.turn([(0, -.05, 1.0), (.045, -.045, 1.2), (.06, -.01, .8), (r * .9, 0, .7), (r * 1.13, .010, 1.2), (r * 1.13, .040, 1.5), (r * .98, .046, .9), (0, .046, .6)], iron, 6)
        p.turn([(0, h + .10, .9), (r * 1.25, h - .012, .9)], RUST, 6); p.turn([(r * 1.25, h - .012, 1.0), (r * 1.28, h + .008, 1.6), (r * .52, h + .135, 1.0), (r * .42, h + .14, .6), (r * .42, h + .195, .9), (r * .55, h + .20, 1.5), (0, h + .26, 1.2)], iron, 6)
        for k in range(6): a = k / 6 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(r * 1.02 * c, r * 1.02 * s, .04), (r * 1.02 * c, r * 1.02 * s, h)], .011, iron * 1.2, 4)
        hoop = [(r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), h * .30) for a in (k / 6 * math.tau for k in range(6))]; p.pipe(hoop + hoop[:2], .007, iron, 3)
    ring_ = [(.032 * math.cos(a), y + h + .285 + .032 * math.sin(a), 0) for a in (k / 7 * math.tau for k in range(7))]; p.pipe(ring_ + ring_[:2], .008, iron, 3)
    for x, z, rc, hc, lit in ((-.055, .045, .044, .20, 1.5), (.075, .03, .036, .11, 1.3), (.0, -.075, .038, .155, 1.35)): candle(p, x, y + .046, z, rc, hc, lit, 7, 3)
    for a, l in ((.4, .10), (1.3, .055), (2.6, .13), (3.9, .07), (5.2, .09)):  # wax has run over the edge for years
        x, z = r * 1.10 * math.cos(a), r * 1.10 * math.sin(a); p.pipe([(x * .8, y + .050, z * .8), (x * 1.04, y + .040, z * 1.04), (x * 1.05, y - l * .5, z * 1.05), (x * 1.03, y - l, z * 1.03)], lambda t: .015 * (1.05 - t), WAX, 4)
    return p.done(.15, .42, [((0, y + .30, 0), WARM, 1.6, .55)], dirt=.4)


def lamp_wall():
    """Origin on the wall at the height of its flame."""
    p = Kit('lamp_wall', 46); iron = FE * 1.0; r, c = .088, .165
    p.sweep(notched(.13, .44, 0, -.005, .03), [(0, 0), (-.004, .012, 1.3), (-.012, .015, 1.6)], iron, cap=.9); p.stud(0, .165, .014, .014, iron * 1.6); p.stud(0, -.185, .014, .014, iron * 1.6)
    p.pipe([(0, -.17, .012), (0, -.19, .08), (0, -.165, .145), (0, -.12, c)], .012, iron * 1.1, 5); p.pipe([(0, -.10, .012), (0, -.14, .07), (0, -.185, .082)], .008, iron, 4)
    with p.stand(0, -.12, c):
        p.turn([(0, -.008, .8), (r * .8, 0, .8), (r * 1.25, .010, 1.3), (r * 1.25, .028, 1.5), (r, .032, .9), (0, .032, .7)], iron, 6)
        p.turn([(0, .30, .9), (r * 1.35, .255, .9)], RUST, 6); p.turn([(r * 1.35, .255, 1.0), (r * 1.38, .268, 1.6), (r * .45, .335, 1.0), (r * .45, .352, .8), (0, .366, 1.4)], iron, 6)
        for k in range(6): a = k / 6 * math.tau; q, s = math.cos(a), math.sin(a); p.pipe([(r * 1.05 * q, r * 1.05 * s, .03), (r * 1.05 * q, r * 1.05 * s, .26)], .0062, iron * 1.2, 3)
    candle(p, 0, -.09, c, .034, .085, 1.15, 7, 3)
    for x, l in ((-.05, .055), (.03, .09), (.07, .04)): p.pipe([(x * .8, -.090, c + .05), (x, -.10, c + .085), (x, -.115 - l * .5, c + .088), (x, -.115 - l, c + .086)], lambda t: .010 * (1.05 - t), WAX, 3)
    return p.done(.10, .45, [((0, .05, c), WARM, 1.5, .30)], dirt=.4)


# ---------------------------------------------------------------- doors
def frame(p, half=.52, sp=2.14, r=.32, jut=.155, n=9):
    """Blocks of stone round a doorway, a flat arch over it."""
    m = 5
    for s in (-1, 1):
        for k in range(m):
            a, b = sorted((s * half, s * (.745 if k % 2 == 0 else .690))); stone(p, a, b, k * sp / m + .004, (k + 1) * sp / m - .004, 0, jut + rng.uniform(-.008, .004), lime(s * 3 + k, k, 5), .014)
    ring(p, 0, sp, half, r, .225, 0, jut, n, lambda x, y: lime(x * 4, y, 6), .01, skip=(n // 2,))
    p.sweep([(-.075, sp + r - .03), (.075, sp + r - .03), (.105, sp + r + .275), (-.105, sp + r + .275)], [(0, 0), (0, jut + .010, 1.0), (-.012, jut + .022, 1.5)], LIME, cap=1.05)
    p.face([(x, .010, z) for x, z in ((-half, .19), (half, .19), (half, .02), (-half, .02))], wet(LIME * .8, .1)); quad(p, -half, half, 0, .010, .19, LIME * .3)
    return lambda x: sp + r * math.sqrt(max(0, 1 - (x / half) ** 2))


def leaf_(p, x0, x1, n, z, top, tone=OAK, back=True):
    """Upright oak boards between x0 and x1, their heads following `top`."""
    if back: p.face([(x0, .01, z - .012), (x1, .01, z - .012), (x1, top(x1 * .98) + .03, z - .012), (0 if x0 < 0 < x1 else (x0 + x1) / 2, top(0 if x0 < 0 < x1 else (x0 + x1) / 2) + .03, z - .012), (x0, top(x0 * .98) + .03, z - .012)], BLACK)
    w = (x1 - x0) / n
    for k in range(n):
        a, b = x0 + k * w + .004, x0 + (k + 1) * w - .004; t = tone * rng.uniform(.72, 1.18); e = z + rng.uniform(-.003, .003); m = (a + b) / 2
        ys = (.015 + rng.uniform(0, .02), LINE, 1.35); prev = ys[0]
        for y in (LINE, 1.35, None):
            q = [(a, prev, e), (b, prev, e), (b, y if y else top(b) + .02, e), (a, y if y else top(a) + .02, e)] if y else [(a, prev, e), (b, prev, e), (b, top(b) + .02, e), (m, top(m) + .02, e), (a, top(a) + .02, e)]
            p.face(q, [(blend(t, SLIME, .45) * .7 if v < .3 else t * (1.0 if v < 1 else 1.12)) for _, v, _ in q]); prev = y
        for _ in range(2): x, y, l = rng.uniform(a + .02, b - .02), rng.uniform(.3, 1.7), rng.uniform(.2, .5); p.face([(x, y, e + .001), (x + .004, y + l * .3, e + .001), (x + .001, y + l, e + .001), (x - .003, y + l * .6, e + .001)], t * .35, False)


def pull(p, x, y, z, s=1.0):
    p.sweep(notched(.09 * s, .15 * s, x, y, .02 * s), [(0, z), (-.005, z + .010, 1.5)], FE, cap=1); p.stud(x, y + .035 * s, z + .010, .022 * s, FE * 1.6, 1)
    p.pipe([(x + .048 * s * math.sin(a), y - .020 * s + .052 * s * math.cos(a), z + .028 - .010 * math.cos(a)) for a in (k / 9 * math.tau for k in range(11))], .008 * s, FE * 1.4, 4)


def door_a():
    """Oak, older than the hotel above. Through the little grating it is only dark."""
    p = Kit('door_a', 11); top = frame(p); Z = .070; leaf_(p, -.52, .52, 5, Z, top)
    for y in (.44, 1.86): strap(p, -.515, y, Z + .002, .86)
    pull(p, .40, 1.06, Z)
    x, y = .0, 1.50
    p.sweep(rect(.26, .22, x, y), [(.030, Z), (.026, Z + .020, 1.4), (0, Z + .022, 1.1), (0, Z + .004, .4)], FE * 1.05, cap=False); quad(p, x - .13, x + .13, y - .11, y + .11, Z + .0045, BLACK * .2, False)
    for k in range(4): p.pipe([(x - .078 + k * .052, y - .12, Z + .016), (x - .078 + k * .052, y + .12, Z + .016)], .0075, FE * 1.3, 4)
    p.sweep(rect(.11, .15, .40, .86), [(0, Z), (-.006, Z + .016, 1.5)], blend(FE, RUST, .3), cap=1); p.face([(.393, .825, Z + .017), (.407, .825, Z + .017), (.405, .87, Z + .017), (.412, .885, Z + .017), (.400, .897, Z + .017), (.388, .885, Z + .017), (.395, .87, Z + .017)], BLACK, False)
    for k in range(5): p.stud(-.415 + k * .2075, 1.15, Z, .015, FE * 1.5, .9); p.stud(-.415 + k * .2075, .15, Z, .015, FE * 1.5, .9)
    return p.done(.28, .30, dirt=.7)


def door_b():
    """Two leaves, a beam across them and a chain. It is shut from this side, and that is meant."""
    p = Kit('door_b', 12); top = frame(p); Z = .066
    for s in (-1, 1): a, b = sorted((s * .006, s * .52)); leaf_(p, a, b, 3, Z, top, OAK * .85); strap(p, s * .515, .38, Z + .002, .40, -s, .034); strap(p, s * .515, 1.88, Z + .002, .40, -s, .034)
    with p.moved((0, 1.17, Z + .055), (0, 0, -1.5)): stone(p, -.60, .60, -.075, .075, -.05, .040, OAK * 1.35, .010)
    for s in (-1, 1): p.block(.055, .23, .020, s * .30, 1.15, Z + .105, FE * 1.1, 'B'); p.block(.055, .028, .10, s * .30, 1.05, Z + .055, FE * .9, 'B'); p.stud(s * .30, 1.235, Z + .115, .014, FE * 1.8)
    path = curve([(-.18, 1.30, Z + .10), (-.10, 1.02, Z + .115), (.04, .90, Z + .10), (.13, 1.03, Z + .115), (.16, 1.30, Z + .10)], 2)
    for k, (a, b) in enumerate(zip(path, path[1:])):
        a, b = Vector(a), Vector(b); d = (b - a) * .60; s = d.cross(Vector((0, 0, 1))).normalized() * .017 if k % 2 else Vector((0, 0, .012)); m = (a + b) / 2; p.pipe([m - d * .98 - s * .1, m - d * .6 + s, m + d * .6 + s, m + d, m + d * .6 - s, m - d * .6 - s, m - d * 1.02], .0065, FE * 1.4, 3)
    with p.moved((.035, .83, Z + .10), (0, 0, 6)): p.mat = 'brass'; p.sweep(rect(.10, .11), [(0, -.02), (0, .014), (-.008, .022, 1.5)], GOLD * .75, cap=1); p.mat = 'walnut'; p.pipe([(-.030, .05, 0), (-.026, .10, 0), (.026, .10, 0), (.030, .05, 0)], .010, FE * 1.6, 4); keyhole(p, 0, 0, .012, .20, FE, BLACK)
    with p.moved((-.24, 1.60, Z + .004), (0, 0, -11)): p.mat = 'brass'; p.sweep(notched(.20, .12, 0, 0, .02), [(0, 0), (-.003, .007, 1.4)], GOLD * .8, cap=.9); p.mat = 'walnut'   # the number plate of a room, rubbed blank
    return p.done(.28, .30, dirt=.7)


def door_open():
    """Ajar. The shoe in the gap was put there by somebody who wanted to come back."""
    p = Kit('door_open', 13); top = frame(p); hinge = -.515
    p.face([(-.52, .012, .014), (.52, .012, .014), (.52, 2.16, .014), (.30, 2.44, .014), (0, 2.49, .014), (-.30, 2.44, .014), (-.52, 2.16, .014)], BLACK * .12, False)
    for k, (w, y) in enumerate(((.30, .10), (.26, .17), (.22, .23))): p.face([(.52 - w, y - .05, .015 + k * .001), (.52, y - .05, .015 + k * .001), (.52, y, .015 + k * .001), (.52 - w, y, .015 + k * .001)], LIME * (.10 - .03 * k), False)   # steps, going down
    with p.moved((hinge, 0, .058), (0, -6.8, 0)):
        with p.moved((-hinge, 0, 0)):
            low = lambda x: top(x) - .035; leaf_(p, -.515, .245, 4, .004, low, OAK * .95)
            p.face([(.245, .015, .004), (.245, .015, -.05), (.245, low(.245) + .02, -.05), (.245, low(.245) + .02, .004)], OAK * .55)
            for y in (.44, 1.86): strap(p, -.510, y, .006, .66)
            pull(p, .15, 1.06, .004, .9)
    shoe(p, .335, .012, .100, -62, rgb('#33251e'), .78)
    return p.done(.28, .28, dirt=.7)


def opening():
    """A walled-up side passage behind bars. It goes on for a long way, and something stands at the end of it."""
    p = Kit('opening', 14); half, sill, sp, r = .50, .92, 2.02, .50; Z = .012
    way = lambda w, y0, h, cx=0: [(cx - w, y0), (cx + w, y0)] + [(cx + w * math.cos(a), y0 + h - w + w * math.sin(a)) for a in (k / 8 * PI for k in range(9))]
    for k, (w, y0, h, t) in enumerate(((.52, .92, 1.62, .13), (.37, 1.06, 1.22, .035), (.265, 1.165, .93, .075), (.185, 1.245, .70, .016), (.130, 1.300, .54, .040), (.092, 1.338, .42, .010))):
        p.face([(x, y, Z + .0012 * k) for x, y in way(w, y0, h)], [BRICK * t * (1.5 if y < y0 + .01 else .8) for x, y in way(w, y0, h)], False)
    p.at = p.at @ Matrix.Translation((.004, 1.345, 0)) @ Matrix.Diagonal((1.45, 1.35, 1, 1)) @ Matrix.Translation((-.004, -1.345, 0)); z = Z + .0085; pale = rgb('#a9a595')   # small, white, and facing this way
    p.face([(x, y, z) for x, y in ((-.026, 1.345), (.034, 1.345), (.027, 1.46), (.020, 1.545), (-.012, 1.545), (-.020, 1.46))], [pale * f for f in (.14, .14, .42, .70, .70, .42)], False); p.face([(.004 + .0165 * math.cos(a), 1.572 + .022 * math.sin(a), z + .001) for a in (k / 7 * math.tau for k in range(7))], pale * .85, False); p.at = Matrix.Rotation(PI / 2, 4, 'X')
    m = 4
    for s in (-1, 1):
        for k in range(m): a, b = sorted((s * half, s * (.735 if k % 2 else .665))); stone(p, a, b, sill + k * (sp - sill) / m + .004, sill + (k + 1) * (sp - sill) / m - .004, 0, .150, lime(s * 2 + k, k, 9), .014)
    ring(p, 0, sp, half, r, .20, 0, .150, 11, lambda x, y: clay(x, y) * 1.1, .010, skip=(5,)); p.sweep([(-.06, sp + r - .025), (.06, sp + r - .025), (.09, sp + r + .25), (-.09, sp + r + .25)], [(0, 0), (0, .162), (-.012, .175, 1.5)], LIME, cap=1.05)
    p.run([(.10, sill - .13, .5), (.165, sill - .11, .8), (.190, sill - .055, 1.0), (.190, sill - .010, 1.3), (.170, sill, 1.6), (.012, sill + .004, 1.1)], -.78, .78, LIME * 1.02, 'LR')
    for s in (-1, 1): p.sweep([(s * .60 - .06, sill - .27), (s * .60 + .06, sill - .27), (s * .60 + .08, sill - .125), (s * .60 - .08, sill - .125)], [(0, 0), (0, .10), (-.012, .115, 1.4)], LIME * .85, cap=1)
    for k in range(6): x = -.42 + k * .168; p.pipe([(x, sill, .095), (x, sp + math.sqrt(max(0, r * r - x * x)) + .02, .095)], .0145, blend(FE, RUST, .2 + .1 * k), 4)
    for y in (1.22, 1.95): p.block(1.02, .045, .016, 0, y, .095, blend(FE, RUST, .4) * 1.2, 'BLR')
    candle(p, .26, sill + .002, .150, .025, .075); candle(p, .33, sill + .002, .140, .020, .035, drips=1)
    web(p, (-.49, 2.02, .10), (-.49, 1.62, .10), (-.12, 2.18, .10), 3)
    return p.done(.22, .30, dirt=.7)


# ---------------------------------------------------------------- the two big ones
def glass_(p, x, y, z, s=1.0, wine=False):
    p.mat = 'brass'; spindle(p, x, y, z, [(.032 * s, 0, 1.4), (.007 * s, .008 * s, 1.0), (.006 * s, .065 * s, 1.2), (.030 * s, .085 * s, .8), (.036 * s, .115 * s, 1.0), (.030 * s, .150 * s, 1.9)], blend(SILVER, GLASS[4], .3) * .9 if not wine else blend(WINE, SILVER, .10), 6)
    p.face([(x + .029 * s * math.cos(a), y + .142 * s, z - .029 * s * math.sin(a)) for a in (k / 6 * math.tau for k in range(6))], WINE * (.9 if wine else .12), False); p.mat = 'walnut'


def place_(p, a, r, y, extra=False):
    """A plate, a glass, a knife and a napkin in front of somebody who sits at the angle a."""
    with p.moved((0, 0, 0), (0, math.degrees(a), 0)):
        spindle(p, 0, y, r, [(.070, 0, .8), (.122, .016, 1.5), (.078, .008, .8), (0, .007, 1.1)], CREAM * 1.15, 10); glass_(p, .13, y, r - .10, 1.0, extra)
        p.mat = 'brass'; p.face([(.150, y + .003, r + .09), (.164, y + .003, r + .09), (.166, y + .003, r - .02), (.152, y + .003, r - .05)], SILVER * 1.1, False); p.mat = 'walnut'
        if extra:  # everything is ready: the napkin stands folded like a mitre
            for s in (-1, 1): p.face([(0, y + .012, r + .035), (s * .055, y + .012, r - .005), (s * .020, y + .125, r - .010), (0, y + .100, r + .012)][::s], LINEN_ * 1.5); p.face([(0, y + .012, r - .04), (s * .055, y + .012, r - .005), (s * .020, y + .125, r - .010), (0, y + .10, r - .025)][::-s], LINEN_ * 1.1)
        else: p.grid([[(-.215, y + .004, r + .075), (-.150, y + .013, r + .08), (-.145, y + .004, r + .05)], [(-.21, y + .004, r - .06), (-.155, y + .012, r - .055), (-.140, y + .004, r - .06)]], lambda i, j: LINEN_ * (1.0, 1.4, .8)[j])


def centre():
    """A tasting table: the head of a great cask on a barrel. Three stools, four places."""
    p = Kit('centre', 47); T = .74; r = .88
    with p.stand():
        cask(p, .40, .70, OAK * .95, 12, (.12, .70), 5, False)
        p.turn([(r - .05, T - .085, .5), (r, T - .080, .8)], OLD, 24)
        drum(p, [(r, T - .080, FE * .8), (r + .014, T - .076, FE * 1.0), (r + .014, T - .012, FE * 1.4), (r, T - .008, FE * 1.8), (r - .004, T, OAK * 1.6), (r - .030, T + .002, OAK * 1.4)], 24, .0); planks(p, r - .028, T + .001, OAK * 1.25, 9)
        p.face([(x, y, T - .084) for x, y, _ in disc(r - .05, 12)[::-1]], OLD * .4, False)
        for x, y, s in ((.30, .22, .10),): p.sweep([(a, b) for a, b, _ in disc(s, 10, x, y)], [(0, T + .0025), (-.012, T + .0028)], WINE * .30, cap=False)   # rings of old glasses
    for x, z, h in ((0, 1.22, .46), (.60, -1.06, .45), (-.60, -1.06, .47)):  # stools: kegs with a board on them
        with p.stand(x, 0, z, (0, 40 * x, 0)): cask(p, .205, h - .035, OAK * rng.uniform(.75, 1.0), 8, (.14, .80), 4, False, .040); p.turn([(.20, h - .036, .6), (.225, h - .034, .9), (.225, h - .006, 1.4), (0, h, 1.25)], OAK * 1.1, 10)
    for a in (0, math.atan2(.60, -1.06), math.atan2(-.60, -1.06)): place_(p, a, .62, T + .002)
    place_(p, math.radians(86), .62, T + .002, True)
    for x, z, h, k in ((-.10, .10, .245, 0), (-.24, .02, .235, 2), (-.17, -.14, .245, 4)): bottle(p, x, T + .002, z, h, blend(GLASS[k], DUST, .15) * 1.2, sides=7)
    with p.stand(-.42, T + .036, .22, (90, 118, 0)): p.mat = 'brass'; p.turn([(.030, -.12, .7), (.032, .02, 1.2), (.011, .06, 1.4), (.011, .11), (0, .112, 1.6)], GLASS[1] * 1.2, 7); p.mat = 'walnut'   # one has been knocked over
    p.face([(-.30, T + .004, .30), (-.20, T + .004, .42), (-.27, T + .004, .53), (-.40, T + .004, .50), (-.46, T + .004, .40), (-.38, T + .004, .33)][::1], WINE * .35, False)
    candle(p, .13, T + .002, -.02, .040, .095, .80, 7, 3); candle(p, .06, T + .002, .05, .028, .050, sides=6)
    p.pipe([(.13, T + .010, .02), (.20, T + .008, .07), (.27, T + .004, .08)], lambda t: .024 * (1.1 - .8 * t), WAX, 4)
    with p.moved((.47, T + .006, .10), (-90, 0, 30)): p.mat = 'brass'; p.face([(a * .8, b * .8, 0) for a, b in service.wash.kit.KEY], GOLD, False); p.mat = 'walnut'
    return p.done(.35, .28, [((.13, .92, -.02), WARM, .9, .8)], dirt=.5)


def hearth():
    """The great tun, built into the wall before the hotel stood on it. A bell for the room service hangs outside; its cord goes in at the bung."""
    p = Kit('hearth', 48); cy, R, Rg = 1.70, 1.17, 1.235; iron = blend(FE, RUST, .3)
    spans = around([(0, Rg, 0, cy, Rg)], 1.5)
    bricks(p, lambda y: spans(max(y, cy)), cy, 4.30, .130, .44, .165, s=21.0); quad(p, -1.5, 1.5, 4.30, 4.8, .10, MORTAR * .35)
    for s in (-1, 1):
        for k, (a, b) in enumerate(zip((0, .30, LINE, .95, 1.32), (.30, LINE, .95, 1.32, 1.70))): x0, x1 = sorted((s * (Rg if k % 2 else 1.15), s * 1.5)); stone(p, x0, x1, a + .005, b - .005, 0, .30, lime(s + k, a, 3), .018)
        p.face([(s * 1.5, cy, 0), (s * 1.5, cy, .13), (s * 1.5, 4.3, .13), (s * 1.5, 4.3, 0)][::s], BRICK * .5)
    ring(p, 0, cy, Rg, Rg, .265, 0, .30, 13, lambda x, y: lime(x * 3, y * 2, 4), 0.0)
    quad(p, -1.3, 1.3, 0, cy, .02, BLACK * .4, False); p.face([(x, y, .021) for x, y in arch(2.6, 1.32, 0, cy, 10, 1.3)], BLACK * .4, False)
    with p.moved((0, cy, 0)):  # the tun itself
        wood = OAK * .92
        rows = [(1.225, .02, wood * .6)]
        for z in (.32, .62): q = lambda z: 1.225 - .055 * (z / .74) ** 2; rows += [(q(z), z, wood * .7), (q(z) + .014, z, iron * .8), (q(z) + .012, z + .062, iron * 1.4), (q(z), z + .062, wood * .7)]
        drum(p, rows + [(1.168, .74, wood * 1.6), (1.105, .74, wood * 1.35), (1.090, .675, wood * .35)], 24, .14); planks(p, 1.095, .676, wood * .95, 9)
        p.sweep(rect(2.08, .20, 0, .02), [(0, .676), (0, .728, 1.0), (-.016, .742, 1.6)], wood * 1.15, cap=1.15)   # the bar across its head
        for x in (-.90, -.45, .45, .90): p.stud(x, .02, .742, .032, iron * 1.4, .6)
        p.mat = 'brass'; 
        with p.moved((0, .52, 0)): p.turn([(.215, .676), (.211, .702, 1.3), (.188, .706, 1.6), (.180, .694, .6), (0, .694, .45)], GOLD * .75, 14)
        p.mat = 'brass'; monogram(p, 0, .52, .706, .24, GOLD * 1.2); p.mat = 'walnut'
        for s in (-1, 1): p.pipe(spiral(s * .40, .52, .085, s, 1, 1.10, 7, .684, [(.16, -.03), (.34, -.17), (.46, -.34)]), fat(.026, .3), wood * 1.6, 4)
        # the small door through which it is cleaned: closed from outside, three times
        y = -.47; p.sweep(notched(.52, .50, 0, y, .10), [(0, .676), (-.030, .704, 1.5)], wood * 1.2, cap=.4); p.sweep(notched(.42, .40, 0, y, .08), [(0, .700), (-.012, .716, 1.5)], wood * 1.25, cap=1.05)
        for q in (-.12, 0, .12): p.block(.60, .046, .022, 0, y + q, .726, iron * rng.uniform(.9, 1.2), 'B'); p.stud(-.27, y + q, .737, .018, iron * 1.7, .8); p.stud(.27, y + q, .737, .018, iron * 1.7, .8)
    p.mat = 'brass'  # tap
    p.pipe([(0, .82, .69), (0, .82, .775)], .030, GOLD, 7); sleeve(p, (0, .82, .748), (0, 0, 0), .030, .030, GOLD * 1.2, 8, 1.5)
    p.pipe([(0, .83, .770), (0, .79, .785), (0, .73, .782)], lambda t: .024 - .005 * t, GOLD * 1.1, 6); p.pipe([(0, .83, .760), (0, .905, .760)], .012, GOLD, 5); p.pipe([(-.060, .905, .760), (.060, .905, .760)], .014, GOLD * 1.3, 5)
    x, y = .62, 2.36   # the bell and its cord
    p.pipe([(x, y + .05, .680), (x, y + .06, .735), (x, y - .01, .742)], .008, GOLD, 4)
    with p.moved((x, y - .115, .742), UP): p.turn([(.066, 0, 1.7), (.047, .026, .95), (.040, .062, 1.1), (.024, .086, 1.4), (0, .094, 1.3)], GOLD * 1.1, 9); p.turn([(0, .06, .2), (.064, 0, .35)], GOLD, 9)
    p.mat = 'walnut'; p.pipe([(x, y + .055, .735), (x - .12, y - .01, .72), (x - .24, y + .03, .70), (x - .285, y + .015, .676)], .006, WINE * 1.6, 4)
    p.face(disc(.034, 8, x - .29, y + .01, .678), wood * .06, False)
    for s in (-1, 1):  # cradle
        q = [(s * .42, 0), (s * 1.02, 0), (s * 1.02, .92), (s * .80, .80), (s * .42, .585)]; q = q if s > 0 else q[::-1]; p.sweep(q, [(0, .10), (0, .60, .8), (-.014, .615, 1.5)], OLD * 1.2, cap=1.1)
    p.block(2.2, .16, .10, 0, .08, .66, OLD * 1.3, 'BD')
    with p.stand(0, 0, .735): p.mat = 'brass'; p.turn([(.040, .16, .4), (.058, .16, .8), (.064, .27, 1.3), (.056, .27, 1.5), (.048, .20, .4), (0, .20, .2)], ZINC_ * .9, 9); p.mat = 'walnut'   # a cup under the tap
    y = 3.22   # the shelf over it
    for k in range(3): a, b = -1.5 + k + .004, -.5 + k - .004; p.run([(.13, y - .10, .5), (.24, y - .08, .7), (.33, y - .02, 1.0), (.34, y + .035, 1.2), (.32, y + .055, 1.7), (.12, y + .06, 1.3)], a, b, lime(a, y), 'LR')
    y += .058
    for x, h, k in ((-1.12, .33, 0), (-1.00, .30, 2), (.98, .31, 4)): bottle(p, x, y, .24, h, glassy(k))
    candle(p, .30, y, .25, .040, .17, 1.3, 7, 3); candle(p, .40, y, .27, .032, .09, sides=6); candle(p, -.44, y, .25, .036, .12, 1.15, 7, 3)
    for x, l in ((.33, .20), (.27, .11), (-.42, .15)): p.pipe([(x, y, .30), (x, y - .01, .345), (x, y - .07, .350), (x + .004, y - .07 - l, .345 - l * .5)], lambda t: .016 * (1.05 - .8 * t), WAX, 4)
    web(p, (1.46, 3.18, .14), (.98, 3.14, .15), (1.46, 2.72, .14), 3)
    return p.done(.40, .28, [((.30, y + .28, .28), WARM, .9, .7), ((-.44, y + .24, .28), WARM, .8, .6)], dirt=.6)
ZINC_ = rgb('#858a86')


# ---------------------------------------------------------------- things along the walls
def barrel_stack():
    p = Kit('barrel_stack', 31); r, long = .40, .78
    for z in (.20, .66):  # cradle
        for y0, y1, w in ((.0, .10, 2.14),): p.block(w, y1 - y0, .11, 0, (y0 + y1) / 2, z, OLD * 1.3, 'D')
        for x in (-.90, 0, .90): h = .16; p.sweep([(x - .16, .10), (x + .16, .10), (x + .03, .10 + h), (x - .03, .10 + h)], [(0, z - .05), (0, z + .05, .9)], OAK * .9, cap=1.1)
    for x, y, t, turn in ((-.45, .52, 1.0, 10), (.45, .52, .82, 40), (.02, 1.205, 1.1, -14)):
        with p.moved((x, y, .06), (0, 0, turn)): cask(p, r, long, OAK * t, 12, (.28, .72, .90))
        q = .06 + long - .034
        if y > 1: keyhole(p, x, y + .05, q, .85, OLD * 1.6, BLACK)
    q = .06 + .78 - .034; p.mat = 'brass'
    p.pipe([(-.45, .33, q), (-.45, .33, q + .075)], .017, GOLD, 6); p.pipe([(-.45, .335, q + .065), (-.45, .29, q + .072)], .013, GOLD, 5); p.pipe([(-.485, .378, q + .055), (-.415, .378, q + .055)], .009, GOLD * 1.2, 4); p.pipe([(-.45, .335, q + .055), (-.45, .378, q + .055)], .008, GOLD, 4); p.mat = 'walnut'
    # tallies in chalk: fives, and then somebody stopped
    for k in range(9): x = .24 + (k % 5) * .045 + .28 * (k // 5); p.face([(x, .55, q + .001), (x + .008, .55, q + .001), (x + .013, .66, q + .001), (x + .005, .66, q + .001)] if k != 4 else [(.215, .575, q + .0015), (.222, .565, q + .0015), (.435, .635, q + .0015), (.428, .645, q + .0015)], SALT, False)
    p.sweep([(a, b) for a, b, _ in disc(.034, 8, .45, .82)], [(0, q), (-.008, q + .028, 1.5)], rgb('#8a6a42'), cap=1.1)  # bung
    # a small keg on its end
    with p.stand(1.06, 0, .46): cask(p, .172, .46, OAK * .75, 10, (.14, .86), 4, True, .040)
    return p.done(.30, .26, dirt=.7)


def wine_rack():
    """One bottle in it is white, and not dusty."""
    p = Kit('wine_rack', 32); W_, D, H_ = 2.30, .44, 2.26
    cells(p, -W_ / 2, W_ / 2, .14, 2.20, 3, 3, D, .073, .74, .20, odd=(1, 1, 5))
    for s in (-1, 1): x = s * (W_ / 2 + .025); p.face([(x, 0, D + .01), (x, 0, .01), (x, H_, .01), (x, H_, D + .01)][::s], OAK * .8); p.block(.07, H_, .035, s * (W_ / 2 + .005), H_ / 2, D + .012, OAK * 1.05, 'BTD')
    p.run([(D, 0), (D + .015, .005, .6), (D + .015, .11, .9), (D - .01, .125, 1.4)], -W_ / 2, W_ / 2, OLD * 1.2)
    p.wrap([(-.01, H_ - .03, .5), (.022, H_ - .02, .8), (.028, H_ + .015, 1.3), (.010, H_ + .035, 1.7)], W_ + .04, D + .01, OAK * 1.1, top=1.1)
    y = H_ + .034
    for k in range(3): p.sweep(rect(.13, .055, -W_ / 3 + k * W_ / 3, H_ - .005), [(0, D + .036), (-.003, D + .042, 1.4)], CREAM * .9, cap=1)   # labels, all empty
    web(p, (-1.10, 2.16, D + .012), (-.78, 2.17, D + .012), (-1.10, 1.86, D + .012), 2)
    return p.done(.28, .28, dirt=.7)


def coal_heap():
    p = Kit('coal_heap', 33); n, m = 11, 5
    def high(x, z): return max(.0, .80 * (1 - (abs(x + .05) / 1.18) ** 1.7) * (1 - (z / .88) ** 1.6) + .07 * fuzz(x * 4, z * 4, 5))
    spot = lambda i, j: Vector((-1.16 + 2.32 * i / n + (.06 * fuzz(i * 3.3, j * 2.1, 1) if 0 < i < n else 0), high(-1.16 + 2.32 * i / n, .84 * (1 - j / m)) + (.05 * fuzz(i * 2.7, j * 3.9, 7) if j else 0) if j and 0 < i < n else 0, .84 * (1 - j / m)))
    for i in range(n):
        for j in range(m):
            q = [spot(i, j), spot(i + 1, j), spot(i + 1, j + 1), spot(i, j + 1)]
            for f in ((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3)): p.face([q[k] for k in f], COAL * rng.uniform(.35, 1.5))
    p.mat = 'brass'
    for k in range(46):
        x, z = rng.uniform(-1.12, 1.10), .80 * rng.random() ** .8; y = high(x, z); r = rng.uniform(.045, .110) * (1.1 - .4 * (z > .6))
        if z + r > .845: z = .845 - r
        q = Matrix.Rotation(rng.uniform(0, 6), 3, 'Y') @ Matrix.Rotation(rng.uniform(0, 6), 3, 'X'); c = Vector((x, max(r * .55, y + r * .15), max(r, z)))
        v = [c + q @ Vector(d) * r * rng.uniform(.75, 1.15) for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]; t = COAL * rng.uniform(.8, 2.2) * np.array([.95, 1, 1.12])
        for f in [(a, b, 4) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))] + [(b, a, 5) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]:
            q = [v[i] for i in f]; o = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
            if o.y > -.25 and o.z > -.35: p.face(q, t * (1 + .9 * o.y) * rng.uniform(.7, 1.4))
    # the shovel stands in it as it was left
    p.mat = 'walnut'; a, b = Vector((.42, .50, .46)), Vector((.60, 1.52, .10)); p.pipe([a, a.lerp(b, .5), b], .017, OAK * 1.3, 6); p.pipe([b + Vector((-.065, .0, 0)), b + Vector((.065, .022, 0))], .016, OAK * 1.5, 5)
    p.mat = 'brass'
    with p.moved((.42, .50, .46), (-19, 0, -10)): p.grid([[(-.11, -.27, .055), (0, -.32, .035), (.11, -.27, .055)], [(-.125, -.12, .055), (0, -.12, .018), (.125, -.12, .055)], [(-.10, .02, .045), (0, .03, .012), (.10, .02, .045)], [(-.015, .07, .012), (0, .09, .016), (.015, .07, .012)]], lambda i, j: FE * (.9 + .35 * i) * (1.2 if j != 1 else .9), back=True)
    p.mat = 'walnut'
    for x0, x1, h in ((-1.20, -1.155, .52),):  # boards hold it at one side
        for k in range(3): p.block(.036, .15, .80, -1.19, .085 + k * .165, .43, OLD * rng.uniform(1.1, 1.6), '')
        for z in (.10, .76): p.block(.050, .60, .055, -1.225, .30, z, OAK * .8, 'D')
    p.mat = 'brass'  # a bell for calling the maid, half buried
    with p.moved((-.42, high(-.42, .60) + .075, .66), (-60, 20, 0)): p.turn([(.055, 0, 1.6), (.040, .024, .95), (.033, .055, 1.1), (.018, .075, 1.4), (.020, .10, 1.5), (0, .108, 1.5)], GOLD, 8); p.turn([(0, .05, .2), (.053, 0, .35)], GOLD, 8)
    p.mat = 'walnut'
    return p.done(.18, .34, dirt=.4)


def crate_stack():
    p = Kit('crate_stack', 34); pine = rgb('#86643f')
    crate(p, -.50, 0, .40, .86, .46, .62, 3, pine * .85); crate(p, .46, 0, .38, .80, .52, .60, -6, pine * .70, False); crate(p, -.44, .485, .37, .72, .38, .52, -7, pine * .95, False, True)
    for cx, cz, y, w in ((.46, .38, .385, .60), (-.44, .37, .755, .52)):
        for k in range(6):
            x, z = cx + (k % 3 - 1) * w * .36, cz - .11 + .22 * (k // 3) + .01 * (k % 2)
            if (k, y > .5) in ((4, False), (2, True)): continue
            bottle(p, x, y - .02, z, .30 + .02 * (k % 2), glassy(), (rng.uniform(-8, 8), 0, rng.uniform(-8, 8)))
        strands(p, cx, y, cz, w * .46, .20, 14)
    strands(p, .05, .004, .74, .5, .08, 6, up=.03)
    with p.moved((.02, .27, .80), (-14, 4, 0)):  # a lid leans in front, stencilled with the keyhole of the hotel
        for k in range(3): stone(p, -.27, .27, -.26 + k * .175, -.09 + k * .175, -.012, .010, pine * rng.uniform(.9, 1.2), .004)
        for s in (-1, 1): stone(p, s * .19 - .03, s * .19 + .03, -.25, .255, .008, .026, pine * .8, .004)
    return p.done(.26, .26, dirt=.7)


def jar(p, x, y, z, r, h, tone, sides=6, cloth=None):
    p.mat = 'brass'; spindle(p, x, y, z, [(r, 0, .6), (r, h * .70, 1.25), (r * .78, h * .82, 1.7)], tone, sides); p.mat = 'walnut'
    c = LINEN_ * .8 if cloth is None else cloth; spindle(p, x, y, z, [(r * 1.0, h * .80, .7), (r * .84, h * .97, 1.1), (0, h, 1.4)], c, sides)


def shelf_jars():
    """Plums, gherkins, peaches, eggs. One of the eggs looks back."""
    p = Kit('shelf_jars', 35); W_, D = 2.0, .34; levels = (.10, .66, 1.20, 1.72)
    for s in (-1, 1): p.block(.055, 1.98, D, s * (W_ / 2), .99, D / 2 + .01, OAK * .8, 'BD')
    quad(p, -W_ / 2, W_ / 2, .1, 1.95, .012, OLD * .45)
    for k, y in enumerate(levels): p.block(W_ - .05, .036, D - .01, 0, y - .018, D / 2 + .005, OAK * rng.uniform(.95, 1.25), 'BLR')
    p.wrap([(-.01, 1.95, .6), (.022, 1.965, 1.0), (.026, 1.99, 1.4), (.0, 2.01, 1.6)], W_ + .055, D + .01, OAK * 1.1, top=1.1)
    fruit = [rgb('#5a1f33'), rgb('#b5702a'), rgb('#6d7a34'), rgb('#8e2a1e'), rgb('#c2913a'), rgb('#3d2a38')]
    for row, y in enumerate(levels[1:]):
        x = -.84; k = 0
        while x < .88:
            r = rng.uniform(.066, .090); h = r * rng.uniform(2.4, 2.9)
            if (row, k) in ((0, 3), (2, 6)): x += .16; k += 1; continue
            if row == 1 and -.05 < x < .22:  # the wrong one
                e = (.10, y, .215); jar(p, *e, .115, .34, blend(rgb('#8fa06a'), BLACK, .30), 9, WINE)
                p.pipe([(e[0] + .098 * math.cos(a), y + .285, e[2] + .098 * math.sin(a)) for a in (q / 8 * math.tau for q in range(10))], .006, STRAW, 3)
                for q, (a, b) in enumerate(((-50, .085), (-10, .055), (-10, .135), (30, .065), (30, .150))):  # the glass has nine sides; an egg lies behind each
                    with p.moved((e[0] + .1085 * math.sin(math.radians(a)), y + b, e[2] + .1085 * math.cos(math.radians(a))), (0, a, (20, -8, 14, 0, -12)[q])):
                        p.mat = 'brass'; c = CREAM * 1.6; m = p.add([(-.004, .008, .009)], [c * 1.25], False); o = p.add([(x_, y_, .001) for x_, y_ in oval(.058, .072, 9)], [c * (.55 + .30 * (y_ > 0)) for x_, y_ in oval(.058, .072, 9)], False)
                        for i in range(9): p.tie((m, o + i, o + (i + 1) % 9))
                        if q == 4: p.face(disc(.0165, 9, .002, .002, .0100), rgb('#5d7a86') * 1.3, False); p.face(disc(.0080, 7, .002, .002, .0104), BLACK * .2, False); p.stud(.007, .008, .0106, .0030, PAGE * 1.4, .3)
                        p.mat = 'walnut'
                x += .30; k += 1; continue
            t = fruit[(k + row * 2) % 6] * rng.uniform(.8, 1.2); jar(p, x + r, y, .20 + rng.uniform(-.05, .04), r, h, t); x += 2 * r + rng.uniform(.025, .06); k += 1
    for x, w, h in ((-.62, .175, .27), (.0, .165, .33)):  # baskets below, and a crock with a lid
        with p.stand(x, .10, .185):
            c = rgb('#7d5f38'); drum(p, [(w * (.72 + .28 * k / 4) + .008 * (k % 2), h * k / 4, c * (.45 if k % 2 else 1.1)) for k in range(5)] + [(w * 1.02, h + .012, c * 1.5), (w * .88, h + .010, c * 1.3), (w * .80, h * .6, c * .3)], 10, .30); p.face([(a, b, h * .62) for a, b, _ in disc(w * .84, 10)], LINEN_ * .35, False)
    spindle(p, .62, .10, .20, [(.12, 0, .6), (.15, .08, .9), (.15, .24, 1.1), (.12, .30, 1.4), (.135, .315, 1.5), (.03, .36, 1.2), (0, .385, 1.5)], rgb('#8b7355'), 10)
    return p.done(.26, .30, dirt=.5)


def bottle_bin():
    """Two brick bins with a slab on them, full to the arch. The dust on them has been wiped off in one place, with a sleeve."""
    p = Kit('bottle_bin', 36); D, X, H_ = .56, 1.18, 1.10; ops = [(s * .56, .44, .14, .62, .30) for s in (-1, 1)]; spans = around(ops, X, .05)
    bricks(p, spans, 0, H_, D - .02, .30, .122, s=31.0)
    for s in (-1, 1):
        with p.moved((s * X, 0, 0), (0, 90 * s, 0)): bricks(p, lambda y: [(-D + .03, -.01)] if s > 0 else [(.01, D - .03)], 0, H_, -.004, .30, .122, s=33.0)
        cx, half, sill, sp, r = ops[0 if s < 0 else 1]
        ring(p, cx, sp, half, r, .105, D - .02, D + .005, 9, lambda x, y: clay(x, y) * 1.12, D - .22, edge=False)
        for t in (-1, 1):
            with p.moved((cx + t * half, 0, 0), (0, -90 * t, 0)): q = (D - .24, D - .02) if t > 0 else (.02 - D, .24 - D); quad(p, *q, sill, sp, 0, BRICK * .5)
        p.face([(cx - half, sill, D - .02), (cx + half, sill, D - .02), (cx + half, sill, D - .24), (cx - half, sill, D - .24)], LIME * .6); quad(p, cx - half - .06, cx + half + .06, sill, sp + r + .06, D - .23, BLACK * .5, False)
        p.mat = 'brass'; q = .071
        for j in range(7):
            for i in range(7):
                x, y = cx - half + q * 1.05 + (i + .5 * (j % 2)) * q * 2.04, sill + q + j * q * 1.77; e = half if y < sp else half * math.sqrt(max(0, 1 - ((y - sp) / r) ** 2))
                if abs(x - cx) > e - q * .85 or y + q > sp + r - (.16 if s > 0 else .02) - .05 * math.sin(i * 2) or rng.random() < .07: continue
                clean = s > 0 and (x - .66) ** 2 + (y - .42) ** 2 < .024
                t = GLASS[(i + j) % 2] * 1.5 if clean else blend(rng.choice(GLASS), DUST, rng.uniform(.30, .75))
                if rng.random() < .16: neck(p, x, y, D - .10, q, t)
                else: butt(p, x, y, D - .055 + rng.uniform(-.025, .02), q * .97, t)
        p.mat = 'walnut'
    p.wrap([(-.02, H_ - .01, .5), (.030, H_, .7), (.034, H_ + .050, 1.1), (.018, H_ + .072, 1.7)], 2 * X, D, LIME * .95, top=1.1)
    y = H_ + .071
    for x, z, h, k in ((-.92, .28, .33, 0), (-.78, .36, .31, 2), (.86, .26, .34, 3)): bottle(p, x, y, z, h, glassy(k))
    with p.stand(.22, y + .043, .30, (90, 66, 0)): p.mat = 'brass'; p.turn([(.040, -.16, .7), (.042, .03, 1.2), (.014, .085, 1.4), (.014, .15), (0, .152, 1.6)], blend(GLASS[1], DUST, .4), 7); p.mat = 'walnut'
    candle(p, -.36, y, .34, .036, .12); candle(p, -.27, y, .30, .028, .06); p.pipe([(-.35, y, .40), (-.35, y - .01, D + .02), (-.352, y - .08, D + .036), (-.35, y - .20, D + .010)], lambda t: .016 * (1.05 - .8 * t), WAX, 4)
    return p.done(.26, .28, dirt=.7)


def bucket(p, x, y, z, r, h, tone=OAK, rot=(0, 0, 0), up=True):
    with p.stand(x, y, z, rot):
        iron = blend(FE, RUST, .35); rows = [(r * .82, 0, tone * .6), (r * .84, h * .14, tone * .8), (r * .84 + .008, h * .14, iron), (r * .87 + .008, h * .27, iron * 1.4), (r * .87, h * .27, tone * .8), (r * .95, h * .74, tone), (r * .95 + .008, h * .74, iron), (r * .98 + .008, h * .87, iron * 1.4), (r * .98, h * .87, tone * .8), (r, h, tone * 1.6), (r * .90, h, tone * 1.4), (r * .80, h * .45, tone * .3)]
        drum(p, rows, 10); p.face([(a, b, h * .45) for a, b, _ in disc(r * .80, 10)], BLACK * .8, False)
        c = [(r * 1.02 * math.cos(a), 0, h * .92 + (r * 1.35 if up else .06) * math.sin(a)) if up else (r * 1.04 * math.cos(a), -r * 1.04 * math.sin(a), h * .92 - .05 * math.sin(a)) for a in (PI * k / 8 for k in range(9))]; p.pipe(c, .007, iron * 1.3, 4)


def ladder_low():
    p = Kit('ladder_low', 37); a = {s: (Vector((s * .27 - .12, 0, .80)), Vector((s * .215 - .06, 2.58, .085))) for s in (-1, 1)}
    for s, (u, v) in a.items():
        d = (v - u).normalized(); n = d.cross(Vector((1, 0, 0))).normalized(); w, h = .024, .038; ends = [[q + Vector((i * w, 0, 0)) + n * j * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q in (u, u.lerp(v, .5), v)]
        for e, f in zip(ends, ends[1:]):
            for k in range(4): q = [e[k], e[(k + 1) % 4], f[(k + 1) % 4], f[k]]; p.face(q if (q[1] - q[0]).cross(q[3] - q[0]).dot((q[0] + q[1]) / 2 - (sum(e, Vector()) / 4)) > 0 else q[::-1], OAK * (1.0 + .15 * s) * (1.25 if k % 2 else .9))
        q = ends[-1]; p.face(q if (q[1] - q[0]).cross(q[2] - q[0]).dot(d) > 0 else q[::-1], OAK * 1.5)
    for k in range(8):
        t = .08 + k * .118; l, r = a[-1][0].lerp(a[-1][1], t), a[1][0].lerp(a[1][1], t); tone = OAK * rng.uniform(1.0, 1.4)
        if k == 4:  # this rung gave way under somebody
            p.pipe([l, l.lerp(r, .30) + Vector((0, -.01, 0)), l.lerp(r, .40) + Vector((0, -.07, .02))], lambda q: .016 * (1.1 - .7 * q), tone, 5); p.pipe([r, r.lerp(l, .25) + Vector((0, -.01, 0)), r.lerp(l, .34) + Vector((0, -.05, .01))], lambda q: .016 * (1.1 - .7 * q), tone, 5); continue
        p.pipe([l, l.lerp(r, .5) + Vector((0, -.008, 0)), r], .0155, tone, 6)
    # the bucket hangs from a rung on a rope
    m = a[-1][0].lerp(a[-1][1], .08 + 6 * .118).lerp(a[1][0].lerp(a[1][1], .08 + 6 * .118), .35); rope = rgb('#9a865c')
    p.pipe([m + Vector((0, .018, -.02)), m + Vector((0, .02, .02)), m + Vector((.005, -.30, .035)), m + Vector((.006, -.585, .035))], .009, rope, 4); sleeve(p, m, SIDE, .017, .05, rope * .9, 6, 1.6)
    bucket(p, m.x + .006, m.y - .97, m.z + .035, .150, .25, OAK * .95)
    # below: another one, a coil of rope, and a clean napkin over a rung
    bucket(p, .46, 0, .36, .185, .29, OAK * .75, (0, 40, 0), False)
    for k in range(2): r = .135 - .016 * k; c = [(-.60 + r * math.cos(q), .022 + .034 * k, .34 + r * math.sin(q)) for q in (i / 10 * math.tau for i in range(10))]; p.pipe(c + c[:2], .022, rope * rng.uniform(.8, 1.1), 4)
    p.pipe([(-.48, .06, .40), (-.40, .03, .52), (-.44, .016, .64), (-.36, .014, .70)], .017, rope, 4)
    l, r = a[-1][0].lerp(a[-1][1], .08 + 2 * .118), a[1][0].lerp(a[1][1], .08 + 2 * .118); q = l.lerp(r, .60)
    p.grid([[(q.x + i * .052 + (.006 * j if i else 0), q.y + y, q.z + z + .010 * (i % 2)) for i in (-2, -1, 0, 1, 2)] for j, (y, z) in enumerate(((-.27, .052), (-.13, .040), (.0, .026), (.022, .0), (.0, -.024)))], lambda j, i: LINEN_ * (1.2 if i % 2 else 1.6), back=False)
    keyhole(p, q.x + .02, q.y - .20, q.z + .056, .16, WINE * 1.2, LINEN_)
    return p.done(.25, .32, dirt=.6)


def hanging_hams():
    """Hung to dry and forgotten. All of them are wrapped; not all of them are hams."""
    p = Kit('hanging_hams', 38); y, z = 2.80, .20; iron = blend(FE, RUST, .3); rope = rgb('#8f7b52')
    p.pipe([(-1.18, y, z), (1.18, y, z)], .017, iron * 1.2, 6)
    for x in (-1.02, 0, 1.02): p.pipe([(x, y, z), (x, y + .005, .012)], .013, iron, 4); p.pipe([(x, y - .20, .012), (x, y - .03, z - .02)], .010, iron, 4); p.block(.07, .30, .012, x, y - .09, .006, iron, 'B')
    for s in (-1, 1): p.stud(s * 1.18, y, z, .030, iron * 1.5)
    def bundle(x, spine, tone, n=7, ties=(), long=.10, turn=0):
        p.pipe([(x, y + .022, z - .012), (x, y + .018, z + .020), (x, y - .05, z + .020), (x, y - long, z)], .0065, iron * 1.4, 3)
        with p.moved((x, y - long, z), (0, turn, 0)):
            limb(p, [(a, -b, c, r) for a, b, c, r in spine], tone, n, .06, .88)
            for b in ties:
                r = float(np.interp(b, [q[1] for q in spine], [q[3] for q in spine])) * 1.05; cx = float(np.interp(b, [q[1] for q in spine], [q[0] for q in spine])); c = [(cx + r * math.cos(q), -b, r * .9 * math.sin(q)) for q in (i / 6 * math.tau for i in range(6))]; p.pipe(c + c[:2], .007, rope, 3)
    ham = lambda k: [(0, 0, 0, .012), (0, .05, 0, .034), (0, .13, 0, .050 * k), (.01, .27, 0, .098 * k), (.012, .42, 0, .122 * k), (.006, .54, 0, .098 * k), (0, .60, 0, .03)]
    bundle(-.86, ham(1.05), LINEN_ * .80, ties=(.13, .30, .46)); bundle(-.50, ham(.86), rgb('#9a7f5a') * .9, ties=(.15, .40), turn=40)
    bundle(-.18, [(0, 0, 0, .010), (0, .05, 0, .030), (.004, .20, 0, .046), (.010, .45, 0, .050), (.006, .66, 0, .044), (0, .71, 0, .012)], rgb('#7a4030') * .9, 6, (.12, .36, .60))
    bundle(.02, [(0, 0, 0, .010), (0, .05, 0, .028), (-.006, .22, 0, .044), (-.004, .42, 0, .046), (0, .55, 0, .012)], rgb('#7a4030') * 1.1, 6, (.14, .30))
    # this one has shoulders, and somebody has buttoned it up
    bundle(.45, [(0, 0, 0, .020), (0, .06, 0, .058), (0, .12, 0, .064), (0, .17, 0, .046), (0, .215, 0, .115), (0, .30, 0, .132), (0, .48, 0, .112), (0, .64, 0, .094), (0, .74, 0, .03)], LINEN_ * 1.15, 11, (.175, .58), .06)
    p.mat = 'brass'
    for k in range(4): p.stud(.45, y - .06 - .27 - k * .085, z + .128 - .006 * k, .011, GOLD * 1.1, .8)
    p.mat = 'walnut'; bundle(.90, ham(.98), LINEN_ * .72, ties=(.14, .33, .47), turn=-25)
    with p.moved((.90, y - .28, z + .075), (0, 0, 8)): p.face([(-.032, -.10, .02), (.032, -.10, .02), (.032, -.02, .008), (0, .01, .004), (-.032, -.02, .008)], PAGE * 1.1, False)
    return p.done(.22, .34, dirt=.6)


# ---------------------------------------------------------------- export and checks
SPEC = {  # x0, x1, y0, y1, z0, z1, most triangles
    'panel': (-1.5, 1.5, 0, 4.8, 0, .12, 700), 'panel_worn': (-1.5, 1.5, 0, 4.8, 0, .125, 700), 'post': (-.285, .285, 0, 4.8, 0, .45, 700), 'cornice': (-1.625, 1.625, 3.4, 4.8, 0, .5, 700), 'beam': (-XB, XB, 3.7, 4.8, -.25, .25, 700), 'ceiling': (-XB, XB, 3.9, 4.8, -1.8, 1.8, 700),
    'divider': (-XB, XB, 0, 4.8, -.35, .35, 3000), 'divider_b': (-XB, XB, 0, 4.8, -.35, .35, 3000), 'screen': (0, 3.3, 0, 4.8, -.25, .25, 3000), 'column': (-.48, .48, 0, 4.8, -.48, .48, 3000), 'track': (-1.4, 1.4, 0, .03, -1.625, 1.625, 1000),
    'lamp_hang': (-.4, .4, 3.3, 4.8, -.4, .4, 1200), 'lamp_wall': (-.3, .3, -.25, .25, 0, .3, 700), 'door_a': (-.75, .75, 0, 2.9, 0, .2, 1400), 'door_b': (-.75, .75, 0, 2.9, 0, .2, 1400), 'door_open': (-.75, .75, 0, 2.9, 0, .2, 1400), 'opening': (-.8, .8, .6, 3.2, 0, .2, 1400),
    'centre': (-.95, .95, 0, 1.0, -1.6, 1.6, 3000), 'hearth': (-1.5, 1.5, 0, 4.8, 0, .8, 3000), 'debris': (-.62, .62, 0, .05, -.62, .62, 700),
    'barrel_stack': (-1.25, 1.25, 0, 2.4, 0, .9, 1800), 'wine_rack': (-1.2, 1.2, 0, 2.4, 0, .5, 1800), 'coal_heap': (-1.3, 1.3, 0, 2.4, 0, .85, 1800), 'crate_stack': (-1.3, 1.3, 0, 2.4, 0, .9, 1800), 'shelf_jars': (-1.3, 1.3, 0, 2.4, 0, .9, 1800), 'bottle_bin': (-1.3, 1.3, 0, 2.4, 0, .9, 1800), 'ladder_low': (-1.3, 1.3, 0, 2.8, 0, .9, 1800), 'hanging_hams': (-1.3, 1.3, 1.9, 3.2, 0, .9, 1800)}
NAMES = list(SPEC)
MAKERS = [panel_, lambda: panel_('panel_worn', True), post, cornice_, beam_, ceiling_, divider, divider_b, screen, column_, track, lamp_hang, lamp_wall, door_a, door_b, door_open, opening, centre, hearth, debris, barrel_stack, wine_rack, coal_heap, crate_stack, shelf_jars, bottle_bin, ladder_low, hanging_hams]
THINGS = NAMES[20:]
hall.NAMES = NAMES; hall.CENTRED = ('beam', 'ceiling', 'divider', 'divider_b', 'screen', 'column', 'track', 'lamp_hang', 'centre', 'debris'); hall.SOLID = tuple(THINGS[:-1])
hall.LIMITS = {n: q[6] for n, q in SPEC.items()}


def pack(path_):
    """Vertex colours in four bytes instead of eight; the rounding is spread by the value itself, so equal colours stay equal."""
    raw, head, data = hall.read(path_); colours = {q['attributes']['COLOR_0'] for m in head['meshes'] for q in m['primitives']}; blob, views, parts = b'', [], {}
    for i, a in enumerate(head['accessors']):
        v = data(i); kind = (head['bufferViews'][a['bufferView']].get('target'), a['type'], i in colours)
        if i in colours and a['componentType'] == 5123: q = v.astype(float) / 65535; a['componentType'] = 5121; v = np.clip(np.floor(q * 255 + .5 + ((q * 98765.4321) % 1 - .5) * .8), 0, 255).astype('<u1')
        parts.setdefault(kind + (a['componentType'],), []).append((a, v))
    for (target, *_), group_ in parts.items():
        start_ = len(blob)
        for a, v in group_: a['bufferView'], a['byteOffset'] = len(views), len(blob) - start_; blob += v.tobytes() + b'\0' * (-v.nbytes % 4)
        views.append({'buffer': 0, 'byteOffset': start_, 'byteLength': len(blob) - start_, **({'target': target} if target else {}), **({'byteStride': 12 if group_[0][0]['componentType'] == 5126 else 4} if target == 34962 else {})})
    head['bufferViews'], head['buffers'] = views, [{'byteLength': len(blob)}]; text = json.dumps(head, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    with open(path_, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def fit(obj):
    """Keeps a part inside its agreed box; tells when more than a hair had to be pushed in."""
    x0, x1, y0, y1, z0, z1, _ = SPEC[obj.name]; far, where = 0, None
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.z, -v.co.y; a, b, c = min(x1, max(x0, x)), min(y1, max(y0, y)), min(z1, max(z0, z)); off = max(abs(a - x), abs(b - y), abs(c - z))
        if off > far: far, where = off, (round(x, 2), round(y, 2), round(z, 2))
        v.co = (a, -c, b)
    obj.data.update()
    if far > .004: print(f'CHECK {obj.name}: pushed in by {far:.3f} m at {where}')


def look_through():
    """Reads the file back: joints, free openings, what stands on the floor and where."""
    raw, head, data = hall.read(GLB); bad = []; at, tri, col = {}, {}, {}
    for node in head['nodes']:
        prims = head['meshes'][node['mesh']]['primitives']; n = node['name']
        at[n] = np.concatenate([data(q['attributes']['POSITION']) for q in prims]).astype(float); col[n] = np.concatenate([data(q['attributes']['COLOR_0'])[:, :3].astype(float) / (65535 if head['accessors'][q['attributes']['COLOR_0']]['componentType'] == 5123 else 255) for q in prims])
        tri[n] = np.concatenate([data(q['attributes']['POSITION'])[data(q['indices']).ravel().astype(int)].reshape(-1, 3, 3).astype(float) for q in prims])
    pts = lambda n, k=9: np.concatenate([tri[n][:, 0] * a + tri[n][:, 1] * b + tri[n][:, 2] * (1 - a - b) for a in np.linspace(0, 1, k) for b in np.linspace(0, 1 - a, k)])
    for n, s in SPEC.items():
        lo, hi = at[n].min(0), at[n].max(0)
        if any(lo[k] < s[2 * k] - 1e-4 or hi[k] > s[2 * k + 1] + 1e-4 for k in range(3)): bad.append(n + ' leaves its box')
    for n, axis, edge in (('cornice', 0, 1.625), ('track', 2, 1.625)):
        a, b = ({tuple(np.round(np.delete(v, axis), 3)): c for v, c in zip(at[n], col[n]) if abs(v[axis] - s * edge) < 1e-4} for s in (-1, 1)); miss = set(a) ^ set(b); step = max((float(np.abs(a[k] - b[k]).max()) for k in set(a) & set(b)), default=0)
        print(f'CHECK ends of {n}: {len(a)} and {len(b)} points, {len(miss)} without a partner, colour step {step:.3f}')
        if miss: bad.append(n + ' has a seam ' + str(sorted(miss)))
    for n in ('beam', 'ceiling'):
        v = at[n]; ends = [v[np.abs(v[:, 0] - s * XB) < 1e-4] for s in (-1, 1)]; print(f'CHECK {n}: lowest {v[:, 1].min():.3f}, over the middle (|x| < 1.5) {pts(n)[np.abs(pts(n)[:, 0]) < 1.5][:, 1].min():.3f}, points at the walls {[len(e) for e in ends]}, z {v[:, 2].min():.3f}..{v[:, 2].max():.3f}')
    for n, half, tall in (('divider', 2.30, 3.60), ('divider_b', 1.70, 3.60)):
        q = pts(n, 13); low = q[(q[:, 1] > .2) & (q[:, 1] < 1.9)]; mid = q[np.abs(q[:, 0]) < .30]
        print(f'CHECK {n}: free for |x| < {np.abs(low[:, 0]).min():.3f} between y 0.2 and 1.9, {mid[:, 1].min():.3f} high in the middle, over |x| < 1.45: {q[np.abs(q[:, 0]) < 1.45][:, 1].min():.3f}, at stretch .63: {q[np.abs(q[:, 0] * .63) < 1.2][:, 1].min():.3f} over 2.4 m')
        if np.abs(low[:, 0]).min() < half or mid[:, 1].min() < tall: bad.append(n + ' is too narrow')
        for a, b in ((0, 1.75), (1.75, 2.45), (2.45, 4.03), (4.03, 5.3)):
            w = low[(low[:, 0] > a) & (low[:, 0] < b)]
            if len(w): print(f'    solid x {w[:, 0].min():.2f}..{w[:, 0].max():.2f}, z {w[:, 2].min():.3f}..{w[:, 2].max():.3f}')
    if at['track'][:, 1].max() > .0301: bad.append('track too high')
    if at['centre'][:, 1].max() > 1.0: bad.append('centre too high')
    if at['hanging_hams'][:, 1].min() < 1.9: bad.append('hams hang too low')
    for n in NAMES:
        v = pts(n); v = v[(v[:, 1] > .0) & (v[:, 1] < 1.9)]
        if len(v) and n not in ('track', 'debris', 'lamp_wall'): f = lambda q: ' '.join(f'{k} {q[:, i].min():.2f}..{q[:, i].max():.2f}' for i, k in ((0, 'x'), (2, 'z'))); print(f'  FOOT {n}: {f(v)}')
    if len(raw) > 1.1e6: bad.append(f'file {len(raw) / 1e6:.3f} MB')
    print('CHECK vaults:', bad or 'all good')


# ---------------------------------------------------------------- two sample halls, laid out by the same rules as in src/world/hallway.js
W, PITCH, BAYS_ = 10.5, 3.25, 7
L = PITCH * BAYS_
FIRST = ({0: ['barrel_stack'], 1: ['door_a'], 2: ['coal_heap'], 3: ['hearth'], 4: ['shelf_jars'], 5: ['door_open'], 6: ['bottle_bin']}, {0: ['wine_rack'], 1: ['opening'], 2: ['crate_stack', 'hanging_hams'], 3: ['door_b'], 4: ['ladder_low'], 5: ['wine_rack'], 6: ['door_a']})
SECOND = ({0: ['crate_stack'], 1: ['door_b'], 2: ['barrel_stack'], 3: ['bottle_bin'], 4: ['opening'], 5: ['coal_heap']}, {0: ['door_a'], 1: ['bottle_bin', 'hanging_hams'], 2: ['door_open'], 3: ['shelf_jars'], 4: ['barrel_stack'], 5: ['ladder_low']})


def plan(extras, second=False, w=W):
    out, lines, middles = [], [-PITCH * (i + 1) for i in range(BAYS_ - 1)], [-PITCH * (i + .5) for i in range(BAYS_)]; sx = w / 10.5
    for side, turn, more in ((-1, 90, extras[0]), (1, -90, extras[1])):
        x = side * w / 2
        for k, z in enumerate(middles):
            out += [('panel_worn' if (side, k) in ((-1, 2), (1, 4), (1, 6)) else 'panel', x, z, turn, (PITCH - .24) / 3, 0), ('cornice', x, z, turn, 1.006, 0)]
            for n in more.get(k, ()): out.append((n, x - side * (.12 if n in THINGS else .07 if 'door' in n else .04 if n == 'opening' else 0), z, turn, 1, 0))
        for i, z in enumerate(lines):
            out.append(('post', x, z, turn, 1, 0))
            if i % 2 == (side > 0): out.append(('lamp_wall', x - side * .215, z, turn, 1, 2.75))
    out += [('beam', 0, z, 0, sx, 0) for z in lines] + [('ceiling', 0, z, 180 * (k % 2), sx, 0) for k, z in enumerate(middles)] + [('track', 0, z, 0, 1, 0) for z in middles]
    for z, turn in ((-L, 0), (0, 180)):
        for s in (-1, 1): out += [('panel', s * (w / 4 + .76), z, turn, (w / 2 - 1.52) / 3, 0), ('cornice', s * w / 4, z, turn, (w / 2 + .02) / 3.25, 0)]
    if second: out += [('divider', 0, lines[1], 0, sx, 0), ('divider_b', 0, lines[4], 0, sx, 0), ('screen', -w / 2, lines[3], 0, 1, 0)] + [('column', s * 3.3, lines[k], 0, 1, 0) for k in (0, 2) for s in (-1, 1)] + [('lamp_hang', 0, middles[k], 0, 1, 0) for k in (0, 2, 4, 6)] + [('debris', 2.2, -9.0, 30, 1, 0)]
    else: out += [('lamp_hang', 0, middles[k], 0, 1, 0) for k in (1, 3, 5)] + [('centre', 0, middles[3], 0, 1, 0), ('debris', 2.4, -8.2, 30, 1, 0), ('debris', -2.5, -17.6, 200, 1, 0)]
    return out


def scenes(count):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 7; continue
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, ground, roof = plain('brick wall', '#5a3526', .9), plain('flags', '#4a4038', .85), plain('dark', '#1c1411', .9)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-wood.glb')); fresh = [o for o in bpy.data.objects if o not in before]; keep = []
    for o in fresh:
        top = o
        while top.parent: top = top.parent
        if o.type == 'MESH' and top.name.split('.')[0] in ('doorframe', 'doorleaf'):
            for m in o.data.materials:
                if not any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in m.node_tree.nodes): a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = o.data.color_attributes[0].name; m.node_tree.links.new(a.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            keep.append((o.data, o.matrix_world.copy()))
    for o in fresh: bpy.data.objects.remove(o)
    halls = {}
    for key, extras, second, ox in (('hall', FIRST, False, 0), ('crossing', SECOND, True, 40)):
        g = halls[key] = group(key); shell_of_room(g, W, L, wall, ground, roof); used = plan(extras, second)
        for n, x, z, turn, sx, y in used: put(n, x, z, turn, sx, y, g)
        kinds = {n for n, *_ in used}; print(f'CHECK {key}: {len(used)} placements, {sum(count[n][0] for n, *_ in used)} triangles, {sum(count[k][1] for k in kinds)} draw calls if every part is instanced ({len(kinds)} kinds)')
        if sum(count[n][0] for n, *_ in used) > 9e4 or sum(count[k][1] for k in kinds) > 45: print('CHECK', key, 'IS TOO HEAVY')
        for z, turn in ((-L + .14, 0), (-.14, 180)):
            for d, m in keep: o = bpy.data.objects.new('game_door', d); o.matrix_world = Matrix.Translation((0, -z, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ m; g.objects.link(o)
        for n, x, z, turn, sx, y in used:
            if n == 'lamp_wall': light(g, x - math.copysign(.34, x), 2.82, z, 62, '#ffb45a', .08)
            if n == 'lamp_hang': light(g, x, 3.72, z, 250, '#ffb45a', .22, True)
            if n == 'centre': light(g, .13, 1.12, z, 14, '#ffb45a', .05, False)
            if n == 'hearth': light(g, x + 1.0, 3.55, z, 40, '#ffb45a', .10, False)
        light(g, 0, 2.6, -1.4, 22, '#ffb45a', .4, False); light(g, 0, 2.8, -L + 1.8, 60, '#ffb45a', .3, False)
        for o in g.objects: o.location.x += ox
    show, studio = group('pieces'), group('studio lamps')
    shelf = [[('barrel_stack', 2.7), ('wine_rack', 2.7), ('coal_heap', 2.7), ('crate_stack', 2.2), ('shelf_jars', 2.4), ('bottle_bin', 2.8), ('ladder_low', 1.8), ('hanging_hams', 2.7)], [('panel', 3.4), ('panel_worn', 3.4), ('post', 1.0), ('door_a', 1.8), ('door_b', 1.8), ('door_open', 1.8), ('opening', 1.9), ('hearth', 3.4)], [('divider', 11.4), ('divider_b', 11.4)], [('beam', 11.4), ('cornice', 3.8), ('screen', 3.8), ('column', 1.6), ('lamp_hang', 1.2), ('lamp_wall', .8)]]
    spots = {}
    for row, y in zip(shelf, (0, 4.4, 10.4, 16.4)):
        x = 90 - sum(w for _, w in row) / 2
        for n, w in row: spots[n] = (x + w / 2 - (1.65 if n == 'screen' else 0), y + (1.5 if n == 'lamp_wall' else 0)); put(n, spots[n][0], 0, 0, 1, spots[n][1], show); x += w
    for k in range(2): put('track', 120, -1.6 - 3.25 * k, 0, 1, 0, show)
    put('debris', 122.4, -2.4, 0, 1, 0, show); put('centre', 124.6, -2.6, 0, 1, 0, show); spots.update(track=(120, 0), centre=(124.6, 0), debris=(122.4, 0)); flat('flags', [(116, 0, 3), (128, 0, 3), (128, 0, -8), (116, 0, -8)], ground, show)
    flat('back', [(76, -.2, -.02), (104, -.2, -.02), (104, 22, -.02), (76, 22, -.02)], wall, show)
    for x, y, z, watts in ((82, 7, 9, 1100), (90, 9, 10, 1100), (98, 7, 9, 1100), (90, 17, 10, 1300), (90, 2, 10, 700), (122, 6, 3, 700)): light(studio, x, y, z, watts, '#ffe6c4', .5, False)
    scene['spots'] = json.dumps(spots)   # so that pictures can be taken again from the saved scene
    for n in NAMES: bpy.data.objects.remove(bpy.data.objects[n])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.36, .22, .14, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .62
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 8; scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
    cam.data.sensor_fit, cam.data.angle = 'VERTICAL', math.radians(68); cam.location = (0, .9, 1.7); cam.rotation_euler = (Vector((0, 12, 1.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    return scene, cam, {**halls, 'pieces': show, 'studio lamps': studio}, spots


H1, H2, ST = ('hall',), ('crossing',), ('pieces', 'studio lamps')
SHOTS_ = {  # name: (groups, from, to, vertical angle, width, height) in game axes
    'entrance': (H1, (0, 1.7, -.9), (0, 1.95, -12), 68, 1280, 720), 'left': (H1, (1.6, 1.7, -8.2), (-5.2, 1.75, -11.8), 68, 1280, 720), 'right': (H1, (-2.4, 1.7, -4.4), (5.2, 1.7, -8.0), 68, 1280, 720), 'up': (H1, (-.8, 1.7, -4.4), (1.8, 4.4, -9.6), 66, 1280, 720), 'back': (H1, (1.4, 1.7, -21.2), (-.8, 1.8, -10), 68, 1280, 720),
    'dividers': (H2, (40.3, 1.7, -.9), (40, 1.95, -12), 68, 1280, 720), 'dividers-near': (H2, (40.8, 1.7, -11.6), (39.6, 1.9, -19), 68, 1280, 720),
    'things': (ST, (90, 1.6, 22), (90, 1.35, 0), 8.6, 2700, 440), 'walls': (ST, (90, 6.4, 22), (90, 6.75, 0), 12.6, 2700, 780), 'large': (ST, (90, 12.7, 26), (90, 12.8, 0), 10.9, 2700, 640), 'ribs': (ST, (90, 17.4, 24), (90, 18.8, 0), 12.6, 2700, 640), 'floor': (ST, (122.4, 3.6, 3.6), (122.4, .2, -2.8), 48, 1500, 800)}
NEAR = {'post': ((.7, 1.7, 2.3), (0, 3.2, .1), 36), 'hearth': ((-.9, 1.7, 4.6), (0, 2.0, 0), 56), 'opening': ((.2, 1.7, 2.2), (0, 1.75, 0), 60), 'door_b': ((.3, 1.7, 2.6), (0, 1.45, 0), 62), 'screen': ((3.2, 1.7, 4.2), (1.6, 2.2, 0), 62), 'column': ((.8, 1.7, 4.0), (.0, 2.3, 0), 62), 'shelf_jars': ((.3, 1.6, 1.5), (.1, 1.3, 0), 44), 'coal_heap': ((-.4, 1.7, 2.6), (0, .5, .2), 46), 'hanging_hams': ((.0, 1.7, 2.6), (.1, 2.45, 0), 46), 'lamp_hang': ((.0, 1.9, 2.0), (0, 3.8, 0), 40), 'panel_worn': ((.2, 1.7, 2.9), (0, 1.9, 0), 70), 'barrel_stack': ((.5, 1.7, 2.9), (0, .8, .2), 48), 'centre': ((1.9, 1.7, -.2), (0, .6, -2.6), 44)}


def pictures(scene, cam, groups, spots):
    def aim_at(at, aim): cam.location = (at[0], -at[2], at[1]); cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    for n, (at, aim, angle) in NEAR.items(): x, y = spots[n]; SHOTS_['near-' + n] = (ST, (x + at[0], y + at[1], at[2]), (x + aim[0], y + aim[1], aim[2]), angle, 720, 640)
    for name in os.environ.get('SHOTS', ','.join(k for k in SHOTS_ if not k.startswith('near-'))).split(','):
        if name not in SHOTS_: continue
        rooms, at, aim, angle, wide, high = SHOTS_[name]
        for key, g in groups.items(): g.hide_render = key not in rooms
        aim_at(at, aim); cam.data.angle = math.radians(angle); scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'vault-{name}.png'); bpy.ops.render.render(write_still=True)
    for g in groups.values(): g.hide_render = False
    aim_at(*SHOTS_['entrance'][1:3]); cam.data.angle = math.radians(68)


def again():
    """Takes pictures from scenes/vault-kit.blend as it was saved: blender --background scenes/vault-kit.blend --python vault_kit.py"""
    scene = bpy.context.scene; pictures(scene, scene.camera, {k: bpy.data.collections[k] for k in ('hall', 'crossing', 'pieces', 'studio lamps')}, json.loads(scene['spots']))


def main():
    if bpy.data.filepath: return again()
    start(7); white = '#ffffff'
    library.MATS = {'walnut': material('matte', white, .80), 'brass': material('sheen', white, .34, .40), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070')}
    for make in MAKERS: obj = make(); hall.snap(obj); fit(obj)
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    pack(GLB); count = hall.check(); look_through(); print('CHECK vertices', {o.name: len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'})
    if os.environ.get('SHOTS') == 'none': return
    got = scenes(count); os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'vault-kit.blend'), compress=True); pictures(*got)


if __name__ == '__main__':
    main()
