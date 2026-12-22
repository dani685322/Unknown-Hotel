"""The Cavern, second floor of the game: the diggers broke through into a cave that was there long before the hotel. Run with

    blender --background --factory-startup --threads 4 --python blender/cavern_room.py

Built with the helpers of mine_kit.py: GAME axes, x right, y up, z toward the viewer; the room runs toward -z and d = -z.
Inside `p.stand()` coordinates are (x, d, height). Writes src/assets/rooms/cavern.glb, cavern-layout.json and
scenes/cavern.blend once every check has passed (DRAFT=1 saves the scene anyway). Original design.
"""
import json
import os
import shutil
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from mine_kit import *

W, L, H = lib.W, lib.L, lib.H = 26.0, 38.0, 10.0
DEEP = -9.4
NIGHT, BLUE, STEELY, VIOLET, TEAL = rgb('#1d2836'), rgb('#33475f'), rgb('#5a7088'), rgb('#37324e'), rgb('#264a50')
EARTH, PATH, CAPS, SKINS, STALK = rgb('#46382e'), rgb('#6a5440'), rgb('#33617f'), rgb('#9fd3ee'), rgb('#8fb0c0')
RUNNER, STRAW = rgb('#7a1c22'), rgb('#b89a55')
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- the plan (x, d)
NEAR = [(-13, 13.7), (-10.8, 14.3), (-8.4, 13.8), (-6, 14.3), (-4, 14.7), (-2.4, 14.2), (0, 14.4), (2.4, 14.2), (4.4, 15.0), (6.3, 14.6), (11.2, 13.8), (13, 13.3)]
FAR = [(-13, 24.0), (-10.8, 23.3), (-8.2, 24.0), (-6, 23.6), (-4, 23.2), (-2.4, 23.8), (0, 23.6), (2.4, 23.8), (4.4, 23.0), (6.3, 23.7), (11.2, 23.4), (13, 22.8)]
LEFT_ = [(14.6, 6.3), (16.6, 6.75), (19, 6.85), (21.6, 6.7), (23.7, 6.3)]      # the natural arch, seen from above: d, x
RIGHT_ = [(13.8, 11.25), (16.4, 11.0), (19, 10.85), (21.4, 11.0), (23.4, 11.25)]
near, far = lambda x: float(np.interp(x, *zip(*NEAR))), lambda x: float(np.interp(x, *zip(*FAR)))
al, ar = lambda d: float(np.interp(d, *zip(*LEFT_))), lambda d: float(np.interp(d, *zip(*RIGHT_)))
POOL = [(10.2 + 2.25 * math.cos(a) * (1 + .12 * math.sin(3 * a + 1)), 3.35 + 2.0 * math.sin(a) * (1 + .10 * math.sin(2 * a))) for a in (k / 16 * math.tau for k in range(16))]
WATER = -.10
BRIDGE = (-1.75, 1.75, 13.0, 25.0)   # what one can walk on of it: x0, x1, d0, d1
HEART = 19.0                         # the chandelier hangs over the middle of the bridge


def ragged(points, step=.75, rough=.11):
    """A line of points broken up like the edge of rock; its corners stay."""
    out = []
    for a, b in zip(points, points[1:]):
        n = max(1, round(math.dist(a, b) / step)); l = math.dist(a, b); nx, nd = (b[1] - a[1]) / l, (a[0] - b[0]) / l
        for k in range(n): t, r = k / n, rng.uniform(-rough, rough) * (k > 0); out.append((a[0] + (b[0] - a[0]) * t + nx * r, a[1] + (b[1] - a[1]) * t + nd * r))
    return out


rng.seed(77)
_l, _r = [(x, d) for d, x in LEFT_], [(x, d) for d, x in RIGHT_]
tame = lambda poly: [(max(-13, min(13, x)), d) for x, d in poly]
HOLE_A = tame(ragged(NEAR[:9] + _l + FAR[8::-1] + [NEAR[0]]))
HOLE_B = tame(ragged(_r + [FAR[-1], NEAR[-1], _r[0]]))
HOLES = [HOLE_A, HOLE_B, POOL]


def inside(x, d, poly):
    hit = False
    for (a, b), (c, e) in zip(poly, poly[1:] + poly[:1]):
        if (b > d) != (e > d) and x < (c - a) * (d - b) / (e - b) + a: hit = not hit
    return hit


def off(x, d, a, b):
    ux, ud = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((x - a[0]) * ux + (d - a[1]) * ud) / max(1e-9, ux * ux + ud * ud)))
    return math.hypot(x - a[0] - ux * t, d - a[1] - ud * t)


SEGMENTS = [(a, b, k) for k, poly in enumerate(HOLES) for a, b in zip(poly, poly[1:] + poly[:1]) if not (abs(a[0]) > 12.95 and abs(b[0]) > 12.95)]
def void(x, d): return any(inside(x, d, poly) for poly in HOLES)
def edge(x, d): return min(off(x, d, a, b) for a, b, _ in SEGMENTS)
def on(x, d, box, m=0.0): return box[0] - m < x < box[1] + m and box[2] - m < d < box[3] + m


R = 5.0                              # the corners of the cave are round
SIDE_L, SIDE_W, ARC = L - 2 * R, W - 2 * R, PI / 2 * R
ROUND = 2 * (SIDE_L + SIDE_W) + 4 * ARC


def brink(x, d):
    u, v = max(0, abs(x) - (W / 2 - R)), max(0, abs(d - L / 2) - (L / 2 - R))
    return R - math.hypot(u, v) if u and v else min(W / 2 - abs(x), d, L - d)


def rim(s):
    """A point s metres along the foot of the wall (left wall first, away from the entrance) and the way into the room."""
    s %= ROUND
    for x, d, ux, ud, long in ((-W / 2, R, 0, 1, SIDE_L), (-W / 2 + R, L, 1, 0, SIDE_W), (W / 2, L - R, 0, -1, SIDE_L), (W / 2 - R, 0, -1, 0, SIDE_W)):
        nx, nd = ud, -ux
        if s <= long: return x + ux * s, d + ud * s, nx, nd
        s -= long
        if s <= ARC:
            a = s / R; cx, cd = x + ux * long + nx * R, d + ud * long + nd * R; ex, ed = -nx * math.cos(a) + ux * math.sin(a), -nd * math.cos(a) + ud * math.sin(a)
            return cx + ex * R, cd + ed * R, -ex, -ed
        s -= ARC
    return -W / 2, R, 1, 0


def twin(x, d):
    """The same number for a point and for the one opposite: walls and dome are one half, placed twice."""
    d -= 19; return x * d * .09, (d * d - x * x) * .05


def vault(x, d):
    """The dome, without its lumps."""
    r = ((abs(x) / 13) ** 2.6 + (abs(d - 19) / 19) ** 2.6) ** (1 / 2.6)
    return min(9.9, 5.6 + 4.0 * math.sqrt(max(0, 1 - min(1, r) ** 2.6)) + .4 * noise.noise(Vector((twin(x, d)[0] * .19, twin(x, d)[1] * .19, 4.4))))


CHASM = [(x, d - .30) for x, d in NEAR[::-1]] + [(x, d + .30) for x, d in FAR]; CHASM = [(max(-12.97, min(12.97, x)), d) for x, d in CHASM]
CHASM_AT = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(CHASM, CHASM[1:] + CHASM[:1])])]); AROUND = float(CHASM_AT[-1])


def pit(s):
    """A point on the edge of the chasm and the way out over it, turning slowly at the corners."""
    def raw(s):
        s %= AROUND; k = min(len(CHASM) - 1, int(np.searchsorted(CHASM_AT, s, 'right')) - 1); a, b = CHASM[k], CHASM[(k + 1) % len(CHASM)]; l = math.dist(a, b); t = (s - CHASM_AT[k]) / l
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[1] - a[1]) / l, -(b[0] - a[0]) / l
    x, d, *_ = raw(s); n = np.sum([raw(s + o)[2:] for o in (-1.0, -.6, -.25, 0, .25, .6, 1.0)], 0); n /= np.hypot(*n); return x, d, n[0], n[1]


def lean(y): t = max(0, -y / 9); return 1.5 * t ** 1.25 + .45 * (1 / (1 + math.exp((y + 2.6) * 5))) + .5 * (1 / (1 + math.exp((y + 5.6) * 5)))
def fade(y): return 1 if y > -.2 else max(.0, math.exp((y + .2) / 3.1) - .035)


# ---------------------------------------------------------------- lamps
AMBER, PALEBLUE = '#ff9a45', '#8fd0ff'
LAMPS = [(-8.75, 2.75, 11.7, AMBER, 1.25, 13), (2.45, 3.05, 36.6, AMBER, 1.25, 13), (3.5, 3.7, 6.8, PALEBLUE, 1.3, 16), (0, 4.5, HEART, PALEBLUE, 1.45, 19), (9.1, 2.6, 3.9, PALEBLUE, .95, 12), (-6.3, 3.7, 28.8, PALEBLUE, 1.25, 16), (5.4, 2.9, 27.8, PALEBLUE, 1.15, 15), (-3.3, -.35, 16.6, '#7fc0f4', 1.2, 13)]
glow_ = lambda c: np.array(srgb(c)) * 1.35
GLOWS = [(x, y, -d, glow_(c), i) for x, y, d, c, i, _ in LAMPS]
TWIN = [q for x, y, z, c, i in GLOWS if y > 0 and c[2] > c[0] for q in ((x, y, z, c, i * .55), (-x, y, -L - z, c, i * .55))]


# ---------------------------------------------------------------- rock
def deep(q, s=0.0):
    """Blue-black beds with violet and green in them, brown where the mine breaks in; `q` in game axes."""
    x0, y, z0 = q; x, z = twin(x0, -z0); f = fuzz(x * .13 + z * .11, y * .3 - z * .07, s); v = y * .95 + x * .16 - z * .13 + 1.5 * f; band = .5 + .5 * math.sin(v * 1.9 + s)
    t = blend(blend(NIGHT, BLUE, .25 + .75 * band), STEELY, max(0, fuzz(x * .31, z * .31 + y * .42, s + 3)) * 1.3)
    t = blend(t, VIOLET, max(0, fuzz(z * .17 + 5, y * .24 + x * .17, s + 6)) * 1.5); t = blend(t, TEAL, max(0, .55 - abs(y) * .16) * (.45 + fuzz(x * .4, z * .4, 8)))
    door = max(0, 1 - min(-z0, L + z0) / 5.0) * max(0, 1 - max(0, abs(x0) - 2) / 5); t = blend(t, blend(UMBER, ROCK, band), door * .8)
    return t * (1.10 - .03 * max(0, y)) * fade(y)


