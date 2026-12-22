"""The Ice House: where the hotel kept its ice before there were machines. Set pieces, the plan and its checks. Run with

    blender --background --factory-startup --threads 4 --python blender/icehouse_room.py      (PLAN=1 checks the plan only)

Pieces are modelled in GAME axes like the hall kits (x right, y up, z toward the viewer), whose builder is used here; the plan
is in game coordinates with d = distance from the entrance.

The idea: some of the ice is clear, and things have been frozen into it: flowers, a clock, a table laid for two, and in the
biggest block a guest in a ball gown and the waiter who bows to her. The quiet wrong thing: his tray is on our side of the ice.
Clear blocks are hollow: painted walls of ice inside, dark shapes, and one see-through pane (material `ice`) in front.
Clatter's lane along x = 0 stays open above 0.3 m: two basins of meltwater lie under it, and the ways go round them.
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
import kitchen_room as kitchen
from exit_room import spin
import vault_kit as vk
from vault_kit import *
from library import clearance, flood

W, L, H = lib.W, lib.L, lib.H = 18.0, 28.0, 5.6   # the kits set other sizes when they are imported
STEP, T, IN = lib.STEP, .30, 8.70                 # walls stand 0.3 m inside the boundary
BAY, SPRING = 5.6, 3.6
DRAFT = os.path.join(tempfile.gettempdir(), 'icehouse-draft')
BAD = []
WHITE, PALE, MID, DEEP, ABYSS = rgb('#dfeef4'), rgb('#a4cbd9'), rgb('#4f8fab'), rgb('#23566f'), rgb('#0e2a38')
LIMEWASH, DAMP, RED, JOINT = rgb('#7c8281'), rgb('#3c4b4d'), rgb('#74402f'), rgb('#4c5152')
FLAGS, KERB, PINE, OAK_, FE_ = rgb('#3d4345'), rgb('#59625f'), rgb('#7a5f42'), rgb('#54392a'), rgb('#3d4346')
HAY, STEEL_, ROPE, CLOTH, BRASS_ = rgb('#a98f55'), rgb('#7e8a8f'), rgb('#8f7b52'), rgb('#a39c8c'), rgb('#b88a3e')


def must(ok, what):
    if not ok: BAD.append(what)


class Ice(Kit):
    def done(self, reach=.42, floor=.32, lamps=(), dirt=.6):
        self.mats = ['walnut' if m in ('brass', 'wood') else m for m in self.mats]
        obj = super().done(reach, floor, lamps, dirt); obj.data.validate(); return obj


# ---------------------------------------------------------------- helpers
def aim(p, pts, tone, at, ao=True):
    """A face turned so that it can be seen from the point `at`."""
    a, b, c = (Vector(q) for q in (pts[0], pts[1], pts[-1])); mid = sum((Vector(q) for q in pts), Vector()) / len(pts)
    if (b - a).cross(c - a).dot(Vector(at) - mid) < 0: pts = pts[::-1]; tone = tone[::-1] if isinstance(tone, list) else tone
    p.face(pts, tone, ao)


def sides(p, w, h, d, x, y, z):
    """The six frames of a box: (name, frame, width, height); inside a frame z points out of the box."""
    return {'F': (p.moved((x, y, z + d / 2)), w, h), 'B': (p.moved((x, y, z - d / 2), (0, 180, 0)), w, h), 'R': (p.moved((x + w / 2, y, z), (0, 90, 0)), d, h),
            'L': (p.moved((x - w / 2, y, z), (0, -90, 0)), d, h), 'T': (p.moved((x, y + h / 2, z), (-90, 0, 0)), w, d)}


def iceface(p, w, h, kind, snow=False, b=.030):
    """A sawn face: bright worn edges, and colour that sinks away toward the middle."""
    q = lambda i, z, j=0: [(sx * (w / 2 - i * rng.uniform(1 - j, 1 + j)), sy * (h / 2 - i * rng.uniform(1 - j, 1 + j)), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    inset = min(w, h) * rng.uniform(.20, .34); lift = lambda k: (.86, .90, 1.08, 1.04)[k]
    if snow: tones = [[WHITE] * 4, [WHITE * 1.02] * 4, [blend(PALE, WHITE, rng.uniform(.4, 1)) for _ in range(4)]]; heart = blend(PALE, WHITE, .75)
    else:
        near, far = (blend(PALE, MID, .15), blend(PALE, MID, .45)) if kind > .72 else (blend(MID, PALE, .12), DEEP) if kind > .3 else (MID * .8, blend(DEEP, ABYSS, .55))
        tones = [[blend(PALE, WHITE, .8)] * 4, [blend(PALE, WHITE, .35) * lift(k) for k in range(4)], [blend(near, far, rng.uniform(.0, .8)) * lift(k) for k in range(4)]]; heart = far * rng.uniform(.85, 1.15)
    if min(w, h) > .60 and not snow:  # a broad face: clouds instead of one dark heart
        e = p.add(q(b / 2, -b / 2) + q(b, 0), sum(tones[:2], []))
        for k in range(4): l = (k + 1) % 4; p.tie((e + k, e + l, e + 4 + l, e + 4 + k))
        nx, ny, o = max(3, round(w / .36)), max(3, round(h / .36)), rng.uniform(0, 9); u, v = w / 2 - b, h / 2 - b
        p.grid([[(-u + 2 * u * i / nx, -v + 2 * v * j / ny, 0) for i in range(nx + 1)] for j in range(ny + 1)], lambda j, i: blend(blend(PALE, WHITE, .3), far, (1.5 * min(i / nx, 1 - i / nx, .4) + 1.5 * min(j / ny, 1 - j / ny, .4)) * (.75 + 1.6 * fuzz(i * .8, j * .7, o))) * (.85 + .25 * j / ny)); return
    e = p.add(q(b / 2, -b / 2) + q(b, 0) + q(inset, 0, .45) + [(rng.uniform(-.1, .1) * w, rng.uniform(-.1, .1) * h, 0)], sum(tones, []) + [heart])
    for r in (0, 4):
        for k in range(4): l = (k + 1) % 4; p.tie((e + r + k, e + r + l, e + r + 4 + l, e + r + 4 + k))
    for k in range(4): p.tie((e + 8 + k, e + 8 + (k + 1) % 4, e + 12))
    if not snow and rng.random() < .34:  # a crack that has caught the light
        x, y, a = rng.uniform(-.3, .3) * w, -h / 2 + b, rng.uniform(1.1, 2.0); g = h * rng.uniform(.4, .8); m = (x + g * .5 * math.cos(a) + .03, y + g * .5)
        p.face([(x - .007, y, .0015), (x + .007, y, .0015), (m[0] + .006, m[1], .0015), (x + g * math.cos(a), y + g, .0015), (m[0] - .006, m[1], .0015)], WHITE, False)


def cube(p, w, h, d, x, y, z, show='FBLRT', kind=None, turn=0):
    kind = rng.random() if kind is None else kind
    with p.moved((x, y, z), (0, turn, 0)):
        for k, (frame, u, v) in sides(p, w, h, d, 0, 0, 0).items():
            if k in show:
                with frame: iceface(p, u, v, kind, k == 'T')


def spike(p, x, y, z, long, r, tone=PALE):
    """An icicle."""
    a = rng.uniform(0, 2); e = p.add([(x + r * math.cos(a + k * math.tau / 4), y, z + r * math.sin(a + k * math.tau / 4)) for k in range(4)] + [(x + r * .5 * math.cos(a + k * math.tau / 4), y - long * .5, z + r * .5 * math.sin(a + k * math.tau / 4)) for k in range(4)] + [(x, y - long, z)], [tone * .8] * 4 + [tone] * 4 + [WHITE * 1.1])
    for k in range(4): l = (k + 1) % 4; p.tie((e + l, e + k, e + 4 + k, e + 4 + l)[::-1]); p.tie((e + 4 + k, e + 4 + l, e + 8))


def skin(p, rows, n=10, fold=0.0, waves=5, a0=0.0):
    """Rings laid one above the other: [(x, y, z, half width, half depth, colour, fold?)]."""
    first = []
    for x, y, z, rx, rz, t, *f in rows:
        k_ = f[0] if f else fold; ring_ = []; tone = []
        for i in range(n): a = a0 + i / n * math.tau; s = 1 + k_ * math.cos(waves * a); ring_.append((x + rx * s * math.cos(a), y, z - rz * s * math.sin(a))); tone.append(t * (1 + 2.6 * k_ * math.cos(waves * a)))
        first.append(p.add(ring_, tone))
    for a, b in zip(first, first[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))


def ball_(p, x, y, z, rx, ry, rz, tone, n=8, m=5): skin(p, [(x, y + ry * math.sin(q), z, max(.001, rx * math.cos(q)), max(.001, rz * math.cos(q)), tone * (.8 + .3 * k / m)) for k, q in ((k, -PI / 2 + PI * k / m) for k in range(m + 1))], n)


def beam(p, x0, x1, y0, y1, z0, z1, tone, skip='D'): p.block(x1 - x0, y1 - y0, z1 - z0, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, tone * rng.uniform(.85, 1.1), skip)


def deep(t, k=.55): return blend(t, rgb('#0c2836'), k)


def clear(p, w, h, d, y0, crown=()):
    """A block of clear ice with its front at z = 0 and its foot at y0: opaque outside, hollow and lit inside, a pane in front."""
    old = p.mat; p.mat = 'glace'; y = y0 + h / 2; e, back = .085, -d + .07
    for k, (frame, u, v) in sides(p, w, h, d, 0, y, -d / 2).items():
        if k != 'F' and not (k == 'T' and crown):
            with frame: iceface(p, u, v, .5, k == 'T')
    ring_ = lambda i, z: [(sx * (w / 2 - i), y + sy * (h / 2 - i), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r = [ring_(.018, -.018), ring_(.036, 0), ring_(e, 0), ring_(e, -.06)]; t = [WHITE, blend(PALE, WHITE, .7), PALE, blend(PALE, MID, .3)]
    f = p.add(sum(r, []), sum([[c] * 4 for c in t], []))
    for q in (0, 4, 8):
        for k in range(4): l = (k + 1) % 4; p.tie((f + q + k, f + q + l, f + q + 4 + l, f + q + 4 + k))
    X, Y0, Y1, Z = w / 2 - e, y0 + e, y0 + h - e, -.06; s = rng.uniform(0, 9)
    # the inside is one round hollow, so that no corners show: clear and lit in the middle, deep blue round it, pale again at the pane
    nx, ny = max(8, round(w / .24)), max(8, round(h / .24))
    def inside(j, i):
        u, v = 2 * i / nx - 1, 2 * j / ny - 1; q = max(abs(u), abs(v)); f = (1 - (1 - q) ** 2.5) / q if q > 1e-6 else 2.5
        return (X * u * f, (Y0 + Y1) / 2 + (Y1 - Y0) / 2 * v * f, Z + (back - Z) * (1 - q ** 2.6))
    def hue(j, i):
        u, v = 2 * i / nx - 1, 2 * j / ny - 1; q = min(1, .55 * max(abs(u), abs(v)) + .45 * math.hypot(u, v - .12)) + .30 * fuzz(i * .55, j * .5, s)
        return blend(blend(MID, PALE, .75), DEEP * .55, (q - .12) / .50) if q < .80 else blend(DEEP * .55, blend(PALE, WHITE, .3), (q - .80) / .20)
    p.grid([[inside(j, i) for i in range(nx + 1)] for j in range(ny + 1)], hue, False)
    # breath and cracks inside the ice: more panes of the same see-through material, and threads of bubbles
    p.mat = 'glow-ice'; k = max(6, round(w / .3)), max(5, round(h / .35))
    for _ in range(3):
        a, b, z, tilt = rng.uniform(-.7, .7) * X, rng.uniform(Y0 + .3 * h, Y1 - .15 * h), rng.uniform(.15, .4) * back, rng.uniform(-.5, .5); n = 7
        p.face([(max(-X, min(X, a + math.cos(q) * w * .22 * rng.uniform(.5, 1.1))), max(Y0, min(Y1, b + math.sin(q) * h * .2 * rng.uniform(.5, 1.1))), max(back, min(-.03, z + tilt * .4 * math.cos(q)))) for q in (i / n * math.tau for i in range(n))], WHITE, False)
    p.grid([[(-X + 2 * X * i / k[0], Y0 + (Y1 - Y0) * j / k[1], -.012) for i in range(k[0] + 1)] for j in range(k[1] + 1)], lambda j, i: blend(MID, WHITE, .45 + 1.0 * fuzz(i * .55, j * .5, s)), False)
    p.mat = 'glace'
    for _ in range(int(3.4 * w)):
        a, z, b = rng.uniform(-.92, .92) * X, rng.uniform(.12, .75) * back, rng.uniform(Y0, Y0 + .4 * h)
        for q in range(rng.randint(2, 4)): p.stud(a + rng.uniform(-.01, .01), b + q * rng.uniform(.05, .11), z, rng.uniform(.006, .013), WHITE, .8)
    # frost creeping in from the edges of the pane
    def creep(a, b, inward, n):
        a, b, v = Vector(a), Vector(b), Vector(inward); outer_ = [a.lerp(b, i / n) for i in range(n + 1)]; reach = [rng.uniform(.012, .05) if rng.random() < .62 else rng.uniform(.06, .19) * min(1, min(w, h) / 1.7) for _ in range(n + 1)]
        inner_ = [q + v * g for q, g in zip(outer_, reach)]
        for i in range(n): p.face([tuple(outer_[i]), tuple(outer_[i + 1]), tuple(inner_[i + 1]), tuple(inner_[i])], [WHITE, WHITE, PALE, PALE], False)
    z = -.004; nx, ny = round(2 * X / .10), round((Y1 - Y0) / .10)
    creep((-X, Y0, z), (X, Y0, z), (0, 1.5, 0), nx); creep((X, Y0, z), (X, Y1, z), (-1, 0, 0), ny); creep((X, Y1, z), (-X, Y1, z), (0, -1, 0), nx); creep((-X, Y1, z), (-X, Y0, z), (1, 0, 0), ny)
    for x in np.arange(-w / 2 + .1, w / 2 - .05, .13):  # what runs down freezes again
        if y0 > .1 and rng.random() < .45: spike(p, x, y0 + .03, .004, rng.uniform(.04, max(.05, y0 - .03)), .016)
    x = -w / 2
    for a, b, high in crown: cube(p, b - a - .01, high, d - .06, (a + b) / 2, y0 + h + high / 2, -d / 2, 'FBLRT')
    p.mat = old


def bed(p, w, d, y1, out=.0, n=3):
    """Timbers under a block, so that it does not stand in its own water."""
    for k in range(n): x = -w / 2 + .22 + (w - .44) * k / (n - 1); beam(p, x - .10, x + .10, 0, y1, -d + .04, out, PINE * .75, 'D')


# ---------------------------------------------------------------- the shell: limewashed brick
def coat(x, y, s, low=.9):
    """Limewash that has come off in patches, damp at the foot, frost where the ice has stood against it."""
    q = Vector((x * .55 + s * 3.7, y * .60, s * 1.9)); bare = noise.fractal(q, 1.0, 2.0, 3) + .30 * max(0, low - y) + .10 * (y > 2.9); wet_ = min(1, max(0, .15 + 1.2 * noise.fractal(q * .8 + Vector((5, 1, 8)), 1.0, 2.0, 2) + .4 * max(0, 1 - y)))
    t = blend(LIMEWASH * rng.uniform(.84, 1.06), DAMP * rng.uniform(.85, 1.1), wet_)
    if bare > .25: t = blend(t, RED * rng.uniform(.6, 1.15), (bare - .25) * 9)
    frost = noise.fractal(q * 1.3 + Vector((2, 7, 3)), 1.0, 2.0, 3) + .35 * max(0, .8 - y)
    return blend(t, WHITE * .86, max(0, frost - .30) * 1.6)


def laid(p, x0, x1, y0, y1, z, s, w=.52, h=.190, keep=None, g=.007):
    n = round((y1 - y0) / h); h = (y1 - y0) / n
    for j in range(n):
        y = y0 + j * h; off = .5 * (j % 2)
        for i in range(math.floor(x0 / w - off), math.ceil(x1 / w) + 1):
            a, b = max(x0, (i + off) * w), min(x1, (i + 1 + off) * w)
            if b - a < .05 or keep and not keep((a + b) / 2, y + h / 2): continue
            t = coat((a + b) / 2, y, s); p.face([(a + g, y + g, z), (b - g, y + g, z), (b - g, y + h - g, z), (a + g, y + h - g, z)], [t * f for f in (.84, .88, 1.10, 1.04)])


def wall(name, kind, seed):
    """One bay of the long walls, 5.6 m, its origin on the boundary."""
    p = Ice(name, seed); X = BAY / 2; hole = lambda x, y: kind == 'niche' and abs(x) < .78 and .95 < y < 2.12 + .5 * math.sqrt(max(0, 1 - (x / .78) ** 2))
    p.grid([[(-X + 2 * X * i / 8, .18 + 3.72 * j / 5, .278) for i in range(9)] for j in range(6)], lambda j, i: JOINT * (.8 + .5 * fuzz(i, j, seed)))
    p.run([(.36, 0, .6), (.36, .24, .8), (.335, .30, 1.4), (.30, .31, 1.2)], -X, X, KERB * .75); laid(p, -X, X, .31, 3.85, .300, seed, keep=lambda x, y: not hole(x, y) and not (kind == 'niche' and math.hypot(x / .98, (y - 2.12) / .70) < 1 and y > 2.12))
    if kind == 'niche':  # a recess for lamps and ledgers; something has been left in it
        p.face([(x, y, .284) for x, y in arch(1.56, 1.67, 0, .95, 8, .5)], ABYSS * .5, False); ring(p, 0, 2.12, .78, .5, .20, .278, .318, 11, lambda x, y: blend(coat(x, y, 3), RED, .55), .285, edge=True)
        p.wrap([(0, .86, .6), (.03, .87, .9), (.03, .94, 1.2), (.0, .955, 1.6)], 1.70, .13, KERB, 0, .27, top=1.2)
        candle(p, -.42, .955, .34, .035, .14); bottle(p, .30, .955, .35, .30, vk.GLASS[0]); bottle(p, .44, .955, .345, .26, vk.GLASS[2])
        for k in range(5): spike(p, -.6 + k * .3 + rng.uniform(-.08, .08), .90, .43, rng.uniform(.06, .2), .013)
    else:  # hooks and a relieving arch
        ring(p, 0, 2.0, 2.3, 1.05, .20, .285, .312, 25, lambda x, y: blend(coat(x, y, 5), RED, .35), None, .12, PI - .12, edge=False)
        for x in (-1.9, 1.9): p.block(.07, .16, .012, x, 2.05, .312, FE_, 'B'); p.pipe([(x, 2.08, .31), (x, 2.05, .40), (x, 1.98, .43), (x, 1.95, .38)], .011, FE_, 4)
    return p.done(.40, .34, dirt=.7)


def gate():
    """The end walls, with the way out for the game's door."""
    p = Ice('gate', 4); hole = lambda x, y: abs(x) < 1.40 and y < 3.60
    for a, b, c, d in ((-9, -1.2, 0, 5.42), (1.2, 9, 0, 5.42), (-1.2, 1.2, 3.5, 5.42)): quad(p, a, b, c, d, .280, JOINT * .8)
    laid(p, -9, 9, .31, 5.42, .300, 2.6, .52, .195, keep=lambda x, y: not hole(x, y) and (abs(x) < 8.75) and y < (SPRING + .1 + 1.8 * math.sqrt(max(0, 1 - (x / 4.4) ** 2)) if abs(x) < 4.4 else SPRING + .1 + 1.2 * math.sqrt(max(0, 1 - ((abs(x) - 6.85) / 1.85) ** 2)) if abs(x) > 5 else SPRING))
    for s in (-1, 1):
        laid(p, *sorted((s * 1.42, s * 1.86)), 0, .31, .300, 2.6, .52, .155); a, b = sorted((s * 1.86, s * 8.9)); p.run([(.36, 0, .6), (.36, .24, .8), (.335, .30, 1.4), (.30, .31, 1.2)], a, b, KERB * .75, 'LR')
        q = s * 1.2; aim(p, [(q, 0, .28), (q, 0, 0), (q, 3.5, 0), (q, 3.5, .28)], JOINT * .7, (0, 1.7, .1))
        for k in range(6): pier(p, s * 4.7, .78, .473 * k, .473 * (k + 1), .0, .42, k)
        p.wrap([(0, 2.56), (.04, 2.60, .8), (.05, 2.70, 1.2), (.0, 2.76, 1.5)], .78, .42, KERB, s * 4.7); quad(p, s * 4.7 - .30, s * 4.7 + .30, 2.75, SPRING, .42, JOINT)
    aim(p, [(-1.2, 3.5, .28), (1.2, 3.5, .28), (1.2, 3.5, 0), (-1.2, 3.5, 0)], JOINT * .5, (0, 1, .1))
    return p.done(.40, .34, dirt=.7)


