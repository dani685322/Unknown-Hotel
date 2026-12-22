"""The black lake (door 190), the deepest place of the Cellars: an older hotel, sunk to its upper windows. Run with

    blender --background --factory-startup --threads 4 --python blender/lake_room.py

Built with the helpers of mine_kit.py: GAME axes, x right, y up, z toward the viewer; the room runs toward -z and d = -z.
Inside `p.stand()` coordinates are (x, d, height), which is how the shore, the decks and everything else on the plan is written.
Writes src/assets/rooms/lake.glb, lake-layout.json and scenes/lake.blend once every check has passed. Original design.
"""
import json
import os
import shutil
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import mine_kit as mk
from mine_kit import *

W, L, H = lib.W, lib.L, lib.H = 30.0, 38.0, 13.0
LAKE_Y, DEEP = -.12, -1.25
NIGHT, BLUE, STEELY, VIOLET, TEAL = rgb('#1e2939'), rgb('#33475f'), rgb('#566c84'), rgb('#33304c'), rgb('#2b4a4c')
FLAG, LIME, SLATES, BRICK = rgb('#5c6a78'), rgb('#7f8a92'), rgb('#3d4c60'), rgb('#6a4540')
WET, FE, WATERLINE = rgb('#3f4147'), rgb('#515c66'), rgb('#33463c')
PLANK, LINENS = rgb('#7d6850'), rgb('#b9bcc0')
AMBER = np.array([1.9, .95, .35])
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- the plan (x, d)
# The shore, with the water on the left hand: q a dressed quay with a kerb, r natural rock, w the wall of the cavern.
SHORE = [(-5.5, 6.5, 'q'), (5.5, 6.5, 'q'), (8.5, 9.5, 'q'), (8.5, 14, 'q'), (9.5, 15, 'q'), (9.5, 21.5, 'q'), (15, 21.5, 'w'), (15, 25.5, 'q'), (9, 25.5, 'r'), (9, 29, 'r'), (6.5, 31.5, 'q'), (-5, 31.5, 'r'),
         (-8.5, 28, 'r'), (-8.5, 26.5, 'q'), (-15, 26.5, 'w'), (-15, 17, 'q'), (-9.5, 17, 'q'), (-9, 16.5, 'q'), (-9, 14.5, 'q'), (-9.5, 14, 'q'), (-15, 14, 'w'), (-15, 11, 'q'), (-8.5, 11, 'r'), (-8.5, 9.5, 'r')]
EDGES = [(a[:2], b[:2], a[2]) for a, b in zip(SHORE, SHORE[1:] + SHORE[:1])]
DECKS = {'bridge': (-14.0, -10.6, 10.45, 14.55), 'jetty': (-14.9, -10.7, 16.5, 27.0), 'finger': (-10.8, -6.45, 20.25, 23.05), 'stone': (9.55, 13.1, 21.05, 25.95)}   # x0, x1, d0, d1
FREE = [(-13.75, -10.75, 10.25, 14.75), (-14.5, -11.0, 16.25, 27.25), (-11.25, -6.75, 20.5, 23.0), (10.0, 12.75, 20.75, 26.25)]                                              # what one can walk on of them
HOTEL = (1.1, 17.3, -13)          # x, d, turn; it lists to its right
LIST = (-2.0, 0, -3.4)
FALL_D = 23.5
COLUMNS = [('column', 8.3, 6.9, 0), ('column', -9.5, 5.1, 40), ('column', 12.55, 34.2, 130), ('column', -7.4, 29.4, 200), ('column', 6.9, 25.0, 310), ('column', -11.2, 34.8, 250)]
R = 3.5                           # the corners of the cavern are round
SIDE_L, SIDE_W, ARC = L - 2 * R, W - 2 * R, math.pi / 2 * R
ROUND = 2 * (SIDE_L + SIDE_W) + 4 * ARC


def inside(x, d):
    hit = False
    for (a, b), (c, e), _ in EDGES:
        if (b > d) != (e > d) and x < (c - a) * (d - b) / (e - b) + a: hit = not hit
    return hit


def off(x, d, a, b):
    """Distance to a line from a to b."""
    ux, ud = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((x - a[0]) * ux + (d - a[1]) * ud) / (ux * ux + ud * ud)))
    return math.hypot(x - a[0] - ux * t, d - a[1] - ud * t)


def shore(x, d): return min(off(x, d, a, b) for a, b, k in EDGES if k != 'w')
def on(x, d, box, m=0.0): return box[0] - m < x < box[1] + m and box[2] - m < d < box[3] + m
def decked(x, d, m=0.0): return any(on(x, d, b, m) for b in DECKS.values())


def brink(x, d):
    """Distance to the wall of the cavern, whose corners are round."""
    u, v = max(0, abs(x) - (W / 2 - R)), max(0, abs(d - L / 2) - (L / 2 - R))
    return R - math.hypot(u, v) if u and v else min(W / 2 - abs(x), d, L - d)


def rim(s):
    """A point s metres along the foot of the wall (left wall first, away from the entrance) and the way into the room."""
    s %= ROUND
    for x, d, ux, ud, long in ((-W / 2, R, 0, 1, SIDE_L), (-W / 2 + R, L, 1, 0, SIDE_W), (W / 2, L - R, 0, -1, SIDE_L), (W / 2 - R, 0, -1, 0, SIDE_W)):
        nx, nd = ud, -ux
        if s <= long: return x + ux * s, d + ud * s, nx, nd
        s -= long
        if s <= ARC:   # round to the right about a centre R inside
            a = s / R; cx, cd = x + ux * long + nx * R, d + ud * long + nd * R; ex, ed = -nx * math.cos(a) + ux * math.sin(a), -nd * math.cos(a) + ud * math.sin(a)
            return cx + ex * R, cd + ed * R, -ex, -ed
        s -= ARC
    return -W / 2, R, 1, 0


def vault(x, d):
    e = max(0, min(W / 2 - abs(x), d, L - d)); return min(12.93, 12.55 - 4.9 * max(0, 1 - e / 8) ** 1.6 + .55 * noise.noise(Vector((x * .19, d * .19, 4.4))))


# ---------------------------------------------------------------- rock
def deep(q, s=0.0):
    """Blue-black beds with violet and a little green in them; `q` in game axes."""
    x, y, z = q; f = fuzz(x * .13 + z * .11, y * .3 - z * .07, s); v = y * .95 + x * .16 - z * .13 + 1.5 * f; band = .5 + .5 * math.sin(v * 1.9 + s)
    t = blend(blend(NIGHT, BLUE, .35 + .75 * band), STEELY, max(0, fuzz(x * .31, z * .31 + y * .42, s + 3)) * 1.3)
    t = blend(t, VIOLET, max(0, fuzz(z * .17 + 5, y * .24 + x * .17, s + 6)) * 1.5); t = blend(t, TEAL, max(0, .55 - y * .16) * (.45 + fuzz(x * .4, z * .4, 8)))
    return t * (1.12 - .035 * max(0, y))