def cliff(p, x0, x1, y0, y1, n, lim, put_, tone=deep, size=lambda x, y: 1.0, lean=14, long=1.35, gap=.010, tilt=.30, period=0, ridge=.30, near=26, tries=7):
    """mine_kit.crag for great walls, as in lake_room.py: every facet only looks at its neighbours, and `size` says how large they may be."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean)); to = lambda x, y: (c * x + s * y, (c * y - s * x) * long); shifts = (-1, 0, 1) if period else (0,)
    every, at = [], np.empty((0, 2))
    for _ in range(n):
        best = None
        for _ in range(tries):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1); u, v = to(x, y); far_ = (np.hypot(at[:, 0] - u, at[:, 1] - v).min() if len(at) else 9) / size(x, y)
            if best is None or far_ > best[0]: best = (far_, x, y)
        _, x, y = best; q = dict(gx=rng.uniform(-tilt, tilt), gy=rng.uniform(-tilt, tilt * .8), u=rng.random() ** .8, ridge=rng.random() < ridge, tone=rng.uniform(.76, 1.22))
        for k in shifts: every.append((x + k * period, y, q))
        at = np.concatenate([at, [to(x + k * period, y) for k in shifts]])
    verts, high, loops, owner, caps = [], [], [], [], []
    for i, (cx, cy, q) in enumerate(every):
        if period and not x0 - 7 < cx < x1 + 7: continue
        a, b = at[i]; cell = [(cx - 7, max(y0, cy - 7)), (cx + 7, max(y0, cy - 7)), (cx + 7, min(y1, cy + 7)), (cx - 7, min(y1, cy + 7))]
        if not period: cell = clip(clip(cell, 1, 0, x1), -1, 0, -x0)
        for j in np.argsort(np.hypot(at[:, 0] - a, at[:, 1] - b))[1:near]:
            if len(cell) < 3: break
            u, v = at[j]; du, dv = u - a, v - b; nx, ny = du * c - dv * s * long, du * s + dv * c * long
            cell = clip(cell, nx, ny, (u * u + v * v - a * a - b * b) / 2 - gap * math.hypot(nx, ny))
        cell = tidy(cell, .05)
        if len(cell) < 3: continue
        for t in (1, .65, .4, .2, 0):
            zs = [t * (q['gx'] * (x - cx) + q['gy'] * (y - cy)) for x, y in cell]; box = [lim(x, y) for x, y in cell]
            lo, up = max(l - z for (l, _), z in zip(box, zs)), min(h - z for (_, h), z in zip(box, zs))
            if lo <= up: break
        flat_ = lo <= up; h = lo + (up - lo) * q['u'] if flat_ else 0
        plane = lambda x, y, t=t, h=h, q=q, cx=cx, cy=cy: h + t * (q['gx'] * (x - cx) + q['gy'] * (y - cy))
        whole = all(x0 <= x <= x1 for x, _ in cell)
        if not whole: cell = clip(clip(cell, 1, 0, x1), -1, 0, -x0)
        if len(cell) < 3: continue
        z = [plane(x, y) if flat_ else lim(x, y)[0] + (lim(x, y)[1] - lim(x, y)[0]) * q['u'] for x, y in cell]
        shade = [tone(put_(x, y, 0)) * q['tone'] for x, y in cell]; loops.append(list(range(len(verts), len(verts) + len(cell)))); verts += cell; high += z; owner += shade; caps.append((cell, z, q, flat_, whole, shade))
    keen, p.crisp = p.crisp, 1
    for cell, z, q, flat_, whole, shade in caps:
        spot = [put_(x, y, h) for (x, y), h in zip(cell, z)]
        if flat_ and (not whole or not q['ridge'] or len(cell) < 5): p.face(spot, shade)
        else:
            mx, my = sum(x for x, _ in cell) / len(cell), sum(y for _, y in cell) / len(cell); lift = min(lim(mx, my)[1], sum(z) / len(z) + (.16 if q['u'] < .7 else -.05)); mid = put_(mx, my, lift)
            for k in range(len(cell)): j = (k + 1) % len(cell); f = (.84, 1.0, 1.16)[k % 3]; p.face([spot[k], spot[j], mid], [shade[k] * f, shade[j] * f, shade[k] * f * 1.08])
    p.crisp = 2; got, _, tris, from_, _, whose = geometry.delaunay_2d_cdt([Vector(q) for q in verts], [], loops, 0, 1e-5)
    for f, w in zip(tris, whose):
        if w: continue
        i = [from_[v][0] if from_[v] else None for v in f]
        if None in i: continue
        (ax, ay), (bx, by), (dx, dy) = (verts[k] for k in i); turn = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
        if abs(turn) < 1e-7: continue
        if turn < 0: i = i[::-1]
        q = [Vector(put_(*verts[k], high[k])) for k in i]; way = (q[1] - q[0]).cross(q[2] - q[0])
        if way.length < 1e-6: continue
        way.normalize(); step = min(1, (max(high[k] for k in i) - min(high[k] for k in i)) / .10); f = 1 + step * (.45 if way.y > .3 else -.30 if way.y > -.3 else -.5); p.face(q, [owner[k] * f for k in i])
    p.crisp = keen


def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)


def walls():
    p = Mine('walls', 160)
    def lim(s, y):
        x, d, nx, nd = rim(s); t = ease((y - 2.9) / 5.2); lo, hi = .02 + .9 * t, .46 + (2.1 + 1.2 * noise.noise(Vector((twin(x, d)[0] * .13, y * .1, twin(x, d)[1] * .13)))) * t
        if abs(x) < 2.75 and y < 4.9 and (d < .01 or d > L - .01): return 0, .12
        return min(lo, hi - .1), hi
    def put_(s, y, h): x, d, nx, nd = rim(s); return x + nx * h, y, -(d + nd * h)
    cliff(p, 0, ROUND / 2, -.35, 8.3, 178, lim, put_, size=lambda s, y: .76 + .10 * max(0, y), period=ROUND / 2, ridge=.20)
    obj = p.done(1.6, .30, [((x * .97, y, z), c, i, 9) for x, y, z, c, i in TWIN], .5)
    for end in (-L,):   # the doorways, cut where the game's casing hides the edge
        bm = bmesh.new(); bm.from_mesh(obj.data)
        here = lambda v: abs(v.co.x) < 5 and v.co.z < 8 and abs(v.co.y + end) < .9
        for co, no in (((-1.34, 0, 0), (1, 0, 0)), ((1.34, 0, 0), (1, 0, 0)), ((0, 0, 3.72), (0, 0, 1))):
            faces = [f for f in bm.faces if all(here(v) for v in f.verts)]; bmesh.ops.bisect_plane(bm, geom=list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces, plane_co=co, plane_no=no, dist=1e-5)
        gone = [f for f in bm.faces if all(here(v) for v in f.verts) and abs(f.calc_center_median().x) < 1.34 and f.calc_center_median().z < 3.72]
        bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(obj.data); bm.free()
    obj.data.update(); return obj


def dome():
    p = Mine('dome', 161)
    cliff(p, -W / 2, W / 2, -L / 2 - 1, 0, 88, lambda x, b: (0, .65), lambda x, b, h: (x, vault(x, -b) - h, b), size=lambda x, b: .8 + .07 * min(7, W / 2 - abs(x), -b, L + b), tilt=.22, lean=30, ridge=.30)
    return p.done(1.6, .35, [((x, y, z), c, i * 1.3, 10) for x, y, z, c, i in TWIN], .5)


def chasm():
    """The walls of the chasm, the underside of the natural arch, and nothing at the bottom."""
    p = Mine('chasm', 162)
    def lim(s, y): t = ease(-y / 1.6); return .0, .05 + .75 * t
    def put_(s, y, h): x, d, nx, nd = pit(s); k = h + lean(y); return max(-12.98, min(12.98, x + nx * k)), y, -(d + nd * k)
    cliff(p, 0, AROUND, DEEP, 0, 132, lim, put_, size=lambda s, y: .85 + .13 * -y, period=AROUND, lean=20, tilt=.34, ridge=.16)
    def soffit(d): t = (d - 13.4) / 10.6; return .55 + 5.0 * abs(2 * t - 1) ** 2.3
    def belly(d, a, h):
        x0, x1 = al(d) + .15, ar(d) - .15; m, w = (x0 + x1) / 2, (x1 - x0) / 2; c, s = math.cos(a), math.sin(a); u, v = (abs(c) ** .55) * (1 if c > 0 else -1), max(0, s) ** .7
        return m - u * (w + h * abs(u)), -v * soffit(d) - h * v, -d
    cliff(p, 13.4, 24.0, 0, PI, 40, lambda d, a: (-.06, .12 + .12 * math.sin(a)), belly, lambda q: deep(q) * 1.15, long=1.5, lean=8, tilt=.16, near=22, ridge=.15)
    with p.stand(): p.face([(-13, 12, DEEP), (13, 12, DEEP), (13, 26, DEEP), (-13, 26, DEEP)], BLACK * 0, False)
    return p.done(1.4, .30, [((x, y, z), c, i * 1.2, 9) for x, y, z, c, i in GLOWS] + [((-8.3, -5.6, -18.6), FLAME, 2.2, 3.0)], .4)


def spike(p, x, z, r, long, tone, down=True, sides=6, rows=4, slip=(0, 0)):
    """A stalactite, or a stalagmite: rings that swell and shrink."""
    way = -1 if down else 1; spin_, rings = rng.uniform(0, 6), []
    for i in range(rows + 1):
        t = i / rows; k = r * ((1 - t) ** 1.25 * (1 + .30 * (i % 2) * (i < rows)) + .03) * (1.5 if i == 0 else 1)
        rings.append([(x + slip[0] * t + k * math.cos(a) * rng.uniform(.82, 1.12), way * (long * t - .10), z + slip[1] * t + k * math.sin(a) * rng.uniform(.82, 1.12)) for a in (spin_ + j / sides * math.tau for j in range(sides))])
    keen, p.crisp = p.crisp, 1
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(sides):
            k = (j + 1) % sides; q = [a[j], a[k], b[k], b[j]]; f = rng.uniform(.8, 1.2) * (.85 + .5 * i / rows); p.face(q if down else q[::-1], [tone * f, tone * f, tone * f * 1.2, tone * f * 1.2])
    p.crisp = keen


def stalactites(name, seed, count):
    p = Mine(name, seed)
    for k in range(count): a, q = k * 2.4, .42 * math.sqrt(k); r = rng.uniform(.13, .30) * (1.35 if k == 0 else 1); spike(p, q * math.cos(a), q * math.sin(a), r, r * rng.uniform(5.0, 8.0), blend(BLUE, STEELY, rng.random()) * 1.05, True, 6 if r > .22 else 5, 4 if r > .22 else 3)
    return p.done(.6, .4, (), .4)


def boulders(name, seed, spots):
    p = Mine(name, seed)
    for x, z, s in spots: stone(p, (x, s * .42, z), (s * 1.1, s * .85, s), blend(blend(BLUE, STEELY, rng.random() * .8), UMBER, rng.random() * .4), 10)
    return p.done(.4, .3, (), .4)


# ---------------------------------------------------------------- the ground
WAY = [[(0, 0), (0, 14.4)], [(0, 23.6), (0, 38)], [(1.5, 6), (6, 11.8), (8.9, 13.5), (8.9, 24), (6, 27), (1.2, 32)]]
def ground(shades):
    p = Mine('ground', 163)
    def shade(x, d):
        near_ = min(brink(x, d) - .3, min((math.hypot(max(a - x, 0, x - b), max(c - d, 0, d - e)) for a, b, c, e in shades), default=9)); return .45 + .55 * min(1, max(0, near_) / .9) ** .7
    def glow(x, d): return 1 + sum(c * i * .8 * max(0, 1 - math.hypot(x - a, d + z, y) / 7) ** 2 for a, y, z, c, i in GLOWS if y > 0)
    def trodden(x, d): return max(0, 1 - min(off(x, d, a, b) for line in WAY for a, b in zip(line, line[1:])) / 2.2)
    def soil(x, d): t = blend(NIGHT * 1.1, BLUE * .85, .5 + fuzz(x * .5, d * .5, 2)); return blend(blend(t, EARTH, .5 + .5 * fuzz(x * .3, d * .3, 5)), PATH, trodden(x, d) * .8)
    with p.stand():
        pts, edges = [], []
        for poly in HOLES: k = len(pts); pts += poly; edges += [(k + i, k + (i + 1) % len(poly)) for i in range(len(poly))]
        pts += [(-13, 0), (13, 0), (13, 38), (-13, 38)]
        for i in range(21):
            for j in range(30):
                x, d = -12.6 + 25.2 * i / 20 + rng.uniform(-.32, .32), .3 + 37.4 * j / 29 + rng.uniform(-.32, .32)
                if not void(x, d) and edge(x, d) > .3: pts.append((min(12.9, max(-12.9, x)), min(37.9, max(.1, d))))
        got, _, tris, *_ = geometry.delaunay_2d_cdt([Vector(q) for q in pts], edges, [], 0, 1e-5)
        first = p.add([(q.x, q.y, 0) for q in got], [np.clip(soil(q.x, q.y) * rng.uniform(.82, 1.12) * shade(q.x, q.y) * glow(q.x, q.y), 0, 1) for q in got], False)
        for f in tris:
            if void(sum(got[i].x for i in f) / 3, sum(got[i].y for i in f) / 3): continue
            a, b, c = (got[i] for i in f)
            if (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x) < 0: f = f[::-1]
            p.tie([first + i for i in f], False)
        for poly in HOLES:                             # the lip, and the basin of the pool
            turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])); low = -.20 if poly is not POOL else -.45
            for a, b in zip(poly, poly[1:] + poly[:1]):
                if turn < 0: a, b = b, a
                t = blend(BLUE, UMBER, rng.random()) * rng.uniform(.7, 1.0); p.face([(*b, low), (*a, low), (*a, 0), (*b, 0)], [t * .5, t * .5, t * 1.3, t * 1.3])
        p.face([(x, d, -.45) for x, d in POOL], TEAL * .30, False)
        p.crisp = 1                                    # flat stones trodden into the way, gravel, and slabs along the edge
        for k in range(215):
            for _ in range(8):
                x, d = rng.uniform(-12, 12), rng.uniform(.5, 37.5); r = rng.uniform(.10, .46) * (1 if trodden(x, d) > .3 else .6)
                if rng.random() < .22 + trodden(x, d) and not void(x, d) and edge(x, d) > r + .08 and brink(x, d) > .5 + r and not any(abs(x - q[0]) < .95 + r and abs(d - q[1]) < .5 for q in RAILWAY): break
            else: continue
            m, turn = 5 + k % 3, rng.uniform(0, 6); t = np.clip(blend(blend(STEELY, ROCK, rng.random()), soil(x, d), .45) * rng.uniform(.75, 1.15) * shade(x, d) * glow(x, d), 0, 1); h = min(.028, .010 + r * .06); u = rng.uniform(.6, .95)
            ring = [(x + r * rng.uniform(.8, 1.15) * math.cos(turn + q / m * math.tau), d + u * r * rng.uniform(.8, 1.15) * math.sin(turn + q / m * math.tau)) for q in range(m)]; a = p.add([(x + (q[0] - x) * .86, d + (q[1] - d) * .86, h) for q in ring], [t * rng.uniform(.9, 1.15) for _ in ring], False) - m
            p.tie([a + m + q for q in range(m)], False)
            if r > .20:
                p.add([(*q, .002) for q in ring], [t * .45] * m, False); a, m_ = a + m, m
                for q in range(m): p.tie((a + m + q, a + m + (q + 1) % m, a + (q + 1) % m, a + q), False)
            for q in (): p.tie((a + q, a + (q + 1) % m, a + m + (q + 1) % m, a + m + q), False)
    return p.done(.5, .5, (), .5)


# ---------------------------------------------------------------- rails that end over the edge
def curved(points): return [(q.x, q.y) for q in curve([Vector((x, d, 0)) for x, d in points], 4)]
RAIL_IN = curved([(0, .5), (0, 2.6), (-.35, 4.6), (-2.0, 7.0), (-4.4, 9.2), (-5.75, 11.6), (-6, 14.1)])
RAIL_OUT = curved([(-6, 23.9), (-5.8, 26.2), (-4.5, 28.6), (-2.2, 30.9), (-.4, 33.2), (0, 35.2), (0, 37.5)])
RAILWAY = RAIL_IN[::2] + RAIL_OUT[::2]


def rails():
    p = Mine('rails', 164, True)
    for path in (RAIL_IN, RAIL_OUT):
        side = []
        for i, q in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; l = math.dist(a, b); side.append(((b[1] - a[1]) / l, (a[0] - b[0]) / l))
        for s in (-.375, .375):
            line = [(x + n[0] * s, d + n[1] * s) for (x, d), n in zip(path, side)]
            for u0, y0, u1, y1, t in ((-.050, .010, -.022, .030, .6), (-.022, .030, .022, .030, 1.9), (.022, .030, .050, .010, .6)):
                rows = [p.add([(x + n[0] * u, y, -(d + n[1] * u)) for (x, d), n in zip(line, side)], [(STEEL * 1.15 if t > 1 else RUST * .9) * t * (1 + .1 * math.sin(i * 1.3)) for i in range(len(line))], False) for u, y in ((u0, y0), (u1, y1))]
                for i in range(len(line) - 1): p.tie((rows[0] + i, rows[1] + i, rows[1] + i + 1, rows[0] + i + 1))
        run_, last = 0, -.5
        for i, (a, b) in enumerate(zip(path, path[1:])):
            run_ += math.dist(a, b)
            if run_ - last > .60:
                last = run_; turn = math.degrees(math.atan2(side[i][1], side[i][0])) + rng.uniform(-4, 4); w = rng.uniform(.62, .74); t = (OLD, TIMBER * .8, OLD * .8, WOOD * 1.2)[rng.randrange(4)]
                with p.stand(b[0], 0, -b[1]), p.moved(rot=(0, 0, turn)):
                    p.face([(-w, -.10, .014), (w, -.10, .014), (w + .03, .02, .014), (w, .10, .014), (-w, .10, .014), (-w - .03, -.03, .014)], [t * f for f in (.8, 1.0, 1.1, .9, .85, 1.0)], False); p.face([(-w, .02, .0148), (0, .01, .0148), (w * .6, .02, .0148), (0, .035, .0148)], t * .45, False)
    # out over the edge: the last lengths, bent by what went down there
    for x, d0, way, seq in ((-6, 14.0, 1, (((-.375, 0), (-.38, .75), (-.44, 1.35), (-.56, 1.75)), (0, .0, -.13, -.42))), (-6, 14.0, 1, (((.375, 0), (.375, .5), (.33, .95), (.22, 1.25)), (0, -.02, -.20, -.58))), (-6, 23.95, -1, (((-.375, 0), (-.375, .5), (-.36, .9)), (0, 0, .05))), (-6, 23.95, -1, (((.375, 0), (.38, .4), (.40, .75)), (0, -.01, -.10)))):
        pts = [(x + u, y + .004, -(d0 + way * v)) for (u, v), y in zip(*seq)]; p.pipe(pts, .030, STEEL * 1.3, 4)
    with p.moved((-6.05, -.03, -14.75), (0, 8, -3)): p.block(1.35, .10, .18, 0, 0, 0, OLD, '')
    with p.moved((-6.0, -.36, -15.35), (34, -6, 9)): p.block(1.2, .10, .17, 0, 0, 0, OLD * .8, '')
    # the buffer that did not hold, and the chain somebody has hung across since
    for s in (-1, 1): log(p, (-6 + s * .92, 0, -13.62), (-6 + s * .96, 1.10, -13.70), .115, TIMBER * (1 + .1 * s), 7, 2, caps='b'); log(p, (-6 + s * .92, .05, -12.85), (-6 + s * .95, .78, -13.62), .07, OLD, 6, 1)
    log(p, (-7.15, .86, -13.74), (-6.38, .80, -13.92), .10, PALE, 7, 1); log(p, (-4.90, .84, -13.74), (-5.48, .70, -13.98), .10, PALE * .9, 7, 1)
    for x, y in ((-6.34, .80), (-5.52, .72)):          # splinters
        w = 1 if x < -6 else -1
        for k in range(3): p.face([(x, y - .07 + k * .05, -13.90), (x + w * rng.uniform(.14, .30), y - .05 + k * .05, -13.98), (x, y - .03 + k * .05, -13.90)][::w], CUT)
    chain(p, [(-6.88, .60, -13.62), (-6.4, .42, -13.60), (-5.6, .42, -13.60), (-5.08, .60, -13.62)], .17, STEEL * 1.6, .017)
    for s in (-1, 1): log(p, (-6 + s * .95, 0, -24.22), (-6 + s * .93, 1.05, -24.20), .09, OLD * 1.15, 7, 1, caps='b')
    chain(p, [(-6.9, .86, -24.2), (-6.4, .64, -24.2), (-5.6, .64, -24.2), (-5.1, .86, -24.2)], .17, STEEL * 1.6, .017)
    return p.done(.3, .4, (), .3)


# ---------------------------------------------------------------- the bridge
def sink(obj, y0=0.0):
    """What goes down into the chasm goes dark."""
    for v, c in zip(obj.data.vertices, obj.data.color_attributes['Col'].data): f = fade(v.co.z + y0); c.color = (c.color[0] * f, c.color[1] * f, c.color[2] * f, 1)
    return obj


def banister(p, a, b, tone):
    """mine_kit.leg, simpler: there are many."""
    with along(p, a, b): z = (Vector(b) - Vector(a)).length; p.turn([(.018, 0, .8), (.020, z * .18), (.036, z * .28, 1.3), (.017, z * .52, .8), (.034, z * .74, 1.3), (.018, z)], tone, 4)


def bridge():
    """One half, from the near edge to the middle; the other is the same, turned round."""
    p = Mine('bridge', 165); d = 13.45
    while d < 18.99:                                   # the deck
        w = min(rng.uniform(.27, .38), 19 - d) if 19 - d > .5 else 19 - d; x0, x1 = -2.04 - rng.uniform(0, .18), 2.04 + rng.uniform(0, .18); h = rng.uniform(.012, .024); t = rng.choice((TIMBER, OLD, OLD * 1.2, PALE * .8, TIMBER * .85)) * rng.uniform(.8, 1.1); s = rng.uniform(-.02, .02) * (d > 13.6) * (d + w < 18.95)
        with p.stand():
            q = [(x0, d + s), (x1, d - s), (x1 + .03, d + w * .5), (x1, d + w - s), (x0, d + w + s), (x0 - .03, d + w * .4)]
            p.face([(*c, h) for c in q], [t * f for f in (1.05, .95, 1.1, 1.0, .9, 1.1)])
            p.face([(q[0][0], q[0][1], -.07), (q[1][0], q[1][1], -.07), (*q[1], h), (*q[0], h)], t * .6); p.face([(q[3][0], q[3][1], -.07), (q[4][0], q[4][1], -.07), (*q[4], h), (*q[3], h)], t * .55)
            for a, b in ((q[1], q[3]), (q[4], q[0])): p.face([(*a, -.07), (*b, -.07), (*b, h), (*a, h)], CUT * .8)
            x = rng.uniform(-1.7, .4); p.face([(x, d + w * .5, h + .0012), (x + .5, d + w * .44, h + .0012), (x + 1.1, d + w * .52, h + .0012), (x + .5, d + w * .54, h + .0012)], t * .4, False)
        d += w + rng.uniform(.012, .035)
    with p.stand():                                    # the hotel's own red runner, from upstairs, nailed down in the middle and torn off at its end
        n = 14; ds = [12.75 + 6.25 * k / n for k in range(n + 1)]; wob = [(.06 * math.sin(k * 1.1) + rng.uniform(-.02, .02)) * (k < n) for k in range(n + 1)]; up = [.0305 + .003 * (k % 2) for k in range(n + 1)]; worn = [1 - .45 * abs(math.sin(k * .7 + 1)) * rng.random() for k in range(n + 1)]; worn[n] = .8
        for a, b, t in ((-.62, -.55, RUNNER * .7), (-.55, -.48, GOLD * .55), (-.48, 0, RUNNER), (0, .48, RUNNER), (.48, .55, GOLD * .55), (.55, .62, RUNNER * .7)):
            tone = lambda x, k, t=t: blend(t, EARTH, .55 * max(0, 1 - abs(x) / .5) + .1) * worn[k]
            first = p.add([(x + wob[k], ds[k], up[k]) for k in range(n + 1) for x in (a, b)], [tone(x, k) for k in range(n + 1) for x in (a, b)], False)
            for k in range(n):
                if not (b > .5 and k in (3, 8)): i = first + 2 * k; p.tie((i, i + 1, i + 3, i + 2), False)
        for a in (-.60, -.3, 0, .30): x = a + wob[0]; p.face([(x + .28, ds[0], up[0]), (x, ds[0], up[0]), (x + .14 + rng.uniform(-.06, .06), ds[0] - rng.uniform(.15, .55), .031)], RUNNER * .7, False)
    for x in (-1.55, 0, 1.55): log(p, (x, -.24, -13.2), (x, -.24, -19), .15, OLD, 7, 1, caps='')
    for k, d in enumerate((15.6, 17.9)):               # trestles, down as far as one can see
        log(p, (-2.3, -.50, -d), (2.3, -.50, -d), .16, TIMBER, 7, 1)
        foot = lambda s, y: s * (1.62 + .20 * -y)
        for s in (-1, 1):
            log(p, (foot(s, -.6), -.6, -d), (foot(s, -9.3), -9.3, -d), .17, TIMBER, 7, 2, caps='')
            log(p, (s * .55, -.6, -d), (s * .75, -9.3, -d), .13, OLD, 6, 2, caps='')
        for y in (-2.5, -4.9, -7.3):
            x = foot(1, y) + .28; log(p, (-x, y, -d + .17), (x, y + .03, -d + .17), .10, OLD * 1.1, 6, 1); x1, x2 = foot(1, y + 2.1), foot(1, y + .2)
            if y > -6:
                for s in (-1, 1): log(p, (s * x1, y + 2.1, -d + s * .15), (-s * x2, y + .2, -d + s * .15), .062, PALE * .8, 5, 1, caps='')
        for s in (-1, 1): log(p, (foot(s, -1), -1.0, -d + .1 - (.2 if k == 0 else 0)), (foot(s, -4.6), -4.6, -d - 2.1 if k == 0 else -d - 1.05), .07, OLD, 5, 1, caps='')
    posts = [13.35, 14.95, 16.45, 18.0, 20.0]          # railings: props, a rail, and between them the banisters of the grand stairs
    for s in (-1, 1):
        x = s * 1.93; lean_ = lambda d, s=s: x + s * .05 * math.sin((min(d, 38 - d) if s > 0 else d) * 1.9 + s) * (d < 17)
        for k, d in enumerate(posts[:4]):
            log(p, (x, -.45 if d > 14.2 else 0, -d), (lean_(d), 1.22, -d), .075, rng.choice((TIMBER, PALE * .9, OLD * 1.2)), 7, 1, .062, 'b')
            p.pipe([(lean_(d) * .985 + .085 * math.cos(a), 1.02 + .02 * math.sin(2 * a), -d + .085 * math.sin(a)) for a in (q / 6 * math.tau for q in range(7))], .022, ROPE, 3)
        for k, (a, b) in enumerate(zip(posts, posts[1:])):
            if k == 3 and s < 0: continue              # the middle stretch is one of a pair as well
            fine = (s, k) in ((-1, 1), (-1, 2), (1, 0), (1, 3)); t = WOOD * 1.5 if fine else TIMBER * rng.uniform(.85, 1.1)
            if fine:
                p.pipe([(lean_(a) - s * .02, 1.02, -a - .02), (lean_(b) - s * .02, 1.02, -b + .02)], .052, t, 6); p.pipe([(x, .15, -a), (x, .15, -b)], .036, t * .8, 4); n = round((b - a) / .27)
                for i in range(1, n):
                    u = a + (b - a) * i / n
                    if (i + k) % 7 != 3: banister(p, (x, .15, -u), (lean_(u) if k < 3 else x, 1.0, -u), t * rng.uniform(.9, 1.1))
            else:
                log(p, (lean_(a) - s * .03, 1.03, -a + .1), (lean_(b) - s * .03, 1.0, -b - .1), .055, t, 6, 1); m = (a + b) / 2
                p.pipe([(x, .60, -a), (x - s * .02, .47, -m), (x, .60, -b)], .022, ROPE, 4); p.pipe([(x, .26, -a), (x - s * .02, .18, -m), (x, .26, -b)], .020, ROPE * .85, 4)
    p.mat = 'brass'
    for s in (-1, 1):                                  # a brass knob of the staircase on either side
        with p.stand(s * 1.93, 1.22, -13.35): p.turn([(.05, 0, .8), (.03, .03), (.085, .09, 1.2), (.09, .14, 1.4), (.05, .20, 1.5), (0, .22, 1.4)], GOLD, 8)
    p.mat = 'walnut'; return sink(p.done(.5, .30, [((x, y, z), c, i * .9, 8) for x, y, z, c, i in GLOWS[3:4]], .45))


# ---------------------------------------------------------------- roots
def limb(p, points, radius, tone, sides=7, steps=3, streak=.30, knob=.14, seed=0.0, spin_=0.0):
    """A grown thing: a tube with bark in long streaks, never quite round. `points` in game axes, `radius` of t in 0..1."""
    pts = curve([Vector(q) for q in points], steps) if steps > 1 else [Vector(q) for q in points]; n, side, rows = len(pts), None, []
    for i, q in enumerate(pts):
        u = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); side = u.orthogonal().normalized() if side is None else (side - u * side.dot(u)).normalized(); w = u.cross(side); t = i / (n - 1); r = radius(t); ring, tones = [], []
        for k in range(sides):
            a = k / sides * math.tau + spin_ * t; f = 1 + knob * noise.noise(Vector((k * 1.7 + seed, t * n * .33, seed))) * 1.6; ring.append(q + (side * math.cos(a) + w * math.sin(a)) * r * f)
            tones.append(tone * (1 + streak * (1 if k % 2 else -1) * (.6 + .4 * math.sin(k * 2.3 + seed))) * (.85 + .5 * max(-.3, min(.5, f - 1 + .1))) * rng.uniform(.92, 1.06))
        rows.append(p.add(ring, tones))
    for a, b in zip(rows, rows[1:]):
        for k in range(sides): j = (k + 1) % sides; p.tie((a + k, a + j, b + j, b + k))
    return pts


BARK = rgb('#8a7055')
def roots():
    """The trees of the park, eleven floors above. They run from the heart of the dome to the walls and down."""
    p = Mine('roots', 166)
    for k, (x1, d1, r, end) in enumerate(((-11.9, 15.8, .34, -6), (12.0, 11.6, .27, .1), (-11.6, 25.4, .28, .1), (11.9, 25.9, .31, .1), (-6.4, 1.6, .24, 2.4), (6.6, 36.2, .25, 2.2))):
        pts = []
        for t in (.02, .10, .22, .38, .54, .68, .79):
            bend = .9 * math.sin(t * 5 + k * 1.7) * t; l = math.hypot(x1, d1 - HEART); nx, nd = -(d1 - HEART) / l, x1 / l; x, d = x1 * t + nx * bend, HEART + (d1 - HEART) * t + nd * bend; pts.append((x, vault(x, d) - .62 - .20 * math.sin(t * 9 + k), -d))
        inn = lambda y, w: (x1 * (1 - w / 13), y, -(d1 + (HEART - d1) * w / 19))
        pts += [inn(5.4, 1.85), inn(3.7, 1.0), inn(2.3, .55)] + ([inn(1.0, .45), inn(.05, .75)] if end < 1 else []) + ([inn(-1.5, 1.4), inn(-4.0, 2.0), inn(end, 2.5)] if end < 0 else [])
        got = limb(p, pts, lambda t, r=r, e=.50 if end < 1 else .98: r * (1.12 - e * t) * (1 + .10 * math.sin(t * 31 + k)), BARK * rng.uniform(.62, .85), 8, 2, seed=k * 3.1)
        for j in range(3):                             # what branches off and hangs down
            q = got[3 + j * 3 + k % 2]; a = rng.uniform(0, 6.3); long = rng.uniform(1.0, 2.1); limb(p, [q, q + Vector((.5 * math.cos(a), -.25 * long, .5 * math.sin(a))), q + Vector((.7 * math.cos(a + .6), -.65 * long, .7 * math.sin(a + .6))), q + Vector((.6 * math.cos(a + .3), -long, .6 * math.sin(a + .3)))], lambda t, r=r: r * .36 * (1 - .86 * t), BARK * .7, 5, 2, seed=j + k)
        if end < 1:
            q = Vector(inn(.35, .62)); s = -1 if x1 > 0 else 1
            for a in (-.8, .1, .9): limb(p, [q + Vector((0, .5, 0)), q + Vector((s * .35, .02, a * .5)), q + Vector((s * .75, -.22, a * 1.1))], lambda t, r=r: r * .55 * (1 - .75 * t), BARK * .7, 5, 2, seed=a)
    for x, d, r, s in ((-7.3, 21.6, .30, 0), (-7.65, 21.9, .17, 2.0)):  # one hangs free through the whole cave into the chasm, thick as a man
        limb(p, [(x + .7 * s, vault(x + .7 * s, d) + .35, -d), (x + .25, 8.0, -d - .2), (x - .2 + .3 * math.sin(s), 6.0, -d + .15), (x + .25, 4.0, -d - .1 * s), (x - .1, 2.0, -d + .2), (x + .2, 0, -d), (x - .1, -2.5, -d + .15), (x + .25, -5.5, -d)], lambda t, r=r: r * (1.25 - .75 * t) * (1 + .08 * math.sin(t * 37)), BARK * .8, 9 if r > .2 else 6, 3, seed=x)
    for a, b in (((-7.4, 5.0, -21.7), (.5, -1.7, .7)), ((-7.3, 3.0, -21.6), (-.7, -1.5, .5)), ((-7.2, 1.0, -21.6), (.9, -1.4, -.3))): q, w = Vector(a), Vector(b); limb(p, [q, q + w * .4 + Vector((w.x * .3, .1, 0)), q + w], lambda t: .09 * (1 - .85 * t), BARK * .75, 5, 3)
    return sink(p.done(.7, .34, [((x, y, z), c, i * 1.1, 8) for x, y, z, c, i in GLOWS], .4))


def candle(p, x, y, z, h, r=.075):
    """A mushroom that burns like a candle: a pale stalk, a pointed cap."""
    p.mat = 'walnut'; p.pipe([(x, y, z), (x, y + h, z)], lambda t: r * (.62 - .16 * t), SKINS * .75, 5)
    p.mat = 'glow-mushroom'
    with p.stand(x, y + h, z): p.turn([(r * .40, -.03), (r * 1.25, -.045), (r * 1.10, .06), (r * .52, .19), (0, .33)], SKINS, 6)
    p.mat = 'walnut'


def chandelier():
    """The roots have grown into the hotel's own chandelier: two hoops, chains, a turned stem, and a light on every arm. One third of
    it; it is placed three times, turned."""
    p = Mine('chandelier', 167); top, third = 9.35, math.tau / 3
    stem = [(9.4, .34), (8.9, .22), (8.45, .10), (8.0, .13), (7.55, .27), (7.2, .30), (6.85, .13), (6.5, .11), (6.05, .24), (5.55, .38), (5.1, .32), (4.75, .12), (4.5, .05)]
    for k in range(2): limb(p, [(r * math.cos(k * third / 2 + (top - y) * .95), y, r * math.sin(k * third / 2 + (top - y) * .95)) for y, r in stem], lambda t: .120 * (1 - .45 * t), BARK * (1.05, .82)[k], 5, 2, seed=k)
    limb(p, [(.05, 4.72, 0), (.02, 4.45, .05), (.05, 4.2, .02), (.10, 3.92, .05)], lambda t: .07 * (1.2 - 1.1 * t), BARK, 5, 1)
    glows = []
    for R_, y, lamps, thick, high in ((2.35, 5.35, 4, .085, 8.6), (1.32, 6.75, 2, .065, 8.95)):
        for s in (0, 1): m = 11 if R_ > 2 else 8; limb(p, [((R_ + thick * .8 * math.cos(a * 6 + s * PI)) * math.cos(a), y + thick * .8 * math.sin(a * 6 + s * PI) + .05 * math.sin(3 * a), (R_ + thick * .8 * math.cos(a * 6 + s * PI)) * math.sin(a)) for a in (i / m * third * 1.02 for i in range(m + 1))], lambda t: thick, BARK * (1.0 if s else .8), 5, 1, knob=0)
        for k in range(2):
            a = k * third / 2 + (.26 if R_ < 2 else .26); c, s = math.cos(a), math.sin(a); turned = lambda q, r: (r * math.cos(a + q), r * math.sin(a + q))
            limb(p, [(R_ * c, y, R_ * s), (R_ * .74 * c, y + (high - y) * .30, R_ * .74 * s), (R_ * .30 * c, y + (high - y) * .68, R_ * .30 * s), (.10 * c, high, .10 * s)], lambda t: .038, BARK * .85, 4, 2)          # the chains
            limb(p, [(R_ * c, y, R_ * s), (R_ * .80 * c, y - .30, R_ * .80 * s), (R_ * .50 * c, y - .32, R_ * .50 * s), (R_ * .26 * c, y + .05, R_ * .26 * s), (.12 * c, y + .30, .12 * s)], lambda t: .064 * (.8 + .5 * t), BARK, 5, 2)   # the scrolled arms
            limb(p, [(R_ * .50 * c, y - .32, R_ * .50 * s), (R_ * .40 * c, y - .50, R_ * .40 * s), (R_ * .52 * c, y - .60, R_ * .52 * s), (R_ * .58 * c, y - .46, R_ * .58 * s)], lambda t: .036 * (1.1 - .6 * t), BARK * .9, 4, 2)
        for k in range(lamps):
            a, b = (k + .5) / lamps * third, (k + 1.5) / lamps * third; x, z = (R_ + .04) * math.cos(a), (R_ + .04) * math.sin(a)
            with p.stand(x, y + thick * .9, z): p.turn([(.04, -.02, .6), (.15, .045, .8), (.165, .065, 1.5), (.05, .055, .9)], PALE * .9, 7)
            h = rng.uniform(.16, .36); candle(p, x, y + thick + .05, z, h, .080 if R_ > 2 else .068); glows.append(((x * 1.05, y + h + .35, z * 1.05), COLD, .8, .9))
            sag = [(R_ * math.cos(a + (b - a) * t), y - .06 - (.42 if R_ > 2 else .28) * math.sin(PI * t), R_ * math.sin(a + (b - a) * t)) for t in (0, .2, .5, .8, 1)]; p.pipe(sag, .012, BARK * 1.1, 3)   # strings of beads, once
            p.mat = 'glow-mushroom'
            for q in sag[1:4]: p.globe(q[0], q[1] - .03, q[2], .036, SKINS, 4, 2)
            p.mat = 'walnut'
    for k in range(2): a = k * third / 2 + .4; limb(p, [(.3 * math.cos(a), top - .15, .3 * math.sin(a)), (1.0 * math.cos(a + .1), top - .32, 1.0 * math.sin(a + .1)), (2.0 * math.cos(a + .3), top - .05, 2.0 * math.sin(a + .3)), (2.9 * math.cos(a + .35), top + .3, 2.9 * math.sin(a + .35))], lambda t: .20 * (1 - .45 * t), BARK * .75, 6, 2, seed=k)
    return p.done(.5, .36, glows, .35)


# ---------------------------------------------------------------- mushrooms as tall as trees
def cap(p, at, r, tilt=(0, 0), n=22, deep_=1.0, spots=7):
    """Dark skin above, light between the gills below."""
    with p.stand(*at, (tilt[0], 0, 0)), p.moved(rot=(0, tilt[1], 0)):
        wave = lambda a, k: (1 + .045 * math.sin(3 * a + r) + .025 * math.sin(7 * a)) * k; bob = lambda a, k: .05 * r * math.sin(3 * a + 1 + r) * k ** 2
        ring = lambda k, h, m=16: [(r * wave(a, k) * math.cos(a), r * wave(a, k) * math.sin(a), r * h * deep_ + bob(a, k)) for a in (i / m * math.tau for i in range(m))]
        rows, tones = [], ((1.0, -.12, SKINS * .85), (1.045, -.03, SKINS * .55), (.95, .13, CAPS * 1.25), (.72, .29, CAPS), (.40, .40, CAPS * .9))
        for k, h, t in tones: rows.append(p.add(ring(k, h), [t * (1 + .5 * noise.noise(Vector((i * .9, k * 5, r)))) for i in range(16)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(16): j = (i + 1) % 16; p.tie((a + i, a + j, b + j, b + i))
        mid = p.add([(0, 0, r * .44 * deep_)], [CAPS * 1.1])
        for i in range(16): p.tie((rows[-1] + i, rows[-1] + (i + 1) % 16, mid))
        for i in range(spots):
            a, k = i * 2.4, .30 + .55 * ((i * .37) % 1); h = float(np.interp(k, [0, .40, .72, .95], [.44, .40, .29, .13])); s = r * rng.uniform(.05, .10); c = Vector((r * wave(a, k) * math.cos(a), r * wave(a, k) * math.sin(a), r * h * deep_ + bob(a, k) + .012 * r))
            nrm = Vector((c.x * (.3 + k), c.y * (.3 + k), r)).normalized(); u = nrm.orthogonal().normalized(); v = nrm.cross(u); p.face([c + (u * math.cos(q) + v * math.sin(q)) * s * rng.uniform(.8, 1.2) for q in (e / 5 * math.tau for e in range(5))], SKINS * .7)
        half_ = PI / n
        for i in range(n):                             # gills: a bright valley, a pale ridge
            a = i / n * math.tau; at_ = lambda ang, k, h: (r * wave(ang, k) * math.cos(ang), r * wave(ang, k) * math.sin(ang), r * h * deep_ + bob(ang, k)); line = ((.99, -.12), (.58, .03), (.15, .10))
            for (k0, h0), (k1, h1) in zip(line, line[1:]):
                p.mat = 'glow-mushroom'; p.face([at_(a + half_ * .62, k0, h0), at_(a - half_ * .62, k0, h0), at_(a - half_ * .62, k1, h1), at_(a + half_ * .62, k1, h1)], SKINS * .5, False)
                p.mat = 'walnut'; m, e = a + half_, .055; low0, low1 = h0 - (e if k0 < .9 else .01), h1 - e * .6
                p.face([at_(m, k0, low0), at_(m - half_ * .38, k0, h0), at_(m - half_ * .38, k1, h1), at_(m, k1, low1)], [SKINS * .55, SKINS * .8, SKINS * .8, SKINS * .5], False); p.face([at_(m + half_ * .38, k0, h0), at_(m, k0, low0), at_(m, k1, low1), at_(m + half_ * .38, k1, h1)], [SKINS * .7, SKINS * .45, SKINS * .4, SKINS * .7], False)


def tree(p, x, z, h, r, bend=(.3, .1), tilt=(0, 0), seed=1.0, n=22, sides=10):
    top = (x + bend[0], h, z + bend[1]); t0 = r * .20
    limb(p, [(x, -.12, z), (x + bend[0] * .02, h * .10, z), (x - bend[0] * .25, h * .40, z - bend[1] * .2), (x + bend[0] * .45, h * .75, z + bend[1] * .5), (top[0], h + r * .08, top[2])], lambda t: t0 * (1.05 - .45 * t + .75 * max(0, 1 - t * 7) ** 1.5 + .25 * max(0, t - .85) * 6), STALK * .58, sides, 3, streak=.16, knob=.10, seed=seed)
    y = h - r * .50; u = (h - r * .5) / h; cx, cz = x + bend[0] * (.45 + .55 * (u - .75) / .25), z + bend[1] * (.5 + .5 * (u - .75) / .25)     # the torn ring under the cap
    rows = [[(cx + t0 * k * (1 + e * (i % 2)) * math.cos(a), y - dy * (1 + .6 * e * (i % 2)), cz + t0 * k * (1 + e * (i % 2)) * math.sin(a)) for i, a in ((i, -i / 14 * math.tau) for i in range(15))] for k, dy, e in ((1.7, .28 * r * .6, .22), (1.35, .10 * r * .6, 0), (.6, 0, 0))]; p.grid(rows, lambda i, j: SKINS * (.42, .65, .8)[i], back=True, flip=True)
    cap(p, top, r, tilt, n)
    return [((top[0] + r * .6 * math.cos(a), h - r * .30, top[2] + r * .6 * math.sin(a)), COLD, 1.0, 2.4) for a in (.4, 2.5, 4.6)]


def giant_a():
    p = Mine('giant_a', 168); lamps = tree(p, 0, 0, 5.6, 1.95, (.45, .25), (5, -4), 1.0) + tree(p, -.75, .55, 3.1, .92, (-.55, .3), (4, 9), 4.0, 16, 8)
    for x, z, h, r, l in ((.72, .62, .70, .24, (.25, .15)), (.95, .20, .42, .16, (.3, 0)), (.10, .95, .50, .19, (0, .25)), (-.15, 1.12, .26, .10, (-.2, .3)), (.85, -.55, .55, .20, (.2, -.2)), (-.62, -.62, .38, .15, (-.2, -.2))): mushroom(p, x, 0, z, h, r, l, sides=8 if r > .18 else 6)
    for x, z, s in ((.50, -.15, .30), (-.42, -.20, .34), (.30, .42, .26), (-.10, -.55, .30), (-1.12, .25, .24), (.62, -.85, .2)): stone(p, (x, s * .35, z), (s * 1.2, s * .8, s), blend(BLUE, UMBER, rng.random() * .6), 8)
    return p.done(.6, .36, lamps, .35)


def giant_b():
    p = Mine('giant_b', 169); lamps = tree(p, 0, 0, 3.7, 1.42, (-.35, .30), (6, 5), 7.0, 20, 9) + tree(p, .62, .25, 2.2, .78, (.42, .25), (8, -10), 9.0, 14, 7)
    for x, z, h, r, l in ((-.55, .45, .48, .18, (-.25, .15)), (-.30, .72, .30, .12, (0, .3)), (.35, .80, .36, .14, (.1, .3)), (.95, -.25, .28, .11, (.3, 0))): mushroom(p, x, 0, z, h, r, l, sides=7)
    for x, z, s in ((-.40, -.10, .28), (.28, -.35, .30), (.10, .42, .22), (.85, .45, .2)): stone(p, (x, s * .35, z), (s * 1.2, s * .8, s), blend(BLUE, UMBER, rng.random() * .6), 8)
    return p.done(.6, .36, lamps, .35)


def shrooms(name, seed, spots, rock=()):
    p = Mine(name, seed)
    for x, y, z, h, r, l in spots: mushroom(p, x, y, z, h, r, l, sides=8 if r > .2 else 6 if r > .09 else 5)
    for x, y, z, s in rock: stone(p, (x, y, z), (s * 1.3, s * .75, s), blend(BLUE, STEELY, rng.random() * .6), 9, False)
    return p.done(.4, .45, [((x, y + h * .85, z + .2), COLD, .8, .3 + 3 * r) for x, y, z, h, r, l in spots if r > .15], .3)


# ---------------------------------------------------------------- crane and cart
TIP = (-5.75, 5.45, 17.3); MAST = (-9.3, 12.2); REACH = math.hypot(TIP[0] - MAST[0], TIP[2] - MAST[1]); CRANE_TURN = math.degrees(math.atan2(TIP[0] - MAST[0], -(TIP[2] - MAST[1])))
def crane():
    """The diggers' derrick, its jib toward +z. It has been holding that cart since they left."""
    p = Mine('crane', 170); z1, y1 = REACH, TIP[1]
    log(p, (0, 0, 0), (0, 6.3, 0), .20, TIMBER, 9, 5, .16, 'b')
    for a in (45, 135, 225, 315): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); log(p, (c * .95, .06, s * .95), (c * .15, 1.25, s * .15), .085, OLD * 1.1, 6, 1)
    for a in (0, 90):
        with p.moved(rot=(0, a + 45, 0)): p.block(2.1, .17, .22, 0, .085 + a * .0001, 0, OLD * (.9 + a / 600), 'D')
    for y, t in ((1.35, RUST), (3.1, STEEL * 1.2), (5.95, RUST * .9)):
        with p.stand(0, y, 0): p.turn([(.19, -.05, .8), (.215, -.045, 1.1), (.215, .045, 1.4), (.18, .05, 1.4)], t, 9)
    for s in (-1, 1): log(p, (s * .20, 1.62, .18), (s * .07, y1 + .02, z1 + .08), .095, TIMBER * (.95 + .1 * s), 7, 3, .075)     # the jib, two poles
    for t in (.25, .5, .75): y, z, w = 1.62 + (y1 - 1.62) * t, .18 + (z1 - .1) * t, .22 - .13 * t; p.block(w * 2, .07, .09, 0, y, z, OLD, '')
    p.pipe([(-.05, 6.15, .10), (-.05, y1 + .12, z1)], .017, STEEL * 1.3, 4); p.pipe([(.05, 6.15, .10), (.05, y1 + .12, z1)], .017, STEEL * 1.3, 4)
    p.pipe([(0, 6.15, -.1), (-.6, 3.0, -1.6), (-.95, .25, -2.2)], .020, ROPE * .9, 4); p.pipe([(0, 6.15, -.1), (.7, 3.0, -1.4), (1.1, .25, -1.9)], .020, ROPE * .9, 4)
    for x, z in ((-.95, -2.2), (1.1, -1.9)): p.pipe([(x, 0, z), (x * 1.02, .30, z - .04)], .035, RUST, 5); stone(p, (x + .2, .10, z), (.22, .14, .18), None, 8)
    for y, z, r in ((y1 - .02, z1, .17), (6.05, .24, .14)):                # sheaves
        with p.moved((0, y, z), SIDE): p.turn([(0, -.035, 1.0), (r, -.035, 1.0), (r * .82, 0, .5), (r, .035, 1.3), (0, .035, 1.2)], RUST * 1.1, 10)
    y, z = 1.02, .52                                                       # the winch at its foot
    for s in (-1, 1): p.block(.08, .9, .13, s * .42, .62, z, OLD * 1.2, 'D'); log(p, (s * .42, .95, z), (s * .13, 1.2, .1), .05, OLD, 5, 1)
    log(p, (-.40, y, z), (.40, y, z), .11, PALE, 9, 1, rough=.04); p.pipe([(-.62, y, z), (.60, y, z)], .024, STEEL * 1.4, 5)
    for k in range(7): x = -.21 + k * .07; p.pipe([(x + .035 * a / math.tau, y + .135 * math.cos(a), z + .135 * math.sin(a)) for a in (q / 8 * math.tau for q in range(9))], .028, STEEL * (1.0 + .3 * (k % 2)), 3)
    with p.moved((.50, y, z), SIDE): n = 12; q = [((.21 if k % 2 else .17) * math.cos(k / n * math.tau), (.21 if k % 2 else .17) * math.sin(k / n * math.tau)) for k in range(n)]; p.sweep(q, [(0, 0), (0, .03, .8)], RUST, cap=1.2); p.face([(a, b, 0) for a, b in q[::-1]], RUST * .7)
    p.pipe([(-.60, y, z), (-.62, y + .30, z + .10), (-.64, y + .31, z + .10)], .020, STEEL * 1.5, 5); p.pipe([(-.62, y + .30, z + .10), (-.86, y + .30, z + .10)], .030, WOOD * 1.5, 6)
    p.pipe([(0, y + .12, z - .02), (0, 5.92, .38)], .022, STEEL * 1.4, 4); p.pipe([(0, 6.18, .26), (0, (y1 + 6.18) / 2 + .02, z1 / 2), (0, y1 + .16, z1 - .02)], .022, STEEL * 1.4, 4)
    p.pipe([(.17, 2.95, .05), (.42, 3.12, .05), (.56, 3.14, .05), (.60, 3.07, .05)], .018, STEEL * 1.4, 4)          # the arm for the lamp
    number_plate(p, 0, 1.92, .195, .24, .14, 3)
    return p.done(.4, .30, [((.6, 2.75, .05), FLAME, 1.5, 2.6)], .45)