def pier(p, x, w, y0, y1, z0, z1, k):
    t = blend(KERB, LIMEWASH, .45) * rng.uniform(.78, 1.08) * (.72 if y0 < .5 else 1); t = blend(t, WHITE, .35 * max(0, fuzz(x + k, y0 * 2, 3)) + .25 * (y0 < .3)); g = .010 + .012 * (k % 2)
    p.wrap([(-g - .012, y0 + .003, .6), (-g, y0 + .015, .85), (-g, y1 - .015, 1.0), (-g - .012, y1 - .002, 1.5)], w, z1 - z0, t, x, z0)


def frame():
    """Two piers, two pilasters and the ribs from wall to wall."""
    p = Ice('frame', 5)
    for s in (-1, 1):
        for turn in (0, 180):
            with p.moved((s * 4.7, 0, 0), (0, turn, 0)):
                p.wrap([(-.035, 0), (-.035, 2.7)], .78, .39, JOINT * .5)
                for k in range(6): pier(p, 0, .78, .46 * k, .46 * (k + 1), 0, .39, k)
                p.wrap([(0, 2.56), (.04, 2.60, .8), (.05, 2.70, 1.2), (.0, 2.76, 1.5)], .78, .39, KERB, top=1.0)
        with p.moved((s * IN, 0, 0), (0, -90 * s, 0)):
            for k in range(7): pier(p, 0, .60, .50 * k, .50 * (k + 1), -.02, .16, k)
            p.wrap([(0, 3.44), (.05, 3.50, .8), (.06, 3.60, 1.2), (.0, 3.66, 1.5)], .60, .16, KERB, top=1.0)
    def rib(cx, half, rise, n):
        at = lambda k, o: (cx + (half - o) * math.cos(PI * k / n), SPRING + (rise - o) * math.sin(PI * k / n)); c = (cx, 2.0, 0)
        for k in range(n):
            t = blend(KERB, LIMEWASH, .5) * rng.uniform(.8, 1.12); (a, b), (e, f), (g, h_), (i, j) = at(k, .20), at(k + 1, .20), at(k + 1, -.03), at(k, -.03)
            aim(p, [(a, b, -.225), (e, f, -.225), (e, f, .225), (a, b, .225)], t * .9, c)
            for z in (-.225, .225): aim(p, [(a, b, z), (e, f, z), (g, h_, z), (i, j, z)], t, (cx, 2.0, z * 40))
    rib(0, 4.42, 1.75, 17); rib(6.85, 1.87, 1.15, 9); rib(-6.85, 1.87, 1.15, 9)
    p.mat = 'walnut'
    for s in (-1, 1):  # icicles along the feet of the ribs
        for k in range(7): x = s * (3.0 + .17 * k) + rng.uniform(-.03, .03); spike(p, x, SPRING + (1.55) * math.sqrt(max(0, 1 - (x / 4.24) ** 2)) + .02, rng.uniform(-.15, .15), rng.uniform(.10, .42), .022)
        for k in range(4): x = s * (5.35 + .15 * k); spike(p, x, SPRING + .95 * math.sqrt(max(0, 1 - ((abs(x) - 6.85) / 1.67) ** 2)) + .02, rng.uniform(-.15, .15), rng.uniform(.08, .30), .018)
    return p.done(.40, .34, dirt=.6)