def cliff(p, x0, x1, y0, y1, n, lim, put_, tone=deep, size=lambda x, y: 1.0, lean=14, long=1.35, gap=.010, tilt=.30, period=0, ridge=.30, near=26, tries=7):
    """mine_kit.crag for great walls: every facet only looks at its neighbours, and `size` says how large they may be."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean)); to = lambda x, y: (c * x + s * y, (c * y - s * x) * long); shifts = (-1, 0, 1) if period else (0,)
    sites, every, at = [], [], np.empty((0, 2))
    for _ in range(n):
        best = None
        for _ in range(tries):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1); u, v = to(x, y); far = (np.hypot(at[:, 0] - u, at[:, 1] - v).min() if len(at) else 9) / size(x, y)
            if best is None or far > best[0]: best = (far, x, y)
        _, x, y = best; q = dict(gx=rng.uniform(-tilt, tilt), gy=rng.uniform(-tilt, tilt * .8), u=rng.random() ** .8, ridge=rng.random() < ridge, tone=rng.uniform(.76, 1.22)); sites.append((x, y, q))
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
        cell = tidy(cell, .03)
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
    p.crisp = 2; got, _, tris, from_, _, whose = geometry.delaunay_2d_cdt([Vector(q) for q in verts], [], loops, 0, 1e-5); spots = np.array(verts); extra = {}
    def origin(v):                                            # where two outlines cross by a hair, borrow the nearest corner's height
        if from_[v]: return from_[v][0]
        if v not in extra: k = int(np.argmin(np.hypot(spots[:, 0] - got[v].x, spots[:, 1] - got[v].y))); extra[v] = len(verts); verts.append(tuple(got[v])); high.append(high[k]); owner.append(owner[k])
        return extra[v]
    for f, w in zip(tris, whose):
        if w: continue
        i = [origin(v) for v in f]
        (ax, ay), (bx, by), (dx, dy) = (verts[k] for k in i); turn = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
        if abs(turn) < 1e-7: continue
        if turn < 0: i = i[::-1]
        q = [Vector(put_(*verts[k], high[k])) for k in i]; way = (q[1] - q[0]).cross(q[2] - q[0])
        if way.length < 1e-6: continue
        way.normalize(); step = min(1, (max(high[k] for k in i) - min(high[k] for k in i)) / .10); f = 1 + step * (.45 if way.y > .3 else -.30 if way.y > -.3 else -.5); p.face(q, [owner[k] * f for k in i])
    p.crisp = keen


def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
HIGHDOOR = (16.7, 5.75)            # d and foot of the door that hangs in the wall


def walls():
    p = Mine('walls', 190)
    def lim(s, y):
        x, d, nx, nd = rim(s); t = ease((y - 2.9) / 6.5); lo, hi = .02 + 1.0 * t, .47 + (2.3 + 1.3 * noise.noise(Vector((x * .11, y * .1, d * .11)))) * t
        if abs(x) < 2.1 and y < 4.6 and (d < .01 or d > L - .01): return 0, .36
        if x > 14.9 and abs(d - FALL_D) < 1.7: return (.02, .30) if y < 7.7 else (1.2, 1.35)
        if x > 14.9 and abs(d - HIGHDOOR[0]) < 1.3 and HIGHDOOR[1] - .8 < y < HIGHDOOR[1] + 3.2: return .80, .86
        return min(lo, hi - .1), hi
    def put_(s, y, h): x, d, nx, nd = rim(s); return x + nx * h, y, -(d + nd * h)
    cliff(p, 0, ROUND, DEEP, 11.2, 325, lim, put_, ridge=.14, size=lambda s, y: .70 + .11 * max(0, y), long=1.75, period=ROUND)
    obj = p.done(1.6, .30, [((x * .97, y, z), c, i * 1.0, 9) for x, y, z, c, i in GLOWS], .5)
    bm = bmesh.new(); bm.from_mesh(obj.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z > vault(v.co.x, v.co.y) + .15 for v in f.verts)], context='FACES'); bm.to_mesh(obj.data); bm.free()   # hidden above the vault
    for end in (0, -L):   # the doorways, cut where the game's casing hides the edge
        bm = bmesh.new(); bm.from_mesh(obj.data)
        here = lambda v: abs(v.co.x) < 5 and v.co.z < 8 and abs(v.co.y + end) < .9
        for co, no in (((-1.34, 0, 0), (1, 0, 0)), ((1.34, 0, 0), (1, 0, 0)), ((0, 0, 3.72), (0, 0, 1))):
            faces = [f for f in bm.faces if all(here(v) for v in f.verts)]; bmesh.ops.bisect_plane(bm, geom=list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces, plane_co=co, plane_no=no, dist=1e-5)
        gone = [f for f in bm.faces if all(here(v) for v in f.verts) and abs(f.calc_center_median().x) < 1.34 and f.calc_center_median().z < 3.72]
        bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(obj.data); bm.free()
    obj.data.update(); return obj


def roofrock():
    p = Mine('vault', 191)
    cliff(p, -W / 2, W / 2, -L, 0, 135, lambda x, b: (0, .85), lambda x, b, h: (x, vault(x, -b) - h, b), size=lambda x, b: .8 + .07 * min(7, W / 2 - abs(x), -b, L + b), tilt=.22, lean=30, ridge=.14)
    return p.done(1.6, .35, [((x, y, z), c, i * 1.2, 11) for x, y, z, c, i in GLOWS], .5)


def spike(p, x, z, r, long, tone, down=True, sides=6, rows=5, lean=(0, 0)):
    """A stalactite, or a stalagmite: rings that swell and shrink, hewn by water."""
    way = -1 if down else 1; spin, rings = rng.uniform(0, 6), []
    for i in range(rows + 1):
        t = i / rows; k = r * ((1 - t) ** (1.15 if down else .62) * (rng.uniform(.72, 1.22) if down else (.72, 1.18, .80, 1.16, .74, 1.1, .6)[i]) + (.03 if down else .09)) * (1.5 if i == 0 else 1)
        rings.append([(x + lean[0] * t + k * math.cos(a) * rng.uniform(.72, 1.18), way * (long * t * rng.uniform(.95, 1.05) - .10), z + lean[1] * t + k * math.sin(a) * rng.uniform(.72, 1.18)) for a in (spin + j / sides * math.tau for j in range(sides))])
    keen, p.crisp = p.crisp, 1
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(sides):
            k = (j + 1) % sides; q = [a[j], a[k], b[k], b[j]]; f = rng.uniform(.8, 1.2) * (.85 + .5 * i / rows)
            p.face(q if down else q[::-1], [tone * f, tone * f, tone * f * 1.2, tone * f * 1.2])
    p.crisp = keen


def stalactites(name, seed, count):
    p = Mine(name, seed)
    for k in range(count):
        a, q = k * 2.4, .28 * math.sqrt(k) * 1.5; r = rng.uniform(.13, .34) * (1.35 if k == 0 else 1); spike(p, q * math.cos(a), q * math.sin(a), r, r * rng.uniform(5.5, 9.5), blend(BLUE, STEELY, rng.random()) * 1.05, True, 6 if r > .22 else 5, 4 if r > .22 else 3)
    return p.done(.6, .4, (), .4)


def spires():
    """Stalagmites that stand in the lake."""
    p = Mine('spires', 23)
    for x, z, r, h in ((0, 0, .46, 2.7), (.62, .24, .30, 1.75), (-.50, .38, .26, 1.5), (.12, -.62, .34, 2.0), (-.66, -.34, .20, 1.25)):
        with p.moved((0, DEEP + .1, 0)): spike(p, x, z, r, h, blend(NIGHT, BLUE, .4 + .6 * rng.random()), False, 6, 5, (rng.uniform(-.15, .15), rng.uniform(-.15, .15)))
    return p.done(.6, .32, (), .4)


def column(name, seed, belt=False):
    """A pillar that was once a stalactite and a stalagmite."""
    p = Mine(name, seed); radius = lambda y: .56 + .62 * max(0, 1 - y / 2.4) ** 1.5 + 1.55 * max(0, (y - 7.2) / 5.6) ** 1.8 + .10 * math.sin(y * 1.7 + seed)
    def put_(a, y, h): r = radius(y) + h; return r * math.cos(a), y, -r * math.sin(a)
    cliff(p, 0, math.tau, DEEP, 12.8, 42, lambda a, y: (-.10, .12), put_, size=lambda a, y: 1 + .05 * y, long=1.0, lean=6, tilt=.12, period=math.tau, gap=.006, near=22)
    for k in range(5):
        a, y = rng.uniform(0, 6.3), rng.uniform(5.2, 7.6); r = radius(y) + .02
        with p.moved((r * math.cos(a), y, r * math.sin(a))): spike(p, 0, 0, .15, rng.uniform(.7, 1.4), STEELY, True, 5, 3)
    return p.done(.7, .34, (), .4)


def boulders():
    p = Mine('boulders', 31)
    for x, z, s in ((0, 0, .46), (.62, .16, .30), (-.60, .10, .34), (.22, .46, .20), (-.28, .50, .24), (.95, -.10, .20), (-.98, -.06, .18)): stone(p, (x, s * .42, z), (s * 1.1, s * .85, s), blend(BLUE, STEELY, rng.random() * .8), 9)
    return p.done(.4, .3, (), .4)


# ---------------------------------------------------------------- shore
def ground(solid):
    p = Mine('ground', 40); p.mat = 'wet'
    def shade(x, d):
        near = min(brink(x, d) - .3, min((math.hypot(max(b['minX'] - x, 0, x - b['maxX']), max(-b['maxZ'] - d, 0, d + b['minZ'])) for b in solid if b.get('stands')), default=9)); return .45 + .55 * min(1, max(0, near) / .9) ** .7
    def glow(x, d): return 1 + sum(c * i * .9 * max(0, 1 - math.hypot(x - a, d + z, y) / 7) ** 2 for a, y, z, c, i in GLOWS)
    with p.stand():
        ring = [(a, b) for (a, b), *_ in EDGES]; pts = list(ring); n = len(ring); edges = [(i, (i + 1) % n) for i in range(n)]
        outer = [(-15, 0), (15, 0), (15, 38), (-15, 38)]; pts += outer
        for i in range(19):
            for j in range(24):
                x, d = -14.6 + 29.2 * i / 18 + rng.uniform(-.3, .3), .3 + 37.4 * j / 23 + rng.uniform(-.3, .3)
                if not inside(x, d) and shore(x, d) > .35: pts.append((min(14.9, max(-14.9, x)), min(37.9, max(.1, d))))
        got, _, tris, *_ = geometry.delaunay_2d_cdt([Vector(q) for q in pts], edges, [], 0, 1e-5)
        tone = {}
        for i, q in enumerate(got):
            f = .5 + fuzz(q.x * .5, q.y * .5, 2); t = blend(NIGHT * .9, BLUE * .8, f); t = blend(t, WET, .4 * (.5 + fuzz(q.x * .3, q.y * .3, 5))); tone[i] = np.clip(t * shade(q.x, q.y) * glow(q.x, q.y), 0, 1)
        first = p.add([(q.x, q.y, 0) for q in got], [tone[i] for i in range(len(got))], False)
        for f in tris:
            mx, md = sum(got[i].x for i in f) / 3, sum(got[i].y for i in f) / 3
            if inside(mx, md): continue
            a, b, c = (got[i] for i in f)
            if (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x) < 0: f = f[::-1]
            p.tie([first + i for i in f], False)
        d = .1                                    # flagstones along the way, fewer toward the walls
        while d < 37.8:
            tall, x = rng.uniform(.72, 1.15), -14.4 + rng.uniform(0, .5)
            while x < 14.3:
                wide = rng.uniform(.8, 1.55); w = lambda: rng.uniform(-.04, .04); q = [(x + .02 + w(), d + .02 + w()), (x + wide - .02 + w(), d + .02 + w()), (x + wide - .02 + w(), d + tall - .02 + w()), (x + .02 + w(), d + tall - .02 + w())]; cx, cd = x + wide / 2, d + tall / 2; x += wide
                near = shore(cx, cd); lay = .95 if near < 3.0 or abs(cx) < 2.4 else .55
                if rng.random() > lay or any(inside(*c) or brink(*c) < .5 or shore(*c) < .30 or decked(*c, .02) for c in q): continue
                t = FLAG * rng.uniform(.50, .98); t = blend(t, TEAL, .35) if rng.random() < .2 else t; t = np.clip(t * shade(cx, cd) * glow(cx, cd), 0, 1); h = rng.uniform(.012, .026)
                p.face([(a, b, h + rng.uniform(-.003, .003)) for a, b in q], [t * rng.uniform(.75, 1.2) for _ in q], False)
            d += tall
        for a, b, kind in EDGES:                  # the edge going down
            n = max(1, round(math.dist(a, b) / 1.1)); ux, ud = (b[0] - a[0]) / n, (b[1] - a[1]) / n
            for k in range(n):
                q, r = (a[0] + ux * k, a[1] + ud * k), (a[0] + ux * (k + 1), a[1] + ud * (k + 1))
                for h0, h1, f in ((-.42, 0, 1.0), (DEEP, -.42, .55)): t = blend(BLUE, FLAG, rng.random()) * f * rng.uniform(.7, 1.1); p.face([(*r, h0), (*q, h0), (*q, h1), (*r, h1)], [t * .5, t * .5, t, t])
        for i in range(5):                        # and the bottom
            for j in range(5): p.face([(-15 + 6 * (i + u), 6 + 5.3 * (j + v), DEEP) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))], NIGHT * rng.uniform(.25, .5), False)
    return p.done(.5, .5, (), .5)


def cube(p, x0, x1, d0, d1, h0, h1, tone, skip='D', chip=.02):
    """A hewn block in (x, d, height), no corner quite true."""
    w = lambda: rng.uniform(-chip, chip); lo = [(x0 + w(), d0 + w(), h0), (x1 + w(), d0 + w(), h0), (x1 + w(), d1 + w(), h0), (x0 + w(), d1 + w(), h0)]; hi = [(x0 + w(), d0 + w(), h1 + w()), (x1 + w(), d0 + w(), h1 + w()), (x1 + w(), d1 + w(), h1 + w()), (x0 + w(), d1 + w(), h1 + w())]
    keen, p.crisp = p.crisp, 1
    for i, key in enumerate('FRBL'):
        j = (i + 1) % 4
        if key not in skip: p.face([lo[i], lo[j], hi[j], hi[i]], [tone * .62, tone * .62, tone, tone])
    if 'T' not in skip: p.face(hi, tone * 1.22)
    if 'D' not in skip: p.face(lo[::-1], tone * .5)
    p.crisp = keen


def steps():
    """Along the edges: (point, unit along, unit toward the land, kind)."""
    for a, b, kind in EDGES:
        long = math.dist(a, b); ux, ud = (b[0] - a[0]) / long, (b[1] - a[1]) / long; yield a, b, long, (ux, ud), (ud, -ux), kind


def stonework():
    """Kerbs, the stone bridge under the fall, the stair that gave up, and the door it went to."""
    p = Mine('stonework', 41)
    with p.stand():
        for a, b, long, (ux, ud), (nx, nd), kind in steps():
            if kind == 'q':
                n = max(1, round(long / 1.05))
                for k in range(n):
                    s0, s1 = long * k / n + .015, long * (k + 1) / n - .015; m = (s0 + s1) / 2; x, d = a[0] + ux * m + nx * .18, a[1] + ud * m + nd * .18
                    if decked(x, d, .12) or brink(x, d) < .2: continue
                    with Within(p, Matrix.Translation((a[0], a[1], 0)) @ Matrix(((ux, nx, 0, 0), (ud, nd, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((1, -1, 1, 1))):
                        cube(p, s0, s1, -.36, .035, 0, rng.uniform(.24, .34) if rng.random() > .1 else .12, blend(FLAG, LIME, rng.random()) * rng.uniform(.7, 1.0), 'DLR', .018)
        for a, b, long, (ux, ud), (nx, nd), kind in steps():
            if kind == 'r':
                for k in range(round(long * 1.9)):
                    m = long * (k + rng.uniform(.2, .8)) / round(long * 1.9); s = rng.uniform(.22, .44); x, d = a[0] + ux * m + nx * .2, a[1] + ud * m + nd * .2
                    if not decked(x, d, .3):
                        with p.moved((x, d, 0), (90, 0, 0)): stone(p, (0, s * .35, 0), (s * 1.15, s, s * .8), blend(BLUE, STEELY, rng.random()) * .95, 8)
        x0, x1, d0, d1 = DECKS['stone']                      # the bridge
        n = 6
        for k in range(n):
            u, v = d0 + (d1 - d0) * k / n, d0 + (d1 - d0) * (k + 1) / n; cut = rng.uniform(.38, .62)
            for a, b in ((0, cut), (cut, 1)): i, j = x0 + .3 + (x1 - x0 - .6) * a, x0 + .3 + (x1 - x0 - .6) * b; cube(p, i + .012, j - .012, u + .012, v - .012, -.1, .02, FLAG * rng.uniform(.7, 1.05), 'DFBLR', .008)
        for side in (x0, x1 - .3):
            p.face([(side + .30, d0, -.02), (side + .30, d1, -.02), (side, d1, -.02), (side, d0, -.02)], NIGHT, False)
            face = [(side, d1, DEEP), (side, d0, DEEP), (side, d0, 0), (side, d1, 0)] if side == x0 else [(side + .3, d0, DEEP), (side + .3, d1, DEEP), (side + .3, d1, 0), (side + .3, d0, 0)]
            p.face(face, FLAG * .5)
            for k in range(6):
                u, v = d0 + .42 + (d1 - d0 - .84) * k / 6, d0 + .42 + (d1 - d0 - .84) * (k + 1) / 6; top = .62 if not (side == x0 and k == 2) else .34
                cube(p, side + .03, side + .27, u + .01, v - .01, 0, top, FLAG * rng.uniform(.65, 1.0), 'DFB' if top > .5 else 'D')
                if top > .5: cube(p, side - .02, side + .32, u + .01, v - .01, .62, .74, LIME * rng.uniform(.75, 1.0), 'FB')
            for d in (d0 + .2, d1 - .2):
                cube(p, side - .06, side + .36, d - .22, d + .22, 0, .95, FLAG * .95); cube(p, side - .11, side + .41, d - .27, d + .27, .95, 1.06, LIME * .95, '')
                if (side, d) != (x0, d0 + .2):
                    with p.moved((side + .15, d, 1.06)): p.turn([(.10, 0, .7), (.07, .05), (.17, .16, 1.1), (.19, .27), (.13, .39, 1.2), (0, .44, 1.3)], LIME * .9, 8)
        for k in range(15):                                  # the stair: sixteen centimetres short of a storey
            u, h = 7.6 + .32 * k, .24 * (k + 1); t = LIME * rng.uniform(.62, .92); edge = 13.02 + rng.uniform(0, .05) + (.35 if k == 9 else 0); cube(p, edge - .04, 14.75, u, u + .36, h - .09, h, t * 1.05, 'DR' + 'B', .015)
            p.face([(edge, u, 0), (14.75, u, 0), (14.75, u, h - .09), (edge, u, h - .09)], t * .6) if k == 0 else p.face([(edge, u, h - .24), (14.75, u, h - .24), (14.75, u, h - .09), (edge, u, h - .09)], t * .55)
            for j in range(k // 4 + 1):
                a, b = (h - .09) * j / (k // 4 + 1), (h - .09) * (j + 1) / (k // 4 + 1); s = FLAG * rng.uniform(.5, .95); p.face([(edge, u + .32, a + .01), (edge, u + .005, a + .01), (edge, u + .005, b - .01), (edge, u + .32, b - .01)], [s * .7, s * .7, s, s])
        for j in range(9):                                   # where it broke
            a = 3.6 * j / 9; cube(p, 13.05 + rng.uniform(0, .12), 13.95, 12.3, 12.42 + rng.uniform(.05, .45) * (1 - j / 14), a, a + .39, FLAG * rng.uniform(.5, .9), 'DFR', .04); cube(p, 13.95, 14.75, 12.3, 12.42 + rng.uniform(.05, .5) * (1 - j / 14), a, a + .39, FLAG * rng.uniform(.5, .9), 'DFR', .04)
        for x, d, s in ((13.4, 13.25, .34), (14.05, 13.15, .28), (13.75, 13.6, .22), (12.95, 12.95, .17), (13.2, 13.75, .13), (14.3, 13.75, .25)):
            with p.moved((x, d, 0), (90, 0, 0)): stone(p, (0, s * .5, 0), (s * 1.2, s * .8, s), LIME * rng.uniform(.6, .9), 8)
        d, y = HIGHDOOR                                      # and the door it led to
        for k, (a, b) in enumerate(((-1.35, -.95), (-.95, .95), (.95, 1.25))): cube(p, 13.15 + .12 * k, 14.9, d + a, d + b, y - .30, y - (.24 if k == 0 else 0), LIME * .8, '', .03)
        for a in (-.78, .78): cube(p, 13.98, 14.6, d + a - .13, d + a + .13, y, y + 2.45, LIME * .85, 'DR', .01)
        cube(p, 13.92, 14.6, d - 1.0, d + 1.0, y + 2.45, y + 2.72, LIME * .95, 'R', .01)
        for a, h in ((-1.6, -.9), (-1.92, -1.35)): cube(p, 13.7, 14.9, d + a - .2, d + a + .16, y + h + .3, y + h + .42, LIME * .7, '', .04)
        for a, x, s in ((-1.1, 13.55, .5), (-.35, 13.42, .62), (.45, 13.45, .58), (1.15, 13.6, .46)):   # the lip the water runs over
            with p.moved((x + .55, FALL_D + a, 8.55), (90, 0, 0)): stone(p, (0, 0, 0), (s * 1.25, s * .55, s), BLUE * 1.05, 9, False)
    for k in (0, 3, 8, 11): x, d, h = 13.12, 7.76 + .32 * k, .24 * (k + 1); p.pipe([(x, h, -d), (x, h + .92, -d)], .018, FE * 1.3, 4)
    p.pipe([(13.12, 1.12, -7.6), (13.12, 1.92, -8.72), (13.05, 2.30, -9.3), (12.92, 2.36, -9.6)], .028, FE * 1.4, 5); p.pipe([(13.12, 3.08, -10.32), (13.12, 3.88, -11.4), (13.2, 4.3, -11.9)], .028, FE * 1.4, 5)
    return p.done(.6, .28, [((x, y, z), c, i * .9, 6) for x, y, z, c, i in GLOWS], .5)


def rails():
    """Posts along the quays and the jetty, and which of them a rope still joins: [(x, d)], [(a, b, state)]."""
    posts, ropes = [], []
    lines = []
    for a, b, long, (ux, ud), (nx, nd), kind in steps():
        if kind != 'q' or long < 1.9: continue
        n = max(1, round((long - .5) / 2.05)); lines.append([(a[0] + ux * (.25 + (long - .5) * k / n) + nx * .17, a[1] + ud * (.25 + (long - .5) * k / n) + nd * .17) for k in range(n + 1)])
    lines += [[(-10.85, 17.0), (-10.85, 18.7), (-10.85, 20.4)], [(-10.85, 22.95), (-10.85, 24.7), (-10.85, 26.4)], [(-9.0, 20.38), (-6.6, 20.38)], [(-9.0, 22.95), (-6.6, 22.95)]]
    for line in lines:
        for q in line:
            if (not decked(*q, .25) or q[0] in (-10.85, -9.0, -6.6)) and brink(*q) > .3 and all(math.dist(q, o) > .6 for o in posts): posts.append(q)
        for a, b in zip(line, line[1:]):
            if a in posts and b in posts and not (decked((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .1) and a[0] not in (-10.85, -9.0)): ropes.append((a, b, len(ropes) % 7))
    return posts, ropes


def post():
    p = Mine('post', 42)
    log(p, (0, DEEP, 0), (.02, .98, .01), .085, PLANK * .95, 6, 2, .070, 'b', .12, .2)
    for y in (.70, .80): p.pipe([(.088 * math.cos(a), y + .015 * math.sin(a * 2), .088 * math.sin(a)) for a in (k / 6 * math.tau for k in range(7))], .016, ROPE * .8, 3)
    return p.done(.3, .35, (), .7)


def shoe(p, x, d, turn, tone, h=.0):
    with p.moved((x, d, h), (0, 0, turn)):       # toe toward +x of its frame
        line = lambda k, o: [(-.13, -.034 - o), (.05, -.044 - o), (.13, -.030 - o), (.158, 0), (.13, .034 + o), (.05, .046 + o), (-.13, .034 + o)]
        a, b = [(x_, y_, .03) for x_, y_ in line(0, 0)], [(-.128, -.028, .115), (.04, -.026, .07), (.11, -.014, .055), (.125, 0, .05), (.11, .014, .055), (.04, .026, .07), (-.128, .028, .115)]
        n = len(a); p.face([(x_, y_, .004) for x_, y_, _ in a][::-1], tone * .3)
        for i in range(n): j = (i + 1) % n; p.face([(a[i][0], a[i][1], .004), (a[j][0], a[j][1], .004), a[j], a[i]], tone * .4); p.face([a[i], a[j], b[j], b[i]], [tone * .8, tone * .8, tone * 1.5, tone * 1.5])
        p.face(b, [tone * (.25 if q[0] < 0 else 1.3) for q in b])


def timber():
    """The jetty, the footbridge railed with the hotel's banisters, the ropes, and the shoes at the end of the finger."""
    p = Mine('timber', 43)
    def planks(x0, x1, d0, d1, across, wide=.25):
        a, b = (d0, d1) if across else (x0, x1); n = round((b - a) / wide)
        for k in range(n):
            u, v = a + (b - a) * k / n + .008, a + (b - a) * (k + 1) / n - .010; h = rng.uniform(.010, .028); t = blend(PLANK, blend(OLD, TEAL, .3), rng.random()) * rng.uniform(.55, 1.05); e0, e1 = rng.uniform(-.05, .05), rng.uniform(-.05, .05)
            q = [(x0 + e0, u, h), (x1 + e1, u, h), (x1 + e1, v, h), (x0 + e0, v, h)] if across else [(u, d0 + e0, h), (v, d0 + e0, h), (v, d1 + e1, h), (u, d1 + e1, h)]
            p.face(q, [t * rng.uniform(.8, 1.15) for _ in q], False)
            for i in ((1,) if name == 'jetty' else (1, 3) if across else (0, 2)): j = (i + 1) % 4; p.face([(*q[i][:2], h - .07), (*q[j][:2], h - .07), q[j], q[i]], t * .6, False)
    with p.stand():
        for name, across in (('bridge', True), ('jetty', True), ('finger', False)): planks(*DECKS[name], across)
        beam = PLANK * .5
        for x0, x1, d0, d1 in ((-13.95, -13.77, 10.6, 14.4), (-10.83, -10.65, 10.6, 14.4), (-10.98, -10.8, 16.7, 26.8), (-14.6, -14.4, 16.7, 26.8), (-10.8, -6.6, 20.33, 20.5), (-10.8, -6.6, 22.82, 23.0)): cube(p, x0, x1, d0, d1, -.30, -.05, beam, 'D', 0)
        for x, d, t in ((-6.98, 21.06, WET), (-6.98, 21.20, WET), (-6.95, 21.62, WINE), (-6.99, 21.75, WINE), (-6.96, 22.22, rgb('#59452f')), (-6.98, 22.35, rgb('#59452f'))): shoe(p, x + .22, d, rng.uniform(-4, 4), t, .026)
        for x in (-13.9, -10.68):                            # the footbridge
            for d in (10.55, 14.45): cube(p, x - .08, x + .08, d - .08, d + .08, -.6, 1.08, OLD, 'D', .008)
    for x in (-13.9, -10.68):
        for k in range(9):
            d = 10.95 + k * .39
            if (x, k) not in ((-10.68, 5), (-13.9, 2)): leg(p, (x, .02, -d), (x + (.05 if k == 4 else 0), .90, -d), 1.25, WOOD * 1.25, 5)
        with p.stand(): cube(p, x - .055, x + .055, 10.6, 14.4, .90, .97, WOOD * 1.5, '', .012)
    _, ropes = rails()
    for (ax, ad), (bx, bd), state in ropes:
        if state == 5:                                        # torn: it hangs down at one end into the water
            nx, nd = -(bd - ad), bx - ax; l = math.hypot(nx, nd); p.pipe([(ax, .76, -ad), (ax + nx / l * .10, .45, -ad - nd / l * .10), (ax + nx / l * .35, .33, -ad - nd / l * .35), (ax + nx / l * .55, -.10, -ad - nd / l * .55), (ax + nx / l * .8, -.13, -ad - nd / l * .8)], .017, ROPE * .7, 3); continue
        sag = .16 + .05 * (state % 3); p.pipe([(ax + (bx - ax) * t, .75 - sag * 4 * t * (1 - t), -ad - (bd - ad) * t) for t in (0, .17, .34, .5, .66, .83, 1)], .018, ROPE * .75, 3)
    for (ax, ad), (bx, bd) in (((-9.0, 20.38), (-8.5, 19.75)), ((-6.6, 22.95), (-7.3, 23.75))): p.pipe([(ax, .62, -ad), ((ax + bx) / 2, .16, -(ad + bd) / 2), (bx, .22, -bd)], .015, ROPE * .8, 3)
    d, y = HIGHDOOR
    with p.moved((14.03, y + 1.21, -d), (0, -90, 0)): mk.hoteldoor(p, 1.28, 2.42, WINE * .55)
    with p.stand():                                           # luggage that nobody carried up again
        for x, d_, turn, w, t, h, tone in ((-4.25, 1.15, 8, .82, .50, .0, rgb('#5a3b26')), (-4.20, 1.12, -9, .66, .42, .27, rgb('#2f4a4a')), (-3.25, 1.0, 20, .60, .40, 0, rgb('#6b2a26'))):
            with p.moved((x, d_, h), (0, 0, turn)):
                cube(p, -w / 2, w / 2, -t / 2, t / 2, .005, .26, tone, 'D', .004)
                for u in (-w * .28, w * .28): cube(p, u - .025, u + .025, -t / 2 - .008, t / 2 + .008, .0, .268, tone * .45, 'D', 0)
                p.pipe([(-.09, -t / 2 - .01, .16), (-.07, -t / 2 - .05, .17), (.07, -t / 2 - .05, .17), (.09, -t / 2 - .01, .16)], .010, GOLD * .6, 4)
    return p.done(.45, .32, [((x, y, z), c, i * .9, 6) for x, y, z, c, i in GLOWS], .7)