def cart_hang():
    p = Mine('cart_hang', 171)
    with p.moved((0, .85, 0)): chain(p, [(0, -1.01, 0), (0, -3.45, 0)], .16, STEEL * 1.5, .016)
    first = len(p.tones); drop = p.moved((0, .85, 0)); drop.__enter__(); p.pipe([(0, -3.40, 0), (0, -3.55, 0), (.06, -3.66, 0), (.13, -3.58, 0), (.12, -3.50, 0)], .024, STEEL * 1.6, 5)
    with Within(p, Matrix.Translation((.05, -3.62, 0)) @ Matrix.Rotation(math.radians(74), 4, 'Z') @ Matrix.Translation((-.93, -.295, 0))): cart(p, 1.70, 1.0, inside=RUST * .95)
    for s in (-1, 1): chain(p, [(.05, -3.60, 0), (-.40, -3.75, s * .42)], .09, STEEL * 1.4, .012)
    drop.__exit__(); p.tones[first:] = [np.minimum(.75, t * 3.4 + .012) for t in p.tones[first:]]; return p.done(.4, .52, [((-1.6, -2.4, 1.6), COLD, .9, 4), ((1.6, -2.4, 1.6), COLD, .8, 4)], .4)


def oil_lamp():
    p = Mine('oil_lamp', 172, True); p.pipe([(0, 0, 0), (0, -.10, 0)], .008, STEEL * 1.5, 3); lamp(p, 0, -.06, 0, 1.25); return p.done(.15, .5, (), .4)