def bay():
    """A bay of the three barrels and of the walls that carry them."""
    p = Ice('bay', 6); Z = BAY / 2
    def barrel(cx, half, rise, m, n, s):
        at = lambda t, o=0.0: (cx + (half - o) * math.cos(t), SPRING + (rise - o) * math.sin(t)); eye = lambda z: (cx, 2.6, z)
        soot = lambda x, z: (.52 + .22 * fuzz(x * .4, z * .5, s)) * (1 - .35 * math.exp(-((x - cx) / (half * .35)) ** 2))
        for i in range(m):
            a, b = PI * i / m, PI * (i + 1) / m
            for z0, z1 in ((-Z, 0), (0, Z)): (x0, y0), (x1, y1) = at(a), at(b); aim(p, [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], JOINT * .55, eye((z0 + z1) / 2))
            for j in range(-1, n):
                w = 2 * Z / n; z0, z1 = max(-Z, -Z + (j + .5 * (i % 2)) * w) + .012, min(Z, -Z + (j + 1 + .5 * (i % 2)) * w) - .012
                if z1 - z0 < .1 or rng.random() < .012: continue
                (x0, y0), (x1, y1) = at(a + .05 * (b - a), .016), at(b - .05 * (b - a), .016); t = coat(z0 + cx, i * .33 + 1.6, s) * soot((x0 + x1) / 2, z0) * rng.uniform(.9, 1.1)
                aim(p, [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], [t * .95, t * 1.05, t * 1.05, t * .95], eye((z0 + z1) / 2))
    barrel(0, 4.42, 1.75, 19, 6, 4); barrel(6.85, 1.87, 1.15, 9, 6, 7); barrel(-6.85, 1.87, 1.15, 9, 6, 9)
    low = lambda z: 2.75 + .50 * (1 - (z / 2.4) ** 2) if abs(z) < 2.4 else 2.75
    for s in (-1, 1):
        for x, way in ((4.40, -1), (5.0, 1)):
            with p.moved((s * x, 0, 0), (0, 90 * s * way, 0)):
                n = 15; cut = [-2.4 + 4.8 * k / n for k in range(n + 1)]
                for a, b in zip([-Z] + cut, cut + [Z]):
                    if b - a > .01: p.face([(a, low(a) if abs(a) < 2.39 or abs(b) > 2.41 else 2.75, 0), (b, low(b), 0), (b, SPRING + .02, 0), (a, SPRING + .02, 0)], coat(a, 3.0, 4 + s) * .85)
                for k, (a, b) in enumerate(zip(cut, cut[1:])):  # bricks on edge round the arch
                    t = blend(coat(a, 3, 2), RED * rng.uniform(.8, 1.2), .6); g = .012; p.face([(a + g, low(a) + .004, .014), (b - g, low(b) + .004, .014), (b - g, low(b) + .21, .014), (a + g, low(a) + .21, .014)], [t * .85, t * .85, t * 1.15, t * 1.15])
        for a, b in zip(cut, cut[1:]): t = blend(coat(a, 3, 2), RED, .5) * .75; aim(p, [(s * 4.4, low(a), a), (s * 5.0, low(a), a), (s * 5.0, low(b), b), (s * 4.4, low(b), b)], t, (s * 4.7, 1, 0))
        for k in range(7): z = rng.uniform(-2.0, 2.0); spike(p, s * rng.choice((4.42, 4.98)), low(z) + .02, z, rng.uniform(.08, .36), .020)
    return p.done(.45, .36, dirt=.5)


def floor():
    p = Ice('floor', 7); X, Z = 3.0, BAY / 2
    p.face([(-X, 0, Z), (X, 0, Z), (X, 0, -Z), (-X, 0, -Z)], FLAGS * .35, False); n = 6
    for j in range(n):
        z1, z0 = Z - 2 * Z * j / n, Z - 2 * Z * (j + 1) / n; x = -X
        while x < X - .01:
            b = min(X, x + rng.uniform(.75, 1.35)); b = X if X - b < .45 else b; g = .012; t = FLAGS * rng.uniform(.66, 1.08); f = lambda u, v: blend(t, WHITE * .8, .9 * max(0, fuzz(u * .8, v * .8, 5) - .18)) * (.85 + .4 * fuzz(u * 1.3, v * 1.3, 2))
            q = [(x + g, z1 - g), (b - g, z1 - g), (b - g, z0 + g), (x + g, z0 + g)]; h = rng.uniform(.004, .009); p.face([(u, h, v) for u, v in q], [f(u, v) for u, v in q], False); x = b
    return p.done(.3, .5, dirt=.6)


def straw():
    """Thick straw, trodden: it kept the ice from the stone."""
    p = Ice('straw', 8); n = 13
    def rim(r, y): return [(r * (1 + .22 * math.sin(3.1 * k + r) + .1 * math.cos(5.3 * k)) * math.cos(k / n * math.tau) * 1.25, y, -r * (1 + .22 * math.sin(3.1 * k + r) + .1 * math.cos(5.3 * k)) * math.sin(k / n * math.tau)) for k in range(n)]
    e = p.add(rim(1.05, .010) + rim(.62, .019) + [(0, .021, 0)], [blend(HAY, FLAGS, .55) * rng.uniform(.30, .55) for _ in range(n)] + [HAY * rng.uniform(.28, .72) for _ in range(n)] + [HAY * .45], False)
    for k in range(n): l = (k + 1) % n; p.tie((e + k, e + l, e + n + l, e + n + k)); p.tie((e + n + k, e + n + l, e + 2 * n))
    for _ in range(210):
        a, r = rng.uniform(0, math.tau), 1.30 * rng.random() ** .42; u, v = r * math.cos(a) * 1.25, r * math.sin(a); q, l = rng.uniform(0, math.tau), rng.uniform(.14, .36); y = rng.uniform(.021, .027) if r < .9 else rng.uniform(.012, .02)
        c, s = math.cos(q), math.sin(q); f = [(u - s * .010, y, v + c * .010), (u + s * .010, y, v - c * .010), (u + c * l, min(.0295, y + rng.uniform(-.004, .006)), v + s * l)]; aim(p, f, HAY * rng.choice((.35, .6, .9, 1.2, 1.6)) * rng.uniform(.85, 1.15), (u, 3, v), False)
    return p.done(.2, .6, dirt=.4)


def channel():
    """A gutter for the meltwater, frozen over: 1.2 m along x."""
    p = Ice('channel', 9); X = .60; p.mat = 'glace'
    for s in (-1, 1):
        for k in range(3): a, b = -X + .4 * k + .006, -X + .4 * (k + 1) - .006; z0, z1 = sorted((s * .13, s * .25)); t = KERB * rng.uniform(.7, 1.0); p.face([(a, .026, z1), (b, .026, z1), (b, .026, z0), (a, .026, z0)], t); aim(p, [(a, .026, s * .13), (b, .026, s * .13), (b, .006, s * .11), (a, .006, s * .11)], t * .6, (0, .3, 0)); aim(p, [(a, .026, s * .25), (b, .026, s * .25), (b, 0, s * .26), (a, 0, s * .26)], t * .7, (0, .5, s * 4))
    p.grid([[(-X + .2 * i, .012, z) for i in range(7)] for z in (.13, 0, -.13)], lambda j, i: blend(DEEP, PALE, .25 + .8 * fuzz(i * .8, j * .9, 2) + .3 * (j != 1)), False)
    return p.done(.15, .5, dirt=.3)


# ---------------------------------------------------------------- walls of ice
def icewall(name, seed, rows, long=2.4, h=.46, thick=.88):
    """Sawn blocks in courses: rows [(from, to)] along x, one per course. Both sides are seen."""
    p = Ice(name, seed); p.mat = 'glace'; D = thick
    for j, (a, b) in enumerate(rows):
        n = max(1, round((b - a) / .80)); step = (b - a) / n; cuts = [a] + [a + step * k + (.16 if j % 2 else -.16) for k in range(1, n)] + [b]; above = rows[j + 1] if j + 1 < len(rows) else None
        for u, v in zip(cuts, cuts[1:]):
            covered = above and above[0] - .03 <= u and above[1] + .03 >= v; end = ('L' if u == a else '') + ('R' if v == b else '')
            cube(p, v - u - .012, h - .008, D + rng.uniform(-.06, .0), (u + v) / 2 + (0 if end else rng.uniform(-.004, .004)), h * (j + .5), rng.uniform(-.018, .018), 'FB' + end + ('' if covered else 'T'))
        beam(p, a + .06, b - .06, h * j, h * (j + 1) - (0 if j + 1 < len(rows) and rows[j + 1] == (a, b) else .05), -D / 2 + .07, D / 2 - .07, ABYSS * .6, 'TD')
        for s in (-1, 1):  # drips that froze on the way down
            for _ in range(2): spike(p, rng.uniform(a + .1, b - .1), h * (j + 1) + .004, s * (D / 2 - .004), rng.uniform(.08, .30), .017)
    a, b = rows[0]
    for s in (-1, 1):  # the foot has melted and frozen again
        n = round((b - a) / .2); q = [(a + (b - a) * i / n, rng.uniform(.03, .11), rng.uniform(.03, .12)) for i in range(n + 1)]
        for (x0, h0, o0), (x1, h1, o1) in zip(q, q[1:]): aim(p, [(x0, .004, s * (D / 2 + o0)), (x1, .004, s * (D / 2 + o1)), (x1, h1, s * (D / 2 - .03)), (x0, h0, s * (D / 2 - .03))], [PALE * .8, PALE * .8, WHITE, WHITE], (0, 3, s * 5))
    return p.done(.35, .38, dirt=.25)