# ---------------------------------------------------------------- the older hotel
HL, EZ, RY, EY = 5.6, 3.6, 4.3, -.95       # half its length, eaves (depth and height), ridge
SLOPE = (RY - EY) / EZ; ROOFLONG = math.hypot(EZ, RY - EY); at_height = lambda y: (RY - y) / SLOPE
TURRET, POLE = (-4.35, .25), 7.95
VANE = Vector((TURRET[0] + .60, POLE + 1.28, TURRET[1]))


def prism(p, rows, tone, n=8, vary=.18, spin=.5):
    """Rings [(radius, height, brightness)] with n flat sides, inside a `stand`."""
    keen, p.crisp = p.crisp, 1; ring = lambda r, z: [(r * math.cos((k + spin) / n * math.tau), r * math.sin((k + spin) / n * math.tau), z) for k in range(n)]
    for (r0, z0, *_), (r1, z1, *f) in zip(rows, rows[1:]):
        a, b = ring(r0, z0), ring(r1, z1); f = f[0] if f else 1
        for k in range(n):
            j = (k + 1) % n; t = tone * f * rng.uniform(1 - vary, 1 + vary); p.face([a[k], a[j], b[j], b[k]] if r1 > 1e-3 else [a[k], a[j], b[k]], [t * .8, t * .8, t * 1.1, t * 1.1][:4 if r1 > 1e-3 else 3])
    p.crisp = keen