def post():
    p = Mine('post', 173, True)
    log(p, (0, 0, 0), (.02, 1.08, .01), .072, TIMBER, 7, 2, .060, 'b')
    for y in (.90, .97): p.pipe([(.078 * math.cos(a), y + .014 * math.sin(a * 2), .078 * math.sin(a)) for a in (k / 6 * math.tau for k in range(7))], .016, ROPE, 3)
    for x, z, s in ((.13, .05, .11), (-.12, .07, .12), (.02, -.14, .12)): stone(p, (x, s * .3, z), (s * 1.1, s * .8, s), None, 7)
    return p.done(.3, .35, (), .6)


def lines():
    """Where posts stand along the edges and which of them a rope joins: lists of (x, d)."""
    e = .30; out = []
    out.append([(x, near(x) - e) for x in (-11.7, -10.1, -8.55, -7.05)]); out.append([(x, near(x) - e) for x in (-4.95, -3.6, -2.15)])
    out.append([(2.15, near(2.15) - e), (3.7, near(3.7) - e), (5.2, near(5.2) - e), (6.42, 14.35)] + [(al(d) + e + .08, d) for d in (16.0, 17.6, 19.2, 20.8, 22.4)] + [(6.42, 23.95), (5.2, far(5.2) + e), (3.7, far(3.7) + e), (2.15, far(2.15) + e)])
    out.append([(x, far(x) + e) for x in (-2.15, -3.6, -4.95)]); out.append([(x, far(x) + e) for x in (-7.05, -8.55, -10.1, -11.7)])
    out.append([(11.9, near(11.9) - e), (11.02, 13.7)] + [(ar(d) - e - .08, d) for d in (15.3, 16.9, 18.5, 20.1, 21.7)] + [(11.02, 23.5), (11.9, far(11.9) + e)])
    return out