# ---------------------------------------------------------------- what is in the ice
def guests():
    """She has held out her hand, he bows. The tray did not freeze in with him."""
    p = Ice('guests', 21); w, h, d, y0 = 3.6, 2.62, 1.40, .18; bed(p, w, d, y0, .36, 5); clear(p, w, h, d, y0, [(-1.62, -.62, .44), (-.60, .42, .44)])
    p.mat = 'walnut'; F = .40; z0 = -.70
    # the guest, looking to the left
    gown, skin_, hair = deep(rgb('#6a1d3c'), .50) * .62, deep(rgb('#8a7268'), .58) * .8, deep(rgb('#1c100c'), .6) * .6; x = .62
    rows = [(.10, .0, .66, .60, 1.0, .09), (.10, .10, .64, .58, .95, .09), (.085, .35, .55, .50, .95, .08), (.065, .60, .43, .39, 1.0, .065), (.035, .84, .28, .27, 1.05, .045), (.0, 1.01, .150, .165, 1.1, .02), (-.005, 1.08, .118, .135, 1.0, 0), (-.015, 1.18, .130, .150, 1.1, 0), (-.03, 1.30, .145, .165, 1.25, 0), (-.025, 1.36, .110, .175, 1.3, 0)]
    skin(p, [(x + a, F + b, z0, c, e, gown * t, f) for a, b, c, e, t, f in rows], 24, waves=8)
    for k, (q, r) in enumerate(((.86, .30), (.70, .40), (.52, .49))): p.pipe([(x + .05 + (r + .015) * math.cos(a), F + q + .035 * math.cos(5 * a) - .05, z0 + r * .92 * math.sin(a)) for a in (i / 15 * math.tau for i in range(16))], .017, gown * 1.8, 3)  # garlands on the skirt
    skin(p, [(x - .025, F + 1.355, z0, .108, .172, skin_), (x - .015, F + 1.405, z0, .062, .085, skin_ * 1.1), (x - .012, F + 1.44, z0, .045, .048, skin_), (x - .015, F + 1.50, z0, .042, .044, skin_)], 10)
    ball_(p, x - .035, F + 1.595, z0, .088, .112, .076, skin_, 10, 6); ball_(p, x + .020, F + 1.640, z0, .098, .098, .090, hair, 10, 5); ball_(p, x + .075, F + 1.735, z0, .070, .062, .066, hair * 1.3, 8, 5)
    p.pipe([(x - .125, F + 1.60, z0), (x - .138, F + 1.572, z0), (x - .118, F + 1.565, z0)], .010, skin_, 4)
    for k in range(5): a = -.9 + k * .45; p.stud(x - .065 + .02 * abs(a), F + 1.715 + .02 * math.cos(a), z0 + .07 * math.sin(a), .011, PALE, 1.0)   # something in her hair
    glove = deep(rgb('#c9c4b6'), .38)
    for s, pts in ((1, [(-.02, 1.335, .165), (-.10, 1.12, .235), (-.30, 1.11, .16), (-.43, 1.16, .10), (-.50, 1.15, .08)]), (-1, [(-.02, 1.335, -.165), (.02, 1.10, -.24), (-.06, .93, -.27), (-.10, .80, -.26)])): p.pipe([(x + a, F + b, z0 + c) for a, b, c in curve(pts, 2)], lambda t: .042 - .020 * t, glove, 6)
    with p.moved((x - .10, F + .74, z0 - .28), (0, 20, 12)):  # a closed fan
        p.pipe([(0, .08, 0), (.02, -.20, 0)], lambda t: .010 + .014 * t, gown * 2, 4)
    # the waiter, looking to the right and down
    coat_, shirt = deep(rgb('#101116'), .40) * .55, deep(rgb('#c9c4b6'), .45) * .7; x = -.80; q = lambda a, b, c: (x + a, F + b, z0 + c)
    for s in (-1, 1):
        p.pipe([q(a, b, c) for a, b, c in ((-.06, .94, s * .075), (-.01, .52, s * .085), (-.05, .10, s * .09))], lambda t: .088 - .034 * t, coat_, 8); p.pipe([q(a, b, c) for a, b, c in ((-.09, .04, s * .09), (.04, .035, s * .095), (.16, .022, s * .10))], lambda t: .046 - .020 * t, coat_ * .7, 6)
    spine = [Vector(v) for v in curve([(-.07, .90, 0), (-.02, 1.06, 0), (.14, 1.20, 0), (.33, 1.29, 0), (.41, 1.315, 0)], 2)]; rad = (.125, .13, .125, .125, .14, .155, .16, .13, .055); base = []
    for i, c in enumerate(spine):
        way = (spine[min(i + 1, len(spine) - 1)] - spine[max(i - 1, 0)]).normalized(); up = Vector((0, 0, 1)).cross(way); r = rad[i]
        base.append(p.add([q(*(c + up * math.cos(a) * r * .82 + Vector((0, 0, 1)) * math.sin(a) * r * 1.22)) for a in (k / 10 * math.tau for k in range(10))], [coat_ * (1.25 if math.cos(a) > 0 else .8) for a in (k / 10 * math.tau for k in range(10))]))
    for a, b in zip(base, base[1:]):
        for i in range(10): j = (i + 1) % 10; p.tie((a + i, a + j, b + j, b + i))
    for s in (-1, 1):  # the tails of his coat
        p.grid([[q(a - .11 - .02 * k, b, s * (.02 + .062 * k)) for k in (0, 1, 2)] for a, b in ((-.17, .44), (-.12, .62), (-.05, .85), (.0, 1.04))], lambda i, j: coat_ * (1.4 - .15 * j), back=True)
    ball_(p, x + .52, F + 1.305, z0, .098, .092, .074, skin_, 9, 5); ball_(p, x + .505, F + 1.345, z0, .100, .075, .080, hair, 9, 5); p.pipe([q(.405, 1.30, 0), q(.46, 1.30, 0)], .050, shirt, 8)
    p.pipe([q(*v) for v in curve([(.32, 1.27, -.16), (.26, 1.02, -.26), (.10, .96, -.10), (.02, .98, .02)], 2)], lambda t: .058 - .022 * t, coat_, 7); ball_(p, x + .02, F + .98, z0 + .03, .04, .035, .045, glove, 6, 4)
    hand = Vector((x + .42, F + .90, -.115))
    p.pipe([q(.32, 1.27, .16), q(.33, 1.08, .28), q(.36, .93, .40), tuple(hand - Vector((0, .004, .05)))], lambda t: .060 - .022 * t, coat_ * 1.2, 7); ball_(p, *hand, .042, .024, .060, glove * 1.5, 7, 4)
    for k in range(4): p.pipe([hand + Vector((-.030 + .02 * k, .004, .03)), hand + Vector((-.036 + .024 * k, .010, .085))], .0095, glove * 1.6, 4)
    # his tray, dry and polished, on our side; its rim is caught in the ice
    X, Y, Z = hand.x, hand.y + .034, .175; silver = rgb('#aeb6b8')
    with p.stand(X, Y, Z): p.turn([(.10, -.006, .5), (.185, .0, .7), (.215, .016, 1.4), (.208, .020, 1.6), (.180, .006, .9), (0, .006, 1.1)], silver, 20)
    with p.stand(X + .05, Y + .006, Z + .02): p.turn([(.034, 0, 1.2), (.030, .004, 1.3), (.004, .010), (.004, .085, 1.3), (.030, .100, 1.2), (.052, .128, 1.6), (.050, .128, 1.4)], blend(silver, PALE, .5), 9); p.turn([(.049, .118, 1.0), (0, .120, 1.2)], rgb('#c58a35'), 9)
    with p.moved((X - .085, Y + .012, Z + .045), (0, 24, 0)):  # a napkin, folded, with the keyhole of the hotel
        beam(p, -.055, .055, 0, .010, -.075, .075, CLOTH * 1.5); beam(p, -.052, .052, .010, .018, -.045, .072, CLOTH * 1.7)
        with p.moved((0, .0185, .03), (-90, 0, 0)): vk.keyhole(p, 0, 0, 0, .17, WINE * 1.4, CLOTH)
    return p.done(.40, .34, dirt=.25)


def supper():
    """A table laid for two. The candles are still burning, in the way that things do in ice."""
    p = Ice('supper', 22); w, h, d, y0 = 2.5, 1.86, 1.30, .16; bed(p, w, d, y0, .10, 4); clear(p, w, h, d, y0, [(-1.24, -.32, .46), (-.30, .54, .46)])
    p.mat = 'walnut'; F, z = .42, -.66; cloth_ = deep(rgb('#a9b4b4'), .66) * .8; wood = deep(rgb('#3a2216'), .45) * .5
    skin(p, [(0, F + .26, z, .60, .46, cloth_ * .7, .06), (0, F + .48, z, .55, .43, cloth_ * .9, .045), (0, F + .70, z, .50, .40, cloth_ * 1.2, .012), (0, F + .725, z, .49, .39, cloth_ * 1.5, 0), (0, F + .726, z, .001, .001, cloth_ * 1.3, 0)], 24, waves=7)
    p.pipe([(0, F, z), (0, F + .4, z)], .05, wood, 6)
    for s in (-1, 1):
        x = s * .80; ball_(p, x, F + .44, z, .19, .035, .19, deep(rgb('#6b1a22'), .4), 10, 4)
        for a, c in ((-1, -1), (1, -1), (-1, 1), (1, 1)): p.pipe([(x + a * .13, F + .43, z + c * .13), (x + a * .17, F, z + c * .16)], .016, wood, 5)
        p.pipe([(x + s * (.17 + .07 * math.sin(v)), F + .44 + .56 * math.sin(v) ** .7, z - .17 * math.cos(v)) for v in (k / 10 * PI for k in range(11))], .017, wood, 5); p.pipe([(x + s * (.16 + .04 * math.sin(v)), F + .44 + .40 * math.sin(v) ** .7, z - .09 * math.cos(v)) for v in (k / 8 * PI for k in range(9))], .011, wood, 4)
        with p.stand(s * .30, F + .728, z + .10): p.turn([(.05, 0), (.105, .012, 1.4), (.10, .012, 1.0), (0, .006, 1.2)], deep(PAGE, .3), 10)
        with p.stand(s * .19, F + .728, z - .10): p.turn([(.032, 0), (.005, .008), (.005, .09), (.036, .125, 1.4), (.030, .19, 1.7), (.026, .19, 1)], blend(MID, WHITE, .3), 7)
        with p.stand(s * .085, F + .728, z + .02):
            p.turn([(.055, 0), (.050, .012, 1.4), (.014, .03), (.020, .10, 1.3), (.010, .18), (.030, .20, 1.5), (.014, .215)], deep(BRASS_, .3), 8); p.turn([(.013, .20), (.013, .42, 1.2), (0, .425)], deep(CLOTH, .2) * 1.3, 6)
            p.turn([(0, .425), (.018, .455, 1.0), (.013, .50, 1.3), (0, .56, 1.6)], rgb('#e0a050'), 6)
    vk.bottle(p, .02, F + .728, z - .22, .34, deep(vk.GLASS[1], .3)); p.pipe([(-.02, F + .75, z + .20), (.09, F + .745, z + .24)], .006, deep(rgb('#2c4a34'), .2), 3); ball_(p, .12, F + .755, z + .25, .032, .024, .032, rgb('#7a2226'), 7, 4)
    return p.done(.35, .36, dirt=.25)


def clock():
    """The clock from the hall upstairs. It stopped at the same minute as all the others."""
    p = Ice('clock', 23); w, h, d, y0 = 1.18, 2.36, .88, 0; clear(p, w, h, d, y0, [(-.57, .30, .42)]); p.mat = 'walnut'
    wood, z, F = deep(rgb('#5a2f1c'), .42) * .6, -.46, .15
    with p.moved((0, F, z), (0, 0, -3)):
        p.wrap([(.02, 0), (.02, .07, 1.0), (0, .09, 1.5), (0, .44), (.02, .46, 1.4), (-.05, .50, 1.2)], .46, .15, wood); p.wrap([(0, .48), (0, 1.30, 1.0)], .32, .11, wood * .9); p.wrap([(-.05, 1.30, .7), (.02, 1.36, 1.5), (.02, 1.40, 1.2), (0, 1.41), (0, 1.82), (.03, 1.85, 1.5), (.03, 1.88, 1.2)], .44, .15, wood, top=1)
        p.plate(arch(.46, .20, 0, 1.87, 8, .16), .13, wood * 1.1); p.sweep(rect(.20, .62, 0, .92), [(0, .11), (0, .125, 1.5), (-.015, .112, 1)], wood, cap=False); quad(p, -.09, .09, .62, 1.22, .113, ABYSS * .5, False)
        p.pipe([(0, 1.20, .118), (.03, .80, .118)], .006, deep(BRASS_, .2), 3); p.face(disc(.055, 10, .032, .77, .120), deep(BRASS_, .15) * 1.3, False)
        ring_ = [(.155 * math.cos(a), 1.62 + .155 * math.sin(a)) for a in (k / 18 * math.tau for k in range(18))]; p.sweep(ring_, [(.02, .15), (.015, .175, 1.5), (0, .165, 1.0)], deep(BRASS_, .2), cap=False); p.face([(a, b, .158) for a, b in ring_], deep(PAGE, .15) * 1.4, False)
        for k in range(12): a = k / 12 * math.tau; p.stud(.128 * math.cos(a), 1.62 + .128 * math.sin(a), .1585, .008, ABYSS * .4, .1)
        for a, long, g in ((92.5, .080, .010), (120, .118, .007)): a = math.radians(a); c, s = math.cos(a), math.sin(a); p.face([(s * g, 1.62 - c * g, .161), (c * long, 1.62 + s * long, .161), (-s * g, 1.62 + c * g, .161), (-c * .02, 1.62 - s * .02, .161)], ABYSS * .3, False)
        for x in (-.20, 0, .20): p.globe(x, 1.92 + (.17 if not x else 0), .07, .032, deep(BRASS_, .3), 6, 4)
    return p.done(.35, .36, dirt=.25)