def tint(y, t):
    """Slime where the lake has stood."""
    k = max(0, min(1, 1 - (y - .05) / .75)); return blend(t, WATERLINE * .7, k * .8)


def reader(p):
    """Somebody sits in there and reads. 1.5 m wide; the sill is y = 0, the glass z = 0."""
    ink = rgb('#0a0605'); q = lambda pts, z=.012, t=ink: p.face([(x * 1.26, y * 1.26, z) for x, y in pts], t, False)
    q([(.24, 0), (.62, 0), (.63, .84), (.36, .60)]); q([(.36, .60), (.63, .84), (.58, .98), (.47, 1.02), (.37, .95)])                                    # a chair with wings
    q([(-.05, 0), (.36, 0), (.37, .28), (.02, .25)], .013); q([(.12, .20), (.37, .20), (.39, .60), (.30, .69), (.19, .66)], .014)                          # lap, back and shoulders
    q([(.19, .64), (.30, .68), (.27, .78), (.17, .76)], .015); head = [(.135 + .105 * math.cos(a), .845 + .125 * math.sin(a)) for a in (k / 11 * math.tau for k in range(11))]; q(head, .016)
    q([(.05, .82), (.032, .795), (.06, .775), (.10, .74), (.16, .78)], .017); q([(.265 + .062 * math.cos(a), .905 + .058 * math.sin(a)) for a in (k / 8 * math.tau for k in range(8))], .017)   # the face bent over the page, a knot of hair
    q([(.20, .60), (.13, .56), (.02, .33), (.09, .29)], .018); q([(.09, .29), (.05, .36), (-.13, .43), (-.14, .38)], .018)                               # an arm
    q([(-.13, .36), (-.10, .39), (-.29, .57), (-.32, .54)], .019); q([(-.13, .36), (-.16, .40), (.00, .50), (.02, .47)], .019)                           # the book
    lampshade = rgb('#a0501c'); q([(-.60, .70), (-.36, .70), (-.41, .92), (-.55, .92)], .012, lampshade * .55); q([(-.485, 0), (-.470, 0), (-.470, .70), (-.485, .70)], .012); q([(-.62, 0), (-.34, 0), (-.34, .07), (-.62, .07)], .013)


def dormer(p, x, lit):
    zf = at_height(-.35) + .06; back = lambda y: at_height(y) - zf - .12; half, tall, low, top = .98, 2.30, .30, 2.02; w = .74
    with p.moved((x, 0, zf)):
        for s in (-1, 1):                                     # cheeks, hung with slates
            for k in range(7):
                a, b = -.7 + 3.0 * k / 7, -.7 + 3.0 * (k + 1) / 7; t = tint(a, SLATES * rng.uniform(.65, 1.1)); q = [(s * half, a, back(a)), (s * half, a, -.02), (s * half, b, -.02), (s * half, b, back(b))]; p.face(q if s < 0 else q[::-1], [t * .7, t * .8, t * 1.1, t])
            p.block(.24, 3.0, .16, s * (half - .11), .80, -.04, tint(.8, LIME * .85), 'BD'); p.block(.32, .13, .22, s * (half - .11), 2.10, -.02, LIME, 'B')
            p.sweep(rect(.13, 1.35, s * (half - .11), 1.22), [(0, .04), (-.02, .055, 1.3), (-.035, .043, .7)], LIME * .9, cap=.8)
        p.block(2 * half - .4, 1.0, .10, 0, -.20, -.05, tint(0, LIME * .7), 'BD'); p.block(1.72, .10, .26, 0, low - .05, 0, LIME * 1.05, 'B'); p.block(1.60, .28, .10, 0, top + .14, -.05, LIME * .8, 'B')
        p.sweep(rect(2 * w, top - low, 0, (top + low) / 2), [(0, .0, 1.2), (0, -.17, .6)], LIME * .9)
        # a pediment with the crest of the house
        p.block(2.24, .10, .30, 0, tall, .02, LIME * 1.05, 'B'); p.face([(-1.02, tall + .05, .06), (1.02, tall + .05, .06), (0, 3.02, .06)], LIME * .55)
        for s in (-1, 1): a, b = Vector((s * 1.16, tall + .03, .09)), Vector((0, 3.10, .09)); a, b = (a, b) if s < 0 else (b, a); p.face([a, b, b + Vector((0, .13, .06)), a + Vector((0, .13, .06))], LIME * 1.15); p.face([a + Vector((0, 0, -.05)), b + Vector((0, 0, -.05)), b, a], LIME * .6)
        with p.moved((0, 2.56, .065)): lib.keyhole(p, 0, 0, .95, False)
        for s in (-1, 1):                                     # its own little roof
            for i in range(4):
                for j in range(5):
                    f0, f1 = i / 4, (i + 1) / 4 + .03; y0, y1 = tall + .07 + .84 * f0, tall + .07 + .84 * f1; x0, x1 = s * 1.18 * (1 - f0), s * 1.18 * (1 - min(1, f1)); far = back(tall + .4) * (1.0 + .28 * f0); z0, z1 = .15 + (far - .15) * j / 5, .15 + (far - .15) * (j + 1) / 5 + .01
                    t = SLATES * rng.uniform(.65, 1.2); q = [(x0, y0 + .03, z1), (x0, y0 + .03, z0), (x1, y1, z0), (x1, y1, z1)]; p.face(q if s < 0 else q[::-1], [t * 1.1, t * 1.1, t * .7, t * .7])
        old = p.mat
        with p.moved((0, low, -.15)):
            high = top - low; pane = [(-w, 0, 0), (w, 0, 0), (w, high, 0), (-w, high, 0)]
            if lit:
                p.mat = 'glow-window'; p.face(pane, PAGE, False); p.mat = old; reader(p)
                for s in (-1, 1):                             # curtains
                    edge = [(.50, high), (.53, 1.25), (.60, .85), (.66, .62), (.60, .5), (.58, 0)]
                    for (a, b), (c, e) in zip(edge, edge[1:]):
                        for f, g, t in ((0, .5, .55), (.5, 1, 1.25)): q = [(s * (a + (w - a) * f), b, .03), (s * (a + (w - a) * g), b, .03), (s * (c + (w - c) * g), e, .03), (s * (c + (w - c) * f), e, .03)]; p.face(q[::-1] if s > 0 else q, [WINE * t * 1.2, WINE * .5, WINE * .5, WINE * t * 1.2], False)
                p.face([(-w, high - .20, .035), (w, high - .20, .035), (w, high, .035), (-w, high, .035)], [WINE * .7, WINE * .7, WINE * .35, WINE * .35], False)
                p.block(2 * w, .045, .05, 0, 1.34, .06, LIME * .55, 'B'); p.block(.045, high - 1.34, .05, 0, (high + 1.34) / 2, .06, LIME * .55, 'BTD')
            else:                                             # the other is dark, and open to the weather there is down here
                p.face([(x_ * 1.0, y_, -.35) for x_, y_, _ in pane], NIGHT * .12, False)
                for a, b, c, e in ((-w, 0, 0, 1.34), (0, 1.34, w, high)): p.face([(a, b, 0), (c, b, 0), (c, e, 0), (a, e, 0)], [STEELY * .35, STEELY * .22, STEELY * .55, STEELY * .3], False)
                p.face([(.0, 0, 0), (.42, 0, 0), (.0, .62, 0)], STEELY * .5, False); p.face([(w, 1.34, 0), (.30, 1.34, 0), (w, .80, 0)][::1], STEELY * .45, False)
                p.block(2 * w, .045, .05, 0, 1.34, .02, LIME * .5, 'B'); p.block(.045, high, .05, 0, high / 2, .02, LIME * .5, 'BTD')
                p.face([(-.70, high, .02), (-.70, 0.35, .10), (-.42, .10, .16), (-.36, high, .03)], [LINENS * .3, LINENS * .5, LINENS * .4, LINENS * .25], False)   # a curtain that got out