def ropes():
    p = Mine('ropes', 174, True)
    for line in lines():
        for k, (a, b) in enumerate(zip(line, line[1:])):
            for y, sag, t in ((.93, .17, ROPE), (.52, .13, ROPE * .8)):
                if y < .6 and (k * 7 + len(line)) % 5 == 0: continue
                p.pipe([(a[0] + (b[0] - a[0]) * t_, y - sag * 4 * t_ * (1 - t_), -(a[1] + (b[1] - a[1]) * t_)) for t_ in (0, .28, .72, 1)], .023, t * rng.uniform(.8, 1.1), 3)
            if k % 3 == 1:                             # a rag of hotel linen, so that one sees it in the dark
                x, z = (a[0] + b[0]) / 2, -(a[1] + b[1]) / 2; w = Vector((b[0] - a[0], 0, -(b[1] - a[1]))).normalized() * .07; c = Vector((x, .77, z)); q = [c - w, c + w, c + w * .9 + Vector((0, -.26, 0)), c - w * .2 + Vector((0, -.34, 0))]
                for f in (q, q[::-1]): p.face(f, [rgb('#b9b5a6') * k_ for k_ in (.8, .7, .9, 1.0)] if f is q else [rgb('#b9b5a6') * k_ for k_ in (1.0, .9, .7, .8)], False)
    return p.done(.3, .5, (), .5)