def runner(p, long, wide, high=.30, tone=OAK_):
    """A sledge: two runners shod with iron, slats, a drawing bar and its rope."""
    for s in (-1, 1):
        z = s * wide / 2; path = [(-long / 2, .035), (long * .30, .035), (long * .42, .07), (long * .49, .17), (long * .47, .28)]
        for (a, b), (c, d) in zip(path, path[1:]):
            for k in (-1, 1): aim(p, [(a, b, z + k * .028), (c, d, z + k * .028), (c - .02, d + .085, z + k * .028), (a - .01, b + .085, z + k * .028)], tone, (0, .2, z + k * 9))
            aim(p, [(a, b + .085, z - .028), (c - .01, d + .085, z - .028), (c - .01, d + .085, z + .028), (a, b + .085, z + .028)], tone * 1.4, (0, 5, z)); aim(p, [(a, b - .012, z - .036), (c + .012, d - .012, z - .036), (c + .012, d - .012, z + .036), (a, b - .012, z + .036)], FE_ * 1.3, (5, b - 1, z)); aim(p, [(a, b - .012, z + s * .036), (c + .012, d - .012, z + s * .036), (c, d + .008, z + s * .036), (a, b + .008, z + s * .036)], FE_ * 1.4, (0, .1, s * 9))
        for x in (-.36, 0, .28): beam(p, x * long - .035, x * long + .035, .11, high - .035, z - .026, z + .026, tone)
    for k in range(6): x = -long * .46 + k * long * .155; beam(p, x, x + .115, high - .035, high, -wide / 2 - .07, wide / 2 + .07, tone * rng.uniform(1.0, 1.35), '')
    p.pipe([(long * .47, .32, -wide / 2 - .05), (long * .47, .32, wide / 2 + .05)], .022, tone * 1.2, 6)
    p.pipe(curve([(long * .47, .32, -wide * .4), (long * .62, .10, -wide * .3), (long * .70, .022, .05), (long * .62, .12, wide * .3), (long * .47, .32, wide * .4)], 3), .012, ROPE, 4)


def flowers():
    """On a sledge by the door, ready to be fetched: a bridal bouquet."""
    p = Ice('flowers', 24); runner(p, 1.50, .66); w, h, d, y0 = .92, .86, .66, .30
    with p.moved((-.06, 0, d / 2)): clear(p, w, h, d, y0)
    p.mat = 'walnut'; k = random.Random(8); leaf_, c = rgb('#2f5a3c'), Vector((-.06, .75, .10))
    for i in range(9): a = i * 2.4; q = Vector((math.cos(a) * .05 * (i % 3), 0, math.sin(a) * .05 * (i % 3))); p.pipe([c + q * 2 + Vector((0, .02, 0)), c + q * .3 + Vector((.02, -.16, 0)), c + Vector((.05, -.30, 0)) - q * .9], .0065, leaf_ * k.uniform(.6, 1.1), 3)
    for i in range(15):  # roses, each with its fold of darker petals
        a, t = i * 2.4, math.sqrt((i + .5) / 15); q = c + Vector((math.cos(a) * .185 * t, .085 * (1 - t * t) + .03, math.sin(a) * .16 * t)); tone = rgb(k.choice(('#9a2630', '#c4636a', '#d9b0a8', '#8a1c2c', '#d8cbb8'))); r = k.uniform(.044, .060)
        with p.stand(q.x, q.y, q.z, (0, 0, math.degrees(a))): p.turn([(0, -r * .7, .5), (r * .9, -r * .3, .7), (r * 1.05, r * .25, 1.2), (r * .72, r * .35, .7), (r * .62, r * .62, 1.3), (r * .30, r * .5, .6), (0, r * .7, 1.2)], tone, 7)
    for i in range(11): a = i * 2.4 + 1; p.leaf(c.x + .15 * math.cos(a), c.y - .03, c.z + .13 * math.sin(a), .085, .13, .06, leaf_, math.degrees(math.atan2(math.cos(a), math.sin(a))))
    for s in (-1, 1): p.grid([[(c.x + .04 + s * (.02 + .02 * j) + .02 * math.sin(j * 2 + s), c.y - .18 - .055 * j, c.z + .05 + dx + .012 * math.cos(j * 2)) for dx in (-.012, .012)] for j in range(4, -1, -1)], lambda i, j: CLOTH * 1.3, back=True)
    return p.done(.30, .40, dirt=.2)


def sledge():
    p = Ice('sledge', 25); runner(p, 1.60, .70, .30, OAK_ * .9); p.mat = 'glace'
    cube(p, .66, .44, .62, -.36, .522, 0, kind=.6); cube(p, .62, .42, .60, .32, .512, .01, kind=.2, turn=4); cube(p, .64, .40, .56, -.12, .942, .0, kind=.9, turn=-7); p.mat = 'walnut'
    for x in (-.40,): p.pipe([(x, .30, .33), (x, .74, .325), (x + .02, 1.15, .27), (x + .02, 1.155, -.27), (x, .74, -.325), (x, .30, -.33)], .012, ROPE, 4)
    return p.done(.35, .36, dirt=.4)


# ---------------------------------------------------------------- water, tools, stores
def basin():
    """Where the meltwater gathers: 3.1 x 5.0 m, its kerb 0.28 high. The game draws the water at 0.17."""
    p = Ice('basin', 31); p.mat = 'glace'; X, Z, w = 1.55, 2.5, .28
    p.grid([[(-X + w + (2 * X - 2 * w) * i / 4, .02, Z - w - (2 * Z - 2 * w) * j / 6) for i in range(5)] for j in range(7)], lambda j, i: FLAGS * (.30 + .25 * fuzz(i, j, 2)), False)
    def kerb(long, n):
        for k in range(n):
            a, b = -long / 2 + long * k / n + .002, -long / 2 + long * (k + 1) / n - .002; t = blend(KERB * rng.uniform(.7, 1.05), WHITE, max(0, rng.uniform(-.25, .4)))
            p.run([(w, 0, .5), (w, .22, .8), (w - .03, .262, 1.35), (w - .06, .270, 1.3), (.05, .270, 1.05), (.01, .255, 1.3), (0, .22, .9), (0, .02, .5)], a, b, t)
    for s in (-1, 1):
        with p.moved((0, 0, s * (Z - w)), (0, 0 if s > 0 else 180, 0)): kerb(2 * X - .02, 4)
        with p.moved((s * (X - w), 0, 0), (0, 90 * s, 0)): kerb(2 * Z - 2 * w + .01, 6)
    for x, z, r, y in ((-.6, -1.5, .34, .20), (.55, -.6, .42, .22), (-.35, .75, .46, .215), (.70, 1.55, .26, .20), (.05, -1.9, .20, .19), (-.85, -.2, .18, .19)):  # what is left of blocks
        n = 7; k = [r * rng.uniform(.75, 1.15) for _ in range(n)]; c = lambda f, h: [(x + q * f * math.cos(i / n * math.tau), h, z - q * f * math.sin(i / n * math.tau)) for i, q in enumerate(k)]
        e = p.add(c(1.0, .06) + c(1.04, y - .03) + c(.86, y) + [(x, y + .012, z)], [DEEP] * n + [PALE] * n + [WHITE] * n + [blend(PALE, WHITE, .4)])
        for i in range(n):
            l = (i + 1) % n
            for o in (0, n): p.tie((e + o + i, e + o + l, e + o + n + l, e + o + n + i))
            p.tie((e + 2 * n + i, e + 2 * n + l, e + 3 * n))
    for _ in range(14): s = rng.choice((-1, 1)); spike(p, s * (X - w - .004), .25, rng.uniform(-2, 2), rng.uniform(.04, .09), .014)
    return p.done(.30, .40, dirt=.4)