def hotel():
    p = Mine('hotel', 44)
    with p.moved((0, 0, 0), LIST):
        tilt = -math.degrees(math.atan2(EZ, RY - EY)); hole = lambda x, y, back: back and math.hypot((x + .6) / 1.7, (y - 3.5) / 1.15) < 1 + .25 * noise.noise(Vector((x * 2, y * 2, 0)))
        for back in (0, 1):
            with p.moved(rot=(0, 180 * back, 0)), p.moved((0, EY, EZ), (tilt, 0, 0)):
                p.face([(-HL, 0, 0), (HL, 0, 0), (HL, ROOFLONG, 0), (-HL, ROOFLONG, 0)], NIGHT * .16, False)
                rows, e = (12, .48) if back else (14, .40)
                for j in range(rows):
                    y = ROOFLONG - .06 - (j + 1) * e; cols = 18 if back else 22; fish = 3 <= j % 8 <= 5
                    for i in range(cols):
                        w = 2 * HL / cols; x = -HL + (i + .5 * (j % 2)) * w; high = EY + (y + .2) * (RY - EY) / ROOFLONG; mid = x + w / 2; real = -mid if back else mid
                        if x + w > HL + .01: continue
                        if not back and any(abs(mid - q) < .92 and high < 2.5 for q in (-1.75, 1.95)): continue
                        if hole(mid, y, back) or rng.random() < .035: continue
                        slip, turn = (rng.uniform(.05, .22), rng.uniform(-.10, .10)) if rng.random() < .05 else (0, rng.uniform(-.008, .008)); t = tint(high, blend(SLATES, VIOLET if fish else TEAL, .30 if fish else .12) * rng.uniform(.60, 1.25)); a, b, u, v, k = x + .008, x + w - .008, y - slip, y + e + .04 - slip, rng.uniform(.035, .06)
                        line = [(a, u + .13, k), (a + .13, u, k), (b - .13, u, k), (b, u + .13, k)] if fish else [(a, u, k), (b, u, k)]
                        line = [(q + turn * (r - y), r + turn * (q - mid), h) for q, r, h in line + [(b, v, .012), (a, v, .012)]]; p.face(line, [t * 1.25] * (len(line) - 2) + [t * .55] * 2, False)
                if back:                                      # rafters show where the slates are gone
                    for k in range(5): p.block(.13, 3.0, .09, -2.0 + .68 * k, 3.5, .045, PLANK * .8, 'BTD')
                    for y in (2.75, 3.35, 3.95): p.block(3.3, .06, .03, -.6, y, .10, PLANK * .95, 'B')
                for s in (-1, 1):                             # coping stones on the gables
                    for k in range(9):
                        if (s, k, back) != (1, 6, 0): a = .25 + k * .68; p.block(.34, .66, .20, s * (HL - .04), a + .33, .06, tint(EY + a * .82, LIME * rng.uniform(.65, 1.0)), 'B')
        for s in (-1, 1):
            tri = [(s * HL, EY, s * EZ), (s * HL, EY, -s * EZ), (s * HL, RY, 0)]; p.face(tri, BRICK * .5)
            with p.moved((s * HL, 0, 0), (0, 90 * s, 0)):
                for k in range(6):
                    y0 = -.55 + k * .75; wide = 2 * at_height(y0 + .7) - .1; n = max(1, round(wide / 1.25))
                    for i in range(n):
                        if wide > .3: a = -wide / 2 + wide * i / n; t = tint(y0 + .2, blend(BRICK, SLATES, .35) * rng.uniform(.50, 1.05)); p.sweep(rect(wide / n - .03, .72, a + wide / n / 2, y0 + .37), [(0, 0), (-.01, .03, 1.1)], t, cap=1.0)
                p.sweep(oval(1.0, 1.0, 12, 0, 1.75), [(.16, 0), (.16, .10, 1.1), (0, .13, 1.3), (0, .03, .6)], LIME * .9, cap=0); p.face([(x, y, .035) for x, y in oval(1.0, 1.0, 12, 0, 1.75)], NIGHT * .3, False)
                for a in (0, 90):
                    with p.moved((0, 1.75, .07), (0, 0, a)): p.block(.05, 1.0, .04, 0, 0, 0, LIME * .7, 'BTD')
        dormer(p, -1.75, False); dormer(p, 1.95, True)
        p.pipe([(-HL - .1, RY + .02, 0), (-2, RY + .02, 0), (0, RY - .02, 0), (2, RY + .01, 0), (HL + .1, RY + .02, 0)], .15, SLATES * 1.1, 6)
        p.mat = 'walnut'
        for k in range(24):                                   # iron cresting, most of it
            x = -HL + .25 + k * .47
            if k in (5, 6, 11, 17) or abs(x - TURRET[0]) < 1.2: continue
            lean = rng.uniform(-.05, .05); spear = [(x - .05, RY + .14), (x + .05, RY + .14), (x + .025 + lean * .3, RY + .24), (x + .10 + lean * .6, RY + .33), (x + .03 + lean * .8, RY + .37), (x + lean, RY + .52), (x - .03 + lean * .8, RY + .37), (x - .10 + lean * .6, RY + .33), (x - .025 + lean * .3, RY + .24)]
            p.face([(a, b, .01) for a, b in spear], FE * 1.3, False); p.face([(a, b, -.01) for a, b in spear[::-1]], FE, False)
        # the sign: its iron frame, a few empty boxes where the last letters were, dead bulbs
        y0, y1, xs = RY + .62, RY + 2.12, [-2.25, -1.35, -.45, .45, 1.35, 2.2]
        for x in xs: p.block(.055, y1 + .12 - RY + .3, .055, x, (RY - .3 + y1 + .12) / 2, 0, FE * 1.2, 'BD'); p.pipe([(x, y1 - .3, -.03), (x, RY - .75, -.62)], .022, FE, 4)
        for y in (y0 - .06, y1 + .06): p.block(4.75, .06, .05, -.02, y, .0, FE * 1.35, 'B'); p.face([(2.35, y - .03, -.025), (-2.40, y - .03, -.025), (-2.40, y + .03, -.025), (2.35, y + .03, -.025)], FE, False)
        def box_(cx, cy, w, h, turn, broken=False):
            with p.moved((cx, cy, .07), (0, 0, turn)):
                line = rect(w, h); p.sweep(line, [(0, -.03, .8), (0, .09, 1.1), (-.03, .09, 1.5), (-.03, -.02, .5)], FE * 1.7)
                p.sweep(line, [(-.13, -.02, .6), (-.13, .09, 1.1), (-.10, .09, 1.5), (-.10, -.02, .8)], FE * 1.6)
                for k in range(6): a = -h / 2 + .12 + (h - .24) * k / 5; p.stud(-w / 2 + .065, a, .01, .028, PAGE * .55); p.stud(w / 2 - .065, a, .01, .028, PAGE * (.55 if k % 3 else .15))
        m = (y0 + y1) / 2; box_(-1.8, m, .66, 1.36, 0); box_(-.88, m - .30, .66, 1.36, -17); box_(.90, m, .66, 1.36, 1.5)
        p.pipe([(-.18, y1 + .03, .03), (-.14, y1 - .45, .06), (.0, y1 - .72, .05), (-.02, y1 - 1.0, .06)], .012, FE, 3); p.pipe([(1.72, y1 + .03, .03), (1.8, y1 - .3, .06), (1.7, y1 - .55, .04)], .012, FE, 3)
        # a turret, its cap, and the pole that something bent
        with p.stand(TURRET[0], 0, TURRET[1]):
            prism(p, [(1.12, .2), (1.12, 1.4), (1.12, 2.6), (1.12, 3.5, 1.05), (1.24, 3.56, 1.3), (1.24, 3.74, 1.2), (1.06, 3.80, .8), (1.06, 5.0), (1.32, 5.10, .7), (1.38, 5.26, 1.3), (1.30, 5.32, 1.2)], LIME * .72, 8, .12)
            prism(p, [(1.40, 5.28), (1.16, 5.62), (.96, 5.98), (.76, 6.40), (.56, 6.86), (.36, 7.36), (.13, 7.86)], SLATES * 1.0, 8, .28)
            p.turn([(.13, 7.82), (.20, 7.88, 1.4), (.10, 7.96), (.15, 8.08, 1.3), (.05, 8.20), (.03, 8.24)], FE * 1.5, 8)
        for k in range(8):                                    # louvres
            with p.moved((TURRET[0], 0, TURRET[1]), (0, k * 45, 0)):
                z = 1.06 * math.cos(math.pi / 8) + .004; p.face([(a, b, z) for a, b in arch(.44, .92, 0, 3.95, 5)], NIGHT * .22, False)
                for j in range(4): p.block(.44, .05, .07, 0, 4.06 + j * .16, z + .02, FE * 1.1, 'B')
        x, y, z = TURRET[0], POLE, TURRET[1]; p.pipe(curve([(x, y + .2, z), (x + .02, y + .62, z), (x + .22, y + 1.02, z), (VANE.x - .02, VANE.y - .03, z)], 3), .030, FE * 1.4, 5)
        # chimney stack
        with p.stand(4.3, 0, -.75): p.sweep(rect(1.35, .62), [(0, 1.2, .7), (0, 5.5), (.06, 5.56, 1.3), (.06, 5.72, 1.2), (.12, 5.78, 1.3), (.12, 5.94, 1.3), (-.06, 5.98, 1.1)], BRICK * .62, cap=.5)
        for x, h in ((3.90, .52), (4.3, .18), (4.7, .46)):
            with p.stand(x, 5.96, -.75): p.turn([(.15, 0, .7), (.12, .06), (.105, h, 1.1), (.14, h + .03, 1.3), (.14, h + .09, 1.3), (.09, h + .09, .3), (.08, h - .1, .1)], BRICK * .62, 7)
    warm = Matrix.Rotation(math.radians(LIST[2]), 4, 'Z') @ Matrix.Rotation(math.radians(LIST[0]), 4, 'X') @ Vector((1.95, .75, at_height(-.35) + .75))
    return p.done(.8, .24, [(tuple(warm), AMBER, 1.5, 2.8)], .55)