def gravel():
    """A patch of what lies about: pebbles, chips of ore, splinters of timber. Flat enough to walk over."""
    p = Mine('gravel', 183, True); p.crisp = 1
    for k in range(34):
        a, q = k * 2.4, 1.25 * math.sqrt((k + .5) / 34) * rng.uniform(.8, 1.1); r = rng.uniform(.035, .12) * (1.15 - .4 * q); x, z = q * math.cos(a), q * math.sin(a); m = 4 + k % 2; turn = rng.uniform(0, 6)
        t = blend(blend(STEELY, ROCK, rng.random()), BLUE, rng.random() * .4) * rng.uniform(.6, 1.05); ring = [(x + r * rng.uniform(.75, 1.2) * math.cos(turn - i / m * math.tau), .002, z + r * rng.uniform(.7, 1.1) * math.sin(turn - i / m * math.tau)) for i in range(m)]
        a = p.add(ring + [(x + r * .2, min(.029, r * .5), z - r * .15)], [t * (.55, .9, 1.2, .8, .7)[i] for i in range(m)] + [t * 1.35], False)
        for i in range(m): p.tie((a + i, a + (i + 1) % m, a + m))
    for x, z, l, w, turn in ((.3, .2, .34, .022, .5), (-.55, -.3, .26, .018, 2.2), (.1, -.85, .30, .02, 1.3)):
        c, s = math.cos(turn), math.sin(turn); p.face([(x + u * c - v * s, .012, z - u * s - v * c) for u, v in ((-l / 2, -w), (l / 2, -w * .4), (l / 2 + .03, w * .5), (-l / 2, w))], PALE * rng.uniform(.5, .8), False)
    return p.done(.1, 1, (), .2)


# ---------------------------------------------------------------- what was delivered to the wrong place
def pallet():
    """Planks laid out for furniture, and the straw it was packed in."""
    p = Mine('pallet', 175, True)
    with p.moved(rot=(-90, 0, 0)):                     # x along, second axis into the depth
        for k in range(7):
            y = .74 - k * .285; long = rng.uniform(2.5, 2.95)
            with p.moved((rng.uniform(-.10, .10), y, .001), (0, 0, rng.uniform(-1.6, 1.6))): slat(p, long, .25, .024, rng.choice((TIMBER, OLD, PALE * .9, OLD * 1.2)), (1, 1), 1)
    for k in range(34): a, x, z = rng.uniform(0, 6.3), rng.uniform(-1.45, 1.45), rng.uniform(.55, 1.25); s = rng.uniform(.08, .20); p.face([(x, .027, z), (x + .010 * math.sin(a), .027, z + .010 * math.cos(a)), (x + s * math.cos(a), .030, z - s * math.sin(a))], STRAW * rng.uniform(.5, 1.0), False)
    return p.done(.2, .5, (), .5)


def crate():
    """What is left of its case: two sides, still standing, with the label nobody read. The wardrobe stands between them."""
    p = Mine('crate', 176, True)
    for s, posts, boards in ((-1, ((-.60, 3.35), (.30, 2.75)), ((.30, 1.18, .30, 1), (.78, 1.22, .28, -1.5), (1.50, 1.12, .32, 2), (2.45, 1.15, .27, -1))), (1, ((-.60, 3.10), (.34, 1.55)), ((.28, 1.22, .32, -1), (.72, 1.10, .24, 2), (1.28, 1.20, .30, -3)))):
        x = s * 1.17
        for z, h in posts: p.block(.085, h, .085, x + s * .065, h / 2, z, TIMBER * rng.uniform(.8, 1.05), 'D')
        for y, long, wide, tilt in boards:
            with p.moved((x, y, -.14), (0, 90, 0)), p.moved(rot=(0, 0, tilt)), p.moved((0, 0, -.014)): slat(p, long, wide, .026, rng.choice((PALE, TIMBER, OLD * 1.3)), (1, 1), 1, back=True)
    with p.moved((-1.255, 1.50, .02), (0, -90, 0)): p.face([(x, y, .0) for x, y in rect(.30, .20)], CREAM * 1.2, False); p.face([(x, y, .002) for x, y in rect(.22, .035, 0, .035)], BLACK * 3, False); p.face([(x, y, .002) for x, y in rect(.14, .025, -.03, -.035)], BLACK * 3, False)
    with p.moved((1.62, 0, -.52), (-9, 0, -7)):        # its front leans beside it
        for k in range(4):
            with p.moved((.02 * (k % 2), .35 + k * .52, 0), (0, 0, rng.uniform(-2, 2))): slat(p, .92, .30, .024, (PALE, TIMBER, PALE * .9, OLD * 1.3)[k], (1, 1), 0, back=True)
        for x in (-.30, .30): p.block(.09, 2.05, .035, x, 1.05, .04, OLD, 'B')
    return p.done(.35, .32, (), .5)


def portal():
    """The last timber set of the mine, where it breaks into the cave. Origin in the middle of the doorway, front into the room."""
    p = Mine('portal', 177, True)
    for s in (-1, 1):
        log(p, (s * 2.22, 0, .42), (s * 2.16, 4.32, .42), .185, TIMBER * (1 + .06 * s), 8, 2, .165, ''); p.block(.52, .12, .50, s * 2.22, .06, .42, OLD, 'D')
        for y in (.95, 3.55):
            with p.stand(s * 2.2, y, .42): p.turn([(.18, -.035, .8), (.196, -.03, 1.1), (.196, .03, 1.4), (.17, .035, 1.4)], RUST, 9)
        log(p, (s * 2.14, 3.55, .42), (s * 1.62, 4.36, .42), .085, OLD * 1.1, 6, 1); wedge(p, s * 2.05, 4.345, .42, .30, .09, .22, 0 if s < 0 else 180)
    log(p, (-2.95, 4.54, .42), (2.9, 4.50, .44), .19, TIMBER, 8, 3)
    for x, w, tilt in ((-2.1, 1.0, 3), (-1.0, .95, -2), (.1, 1.1, 1), (1.2, .9, -3), (2.2, 1.0, 2)):
        with p.moved((x, 4.92, .26), (-14, 0, tilt)): slat(p, w * 1.15, .36, .035, rng.choice((OLD, PALE * .8, TIMBER)), nails=1)
    for x, y, s in ((-1.7, 4.80, .20), (.5, 4.82, .22), (1.7, 4.80, .17)): stone(p, (x, y, .50), (s * 1.2, s * .8, s), None, 8, False)
    number_plate(p, 0, 4.52, .625, .34, .20, 2)
    root(p, [(-2.6, 5.4, .5), (-2.45, 4.7, .66), (-2.55, 3.9, .62), (-2.42, 3.1, .64), (-2.5, 2.4, .6)], .055, sides=5, hairs=1); root(p, [(1.5, 5.5, .5), (1.62, 4.9, .68), (1.95, 4.45, .68), (2.05, 3.95, .64)], .045, sides=5, hairs=1)
    return p.done(.4, .30, (), .5)


# ---------------------------------------------------------------- far below
def below():
    """Far down shine the windows of a corridor. It is only as large as a doll's house, but who would know that from the bridge."""
    p = Mine('below', 178)
    n = 10; at = lambda k: 1 - .78 * (1 - .80 ** k) / (1 - .80 ** n)      # every bay smaller than the last: it runs away into the dark
    where, x = [], 0
    for k in range(n + 1): where.append((x, at(k))); x += .52 * at(k)
    base = lambda x, y, f, z=0.0: (x - 1.4, y * f - .35 * (1 - f), z - 1.6 * (1 - f))
    for k in range(n):
        (x0, f0), (x1, f1) = where[k], where[k + 1]; dim = .9 - .06 * k
        for lo, hi, t in ((0, .16, .030), (.16, .52, .018), (.52, .60, .034), (.60, .96, .018), (.96, 1.10, .036)): p.mat = 'walnut'; p.face([base(x0, lo, f0), base(x1, lo, f1), base(x1, hi, f1), base(x0, hi, f0)], BRICKS * t * dim * 6, False)
        p.mat = 'walnut'; p.face([base(x0, 1.10, f0), base(x1, 1.10, f1), base(x1, 1.22, f1, -.30), base(x0, 1.22, f0, -.30)], BRICKS * .10, False)
        for row, (lo, hi) in enumerate(((.20, .48), (.64, .92))):
            dark = (k * 5 + row * 3) % 7 == 0
            if dark: continue
            u0, u1 = x0 + (x1 - x0) * .28, x0 + (x1 - x0) * .72; g0, g1 = f0 + (f1 - f0) * .28, f0 + (f1 - f0) * .72; p.mat = 'glow-window'
            p.face([base(u0, lo, g0, .012), base(u1, lo, g1, .012), base(u1, hi, g1, .012), base((u0 + u1) / 2, hi + .035, (g0 + g1) / 2, .012), base(u0, hi, g0, .012)], rgb('#ffc27a'), False)
            p.mat = 'walnut'; m, g = (u0 + u1) / 2, (g0 + g1) / 2; p.face([base(m - .006, lo, g, .016), base(m + .006, lo, g, .016), base(m + .006, hi + .03, g, .016), base(m - .006, hi + .03, g, .016)], BLACK, False)
            if (k, row) == (2, 0): p.face([base(u0 + .02, lo, g0, .018), base(u0 + .085, lo, g0, .018), base(u0 + .08, lo + .13, g0, .018), base(u0 + .062, lo + .15, g0, .018), base(u0 + .064, lo + .19, g0, .018), base(u0 + .042, lo + .19, g0, .018), base(u0 + .044, lo + .15, g0, .018), base(u0 + .022, lo + .13, g0, .018)], BLACK * .3, False)   # somebody is standing there, looking up
    return p.done(.1, 1, (), 0)