def shelves():
    """Cakes for feasts that were put off, and never held."""
    p = Ice('shelves', 32); X, D = 2.1, .56; levels = (.12, .72, 1.28, 1.80); rime = lambda t, k=.35: blend(t, WHITE, k * .7)
    for x in (-X, -.70, .70, X): beam(p, x - .035, x + .035, 0, 2.22, D - .06, D, PINE * .8); beam(p, x - .030, x + .030, 0, 2.18, .02, .07, PINE * .6)
    for y in levels:
        for z0, z1 in ((.02, .27), (.285, .55)): beam(p, -X, X, y - .032, y, z0, z1, rime(PINE, .12), '')
        for k in range(9): spike(p, rng.uniform(-X, X), y - .028, D - .005, min(y - .04, rng.uniform(.03, .14)), .011)
    beam(p, -X, X, 2.15, 2.19, .02, D - .02, PINE * .7, 'T')
    p.wrap([(-.01, 2.18, .7), (.02, 2.20, 1.1), (.02, 2.25, 1.5), (-.02, 2.27, 1.3)], 2 * X + .07, D, PINE, top=1.1)
    def cake(x, y, z, tiers, tone, trim, r=.20):
        with p.stand(x, y, z):
            p.turn([(r * .5, 0), (r * 1.25, .02, 1.5), (r * 1.2, .03, 1.4), (0, .03)], STEEL_, 12); h = .03
            for k in range(tiers):
                q = r * (1 - .30 * k); p.turn([(q, h, .7), (q, h + .10, 1.1), (q * .96, h + .115, 1.4), (0, h + .117, 1.3)], tone, 12); h += .115
                for i in range(8): a = i / 8 * math.tau; p.stud(q * .92 * math.cos(a), q * .92 * math.sin(a), h - .003, .014, trim, 1.2)
        return y + h
    top = cake(-1.40, levels[1], .29, 3, rime(rgb('#cfc6b4'), .4), WHITE);
    for s in (-1, 1): p.pipe([(-1.40 + s * .012, top, .29), (-1.40 + s * .014, top + .055, .29)], .009, BLACK if s > 0 else WHITE, 5); ball_(p, -1.40 + s * .014, top + .066, .29, .010, .012, .010, rgb('#a98a80'), 5, 3)  # a pair on top
    cake(-.35, levels[1], .28, 1, rime(rgb('#5a2f24'), .25), WHITE, .22); cake(.30, levels[1], .30, 2, rime(rgb('#b9848a'), .35), rgb('#8a1c2c'), .19); cake(1.38, levels[2], .29, 2, rime(rgb('#b9b48a'), .4), WHITE, .20)
    for x, r, t in ((.98, .12, '#8e2a1e'), (1.34, .14, '#c2913a'), (1.74, .11, '#6d7a34')):  # jellies out of their moulds
        with p.stand(x, levels[1], .30): p.turn([(r * 1.2, 0, 1.2), (r * 1.2, .012, 1.5), (r, .013, .8), (r * .9, .09, 1.2), (r * .62, .10, 1.5), (r * .55, .17, 1.2), (r * .2, .185, 1.5), (r * .22, .13, .6), (0, .13, .6)], rime(rgb(t), .22), 12, flute=.06)
    x = -1.95
    while x < .62:
        if abs(x + .70) > .08 and rng.random() < .74: vk.bottle(p, x, levels[2], rng.uniform(.20, .42), rng.uniform(.29, .37), rime(vk.glassy(), rng.uniform(.0, .28)), sides=5)
        x += .125
    for x, h, t in ((-1.8, .22, '#8a9296'), (-1.45, .28, '#7e6a50'), (-1.05, .18, '#8a9296'), (.95, .25, '#7e8a8f'), (1.35, .20, '#7e6a50'), (1.78, .26, '#8a9296')):  # tins and tubs with lids
        with p.stand(x, levels[0], .30): p.turn([(h * .52, 0, .6), (h * .55, h, 1.1), (h * .60, h, 1.4), (h * .60, h + .03, 1.4), (h * .1, h + .045, 1.2), (h * .1, h + .08, 1.5), (0, h + .085, 1.4)], rime(rgb(t), .2), 11)
    for x in (-.35, .30):  # crates of bottles below
        beam(p, x - .28, x + .28, levels[0], levels[0] + .22, .08, .50, PINE * 1.1, 'BDT')
        for k in range(8): vk.bottle(p, x - .20 + .133 * (k % 4), levels[0] + .02, .19 + .19 * (k // 4), .31, rime(vk.glassy(), .2), sides=5)
    for x, n in ((-1.5, 3), (.0, 4), (1.2, 3)):  # flat fish on ice, wrapped butter
        for k in range(n): t = rime(CLOTH, rng.uniform(.1, .6)); a = x + k * .24; beam(p, a - .09, a + .09, levels[3], levels[3] + rng.uniform(.09, .15), .14, .44, t)
    for x, r in ((-.45, .16), (.95, .13), (1.88, .10)): ball_(p, x, levels[3] + r * .8, .30, r, r * .85, r, rime(rgb('#b0834a'), .5), 9, 5)
    return p.done(.26, .30, dirt=.4)


def parcels():
    """Hung in a row on numbered hooks, as in a cloakroom. Whoever left them here got a brass tag for each."""
    p = Ice('parcels', 33); X, y, z = 2.35, 2.28, .52
    beam(p, -X, X, 2.46, 2.50, .0, .70, PINE, ''); p.pipe([(-X, y, z), (X, y, z)], .020, blend(FE_, BRASS_, .35) * 1.2, 7)
    for x in (-2.2, -.74, .74, 2.2): p.pipe([(x, y, z), (x, y + .19, z)], .012, FE_, 5); p.face([(x - .02, 2.46, .60), (x + .02, 2.46, .60), (x + .02, 2.06, .02), (x - .02, 2.06, .02)][::-1], PINE * .7); beam(p, x - .025, x + .025, 2.02, 2.46, .0, .05, PINE * .8)
    for x, w, h, t in ((-1.7, .5, .22, '#6b4a3a'), (-1.0, .38, .30, '#4a5a5e'), (.1, .42, .20, '#7d6a4c'), (1.2, .55, .26, '#5a3a3c')):  # hat boxes above
        with p.stand(x, 2.50, .36): p.turn([(w * .48, 0, .6), (w * .48, h * .7), (w * .51, h * .7, 1.3), (w * .51, h, 1.3), (0, h, 1.2)], blend(rgb(t), WHITE, .15), 12)
    for k in range(10):
        x = -2.07 + k * .46; p.pipe([(x, y + .03, z - .01), (x, y + .015, z + .028), (x, y - .06, z + .02), (x, y - .12, z)], .007, STEEL_, 4)
        if k == 6: p.pipe([(x - .20, y - .20, z), (x - .04, y - .13, z), (x, y - .115, z), (x + .04, y - .13, z), (x + .20, y - .20, z)], .011, PINE, 5); tag(p, x, y - .20, z + .03); continue   # this one has been collected
        long, r, t = (1.42, 1.24, 1.55, 1.10, 1.46, .86, 0, 1.38, 1.50, 1.20)[k], (.17, .15, .18, .155, .17, .13, 0, .165, .18, .15)[k], blend((CLOTH, rgb('#8a7554'), rgb('#8f8a80'))[k % 3] * rng.uniform(.62, .95), WHITE, rng.uniform(.02, .20)); s = rng.uniform(-.015, .015)
        with p.moved((x, y - .10, z), (0, rng.uniform(-14, 14), 0)):
            prof = [(.0, .018), (.05, .050), (.09, r * .78), (.16, r * 1.08), (.38, r * 1.0), (long * .52, r * .90), (long * .78, r * .98), (long * .94, r * .78), (long, r * .22)]
            limb(p, [(s * i, -b, 0, c) for i, (b, c) in enumerate(prof)], t, 9, .06, .74)
            for b in (.34, long * .55, long * .80):  # string
                q = float(np.interp(b, [a for a, _ in prof], [c for _, c in prof])) * 1.05; o = s * float(np.interp(b, [a for a, _ in prof], range(len(prof)))); c = [(o + q * math.cos(a), -b, q * .75 * math.sin(a)) for a in (i / 7 * math.tau for i in range(7))]; p.pipe(c + c[:2], .0065, ROPE, 3)
            p.pipe([(0, -.13, r * .80), (s * 6, -long * .5, r * .72), (s * 8, -long * .93, r * .60)], .006, ROPE, 3)
        tag(p, x + .03, y - .30, z + r * .82)
    return p.done(.30, .32, dirt=.5)


def tag(p, x, y, z):
    p.pipe([(x - .02, y + .18, z - .03), (x, y + .03, z + .004)], .003, ROPE, 3); p.sweep([(x + a, y + b) for a, b, _ in disc(.034, 9)], [(0, z), (-.004, z + .007, 1.5)], BRASS_, cap=1.1); p.stud(x, y + .020, z + .008, .005, BLACK, .2)


def tools():
    """Saws, tongs and pikes on their hooks."""
    p = Ice('tools', 34); X = 1.95
    for y in (1.30, 2.12): beam(p, -X, X, y - .06, y + .06, 0, .045, PINE, 'BD')
    def saw(x, y, long, tilt):
        with p.moved((x, y, .062), (0, 0, tilt)):
            n = 15; teeth = sum([[(-.105 + .030 * (k / n), -long * k / n), (-.150 + .030 * (k / n), -long * (k + .5) / n)] for k in range(n)], []); p.plate([(.07, 0), *teeth, (-.05, -long), (.02, -long - .03)], .007, blend(STEEL_, vk.RUST, .15))
            p.pipe([(0, -.05, .012), (0, .20, .015)], .016, FE_, 5); p.pipe([(-.17, .21, .018), (.17, .21, .018)], .021, OAK_ * 1.5, 7)
    saw(-1.55, 1.98, 1.35, 0); saw(-1.12, 1.98, 1.20, 2); saw(1.62, 1.98, 1.45, -1)
    def tongs(x, y, s):
        for k in (-1, 1):
            p.pipe([(x + k * a * s, y - b * s, .075 + .012 * k) for a, b in ((.075, -.02), (.11, .05), (.06, .16), (0, .26), (-.12, .36), (-.19, .50), (-.17, .64), (-.10, .68))], lambda t: (.014 - .006 * t) * s, FE_ * 1.4, 5)
        p.stud(x, y - .26 * s, .09, .022 * s, STEEL_, .7); p.pipe([(x - .075 * s, y + .02 * s, .07), (x, y + .07 * s, .075), (x + .075 * s, y + .02 * s, .07)], .012 * s, FE_ * 1.4, 5)
    tongs(-.55, 2.06, 1.0); tongs(-.02, 2.06, .8); tongs(.48, 2.06, 1.1)
    for x, tip in ((.98, 1), (1.22, 0)):  # pikes
        p.pipe([(x, .10, .10), (x + .02, 2.52, .075)], .017, OAK_ * 1.4, 6); p.pipe([(x + .02, 2.50, .075), (x + .02, 2.74, .075)], lambda t: .020 * (1.05 - t), STEEL_, 5)
        if tip: p.pipe([(x + .02, 2.56, .075), (x + .10, 2.60, .08), (x + .13, 2.52, .085), (x + .11, 2.46, .085)], lambda t: .013 * (1.1 - .8 * t), STEEL_, 5)
    for x in (-1.55, -1.12, -.55, -.02, .48, 1.62): p.pipe([(x, 2.16, .04), (x, 2.14, .13), (x, 2.18, .14)], .008, FE_, 4)
    p.wrap([(0, .0, .6), (0, .30, 1.0), (-.01, .32, 1.4)], .62, .40, PINE * .9, -.35, .02); p.face([(-.64, .27, .40), (-.06, .27, .40), (-.06, .27, .04), (-.64, .27, .04)], HAY * .6); vk.strands(p, -.35, .28, .22, .25, .15, 24, HAY * 1.2)
    for k in range(3): x = -.52 + .16 * k; p.pipe([(x, .20, .2), (x + .04, .62 + .05 * k, .16 - .05 * k)], .015, OAK_ * 1.6, 5); p.pipe([(x - .02, .64 + .05 * k, .15 - .05 * k), (x + .11, .60 + .05 * k, .17 - .05 * k)], .018, STEEL_, 5)
    return p.done(.24, .32, dirt=.6)


def chute():
    """From the yard above. Tonight only snow has come down."""
    p = Ice('chute', 35); w = .50
    p.mat = 'glow-cold'; quad(p, -.44, .44, 2.62, 3.36, .325, WHITE, False); p.mat = 'walnut'
    for a, b, c, d in ((-.58, .58, 3.36, 3.50), (-.58, .58, 2.46, 2.62), (-.58, -.44, 2.62, 3.36), (.44, .58, 2.62, 3.36)): beam(p, a, b, c, d, .28, .44, OAK_ * 1.1, 'B')
    for k in range(4): x = -.30 + .2 * k; p.pipe([(x, 2.62, .37), (x, 3.36, .37)], .012, FE_, 5)
    for s in (-1, 1):  # flaps, open
        with p.moved((s * .56, 2.99, .44), (0, -s * 62, 0)): beam(p, *sorted((0, s * .50)), -.38, .38, -.02, .02, PINE * .8, ''); beam(p, *sorted((.03 * s, s * .46)), .16, .22, .02, .035, FE_)
    a, b = Vector((0, 2.56, .40)), Vector((0, .70, 1.86)); way = (b - a).normalized(); up = Vector((1, 0, 0)).cross(way); up = up if up.y > 0 else -up; at = lambda x, t, h: tuple(a.lerp(b, t) + Vector((x, 0, 0)) + up * h)
    for k in range(4): x0, x1 = -w + .25 * k + .004, -w + .25 * (k + 1) - .004; aim(p, [at(x0, 0, 0), at(x1, 0, 0), at(x1, 1, 0), at(x0, 1, 0)], [blend(STEEL_, FE_, .4) * f for f in (.7, .7, 1.2, 1.2)], (0, 9, 6)); aim(p, [at(x0, 0, -.05), at(x1, 0, -.05), at(x1, 1, -.05), at(x0, 1, -.05)], PINE * .5, (0, -9, 0))
    for s in (-1, 1):
        x = s * w
        for q, side in ((x, -s), (x + s * .05, s)): aim(p, [at(q, 0, -.05), at(q, 1, -.05), at(q, 1, .24), at(q, 0, .24)], PINE * rng.uniform(.8, 1.0), (side * 20, 1.5, 1))
        aim(p, [at(x, 0, .24), at(x, 1, .24), at(x + s * .05, 1, .24), at(x + s * .05, 0, .24)], PINE * 1.3, (0, 9, 6)); aim(p, [at(x, 1, -.05), at(x, 1, .24), at(x + s * .05, 1, .24), at(x + s * .05, 1, -.05)], PINE * 1.1, (0, 1, 9))
        for t in (.30, .72): c = at(x + s * .025, t, -.05); beam(p, c[0] - .04, c[0] + .04, 0, c[1], c[2] - .04, c[2] + .04, OAK_)
    for t in (.72,): c = at(0, t, -.05); beam(p, -w, w, c[1] * .45, c[1] * .45 + .07, c[2] - .03, c[2] + .03, OAK_)
    # snow: a tongue in the trough, a heap under it, a dusting on the stones
    p.grid([[at(x * (1 if j else .7), t, .015 + .10 * h * (1 + .5 * fuzz(j, x * 9, 3))) for x, h in ((-.49, .2), (-.25, .8), (0, 1.1), (.25, .7), (.49, .15))] for j, t in enumerate((1.02, .85, .6, .35, .12, 0))], lambda i, j: blend(PALE, WHITE, .35 + .3 * (j in (1, 2, 3)) + .9 * fuzz(i * .9, j * .8, 6)) * .84)
    n, m = 15, 5; e = []
    for i in range(m + 1):
        f = i / m; r = 1 - f; e.append(p.add([(1.0 * r * (1 + .14 * math.sin(2.7 * k)) * math.cos(k / n * math.tau), .012 + .52 * (1 - r ** 1.5) ** 1.3 + (.02 * fuzz(k, i, 4) if r else 0), 1.98 - .72 * r * (1 + .14 * math.sin(2.7 * k)) * math.sin(k / n * math.tau)) for k in range(n)], [blend(WHITE, PALE, .75 * (1 - f) + .8 * fuzz(k * .7, i * .9, 2)) * .86 for k in range(n)]))
    for u, v in zip(e, e[1:]):
        for k in range(n): l = (k + 1) % n; p.tie((u + k, u + l, v + l, v + k))
    p.mat = 'glace'; cube(p, .46, .34, .40, .34, .34, 2.02, 'FBLRT', .5, 28); p.mat = 'walnut'   # the last block that came down
    for _ in range(26): q, r = rng.uniform(0, math.tau), rng.uniform(1.0, 1.6); u, v, o = r * math.cos(q) * 1.0, 1.98 + .72 * r * math.sin(q), rng.uniform(.03, .11); v = max(.5, v); aim(p, [(u + o * 1.6 * math.cos(g), .016, v + o * math.sin(g)) for g in (i / 6 * math.tau for i in range(6))], WHITE * rng.uniform(.7, 1), (u, 5, v), False)
    for k in range(9): spike(p, -.5 + .125 * k, 2.47, .43, rng.uniform(.08, .34), .017)
    return p.done(.35, .38, dirt=.3)


def sawing():
    """Work broken off: the saw still stands in the block."""
    p = Ice('sawing', 36)
    for x in (-.52, .52):
        for s in (-1, 1): p.pipe([(x, .018, s * .34), (x, .62, s * .06)], .030, OAK_ * 1.2, 4)
        beam(p, x - .045, x + .045, .46, .56, -.36, .36, PINE, '')
    beam(p, -.52, .52, .20, .26, -.03, .03, OAK_)
    p.mat = 'glace'; cube(p, .80, .50, .54, -.31, .815, 0, kind=.15); cube(p, .56, .50, .54, .385, .815, 0, kind=.8); beam(p, .09, .108, .58, .82, -.25, .25, ABYSS, 'TD'); p.mat = 'walnut'
    with p.moved((.099, 1.30, .02), (0, 90, 4)):
        for turn in (0, 180):
            with p.moved(rot=(0, turn, 0)): s = 1 if not turn else -1; pts = [(.07 * s, 0), (-.11 * s, -.02), (-.10 * s, -.66), (.05 * s, -.68)]; p.face([(a, b, .003) for a, b in pts][::(1 if sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(pts, pts[1:] + pts[:1])) > 0 else -1)], blend(STEEL_, FE_, .2))
        p.pipe([(-.02, -.03, 0), (-.02, .22, 0)], .016, FE_, 5); p.pipe([(-.20, .23, 0), (.16, .23, 0)], .022, OAK_ * 1.6, 7)
    for _ in range(26): u, v, o = rng.uniform(-.5, .7), rng.uniform(-.35, .5), rng.uniform(.03, .10); aim(p, [(u + o * math.cos(g), .022, v + o * math.sin(g)) for g in (i / 5 * math.tau for i in range(5))], WHITE * rng.uniform(.6, .9), (u, 5, v), False)
    return p.done(.30, .36, dirt=.4)


def lamp():
    """An iron lantern with blue glass, grown over with ice. Origin where its chain meets the vault."""
    p = Ice('lamp', 37)
    for k in range(8): a = 90 * (k % 2); q = -.02 - k * .108; o = .017; p.pipe([(o * math.cos(math.radians(a)) * math.cos(g), q - .045 + .058 * math.sin(g), o * math.sin(math.radians(a)) * math.cos(g)) for g in (i / 5 * math.tau for i in range(6))], .0065, FE_ * 1.3, 3)
    with p.stand(0, -1.46, 0):
        p.turn([(0, .60), (.03, .59), (.05, .55, 1.4), (.17, .46, 1.0), (.19, .44, 1.5), (.13, .43, .6)][::-1], FE_ * 1.2, 8); p.turn([(0, -.03), (.05, -.02), (.12, .02), (.15, .05, 1.4), (.12, .065, 1.2), (0, .066)], FE_ * 1.2, 8)
        p.mat = 'glow-cold'; p.turn([(.085, .066), (.115, .16), (.115, .33), (.09, .43)], WHITE, 8); p.mat = 'walnut'
    for k in range(4): a = k * PI / 2 + PI / 4; c, s = math.cos(a), math.sin(a); p.pipe([(c * .14, -1.40, s * .14), (c * .145, -1.20, s * .145), (c * .15, -1.02, s * .15)], .008, FE_ * 1.3, 4)
    for k in range(7): a = k * .9; spike(p, .165 * math.cos(a), -1.01, .165 * math.sin(a), rng.uniform(.06, .20), .013)
    for k in range(4): a = k * 1.6; spike(p, .10 * math.cos(a), -1.43, .10 * math.sin(a), rng.uniform(.08, .20), .014)
    return p.done(.20, .4, dirt=.3)


def lantern():
    """The warm one, by the way out: a stable lantern on a cask, and gloves that somebody took off."""
    p = Ice('lantern', 38)
    with p.stand(0, 0, 0): vk.cask(p, .34, .86, OAK_ * 1.3, 13, (.10, .28, .72, .90), 5)
    y = .83
    with p.stand(0, y, 0):
        p.turn([(.125, 0, .7), (.125, .05, 1.2), (.10, .07, 1.4), (.0, .071)], blend(FE_, BRASS_, .4), 10); p.turn([(.10, .29), (.115, .30, 1.4), (.07, .37, 1.1), (.05, .38, .8), (.055, .43, 1.4), (0, .45, 1.3)], blend(FE_, BRASS_, .4), 10)
        p.mat = 'glow-lamp'; p.turn([(.07, .075), (.092, .13), (.092, .22), (.075, .29)], PAGE, 9); p.mat = 'walnut'
    for k in range(4): a = k * PI / 2 + .4; p.pipe([(.105 * math.cos(a), y + .06, .105 * math.sin(a)), (.105 * math.cos(a), y + .30, .105 * math.sin(a))], .006, FE_ * 1.3, 4)
    p.pipe([(.11 * math.cos(a), y + .36 + .20 * math.sin(a), 0) for a in (k / 8 * PI for k in range(9))], .006, FE_ * 1.4, 4)
    for s in (-1, 1): ball_(p, .10 + .07 * s, y + .018, .22, .045, .018, .07, CLOTH * .7, 7, 4)
    return p.done(.30, .32, [((0, y + .2, .22), WARM, 1.2, .8)], dirt=.6)


# ---------------------------------------------------------------- the plan; footprints as (x0, x1, z0, z1) round the origin
FOOT = {'icewall_a': [(-1.2, 1.2, -.46, .46)], 'icewall_b': [(-1.2, 1.2, -.46, .46)], 'icestack': [(-.6, .6, -.46, .46)], 'guests': [(-1.8, 1.8, -1.40, .40)], 'supper': [(-1.25, 1.25, -1.30, .12)], 'clock': [(-.59, .59, -.88, .04)],
        'flowers': [(-.76, .80, -.42, .42)], 'sledge': [(-.80, .84, -.43, .43)], 'basin': [(-1.55, 1.55, -2.5, 2.5)], 'shelves': [(-2.15, 2.15, 0, .60)], 'parcels': [(-2.40, 2.40, 0, .74)], 'tools': [(-1.95, 1.95, 0, .43)],
        'chute': [(-.95, .95, .30, 2.60)], 'sawing': [(-.75, .75, -.40, .40)], 'lantern': [(-.36, .36, -.36, .36)]}
PIERS = [BAY * k for k in (1, 2, 3, 4)]
nave = lambda x: SPRING + 1.75 * math.sqrt(1 - (x / 4.42) ** 2)
aisle = lambda x: SPRING + 1.15 * math.sqrt(1 - ((abs(x) - 6.85) / 1.87) ** 2)
BASINS = (9.5, 17.2)


def plan():
    placed, solid = [], []

    def put(piece, x, d, turn=0, y=0.0):
        a = math.radians(turn); placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            xs, zs = zip(*[(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)])
            solid.append({'minX': round(max(-IN, min(xs)), 3), 'maxX': round(min(IN, max(xs)), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    # Shell.
    for k in range(5):
        d = BAY * (k + .5); put('bay', 0, d, 180 * (k % 2))
        for i in (-1, 0, 1): put('floor', 6 * i, d, 180 * ((i + k) % 2))
        put('wall_a', -9, d, 90); put('wall_a' if k < 4 else 'wall_b', 9, d, -90)   # the niche only where nothing stands before it
    put('gate', 0, 0, 180); put('gate', 0, L, 0)
    for k, d in enumerate(PIERS): put('frame', 0, d, 180 * (k % 2))
    block(-9, -IN, 0, L); block(IN, 9, 0, L)
    for s in (-1, 1):
        for d0, d1 in ((0, T), (L - T, L)): block(*sorted((s * 1.5, s * IN)), d0, d1)
        for d0, d1 in ((T, .42), (L - .42, L - T)): block(s * 4.7 - .39, s * 4.7 + .39, d0, d1)
        for d in PIERS: block(s * 4.7 - .39, s * 4.7 + .39, d - .39, d + .39); block(*sorted((s * 8.54, s * IN)), d - .3, d + .3)
    # The maze. On the lines of the piers:
    put('icewall_a', -4.7, 7.21, 90); put('clock', -5.14, 9.01, -90); put('icestack', -4.7, 10.20, 90)
    put('icewall_b', 4.7, 7.21, -90); put('icewall_a', 4.7, 9.61, 90)
    put('icewall_b', -4.7, 18.41, 90)
    put('icewall_a', 4.7, 18.41, -90); put('icewall_b', 4.7, 20.81, 90)
    # across the nave, left of the first basin and right of the second:
    put('supper', -2.97, 7.2); put('icewall_b', -3.03, 8.97, 180)
    put('guests', 3.46, 14.98); put('icewall_a', 2.98, 16.95)
    # loose ones
    put('icestack', 7.75, 23.0, 0); put('icestack', 8.1, 16.0, 0); put('icestack', -7.9, 16.0, 180); put('icestack', 2.45, 22.6, 90); put('icestack', -3.6, 26.9, 0)
    put('flowers', 3.05, 4.45, -22); put('sledge', 3.0, 18.9, 12); put('sledge', -6.7, 23.9, 78)
    for d in BASINS: put('basin', 0, d, 180 * (d > 12))
    # Along the walls.
    put('tools', -IN, 8.75, 90); put('shelves', IN, 8.4, -90); put('parcels', IN, 19.6, -90); put('chute', -9, 20.75, 90); put('sawing', 6.6, 24.9, 8); put('lantern', 2.75, 26.6, 30)
    # Lamps, gutters, straw.
    for x, d in ((-3.0, 4.2), (3.0, 11.2 - 1.4), (3.1, 13.3), (-3.1, 15.6), (-3.0, 20.6)): put('lamp', x, d, 40 * d, nave(x) - .02)
    for x, d in ((-6.85, 8.6), (6.85, 8.0), (6.85, 19.0), (6.85, 25.2)): put('lamp', x, d, 40 * d, aisle(x) - .02)
    for x, d, a in ((2.15, 8.0, 0), (3.35, 8.0, 0), (-2.15, 17.6, 0), (-3.35, 17.6, 0), (-5.75, 13.4, 0), (-4.55, 13.4, 0), (-3.35, 13.4, 0), (-2.15, 13.4, 0), (2.15, 20.4, 0)): put('channel', x, d, a)
    k = random.Random(4)
    for x, d in ((-1.2, 5.2), (1.6, 5.9), (-3.4, 5.9), (-6.6, 3.4), (-6.9, 5.6), (-6.4, 7.6), (-6.9, 10.6), (-6.6, 12.4), (3.1, 6.6), (2.9, 9.4), (3.3, 11.6), (.4, 13.3), (-1.7, 12.6), (2.6, 13.6), (6.9, 5.4), (6.6, 7.9), (7.0, 10.6), (6.3, 13.0), (6.9, 15.6), (6.4, 17.8), (6.7, 20.6),
                 (6.9, 23.2), (-3.0, 11.0), (-3.0, 15.0), (-2.8, 17.6), (-3.2, 20.2), (-6.6, 17.0), (-5.6, 22.6), (-2.6, 22.8), (.2, 21.6), (.4, 25.3), (3.6, 23.6), (-4.4, 24.9), (4.4, 25.8), (-1.6, 3.2), (6.0, 2.4), (-6.0, 1.6)): put('straw', x, d, k.uniform(0, 360))
    wardrobes = [{'x': -IN + .68, 'z': -2.7, 'rotY': 1.5708}, {'x': IN - .68, 'z': -13.4, 'rotY': -1.5708}, {'x': -IN + .68, 'z': -25.9, 'rotY': 1.5708}]
    dressers = [{'x': IN - .56, 'z': -2.8, 'rotY': -1.5708}, {'x': -IN + .56, 'z': -13.4, 'rotY': 1.5708}]
    ice = '#bfe4ff'
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r} for x, d, y, c, i, r in (
        (-2.0, 4.2, 3.4, ice, 1.05, 13), (3.0, 9.6, 3.3, ice, 1.0, 11), (3.0, 12.6, 3.2, ice, 1.05, 11), (-6.9, 8.8, 3.2, ice, 1.0, 10), (-4.6, 16.4, 3.4, ice, 1.05, 12), (-6.3, 20.9, 2.7, ice, 1.0, 9), (6.9, 18.6, 3.2, ice, 1.2, 13), (2.3, 26.2, 1.7, '#ffb45a', 1.7, 13))]
    boxes = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    water = [{'x': 0, 'z': -d, 'width': 2.6, 'length': 4.5, 'y': .17, 'color': '#0b2733'} for d in BASINS]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': [], 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -13.35}, 'lights': lights, 'water': water}, boxes


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); start_at = lib.cell(0, -1); end = lib.cell(0, -L + 1); seen = flood(room >= .4, start_at)
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * k, s['z'] + math.cos(s['rotY']) * k) for g, k in (('wardrobes', 1.25), ('dressers', 1.1)) for s in layout[g]]
    r = {'exit reached': bool(seen[end]), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free but unreached cells': int(((room >= .4) & ~seen).sum())}
    free = []
    for g, wide_, back, deep_ in (('wardrobes', 1.0, .66, 1.4), ('dressers', 1.1, .54, 1.3)):
        for s in layout[g]: c, n = math.cos(s['rotY']), math.sin(s['rotY']); pts = [(s['x'] + n * (back + v) + c * u, s['z'] + c * (back + v) - n * u) for u in np.linspace(-wide_, wide_, 9) for v in np.linspace(.05, deep_, 9)]; free.append(round(float(clearance(*zip(*pts), boxes).min()), 2))
    r['smallest clearance in the free zones before wardrobes and dressers'] = free
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide); r['exit on the 2.2 m network'] = bool(wide[lib.cell(0, -L + 2)])
    far = {tuple(c): float(min(np.hypot(*(spots - c).T)) * STEP) for c in np.argwhere(seen)}; worst = max(far, key=far.get); r['farthest open spot from a 2.2 m wide way (m, where)'] = [round(far[worst], 2), lib.spot_of(worst)]
    lost, where = 0, None; ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::4]:
        close = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = seen & ~close; begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut):
            q = float(np.hypot(*(cut - c).T).max()) * STEP - 1.15
            if q > lost and q < 14: lost, where = q, lib.spot_of(c)
    r['deepest dead end (m)'] = [round(lost, 2), where]
    # how many separate ways: shut one of the four lanes beside each basin after the other, on their own and in pairs
    X = np.arange(-W / 2, W / 2 + .01, STEP); lanes = {'left aisle': (-9, -4.7), 'left nave': (-4.7, 0), 'right nave': (0, 4.7), 'right aisle': (4.7, 9)}; ways = {}
    for d in BASINS:
        j = lib.cell(0, -d - (.9 if d < 12 else 0))[1]; good = []
        for name, (a, b) in lanes.items():
            g = room >= .4; g[~((X > a) & (X < b)), j - 1:j + 2] = False; good.append(name) if flood(g, start_at)[end] else None
        ways[f'past the basin at {d}'] = good
    r['ways'] = ways; path_ = lib.path(np.where(room >= .4, room, 0), start_at, end, .4); r['shortest way (m)'] = round(sum(math.dist(a, b) for a, b in zip(path_, path_[1:])) * STEP, 1)
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    r['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in ((-1.8, 1.8, -4, -T - .001), (-1.8, 1.8, -L + T + .001, -L + 4)))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .005 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .005]
    r['colliders overlapping'] = len(clash); e = layout['eyes']; r['free ground round the eyes'] = round(float(clearance(e['x'], e['z'], boxes)), 2); print('CHECK plan', json.dumps(r, indent=1))
    for c in clash[:8]: print('CLASH', c)
    must(r['exit reached'] and all(r['wardrobe and dresser fronts reached']), 'reach'); must(lost <= 5 and all(len(v) > 1 for v in ways.values()) and r['exit on the 2.2 m network'], 'ways'); must(not r['colliders in the door zones'] and not clash, 'colliders'); must(min(free) >= 0, 'free zones'); must(.3 * L <= -e['z'] <= .55 * L and r['free ground round the eyes'] > .8, 'eyes')


def check_world(layout, by_name):
    names, pts, tris, count, outside = [], [], [], 0, []
    for s in layout['placements']:
        mesh = by_name[s['piece']].data; m = np.array(spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); low, high = g.min(0), g.max(0)
        if low[0] < -W / 2 - .003 or high[0] > W / 2 + .003 or low[2] < -L - .003 or high[2] > .003 or low[1] < -.002 or high[1] > H + .001: outside.append((s['piece'], low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); pts.append(q); tris.append(t.reshape(-1, 3) + count); names += [s['piece']] * (len(t) // 3); count += len(q)
    must(not outside, 'out of bounds'); print('CHECK outside the room:', outside or 'none')
    pts, tris = np.concatenate(pts), np.concatenate(tris); corner = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1)[tris]; lo, hi = corner.min(1), corner.max(1); owner = np.array(names)
    def within(x0, x1, y0, y1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, -4, -T - .005), 'exit zone': within(-1.8, 1.8, .035, 4.1, -L + T + .005, -L + 4), 'openings': within(-1.19, 1.19, .035, 3.49, -T, 1) + within(-1.19, 1.19, .035, 3.49, -L - 1, -L + T), "Clatter's lane, |x| < 1.5, 0.3 to 3.4": within(-1.5, 1.5, .30, 3.4, -L + T + .01, -T - .01)}
    print('CHECK pieces inside', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones or the lane')
    tops = {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('floor', 'straw', 'channel')}; print('CHECK floor pieces reach', tops); must(max(tops.values()) <= .0301, 'floor')
    # nothing between knee and head may stand out of its collider
    loose = {}
    mids = corner.mean(1); body = (hi[:, 1] > .12) & (lo[:, 1] < 1.9); out = clearance(mids[body][:, 0], mids[body][:, 2], layout['colliders'])
    for n, v in zip(owner[body], out):
        if v > .02: loose[str(n)] = round(max(loose.get(str(n), 0), float(v)), 2)
    print('CHECK standing out of the colliders (m):', loose or 'nothing')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, wrong = 3000, PI * (3 - math.sqrt(5)), [], {}
    stand = ((0, 2, 1.7), (-6.6, 4.4, 1.7), (6.6, 4.4, 1.7), (2.9, 9, 1.7), (-6.8, 10.5, 1.7), (6.8, 9, 1.7), (0, 13.3, 1.7), (-6.5, 14, 1.7), (6.6, 14, 1.7), (-3, 11, 1.7), (-3, 17, 1.7), (6.8, 20, 1.7), (-6.0, 18, 1.7), (3, 21.4, 1.7), (0, 24, 1.7), (-5, 25.5, 1.7), (6.5, 23.4, 1.7), (2.6, 14.0, .8), (0, 21, 2.4))
    for at in stand:
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d)
            if hit is None:
                t = -at[1] / d.y if d.y < 0 else (L - at[1]) / max(d.y, 1e-6)
                if not (abs(at[0] + d.x * t) < 1.25 and at[2] + d.z * t < 3.55): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    print('CHECK holes in the shell:', len(leaks), 'of', k * len(stand), 'rays', leaks[:4], '| backs of faces met:', {q: (len(v), v[0], v[-1]) for q, v in wrong.items()} or 'none'); must(not leaks, 'holes')
    e = layout['eyes']; there = within(e['x'] - .95, e['x'] + .95, e['y'] - .95, e['y'] + .95, e['z'] - .95, e['z'] + .95); print('CHECK room for the eyes, 1.9 m cube:', there or 'free'); must(not there, 'eyes')


def main():
    clock_ = time.time(); start(7); layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN'): print('RESULT', BAD or 'plan passed'); return
    os.makedirs(DRAFT, exist_ok=True); white = '#ffffff'; matte, glace, ice = material('matte', white, .82), material('glace', white, .17), material('ice', '#cfeaf5', .07)
    ice.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .085; ice.surface_render_method = 'BLENDED'
    lib.MATS = {'walnut': matte, 'glace': glace, 'glow-ice': ice, 'glow-cold': material('glow-cold', '#bfe4ff', .5, emit='#bfe4ff'), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffb45a')}
    X = 1.2
    make = [lambda: wall('wall_a', 'arch', 1), lambda: wall('wall_b', 'niche', 2), gate, frame, bay, floor, straw, channel, lambda: icewall('icewall_a', 11, [(-X, X)] * 4 + [(-X, .55), (-X, -.35)]), lambda: icewall('icewall_b', 12, [(-X, X)] * 5 + [(-.55, X)]), lambda: icewall('icestack', 13, [(-.6, .6)] * 2 + [(-.6, .15)]),
            guests, supper, clock, flowers, sledge, basin, shelves, parcels, tools, chute, sawing, lamp, lantern]
    pieces = [f() for f in make]; print(f'TIME modelled {time.time() - clock_:.0f} s'); bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if not os.environ.get('QUICK'): kitchen.drop_unseen(layout, by_name, boxes, ('wall_a', 'wall_b', 'gate', 'floor', 'straw', 'channel', 'guests', 'supper', 'clock', 'flowers', 'lamp', 'bay', 'icestack'))
    print(f'TIME trimmed {time.time() - clock_:.0f} s'); out = os.path.join(DRAFT, 'icehouse.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements']]; total = calls = 0
    for o in pieces:
        n, t, mats = used.count(o.name), sum(len(f.vertices) - 2 for f in o.data.polygons), [m.name for m in o.data.materials]; total += n * t; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {len(o.data.vertices)} corners, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements'); must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    kitchen.BAD.clear(); kitchen.check_file(out, layout); BAD.extend(kitchen.BAD); raw = open(out, 'rb').read(); head = json.loads(raw[20:20 + int.from_bytes(raw[12:16], 'little')])
    print('CHECK materials', [(m['name'], m.get('alphaMode', 'OPAQUE'), m['pbrMetallicRoughness'].get('baseColorFactor'), m['pbrMetallicRoughness'].get('roughnessFactor')) for m in head['materials']]); must([m['name'] for m in head['materials'] if m.get('alphaMode', 'OPAQUE') != 'OPAQUE'] == ['ice'], 'see-through materials')
    check_world(layout, by_name); print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed', f'| {time.time() - clock_:.0f} s')
    if not BAD:
        with open(os.path.join(DRAFT, 'icehouse-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('icehouse.glb', 'icehouse-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(lib.ROOMS, name))
    for i, s in enumerate(layout['placements']): obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for obj in list(bpy.data.objects):
        if '.' not in obj.name: bpy.data.objects.remove(obj)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps({k: layout[k] for k in ('lights', 'wardrobes', 'dressers', 'eyes', 'water')})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'icehouse.blend'), compress=True)


if __name__ == '__main__':
    main()