def vane():
    """A key that turns where the wind was."""
    p = Mine('vane', 45); p.at = p.at @ Matrix.Diagonal((1.35, 1.35, 1.35, 1))
    p.pipe([(0, -.05, 0), (0, .62, 0)], .020, FE * 1.4, 5); p.globe(0, .10, 0, .07, GOLD * .7, 6, 4); p.globe(0, .64, 0, .05, GOLD * .7, 6, 4)
    p.pipe([(-.95, .36, 0), (.62, .36, 0)], .024, GOLD * .75, 5)
    for a in (0, 1): p.pipe([(.84 + .24 * math.cos(t), .36 + .22 * math.sin(t), 0) for t in (k / 12 * math.tau for k in range(13))], .030, GOLD * .8, 5); break
    for q in ([(-.92, .36), (-.92, .08), (-.78, .08), (-.78, .20), (-.70, .20), (-.70, .06), (-.58, .06), (-.58, .36)],): p.face([(x, y, .014) for x, y in q], GOLD * .8, False); p.face([(x, y, -.014) for x, y in q[::-1]], GOLD * .6, False)
    p.face([(-1.22, .36, .01), (-.95, .27, .01), (-.95, .45, .01)], GOLD, False); p.face([(-1.22, .36, -.01), (-.95, .45, -.01), (-.95, .27, -.01)], GOLD, False)
    for a in (0, 90):
        with p.moved(rot=(0, a, 0)): p.pipe([(-.30, .20, 0), (.30, .20, 0)], .012, FE * 1.3, 4)
    return p.done(.3, .7, (), .3)


# ---------------------------------------------------------------- water, boats, what grows
def fall():
    """The thin fall: strands of pale glass that hang still between the lip and the lake."""
    p = Mine('fall', 46); p.mat = 'glow-fall'; n = 7; pale, clear = rgb('#bfe2f2'), rgb('#5f94b4')
    for k in range(16):
        d = FALL_D + (k - 7.5) * .135 + rng.uniform(-.05, .05); w = rng.uniform(.035, .125) * (1.2 - abs(k - 7.5) / 12); x = 13.62 + rng.uniform(-.13, .16); end = -.13 if k % 4 else rng.uniform(1.5, 4.8); start_ = 8.75 + rng.uniform(-.1, .12); rows = []
        for i in range(n + 1):
            t = i / n; y = start_ + (end - start_) * t; wide = w * (.5 + .75 * math.sin(math.pi * min(1, t * .9 + .12)) + .22 * math.sin(i * 2.1 + k)) * (1 if end < 0 else 1 - t * .94); out = -.55 * (1 - t) ** 6 + .10 * t; c = d + .035 * math.sin(i * 1.4 + k * 2)
            rows.append([(x - out + .25 * 0, y, -(c + wide)), (x - out - wide * .75, y, -c), (x - out, y, -(c - wide))])
        p.grid([r[::-1] for r in rows[::-1]], lambda i, j, k=k: blend(clear, pale, (.25 + .75 * (j == 1)) * (.55 + .45 * math.sin(i * 1.9 + k) ** 2)), False, back=False)
        p.grid([r for r in rows[::-1]], lambda i, j: clear * .6, False)
    for k in range(3):                                        # rings where it goes in
        r0, r1 = .55 + .5 * k, .60 + .5 * k; m = 16
        for i in range(m):
            if (i + k) % 5 == 4: continue
            a, b = i / m * math.tau, (i + 1) / m * math.tau; f = lambda r, t: (13.62 + r * .62 * math.cos(t), -.105, -(FALL_D + r * 1.25 * math.sin(t)))
            if max(f(r1, a)[0], f(r1, b)[0]) < 14.7 and min(f(r1, a)[0], f(r1, b)[0]) > 13.15: p.face([f(r0, a), f(r1, a), f(r1, b), f(r0, b)], pale * (.8 - .2 * k), False)
    for k in range(16): a = k * 2.4; r = .25 + .045 * k; p.stud(13.62 + r * .5 * math.cos(a), .03 + .30 * rng.random(), -(FALL_D + r * 1.5 * math.sin(a)), rng.uniform(.012, .034), pale)
    return p.done(.3, .8, (), 0)


def hull(p, tone, long=3.7):
    """A clinker-built rowing boat, bow toward +x; y = 0 is the water."""
    n = 10; xs = [-long / 2 + long * i / n for i in range(n + 1)]; T = [i / n for i in range(n + 1)]
    beam = lambda t: .64 * (math.sin(math.pi * (.20 + .80 * t)) ** .62 if t < 1 else 0) + .012; rail = lambda t: .36 + .30 * max(0, t - .45) ** 1.5 + .10 * (1 - t) ** 3; keel = lambda t: -.24 + .40 * max(0, t - .62) ** 1.4 * 2.2
    def side(t, k): c = k / 4; b, y0, y1 = beam(t), keel(t), rail(t); return b * math.sin(c * math.pi / 2) ** .8, y0 + (y1 - y0) * (1 - math.cos(c * math.pi / 2)) ** .9
    for s in (-1, 1):
        for k in range(4):                                    # strakes, each a little over the one below
            lo, up = [side(t, k) for t in T], [side(t, k + 1) for t in T]; c = tone * rng.uniform(.75, 1.05); rows = [[(x, y, s * (z + .016 * (k > 0))) for x, (z, y) in zip(xs, lo)], [(x, y, s * z) for x, (z, y) in zip(xs, up)]]
            p.grid(rows, lambda i, j: c * (.65 if i == 0 else 1.1), True, s < 0)
        inner = [[(x, max(.07, side(t, k)[1]), s * max(0, side(t, k)[0] - .035)) for x, t in zip(xs, T)] for k in (1, 2, 3, 4)]; p.grid(inner, lambda i, j: tone * (.45 + .18 * i), True, s > 0)
        gun = [(x, rail(t) + .012, s * beam(t)) for x, t in zip(xs, T)]; p.pipe(gun, .030, tone * 1.35, 4)
        for i in (2, 4, 6, 8): b = [(xs[i], max(.08, side(T[i], k)[1]), s * (side(T[i], k)[0] - .050)) for k in (1, 2, 3, 4)]; p.pipe(b, .016, tone * .9, 3)
    a = beam(0); p.face([(xs[0], keel(0), 0), (xs[0], rail(0) + .03, a), (xs[0], rail(0) + .05, 0), (xs[0], rail(0) + .03, -a)][::1], tone * .9); p.face([(xs[0] + .03, rail(0) + .03, -a), (xs[0] + .03, rail(0) + .05, 0), (xs[0] + .03, rail(0) + .03, a), (xs[0] + .03, .07, a * .7), (xs[0] + .03, .07, -a * .7)], tone * .7)
    floor_ = [(x, .075, max(0, side(t, 1)[0] + .10) * (t < .93)) for x, t in zip(xs, T)]
    for (x0, y, z0), (x1, _, z1) in zip(floor_, floor_[1:]): p.face([(x0, y, z0), (x1, y, z1), (x1, y, -z1), (x0, y, -z0)] if z1 > .01 else [(x0, y, z0), (x1, y, 0), (x0, y, -z0)], tone * rng.uniform(.45, .7), False)
    return beam, rail


def boat():
    p = Mine('boat', 47); beam, rail = hull(p, blend(PLANK, SLATES, .45) * .95)
    for x in (-1.15, -.05, .95): t = (x + 1.85) / 3.7; b = beam(t) - .03; p.block(.24, .04, 2 * b, x, .29, 0, PLANK * .95, '')
    for s, x0 in ((-1, -1.0), (1, -.7)):
        p.pipe([(x0, .345, s * .16), (x0 + 2.0, .40, s * .24)], .020, PLANK * 1.25, 5); p.block(.42, .018, .13, x0 + 2.16, .405, s * .25, PLANK * 1.2, '')
    p.pipe([(1.62, .52, 0), (1.45, .16, .10), (1.25, .10, -.06), (1.40, .10, -.14), (1.52, .11, .02)], .014, ROPE * .8, 3)
    return p.done(.4, .3, (), .8)


def boat_table():
    """Dinner for one, laid in a boat: cloth, silver, a chair out of the dining room."""
    p = Mine('boat_table', 48); beam, rail = hull(p, blend(PLANK, WINE, .25) * 1.0)
    cloth = lambda x, z: .56 + (0 if abs(z) < .53 else -.10 - .05 * math.sin(x * 9) - .04 * (z > 0)) + (0 if -.42 < x < .78 else -.16 - .03 * math.sin(z * 11))
    xs, zs = [-.52, -.42, -.2, 0, .2, .4, .6, .78, .88], [.70, .54, .52, .3, 0, -.3, -.52, -.54, -.70]
    p.grid([[(x, cloth(x, z), z) for x in xs] for z in zs], lambda i, j: LINENS * (.95 if 0 < i < 8 else .60) * (.82 + .16 * ((i * 3 + j * 5) % 4) / 3), True, back=True)
    def plate_(x, z, r, y=.562, t=PAGE):
        with p.stand(x, y, z): p.turn([(0, .004, .75), (r * .62, .004, .85), (r * .70, .012, .7), (r, .022, 1.15), (r * .98, .012, .6), (r * .5, 0, .4)], t * 1.05, 12)
    plate_(-.18, .02, .17); plate_(.30, -.32, .10); plate_(.30, -.32, .08, .578)
    p.face([(-.18 + .10 * math.cos(a), .574, .02 - .10 * math.sin(a)) for a in (k / 10 * math.tau for k in range(10))], NIGHT * .5, False)             # soup of the day: the lake
    for z, w in ((.25, .012), (.29, .012), (-.22, .014), (-.26, .012)): p.mat = 'brass'; p.block(.22, .006, w, -.18, .568, z, SILVER, 'BD' if 0 else 'D'); p.block(.06, .007, w * 2.4, -.05, .568, z, SILVER * 1.1, 'D')
    with p.stand(.36, .56, .20): p.turn([(.20, 0, .7), (.20, .014, 1.3), (.165, .02), (.16, .08, 1.0), (.125, .15, 1.2), (.05, .19, 1.3), (.015, .195), (.030, .225, 1.4), (0, .245, 1.5)], SILVER * .95, 12)
    with p.stand(.16, .56, -.02):                             # three candles that have burnt down
        p.turn([(.085, 0), (.075, .02, 1.4), (.02, .04), (.028, .14, 1.3), (.014, .20), (.022, .30, 1.4), (.012, .36)], GOLD * .8, 8)
        for s in (-1, 0, 1):
            if s: p.pipe([(0, 0, .28), (0, s * .09, .24), (0, s * .15, .30), (0, s * .15, .35)], .008, GOLD * .8, 4)
            with p.moved((0, s * .15, .35 if s else .37)): p.turn([(.030, 0), (.032, .012, 1.4), (.012, .014)], GOLD * .8, 7); p.mat = 'walnut'; p.turn([(.013, .01), (.012, .05 + .03 * (s == 1)), (0, .055 + .03 * (s == 1), 1.2)], WAX, 5); p.mat = 'brass'
    p.mat = 'walnut'
    with p.stand(.60, .56, -.18): p.turn([(.045, 0), (.047, .18, 1.2), (.018, .25), (.016, .33, 1.1), (0, .335)], rgb('#1e3a2c'), 8)
    for x, z in ((.02, .40), (.04, -.42)):
        with p.stand(x, .56, z): p.turn([(.032, .003), (.006, .012, 1.3), (.006, .09), (.034, .12, 1.4), (.036, .19, 1.7), (.032, .19, .8), (0, .11, .7)], STEELY * 1.2, 8)
    p.face([(-.30, .575, .33), (-.12, .572, .36), (-.14, .572, .52), (-.28, .60, .48)], LINENS, False)
    # the chair
    red, wood = WINE * 1.0, WOOD * 1.1
    for z in (-.20, .20): leg(p, (-.70, .08, z), (-.70, .50, z), 1.1, wood, 5); p.pipe([(-1.13, .08, z), (-1.10, .50, z), (-1.18, 1.10, z * .95)], .022, wood, 5)
    p.block(.48, .05, .48, -.90, .50, 0, wood, ''); p.sweep([], [], red) if 0 else p.block(.42, .06, .42, -.90, .55, 0, red * 1.1, 'D')
    with p.moved((-1.15, .86, 0), (0, 90, 7)): p.sweep(arch(.40, .46, 0, -.23, 6, .16), [(0, -.02, .8), (0, .02, 1.3), (-.04, .025, 1.2), (-.05, .035, .8)], wood, cap=0); p.face([(a * .8, b * .82, .040) for a, b in arch(.40, .46, 0, -.23, 6, .16)], red, False); p.face([(a, b, -.02) for a, b in arch(.40, .46, 0, -.23, 6, .16)[::-1]], red * .7, False)
    p.block(.24, .04, 1.05, 1.15, .32, 0, PLANK, '')
    return p.done(.4, .3, (), .5)