BRICKS = rgb('#5a3a36')


def lost():
    """Luggage of a guest who took the wrong lift."""
    p = Mine('lost', 179)
    with p.stand(0, 0, 0, (0, 14, 0)): p.sweep(rect(.74, .30), [(0, 0, .6), (.0, .02, .9), (0, .50, 1.0), (-.02, .52, 1.4)], WINE * 1.35, cap=1.1)
    with p.moved((0, 0, 0), (0, 14, 0)):
        for x in (-.22, .22): p.block(.05, .53, .318, x, .265, 0, DARK * 1.8, 'D')
        p.pipe([(-.10, .52, 0), (-.08, .585, 0), (.08, .585, 0), (.10, .52, 0)], .014, DARK * 2, 5); p.mat = 'brass'
        for x in (-.22, .22): p.block(.06, .045, .02, x, .36, .165, GOLD * 1.1, 'B')
        for x in (-.36, .36): p.stud(x, .04, .148, .025, GOLD); p.stud(x, .47, .148, .025, GOLD)
        p.mat = 'walnut'
    with p.moved((.62, .13, .20), (0, -24, 0)): p.block(.46, .26, .32, 0, 0, 0, rgb('#6a5a3c'), 'D'); p.block(.05, .27, .33, -.12, 0, 0, DARK * 1.6, 'D'); p.block(.05, .27, .33, .12, 0, 0, DARK * 1.6, 'D')
    with p.stand(.62, .26, .20):                        # the bell of the front desk on top of it
        p.turn([(.085, 0, .8), (.08, .012, 1.3), (.02, .02)], WOOD, 8); p.mat = 'brass'; p.turn([(.064, .022, 1.6), (.050, .056, 1.0), (.032, .080, 1.4), (.010, .088, 1.2), (.013, .104, 1.5), (0, .11, 1.5)], GOLD, 9); p.mat = 'walnut'
    p.pipe([(-.50, .02, .10), (-.42, .55, -.02), (-.36, .92, -.12)], lambda t: .014 + .030 * math.sin(PI * min(1, t * 1.25)) * (t < .8), rgb('#26354a') * 1.6, 7); p.pipe([(-.36, .92, -.12), (-.35, .99, -.14), (-.30, 1.02, -.15), (-.27, .97, -.14)], .013, EDGE, 5)
    key(p, .16, .012, .52, 60, 1.3, GOLD * 1.3, tag=CLAY * 1.6)
    return p.done(.35, .32, (), .5)


# ---------------------------------------------------------------- the plan, in game coordinates
def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')


GIANTS = [('giant_a', 5.4, 8.2, 25), ('giant_a', -7.9, 30.4, 200), ('giant_b', 6.9, 28.9, 120), ('giant_b', 10.5, 3.2, 190), ('giant_b', -10.7, 2.6, 60), ('giant_b', 11.0, 34.6, 300)]
def plan():
    placed, stands = [], []
    def put(piece, x, d, turn=0, y=0.0): placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5)})
    def solid_(x, d, u, v=None): stands.append((x - u, x + u, d - (v or u), d + (v or u)))
    for name in ('chasm', 'ground', 'rails', 'roots', 'ropes'): put(name, 0, 0)
    for name in ('walls', 'dome', 'bridge'): put(name, 0, 0); put(name, 0, L, 180)
    for k in range(3): put('chandelier', 0, HEART, 120 * k)
    put('portal', 0, 0, 180); put('portal', 0, L); stands.extend([(s * 2.25 - .25, s * 2.25 + .25, a, b) for s in (-1, 1) for a, b in ((0, .75), (L - .75, L))])
    put('crane', *MAST, CRANE_TURN); solid_(*MAST, .95); solid_(-10.75, 10.35, .25); solid_(-8.9, 10.1, .25)
    c, s = math.cos(math.radians(CRANE_TURN)), math.sin(math.radians(CRANE_TURN)); put('oil_lamp', MAST[0] + .60 * c + .05 * s, MAST[1] + .60 * s - .05 * c, 0, 3.07); put('oil_lamp', 2.66, 37.42, 0, 4.36)
    moving = [{'piece': 'cart_hang', 'x': TIP[0], 'y': TIP[1], 'z': -TIP[2], 'rotY': round(math.radians(72), 5), 'node': 'cart_swing', 'axis': 'x', 'speed': .75, 'swing': .045}]
    for name, x, d, turn in GIANTS:
        put(name, x, d, turn, -.18 if void(x, d) else 0)
        if not void(x, d): solid_(x, d, 1.05 if name == 'giant_a' else .85)
    put('giant_b', -10.6, 17.6, 40, -3.1); put('giant_b', 4.0, 21.8, 250, -4.6)          # two more have climbed out of the chasm
    for line in lines():
        for x, d in line: put('post', x, d, (x * 97 + d * 31) % 360)
    for s_, y in ((6, -1.7), (13.5, -2.7), (22, -1.4), (27, -4.4), (33.5, -2.2), (41, -3.6), (48, -1.6), (55, -4.9), (62, -2.4), (68, -3.4)):
        x, d, nx, nd = pit(s_); k = lean(y) + (.10 if abs(x) < 12.5 else .45); put('ledge', x + nx * k, d + nd * k, math.degrees(math.atan2(nx, -nd)), y)
    for i in range(20):                                # hanging rock, not where the roots are
        x, d = -10.4 + (i * 6.1) % 20.8, 3.0 + (i * 8.7 + 2.1 * (i % 3)) % 32
        if math.hypot(x, d - HEART) > 3.6 and math.hypot(x + 7.3, d - 21.6) > 1.6: put(('stal_a', 'stal_b')[i % 2], x, d, i * 77 % 360, vault(x, d) - .2)
    for x, d, turn, big in ((-12.0, 11.0, 90, 1), (-12.0, 24.9, 90, 0), (12.0, 24.4, -90, 1), (-11.0, 35.8, 45, 1), (9.4, 36.9, 0, 1), (-4.3, 37.1, 0, 0), (4.6, .95, 180, 0), (-5.0, .95, 180, 1), (7.6, 1.5, 200, 1), (8.1, 5.4, 330, 0), (12.3, 5.9, -90, 0), (-12.2, 4.4, 90, 0), (-12.3, 26.7, 90, 0), (12.2, 31.3, -90, 0), (3.0, 10.0, 30, 0), (-3.3, 27.0, 200, 0)):
        put('boulders_a' if big else 'boulders_b', x, d, turn); a = math.radians(turn); u, v = ((.95, .5) if big else (.62, .42)); u, v = (v, u) if abs(math.sin(a)) > .9 else (u, v) if abs(math.sin(a)) < .1 else ((u + v) / 2 + .1,) * 2; stands.append((x - u, x + u, d - v, d + v))
    for x, d, turn, big in ((-11.9, 9.7, 90, 1), (12.1, 6.9, -90, 1), (3.35, 9.55, 20, 0), (12.1, 25.6, -90, 1), (-12.1, 25.9, 90, 1), (-10.2, 35.0, 60, 1), (4.5, 36.95, 0, 1), (-4.9, 36.8, 0, 0), (-3.9, 1.0, 180, 1), (3.7, 1.0, 180, 0), (8.5, 1.2, 190, 1), (7.7, 4.7, 300, 0), (-12.2, 5.0, 90, 0), (-3.0, 27.55, 20, 0), (12.3, 31.0, -90, 0), (-9.6, 13.2, 160, 0), (10.6, 24.6, 0, 0), (6.9, 13.55, 200, 0), (-7.2, 36.9, 0, 1), (12.0, 13.0, -90, 0)):
        put('shrooms_a' if big else 'shrooms_b', x, d, turn)
        if big and brink(x, d) > .2: solid_(x, d, .4)
    for x, d, turn in ((-2.6, 3.2, 0), (3.0, 4.6, 70), (-6.6, 5.2, 200), (-3.2, 11.0, 130), (1.7, 9.0, 20), (8.6, 8.0, 310), (4.2, 12.4, 90), (-9.0, 8.6, 250), (8.8, 11.6, 160), (-1.9, 26.4, 40), (3.0, 27.4, 100), (-8.8, 26.4, 300), (.6, 30.6, 220), (9.2, 26.8, 10), (3.4, 32.6, 180), (-5.4, 34.2, 60), (9.0, 32.0, 120), (-2.6, 35.0, 280)):
        must(edge(x, d) > 1.35, f'gravel over the edge {x, d}'); put('gravel', x, d, turn)
    for k in (0, 2, 4, 5, 7, 8, 10, 11, 13, 14):     # stones all round the pool
        (x, d), (x1, d1) = POOL[k], POOL[(k + 1) % len(POOL)]; ux, ud = x - 10.2, d - 3.35; l = math.hypot(ux, ud); x, d = (x + x1) / 2 + ux / l * .12, (d + d1) / 2 + ud / l * .12
        if brink(x, d) > .5: put('boulders_b', x, d, math.degrees(math.atan2(ux, -ud)))
    side = lambda x, d, turn: {'x': x, 'z': -d, 'rotY': round(math.radians(turn), 5)}
    wardrobes, dressers = [side(-11.82, 7.25, 90), side(11.82, 28.5, -90), side(-11.82, 32.0, 90)], [side(11.92, 9.4, -90), side(6.9, 36.92, 0)]
    for s in wardrobes:
        put('pallet', s['x'], -s['z'], math.degrees(s['rotY'])); put('crate', s['x'], -s['z'], math.degrees(s['rotY'])); w = 1 if s['rotY'] > 0 else -1
        for a, b in ((-1.45, -1.0), (1.0, 2.15)): q = sorted((-s['z'] + a * w, -s['z'] + b * w)); stands.append((*sorted((s['x'] - w * .7, s['x'] + w * .5)), *q))
    for s in dressers: put('pallet', s['x'], -s['z'], math.degrees(s['rotY']))
    put('lost', 11.9, 11.95, -100); solid_(11.9, 11.95, .45, .85)
    put('below', -8.9, 18.9, 84, -6.3)
    for x, d in ((11.3, 12.1), (-11.0, 25.5), (11.3, 25.8)): solid_(x, d, .4)      # where the great roots reach the ground
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, y, d, c, i, q in LAMPS]
    # Everything one cannot walk through, on a grid of 25 cm, then cut into as few boxes as possible: they never overlap.
    n, m = int(W / .25), int(L / .25); full = np.zeros((n, m), bool); taken = [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    for i in range(n):
        for j in range(m):
            x, d = -W / 2 + .25 * (i + .5), .25 * (j + .5); hit = brink(x, d) < .5 and not (abs(x) < 1.75 and (d < .5 or d > L - .5))
            if not hit and not on(x, d, BRIDGE): hit = void(x, d) or edge(x, d) < .42 or (1.75 < abs(x) < 2.05 and 13.2 < d < 24.8)
            full[i, j] = hit or any(on(x, d, b, .02) for b in stands)
            if any(b['minX'] < x < b['maxX'] and b['minZ'] < -d < b['maxZ'] for b in taken): full[i, j] = brink(x, d) < .5 and full[i, j]
    left, solid = full.copy(), []
    while left.any():
        best = None
        for i, j in np.argwhere(left)[:40]:
            w = 1
            while i + w < n and left[i + w, j]: w += 1
            h = 1
            while j + h < m and left[i:i + w, j + h].all(): h += 1
            h2 = 1
            while j + h2 < m and left[i, j + h2]: h2 += 1
            w2 = 1
            while i + w2 < n and left[i + w2, j:j + h2].all(): w2 += 1
            for a, b in ((w, h), (w2, h2)):
                if best is None or a * b > best[0]: best = (a * b, i, j, a, b)
        _, i, j, a, b = best; left[i:i + a, j:j + b] = False; solid.append({'minX': round(-W / 2 + .25 * float(i), 3), 'maxX': round(-W / 2 + .25 * float(i + a), 3), 'minZ': round(-.25 * float(j + b), 3), 'maxZ': round(-.25 * float(j), 3)})
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -11.6}, 'lights': lights,
              'water': [{'x': 10.3, 'z': -3.4, 'width': 5.0, 'length': 4.8, 'y': WATER, 'color': '#07131c'}]}
    return layout, taken, stands + [(b['minX'], b['maxX'], -b['maxZ'], -b['minZ']) for b in taken]