def shrooms(name, seed, tall):
    """Pale blue mushrooms: a family with three great caps, or a low patch."""
    p = Mine(name, seed)
    spots = [(0, 0, .95, .30, (.10, .05)), (.36, .14, .62, .21, (.25, .05)), (-.34, .10, .72, .23, (-.20, .1)), (.14, .40, .36, .13, (.1, .3)), (-.16, .42, .25, .10, (-.1, .3)), (.56, .34, .20, .08, (.3, .2)), (-.56, .32, .28, .10, (-.2, .1))] if tall else [(0, 0, .26, .11, (0, .1)), (.22, .10, .17, .08, (.2, 0)), (-.2, .06, .20, .09, (-.2, .1)), (.08, .24, .12, .06, (0, .3)), (-.34, .24, .11, .055, (0, 0)), (.40, .22, .13, .06, (.3, .1))]
    for x, z, h, r, lean in spots: mushroom(p, x, 0, z, h, r, lean, sides=8 if r > .2 else 6 if r > .09 else 5)
    if tall:
        for x, z, s in ((.18, -.12, .17), (-.24, -.10, .14), (.42, -.02, .11)): stone(p, (x, s * .3, z), (s * 1.2, s * .8, s), BLUE, 7)
    return p.done(.4, .5, [((0, .9, .2), COLD, .9, 1.4)] if tall else (), .3)


def jar():
    """The diggers' cold lamp: mushrooms in one of the hotel's lanterns, hung from a crooked post."""
    p = Mine('jar', 50, True)
    log(p, (0, 0, 0), (.05, 2.62, 0), .085, PLANK, 7, 3, .062, 'b'); log(p, (.03, 2.42, 0), (.03, 2.46, .52), .040, PLANK * 1.1, 5, 1, .030, 'b'); p.pipe([(.03, 2.02, .02), (.03, 2.25, .22), (.03, 2.42, .36)], .024, PLANK, 4)
    for x, z, s in ((.13, .06, .14), (-.12, .10, .13), (.0, -.14, .15)): stone(p, (x, s * .35, z), (s, s * .8, s), BLUE, 7)
    p.pipe([(.03, 2.42, .44), (.03, 2.28, .44)], .008, FE * 1.4, 3)
    with p.stand(.03, 1.86, .44):
        p.turn([(0, 0, .5), (.13, 0, .6), (.14, .02, 1.4), (.11, .05)], FE * 1.3, 6); p.turn([(.10, .34, .5), (.16, .35, .7), (.15, .37, 1.4), (.06, .44, 1.2), (.02, .46), (0, .48)], FE * 1.3, 6)
        for k in range(6): a = k / 6 * math.tau; p.pipe([(.125 * math.cos(a), .125 * math.sin(a), .02), (.125 * math.cos(a), .125 * math.sin(a), .36)], .007, FE * 1.5, 3)
    for x, z, h, r in ((.03, .46, .19, .080), (-.03, .40, .12, .050), (.09, .41, .10, .045)): mushroom(p, x, 1.90, z, h, r, (0, 0), sides=7)
    return p.done(.3, .4, [((.03, 2.0, .44), COLD, 1.0, .9)], .5)


def roots():
    """The park's trees, eleven floors above, looking for water. Origin where they break through the vault."""
    p = Mine('roots', 51)
    for k in range(11):
        a = k * 2.4; long, r = (5.2, 4.1, 3.4)[k % 3] * rng.uniform(.8, 1.1), (.13, .075, .05)[k % 3]; c, s = math.cos(a), math.sin(a); q = .22 + .10 * (k % 4)
        pts = [(q * .5 * c, .5, q * .5 * s)] + [(c * (q + .55 * t + .16 * math.sin(k * 2.1 + t * 7)), -long * t, s * (q + .55 * t) + .16 * math.cos(k * 1.7 + t * 6)) for t in (.12, .34, .58, .80, 1)]
        root(p, pts, r, ROOT_ * rng.uniform(.45, .75), 6 if r > .1 else 4, .12, 2 if k % 3 == 0 else 1)
    for k in range(5): a = k * 1.3 + .4; root(p, [(0, .3, 0), (.8 * math.cos(a), -.12, .8 * math.sin(a)), (1.7 * math.cos(a + .2), .05, 1.7 * math.sin(a + .2)), (2.5 * math.cos(a + .1), .5, 2.5 * math.sin(a + .1))], .12, ROOT_ * .55, 5, .4)
    for x, y, z, r in ((.30, -1.35, .22, .10), (-.32, -.95, .20, .075), (.05, -2.0, .42, .065)): mushroom(p, x, y, z, .10, r, (.4, .3), sides=6)
    return p.done(.4, .4, [((.1, -1.2, .5), COLD, .7, 1.6)], .4)


# ---------------------------------------------------------------- the plan, in game coordinates
JARS = [(-6.3, 5.2, 180), (6.1, 5.2, 180), (-9.6, 10.35, 200), (-9.75, 15.6, 90), (-7.1, 23.12, 100), (10.05, 15.0, 270), (9.35, 26.45, 250), (-9.3, 27.2, 60), (-4.4, 31.85, 0), (5.4, 31.85, 0), (2.5, 36.75, 0), (-2.5, 36.75, 0)]
def hangs(k, out=.80, y=2.12): x, d, turn = JARS[k]; a = math.radians(turn); return round(x + math.sin(a) * out, 3), y, round(d - math.cos(a) * out, 3)
LAMPS = [(*hangs(1), '#79c2ff', 1.2, 17), (*hangs(2), '#79c2ff', 1.1, 15), (*hangs(4), '#79c2ff', 1.05, 15), (*hangs(5), '#79c2ff', 1.1, 15), (12.9, 3.2, FALL_D, '#a8dcff', 1.35, 18), (*hangs(10), '#a4d6ff', 1.9, 24), (-1.8, 9.2, 25.2, '#5a80d8', 1.1, 32)]
blue_ = lambda c: np.array(srgb(c)) * 1.5
CAPS = [(13.9, 6.2, -80, 1), (13.75, 14.9, -90, 1), (8.0, 30.6, 160, 1), (13.7, 28.6, -90, 1), (3.1, 36.9, 0, 1), (-10.35, 35.6, 20, 1), (-13.95, 28.4, 90, 1)]   # the great families of mushrooms
GLOWS = [(x, y, -d, blue_(c), i) for x, y, d, c, i, _ in LAMPS[:6]] + [(x, .8, -d, blue_('#6fc8ff'), 1.3) for x, d, *_ in CAPS]   # painted into the colours, not lamps


def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')
def hotel_at(q):
    """From the hotel's own axes to the room's."""
    q = Matrix.Rotation(math.radians(LIST[2]), 4, 'Z') @ Matrix.Rotation(math.radians(LIST[0]), 4, 'X') @ Vector(q); a = math.radians(HOTEL[2]); return HOTEL[0] + q.x * math.cos(a) + q.z * math.sin(a), q.y, -HOTEL[1] - q.x * math.sin(a) + q.z * math.cos(a)


def plan():
    placed, stands = [], []
    def put(piece, x, d, turn=0, y=0.0): placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5)})
    for name in ('walls', 'vault', 'ground', 'stonework', 'timber', 'fall'): put(name, 0, 0)
    put('hotel', *HOTEL)
    x, y, z = hotel_at(VANE); moving = [{'piece': 'vane', 'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'rotY': round(math.radians(24), 5), 'node': 'vane_turn', 'axis': 'y', 'speed': .55, 'swing': .5},
                                        {'piece': 'boat_table', 'x': -8.35, 'y': LAKE_Y, 'z': -19.1, 'rotY': round(math.radians(172), 5), 'node': 'boat_rock', 'axis': 'x', 'speed': .8, 'swing': .03}]
    put('boat', -8.0, 24.15, 8, LAKE_Y); put('boat', -5.0, 28.4, 63, LAKE_Y); put('boat', 7.0, 12.4, 100, LAKE_Y)
    put('boat', -5.9, 35.5, 12, .24); stands.append((-7.7, -4.1, 34.8, 36.2))
    for name, x, d, turn in COLUMNS:
        put(name, x, d, turn)
        if not inside(x, d) or shore(x, d) < 1: stands.append((x - .95, x + .95, d - .95, d + .95))
    for x, d, turn in JARS: put('jar', x, d, turn); stands.append((x - .13, x + .13, d - .13, d + .13))
    for x, d in rails()[0]: put('post', x, d, (x * 97 + d * 31) % 360)
    for x, d, turn in ((-5.7, 12.1, 0), (6.2, 29.6, 80), (-6.4, 26.4, 140), (3.3, 29.2, 220), (13.7, 22.1, 20), (-9.4, 12.7, 60), (-5.0, 9.7, 300)): put('spires', x, d, turn)
    k = 0
    for i in range(24):                                       # hanging rock, not where the roots come through
        x, d = -12.6 + (i * 7.3) % 25.2, 2.4 + (i * 9.1 + 2.1 * (i % 3)) % 33.4
        if math.hypot(x + 2.0, d - 27.0) > 2.8 and math.hypot(x + 3, d - 17) > 2.6 and math.hypot(x - 13.6, d - FALL_D) > 2.4 and all(math.hypot(x - a, d - b) > 2.2 for _, a, b, _ in COLUMNS): put(('stal_a', 'stal_b')[i % 2], x, d, i * 77 % 360, vault(x, d) - .25)
    for x, d, turn in ((-2.0, 27.0, 0), (-11.2, 13.2, 110), (10.2, 11.0, 200), (4.5, 33.6, 300), (-6.5, 3.6, 60)): put('roots', x, d, turn, vault(x, d) - .1)
    solids = [(12.75, 14.5, 7.25, 14.0), (-4.75, -2.9, .5, 1.5)]
    for x, d, turn in ((-13.9, 8.3, 90), (13.8, 5.0, -90), (13.7, 19.9, -90), (13.8, 27.3, -90), (-13.85, 34.0, 90), (4.2, 36.95, 0), (-13.35, 1.5, 135), (13.35, 1.5, 225), (8.2, .95, 180)):
        put('boulders', x, d, turn); a = math.radians(turn); u, v = (.45, 1.05) if abs(math.sin(a)) > .9 else (1.05, .45) if abs(math.sin(a)) < .1 else (.75, .75); stands.append((x - u, x + u, d - v, d + v))
    for x, d, turn, big in (*CAPS, (-8.7, 4.15, 20, 0), (-14.2, 15.7, 90, 0), (-14.15, 32.8, 90, 0), (-3.2, 37.2, 0, 0), (6.75, 6.45, 200, 0),
                           (-10.3, 6.1, 330, 0), (-13.85, 10.3, 90, 0), (13.8, 20.6, -90, 0), (-13.9, 27.0, 90, 0), (4.4, 1.0, 180, 0), (-9.0, .95, 180, 0), (9.5, 29.5, 90, 0), (13.9, 26.4, -90, 0), (-10.1, 34.0, 60, 0)):
        put('shrooms_a' if big else 'shrooms_b', x, d, turn)
        if big and brink(x, d) > .2: stands.append((x - .4, x + .4, d - .4, d + .4))
    side = lambda x, d, turn: {'x': x, 'z': -d, 'rotY': round(math.radians(turn), 5)}
    wardrobes, dressers = [side(-13.83, 5.6, 90), side(13.83, 17.4, -90), side(-13.83, 30.6, 90)], [side(-7.2, 1.05, 180), side(13.95, 31.2, -90)]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, y, d, c, i, q in LAMPS]; x, y, z = hotel_at((1.95, .45, 4.35)); lights.insert(0, {'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'color': '#ffa24e', 'intensity': 1.35, 'distance': 12})
    # Everything one cannot walk through, on a grid of 25 cm, then cut into as few boxes as possible: they never overlap.
    n, m = int(W / .25), int(L / .25); full = np.zeros((n, m), bool); taken = [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    for i in range(n):
        for j in range(m):
            x, d = -W / 2 + .25 * (i + .5), .25 * (j + .5); hit = brink(x, d) < .5 and not (abs(x) < 1.75 and (d < .5 or d > L - .5))
            if not hit and not any(on(x, d, f) for f in FREE): hit = inside(x, d) or any(off(x, d, a, b) < (.40 if k == 'q' else .55) for a, b, k in EDGES if k != 'w')
            full[i, j] = hit or any(on(x, d, b, .02) for b in stands + solids)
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
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': -11.7, 'y': 2.05, 'z': -15.5}, 'lights': lights,
              'water': [{'x': 0, 'z': -19, 'width': 29.6, 'length': 25.6, 'y': LAKE_Y, 'color': '#07121d'}]}
    shades = [{'minX': a, 'maxX': b, 'minZ': -e, 'maxZ': -c, 'stands': True} for a, b, c, e in stands + solids] + [{**b, 'stands': True} for b in taken]
    return layout, taken, shades


def check_plan(layout, taken):
    boxes = layout['colliders'] + taken; xs, ds = np.arange(-W / 2, W / 2 + .01, lib.STEP), np.arange(0, L + .01, lib.STEP); room = lib.grid(boxes); free = room >= .4; seen = lib.flood(free, lib.cell(0, -1))
    def reached(x, z, map_): i, j = lib.cell(x, z); return bool(map_[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.3, s['z'] + math.cos(s['rotY']) * 1.3) for s in layout['wardrobes'] + layout['dressers']]; report = {'exit': reached(0, -37, seen), 'fronts': [reached(*f, seen) for f in fronts], 'colliders': len(layout['colliders'])}
    for name, keep in (('left way', xs < 0), ('right way', xs > 0)):
        only = room.copy(); only[np.ix_(~keep, (ds > 13) & (ds < 25))] = 0
        for wide in (2.6, 2.5, 2.4, 2.2, 2.0, 1.6):
            if reached(0, -36, lib.flood(only >= wide / 2 - 1e-6, lib.cell(0, -2))): break
        else: wide = 0
        report[name + ', m wide'] = wide; must(wide >= 2.4, f'{name} {wide}')
    report['unreached free cells'] = int((free & ~seen).sum()); report['in the doorways'] = sum(b['minX'] < 1.8 and b['maxX'] > -1.8 and (b['maxZ'] > -4 or b['minZ'] < -34) for b in boxes if not (abs(b['minX']) >= 1.74 and abs(b['maxX']) >= 1.74 and b['minX'] * b['maxX'] > 0))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .03 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .03]; report['overlapping'] = len(clash)
    small = lib.flood(seen[::2, ::2], (30, 2)); cells = [tuple(c) for c in np.argwhere(small)]; worst = (0, None)          # dead ends: block a disc 1.6 m wide, see how deep the part is that is cut off
    for c in cells[::3]:
        i, j = np.ogrid[:small.shape[0], :small.shape[1]]; disc = np.hypot(i - c[0], j - c[1]) * .5 <= 1.3; from_ = (30, 2) if not disc[30, 2] else (30, 74); rest = lib.flood(small & ~disc, from_); lost = np.argwhere(small & ~disc & ~rest)
        if len(lost): deep_ = float(np.hypot(*(lost - np.array(c)).T).max()) * .5; worst = max(worst, (deep_, (c[0] * .5 - 15, c[1] * .5)))
    report['deepest dead end'] = worst; e = layout['eyes']; report['room round the eyes'] = round(float(lib.clearance(e['x'], e['z'], boxes)), 2)
    wet = [(x, d) for i, x in enumerate(xs) for j, d in enumerate(ds) if seen[i, j] and (inside(x, d) and not decked(x, d))]; report['reached in the water'] = len(wet)
    print('CHECK plan', json.dumps(report)); [print('CLASH', c) for c in clash[:5]]
    must(report['exit'] and all(report['fronts']), 'reach'); must(not report['in the doorways'], 'doorways'); must(not clash, 'clash'); must(worst[0] <= 5, 'dead end'); must(not wet, 'wet feet'); must(report['room round the eyes'] >= .95, 'eyes')


def check_world(layout, meshes):
    names, pts, tris, count, outside, loose = [], [], [], 0, [], {}; boxes = layout['colliders'] + [lib.box_of(s, 1.0, .66) for s in layout['wardrobes']] + [lib.box_of(s, 1.12, .54) for s in layout['dressers']]
    for s in layout['placements'] + layout['moving']:
        mesh = meshes[s['piece']]; m = np.array(spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -15.01 or high[0] > 15.01 or low[1] < -.01 or high[1] > 38.01 or low[2] < DEEP - .2 or high[2] > 13.01: outside.append((s['piece'], np.round([*low, *high], 2).tolist()))
        if s['piece'] not in ('ground', 'vault'):
            zone = q[(np.abs(q[:, 0]) < 1.8) & ((q[:, 1] < 4) | (q[:, 1] > 34)) & (q[:, 2] < 3.4) & (q[:, 2] > .035)]
            if s['piece'] == 'walls': zone = zone[(np.minimum(zone[:, 1], L - zone[:, 1]) > .44) & (np.abs(zone[:, 0]) < 1.6)]
            if len(zone): outside.append((s['piece'], 'in a door zone', len(zone), np.round(zone[0], 2).tolist()))
        body = q[(q[:, 2] > .20) & (q[:, 2] < 1.95)]; air = lib.clearance(body[:, 0], -body[:, 1], boxes) if len(body) else np.zeros(0)   # nothing solid may stand where people walk
        if len(air) and air.max() > .13: loose.setdefault(s['piece'], []).append((round(float(air.max()), 2), np.round(body[int(air.argmax())], 2).tolist()))
        for f in mesh.polygons: v = [count + i for i in f.vertices]; tris += [(v[0], v[i], v[i + 1]) for i in range(1, len(v) - 1)]; names += [s['piece']] * (len(v) - 2)
        pts += [tuple(r) for r in q]; count += len(q)
    print('CHECK standing in the way without a collider:', {k: (len(v), max(v)) for k, v in loose.items()} or 'none')
    print('CHECK outside the room or in the door zones:', outside or 'none'); must(not outside, 'outside'); tree = BVHTree.FromPolygons(pts, tris); golden = math.pi * (3 - math.sqrt(5)); leaks, wrong, rays = [], {}, 0
    for x, d in ((0, 1.2), (-6.5, 4), (11, 8), (-11.7, 12.5), (-12, 22), (-7.3, 21.7), (11.4, 23.5), (11.5, 33), (-11, 31.5), (0, 35), (10.8, 12), (-3, 34)):
        for i in range(900):
            z = 1 - 2 * (i + .5) / 900; r = math.sqrt(1 - z * z); way = Vector((r * math.cos(i * golden), r * math.sin(i * golden), z)); hit, normal, k, dist = tree.ray_cast(Vector((x, d, 1.7)), way); rays += 1
            if hit is None:
                t = (.40 - d) / way.y if way.y < 0 else (L - .40 - d) / way.y; q = Vector((x, d, 1.7)) + way * t
                if not (abs(q.x) < 1.45 and q.z < 3.85): leaks.append([round(v, 2) for v in q])
            elif normal.dot(way) > 0: wrong.setdefault(names[k], []).append([round(v, 2) for v in hit])
    print(f'CHECK holes in the shell: {len(leaks)} of {rays} rays', leaks[::4], '| backs of faces met:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none'); must(not leaks, 'holes')


def main():
    start(190); layout, taken, shades = plan(); check_plan(layout, taken); white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .80), 'wet': material('wet', white, .42), 'brass': material('brass', white, .36, .45), 'glow-mushroom': material('glow-mushroom', '#6fc8ff', .5, emit='#2f86cf'),
                'glow-window': material('glow-window', '#c8762c', .6, emit='#a8561a'), 'glow-fall': material('glow-fall', '#a9d6ea', .12, emit='#173447')}
    pieces = [walls(), roofrock(), ground(shades), stonework(), timber(), fall(), hotel(), vane(), boat(), boat_table(), column('column', 24), stalactites('stal_a', 21, 6), stalactites('stal_b', 22, 4), spires(), boulders(), post(), jar(), shrooms('shrooms_a', 52, True), shrooms('shrooms_b', 53, False), roots()]
    for obj in list(bpy.data.objects):
        if obj not in pieces: bpy.data.objects.remove(obj)
    meshes = {o.name: o.data for o in pieces}; used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for obj in pieces:
        t, mats, n = sum(len(f.vertices) - 2 for f in obj.data.polygons), [m.name for m in obj.data.materials], used.count(obj.name); total += n * t; calls += len(mats) * (n > 0); print(f'PIECE {obj.name}: {len(obj.data.vertices)} points, {t} triangles x {n} = {t * n}, {"+".join(mats)}')
    for s in layout['moving']:                                # a piece, the node that turns inside it, and the mesh
        obj = next(o for o in pieces if o.name == s['piece']); obj.name = s['piece'] + '_mesh'; top, node = bpy.data.objects.new(s['piece'], None), bpy.data.objects.new(s['node'], None)
        for o in (top, node): bpy.context.scene.collection.objects.link(o)
        node.parent, obj.parent = top, node
    out = os.path.join(tempfile.gettempdir(), 'lake-new.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    raw = open(out, 'rb').read(); head = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]]); tops = [head['nodes'][i]['name'] for i in head['scenes'][0]['nodes']]; must(set(tops) == set(used), f'names {set(tops) ^ set(used)}')
    must(not any(k in n for n in head['nodes'] for k in ('rotation', 'scale', 'translation', 'matrix')), 'transforms')
    print(f"TOTAL {total} triangles, {calls} draw calls, {len(raw) / 1e6:.3f} MB, {sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives'])} vertices, {len(tops)} pieces, names match: {set(tops) == set(used)}")
    must(total <= 100000, 'triangles'); must(calls <= 40, 'draw calls'); must(len(raw) < 1.2e6, 'file size'); check_world(layout, meshes); print('CHECK problems:', BAD or 'none')
    draft = bool(os.environ.get('DRAFT'))
    if not BAD:
        shutil.move(out, os.path.join(lib.ROOMS, 'lake.glb'))
        with open(os.path.join(lib.ROOMS, 'lake-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        print('WRITTEN')
    if BAD and not draft: raise SystemExit('NOT WRITTEN')
    for obj in list(bpy.data.objects): bpy.data.objects.remove(obj)
    for i, s in enumerate(layout['placements'] + layout['moving']): obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", meshes[s['piece']]); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    bpy.context.scene['layout'] = json.dumps(layout); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'lake.blend'), compress=True)


if __name__ == '__main__':
    main()