def check_plan(layout, taken):
    boxes = layout['colliders'] + taken; xs, ds = np.arange(-W / 2, W / 2 + .01, lib.STEP), np.arange(0, L + .01, lib.STEP); room = lib.grid(boxes); free = room >= .4; seen = lib.flood(free, lib.cell(0, -1))
    def reached(x, z, map_): i, j = lib.cell(x, z); return bool(map_[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.3, s['z'] + math.cos(s['rotY']) * 1.3) for s in layout['wardrobes'] + layout['dressers']]; report = {'exit': reached(0, -37, seen), 'fronts': [reached(*f, seen) for f in fronts], 'colliders': len(layout['colliders'])}
    for name, keep, least in (('bridge', xs < 4, 3.0), ('arch', xs > 4, 2.6)):
        only = room.copy(); only[np.ix_(~keep, (ds > 15) & (ds < 23))] = 0
        for wide in (3.5, 3.4, 3.2, 3.0, 2.8, 2.6, 2.4, 2.2, 1.6):
            if reached(0, -36, lib.flood(only >= wide / 2 - 1e-6, lib.cell(0, -2))): break
        else: wide = 0
        report[name + ', m wide'] = wide; must(wide >= least - .21, f'{name} {wide}')
    report['bridge between colliders'] = round(min(b['minX'] for b in boxes if b['minX'] > .5 and b['minZ'] < -19 < b['maxZ']) - max(b['maxX'] for b in boxes if b['maxX'] < -.5 and b['minZ'] < -19 < b['maxZ']), 2)
    clear_arch = [min(b['minX'] for b in boxes if b['minX'] > 9 and b['minZ'] < -d < b['maxZ']) - max(b['maxX'] for b in boxes if 5 < b['maxX'] < 9 and b['minZ'] < -d < b['maxZ']) for d in np.arange(14.6, 23.3, .25) + .01]; report['arch between colliders'] = round(min(clear_arch), 2); must(min(clear_arch) >= 2.6, 'arch too narrow')
    fronts4 = [round(float(lib.clearance(s['x'] + math.sin(s['rotY']) * 1.36, s['z'] + math.cos(s['rotY']) * 1.36, [b for b in boxes if b not in taken])), 2) for s in layout['wardrobes'] + layout['dressers']]; report['room before furniture'] = fronts4; must(min(fronts4) >= .65, 'furniture blocked')
    report['unreached free cells'] = int((free & ~seen).sum()); report['in the doorways'] = sum(b['minX'] < 1.8 and b['maxX'] > -1.8 and (b['maxZ'] > -4 or b['minZ'] < -34) for b in boxes if not (abs(b['minX']) >= 1.74 and abs(b['maxX']) >= 1.74 and b['minX'] * b['maxX'] > 0))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .03 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .03]; report['overlapping'] = len(clash)
    small = seen[::2, ::2]; cells = [tuple(c) for c in np.argwhere(small)]; worst = (0, None)          # dead ends: block a disc 1.3 m wide, see how deep the part is that is cut off
    for c in cells[::3]:
        i, j = np.ogrid[:small.shape[0], :small.shape[1]]; disc = np.hypot(i - c[0], j - c[1]) * .5 <= 1.3; from_ = (26, 2) if not disc[26, 2] else (26, 74); rest = lib.flood(small & ~disc, from_); lost_ = np.argwhere(small & ~disc & ~rest)
        if len(lost_): deep_ = float(np.hypot(*(lost_ - np.array(c)).T).max()) * .5; worst = max(worst, (deep_, (c[0] * .5 - 13, c[1] * .5)))
    report['deepest dead end'] = worst; e = layout['eyes']; report['room round the eyes'] = round(float(lib.clearance(e['x'], e['z'], boxes)), 2)
    air = [(x, d) for i, x in enumerate(xs) for j, d in enumerate(ds) if seen[i, j] and not on(x, d, BRIDGE, .01) and (void(x, d) or edge(x, d) < .35)]; report['reached over the edge'] = len(air)
    print('CHECK plan', json.dumps(report)); [print('CLASH', c) for c in clash[:5]]
    must(report['exit'] and all(report['fronts']), 'reach'); must(not report['in the doorways'], 'doorways'); must(not clash, 'clash'); must(worst[0] <= 5, 'dead end'); must(not air, f'over the edge {air[:3]}'); must(report['room round the eyes'] >= .95, 'eyes')


def check_world(layout, meshes):
    names, pts, tris, count, outside = [], [], [], 0, []
    for s in layout['placements'] + layout['moving']:
        mesh = meshes[s['piece']]; m = np.array(spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -13.02 or high[0] > 13.02 or low[1] < -.02 or high[1] > 38.02 or low[2] < DEEP - .3 or high[2] > 10.02: outside.append((s['piece'], np.round([*low, *high], 2).tolist()))
        if s['piece'] not in ('ground', 'dome'):
            zone = q[(np.abs(q[:, 0]) < 1.8) & ((q[:, 1] < 4) | (q[:, 1] > 34)) & (q[:, 2] < 4.0) & (q[:, 2] > .035)]
            if s['piece'] == 'walls': zone = zone[(np.minimum(zone[:, 1], L - zone[:, 1]) > .30)]
            if len(zone): outside.append((s['piece'], 'in a door zone', len(zone), np.round(zone[0], 2).tolist()))
        lane = q[(np.abs(q[:, 0]) < 1.5) & (q[:, 2] > .3) & (q[:, 2] < 3.4) & (q[:, 1] > .5) & (q[:, 1] < 37.5)]
        if len(lane): outside.append((s['piece'], 'in the lane of Clatter', len(lane), np.round(lane[0], 2).tolist()))
        for f in mesh.polygons: v = [count + i for i in f.vertices]; tris += [(v[0], v[i], v[i + 1]) for i in range(1, len(v) - 1)]; names += [s['piece']] * (len(v) - 2)
        pts += [tuple(r) for r in q]; count += len(q)
    print('CHECK outside the room, in the door zones or in the lane:', outside or 'none'); must(not outside, 'outside')
    for d in (0, L - .45):                             # the game's own casing and door, 3.0 x 4.0 x 0.45
        i = len(pts); pts += [(x, d + e, h) for x in (-1.5, 1.5) for e in (0, .45) for h in (0, 4)]; quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)]; tris += [tuple(i + v for v in t) for a, b, c, e in quads for t in ((a, b, c), (a, c, e))]; names += ['casing'] * 10
    tree_ = BVHTree.FromPolygons(pts, tris); golden = PI * (3 - math.sqrt(5)); leaks, wrong, rays = [], {}, 0
    for x, d in ((0, 1.2), (-8, 5), (8, 6.5), (-7.4, 12.3), (1.5, 13.5), (-1.3, 17), (1.3, 21), (8.9, 16), (8.8, 21), (9.5, 26), (-9, 26), (0, 30), (-6, 34.5), (9, 32), (0, 36)):
        for i in range(900):
            z = 1 - 2 * (i + .5) / 900; r = math.sqrt(1 - z * z); way = Vector((r * math.cos(i * golden), r * math.sin(i * golden), z)); hit, normal, k, dist = tree_.ray_cast(Vector((x, d, 1.7)), way); rays += 1
            if hit is None: leaks.append((x, d, [round(v, 2) for v in way]))
            elif normal.dot(way) > 0 and names[k] != 'casing': wrong.setdefault(names[k], []).append([round(v, 2) for v in hit])
    s = next(q for q in layout['placements'] if q['piece'] == 'below'); mesh = meshes['below']; lit = [spin(s) @ f.center for f in mesh.polygons if mesh.materials[f.material_index].name == 'glow-window']; views = {}
    for x, d in ((-1.35, 16), (-1.35, 17.5), (-1.35, 19), (-1.35, 20.5), (-1.0, 22), (-3.4, 13.7), (-7.8, 13.0)):
        eye = Vector((x, d, 1.7)); views[x, d] = sum(tree_.ray_cast(eye, (q - eye).normalized())[3] > (q - eye).length - .06 for q in lit)
    print('CHECK windows below, seen of', len(lit), views); must(max(views.values()) >= 6, 'nobody sees the windows')
    print(f'CHECK holes in the shell: {len(leaks)} of {rays} rays', leaks[:6], '| backs of faces met:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none'); must(not leaks, 'holes')


def main():
    start(160); layout, taken, shades = plan(); check_plan(layout, taken); white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .80), 'brass': material('brass', white, .36, .45), 'glow-lamp': material('glow-lamp', '#ffb060', .5, emit='#ff9a45'), 'glow-mushroom': material('glow-mushroom', '#6fc8ff', .5, emit='#3388c0'), 'glow-window': material('glow-window', '#ffb45a', .6, emit='#ff9a3c')}
    few = [(0, 0, 0, .52, .20, (.12, .1)), (.30, 0, .10, .34, .14, (.25, .05)), (-.28, 0, .08, .40, .16, (-.2, .1)), (.12, 0, .30, .20, .09, (.1, .3)), (-.14, 0, .32, .14, .07, (-.1, .3)), (.48, 0, .24, .12, .06, (.3, .2)), (-.46, 0, .24, .16, .07, (-.2, .1))]
    low = [(0, 0, 0, .20, .09, (0, .1)), (.20, 0, .10, .13, .065, (.2, 0)), (-.18, 0, .06, .16, .075, (-.2, .1)), (.08, 0, .22, .09, .05, (0, .3)), (-.32, 0, .22, .08, .045, (0, 0)), (.38, 0, .20, .10, .05, (.3, .1))]
    shelf = [(.0, .10, .30, .75, .34, (.05, .25)), (-.42, .08, .22, .46, .22, (-.2, .3)), (.40, .08, .26, .38, .18, (.2, .3)), (.16, .08, .52, .22, .11, (.1, .4)), (-.22, .08, .50, .26, .12, (-.1, .4))]
    pieces = [walls(), dome(), chasm(), ground(shades), rails(), bridge(), roots(), chandelier(), giant_a(), giant_b(), crane(), cart_hang(), oil_lamp(), post(), ropes(), gravel(), pallet(), crate(), portal(), below(), lost(),
              shrooms('shrooms_a', 180, few, [(.02, .02, -.10, .16)]), shrooms('shrooms_b', 181, low), shrooms('ledge', 182, shelf, [(0, -.12, -.05, .50), (-.55, -.10, -.02, .30), (.52, -.12, .0, .32)]),
              stalactites('stal_a', 21, 6), stalactites('stal_b', 22, 4), boulders('boulders_a', 31, ((0, 0, .46), (.62, .12, .30), (-.60, .08, .34), (.22, .42, .20), (-.28, .46, .22))), boulders('boulders_b', 32, ((0, 0, .32), (.42, .08, .22), (-.38, .10, .20), (.10, .30, .15)))]
    for obj in list(bpy.data.objects):
        if obj not in pieces: bpy.data.objects.remove(obj)
    meshes = {o.name: o.data for o in pieces}; used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for obj in pieces:
        t, mats, n = sum(len(f.vertices) - 2 for f in obj.data.polygons), [m.name for m in obj.data.materials], used.count(obj.name); total += n * t; calls += len(mats) * (n > 0); print(f'PIECE {obj.name}: {len(obj.data.vertices)} points, {t} triangles x {n} = {t * n}, {"+".join(mats)}')
    for s in layout['moving']:                         # a piece, the node that turns inside it, and the mesh
        obj = next(o for o in pieces if o.name == s['piece']); obj.name = s['piece'] + '_mesh'; top, node = bpy.data.objects.new(s['piece'], None), bpy.data.objects.new(s['node'], None)
        for o in (top, node): bpy.context.scene.collection.objects.link(o)
        node.parent, obj.parent = top, node
    out = os.path.join(tempfile.gettempdir(), 'cavern-new.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    raw = open(out, 'rb').read(); head = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]]); tops = [head['nodes'][i]['name'] for i in head['scenes'][0]['nodes']]; must(set(tops) == set(used), f'names {set(tops) ^ set(used)}')
    must(not any(k in n for n in head['nodes'] for k in ('rotation', 'scale', 'translation', 'matrix')), 'transforms')
    print(f"TOTAL {total} triangles, {calls} draw calls, {len(raw) / 1e6:.3f} MB, {sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives'])} vertices, {len(tops)} pieces, names match: {set(tops) == set(used)}")
    must(total <= 100000, 'triangles'); must(calls <= 40, 'draw calls'); must(len(raw) < 1.2e6, 'file size'); check_world(layout, meshes); print('CHECK problems:', BAD or 'none')
    if not BAD:
        shutil.move(out, os.path.join(lib.ROOMS, 'cavern.glb'))
        with open(os.path.join(lib.ROOMS, 'cavern-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        print('WRITTEN')
    if BAD and not os.environ.get('DRAFT'): raise SystemExit('NOT WRITTEN')
    for obj in list(bpy.data.objects): bpy.data.objects.remove(obj)
    for i, s in enumerate(layout['placements'] + layout['moving']): obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", meshes[s['piece']]); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    bpy.context.scene['layout'] = json.dumps(layout); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'cavern.blend'), compress=True)


if __name__ == '__main__':
    main()
