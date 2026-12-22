"""Door 135, the mine railway under the hotel: Seek's second chase, a switchback drift past a station that never opened. Run with

    blender --background --factory-startup --threads 4 --python blender/railway_room.py

Built on two older files. seek_hall.py gives the way of working: a middle line (s = metres along it, u = metres to its right),
walls that follow it, obstacles that leave one gap, the route, and all the checks; its line is replaced by ours in `relay`.
mine_kit.py gives the rock (`crag`), timber, lamps and mushrooms. Our own pieces are modelled in GAME axes like the mine kit.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
import library as lib
import seek_hall as sk
import mine_kit as mine
from mine_kit import *
from seek_hall import spot, frame, half, middle, outer, on_wall, bay, must

L = 64.0
lib.W, lib.L, lib.H, lib.STEP = 26.0, L, 5.6, .2  # the kits set other sizes when they are imported
NAVY, BONE, MATTRESS = rgb('#26314e'), rgb('#d9cfb4'), rgb('#9c917a')
DEEP, INK, STEELBLUE = rgb('#3a4a61'), rgb('#182130'), rgb('#5b7088')
LIVERY = rgb('#1f4a3e')


# ---------------------------------------------------------------- our own middle line, handed to seek_hall
HOTEL = sk.TOTAL  # the length the chase was tuned for


def relay(reach):
    R, first, last = sk.BEND, 9.6, 13.35
    way = lambda a: Vector((math.sin(a), math.cos(a)))
    def corners(steep):
        a = [math.radians(v) for v in (0, -55, steep, -steep, 55, 0)]; at = Vector((0, first)); out = [Vector((0, 0)), at.copy()]
        for k in (1, 2, 3):  # a corner lies so far out that the rounded bend just reaches `reach`
            u, v = way(a[k]), way(a[k + 1]); t = abs(a[k + 1] - a[k]); side = 1 if u.x > 0 else -1
            x = side * (reach + R / math.cos(t / 2) * abs((v - u).normalized().x) - R); at = at + u * ((x - at.x) / u.x); out.append(at.copy())
        out.append(at + way(a[4]) * (-at.x / way(a[4]).x)); return out
    lo, hi = 50, 80
    for _ in range(40):
        m = (lo + hi) / 2
        if corners(m)[-1].y > L - last: lo = m
        else: hi = m
    sk.CORNERS = corners(lo) + [Vector((0, L))]; sk.LEGS = ['start', 'leg1', 'platform', 'carriage', 'leg4', 'last']
    sk.PARTS, sk.TOTAL = sk.line(); sk.SPAN = {q[1]: (q[2], q[3]) for q in sk.PARTS}; sk.BAYS = []
    for kind, name, a, b, *_, turn_ in sk.PARTS:
        n = max(2, round(abs(math.degrees(turn_)) / 25)) if kind == 'bend' else max(1, round((b - a) / 3.1))
        sk.BAYS += [{'s0': a + (b - a) * k / n, 's1': a + (b - a) * (k + 1) / n, 'part': name, 'k': k, 'n': n, 'turn': turn_} for k in range(n)]
    sk.STATIONS = [b['s0'] for b in sk.BAYS] + [sk.TOTAL]; sk.SUBS = sorted(set(sk.STATIONS + [(b['s0'] + b['s1']) / 2 for b in sk.BAYS]))
    S, D, N, Wd = sk.SPAN, sk.DOORS, sk.NARROW, sk.WIDE; a, b = S['platform']; q = S['last']
    sk._h = [(0, D), (3.4, D), (S['start'][1], N), (a, N), (a + 3, Wd), (b - 3, Wd), (b, N), (q[0], N), (q[0] + 3, D), (sk.TOTAL, D)]


_lo, _hi = 7.0, 10.0
for _ in range(24):  # as far out to the sides as it takes to be as long as the hotel's hall
    relay((_lo + _hi) / 2)
    if sk.TOTAL < HOTEL + 1.5: _lo = (_lo + _hi) / 2
    else: _hi = (_lo + _hi) / 2
TOTAL, SPAN, BAYS, STATIONS, SUBS = sk.TOTAL, sk.SPAN, sk.BAYS, sk.STATIONS, sk.SUBS
BLUE = sk.BLUE


def flat(q, y): return (q.x, y, -q.y)  # plan to game axes
def rot(s): return min(1, max(0, (s - 6) / 70))


def behind(s, side):
    b = next((b for b in BAYS if b['s0'] < s < b['s1'] or b['turn'] and b['k'] and s == b['s0']), None); return .46 if b and b['turn'] and side != outer(b) else .16


class Wall:
    """One side of the drift unrolled: x runs to the right for somebody who looks at it."""
    def __init__(self, side):
        self.side = side; self.s = np.arange(0, TOTAL + .05, .1); self.s[-1] = TOTAL
        pts = [spot(float(s), side * half(float(s))) for s in self.s]; self.x = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(pts, pts[1:])])]); self.long = float(self.x[-1])
        self.x0, self.x1 = (0, self.long) if side < 0 else (-self.long, 0)
    def at(self, x): return float(np.interp(x if self.side < 0 else -x, self.x, self.s))
    def of(self, s): return float(np.interp(s, self.s, self.x)) * (1 if self.side < 0 else -1)
    def put(self, x, y, z): s = self.at(x); return flat(spot(s, self.side * (half(s) - z)), y)


def night(x, y, s, lean=.3):
    """Blue-black rock in tilted beds with a little brown and rust; paler where the lamps hang."""
    v = y * math.cos(lean) - x * math.sin(lean) + .6 * fuzz(x * .5, y * .5, s); band = .5 + .5 * math.sin(v * 3.1 + s)
    tone = blend(blend(DEEP, INK, .30 + 1.1 * fuzz(x * .8, y * .8, s + 9) + .25 * band), blend(UMBER, ROCK, .4 + fuzz(x, y, s + 4)), .62 * band * band)
    tone = blend(tone, STEELBLUE, max(0, fuzz(x * .7 + 5, v * 1.6, s + 6) - .15) * 1.2)
    return blend(tone, OCHRE * .8, min(.5, max(0, fuzz(x * .7 + 3, v * 2.0, s + 2) - .26) * 2.0)) * .95


class Rock(Mine):
    """The long rock pieces: corners in the cracks between two facets are shared, with their mean colour, to keep the file small."""
    def done(self, reach, floor, dirt):
        obj = self.build(reach, floor); old, n = obj.data, len(obj.data.vertices); co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
        old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col); co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4)
        spots, back, keep, many = {}, np.zeros(n, int), [], []
        for v in range(n):
            k = self.keen[v]; stain = min(1, max(0, .5 + .9 * noise.fractal(Vector(co[v]) * 1.3, 1.0, 2.0, 3))) * dirt; col[v, :3] *= 1.1 - .4 * stain
            near = spots.setdefault((*np.round(co[v] * 1000).astype(int).tolist(), k), [])
            for w in near:
                if no[v] @ no[keep[w]] > (.85, .985, -.3)[k]: back[v] = w; many[w].append(v); break
            else: near.append(len(keep)); back[v] = len(keep); keep.append(v); many.append([v])
        faces = []
        for q in old.polygons:
            loop = [int(back[i]) for i in q.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
            if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop)
        mesh = bpy.data.meshes.new(old.name + '_w'); mesh.from_pydata(co[keep].tolist(), [], faces); mesh.materials.append(old.materials[0]); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
        layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', np.array([col[m].mean(0) for m in many]).ravel()); mesh.color_attributes.active_color = layer; obj.data = mesh; bpy.data.meshes.remove(old); return obj


# ---------------------------------------------------------------- the three long pieces
def lit(tone, q, n=None): return np.clip(tone * (1 + 1.25 * sk.pool(q, n)), 0, 1)


def almond(r, n=6): return [(-r * math.cos(k / n * PI), r * .52 * math.sin(k / n * PI) ** .85) for k in range(n)] + [(r * math.cos(k / n * PI), -r * .42 * math.sin(k / n * PI) ** .85) for k in range(n)]


def eye_mark(p, w, top, s, y, r, tone, seed):
    """Somebody painted an eye on the rock, with a keyhole in it. It follows the facets."""
    x = w.of(s); k = random.Random(seed); lean = k.uniform(-.25, .25); c, d = math.cos(lean), math.sin(lean)
    def at(a, b, lift): u, v = x + a * c - b * d, y + a * d + b * c; return w.put(u, v, max(top(u, v), top(u + .05, v) - .01, top(u, v + .05) - .01) + lift)
    ring = almond(r)[::-1]; n = len(ring); rough = [k.uniform(.70, .84) for _ in ring]
    for i in range(n):
        j = (i + 1) % n; (a, b), (e, f) = ring[i], ring[j]
        p.face([at(a, b, .012), at(e, f, .012), at(e * rough[j], f * rough[j], .012), at(a * rough[i], b * rough[i], .012)], tone * k.uniform(.75, 1.1), False)
    p.face([at(r * .36 * math.cos(q), r * .03 + r * .36 * math.sin(q), .016) for q in (i / 9 * math.tau for i in range(9))], tone * .95, False)
    p.face([at(r * a, r * b, .021) for a, b in ((-.13, -.24), (.13, -.24), (.06, .02), (.14, .10), (.09, .25), (-.09, .25), (-.14, .10), (-.06, .02))], INK * .25, False)
    if r > .3:  # paint that ran
        for q in (-.35, .1, .42): long = r * k.uniform(.4, 1.0); p.face([at(q * r - .014, -r * .34, .012), at(q * r, -r * .34 - long, .012), at(q * r + .014, -r * .34, .012)], tone * .7, False)


MARKS = [('start', .30, -1, 1.9, .30), ('start', .62, 1, 2.35, .24), ('leg1', .15, 1, 2.2, .30), ('leg1', .5, -1, 2.6, .26), ('bend2', .35, -1, 1.45, .30), ('bend2', .72, -1, 2.0, .36), ('platform', .10, 1, 2.3, .34), ('platform', .55, 1, 2.0, .42), ('platform', .72, 1, 2.7, .26),
         ('bend3', .18, 1, 1.5, .34), ('bend3', .38, 1, 2.1, .46), ('bend3', .55, 1, 1.35, .28), ('bend3', .80, 1, 2.2, .40), ('carriage', .06, -1, 2.2, .40), ('carriage', .12, 1, 2.1, .38), ('carriage', .84, 1, 2.0, .46), ('carriage', .94, -1, 1.8, .36),
         ('bend4', .10, -1, 2.1, .44), ('bend4', .22, -1, 1.3, .28), ('bend4', .36, -1, 2.4, .36), ('bend4', .50, -1, 1.6, .50), ('bend4', .68, -1, 2.3, .34), ('bend4', .84, -1, 1.5, .42), ('leg4', .12, 1, 2.2, .46), ('leg4', .30, -1, 1.7, .40), ('leg4', .42, 1, 1.4, .30), ('leg4', .72, 1, 2.3, .50),
         ('last', .06, 1, 1.8, .46), ('last', .13, -1, 2.3, .50), ('last', .24, 1, 2.5, .34), ('last', .30, -1, 1.4, .36), ('last', .38, -1, 2.4, .46), ('last', .58, -1, 1.9, .54), ('last', .66, 1, 2.5, .44), ('last', .78, -1, 2.6, .34)]


def railway_walls():
    p = Rock('railway_walls', 135)
    for side in (-1, 1):
        w = Wall(side); high = 5.42
        def lim(x, y):
            t = min(1, max(0, (y - 2.5) / 1.6)); over = max(0, (y - 4.3) / 1.1); return .01 + .06 * t + .16 * over, .125 + .27 * t + .16 * over
        def tone(x, y): q = Vector(w.put(x, y, .1)); s = w.at(x); c, t, r = frame(s); return lit(night(x, y, 3.0 + side) * (1 - .20 * rot(s)), Vector((q.x, -q.z, q.y)), Vector((-r.x * side, -r.y * side, 0)))
        crag(p, w.x0, w.x1, 0, high, round(w.long * high / 1.56), lim, tone, 20 * side, 1.35, .010, .36, put_=w.put, ridge=.08)
        rows = [p.add([w.put(w.of(s), y, -behind(s, side)) for s in SUBS], [INK * .7] * len(SUBS), False) for y in (0, 5.59)]  # a dark skin behind, so that no crack is open
        for i in range(len(SUBS) - 1): loop = (rows[0] + i, rows[0] + i + 1, rows[1] + i + 1, rows[1] + i); p.tie(loop if side < 0 else loop[::-1])
        tree = BVHTree.FromPolygons(p.points, p.faces)
        def top(x, y):
            a, b = (p.at @ Vector(w.put(x, y, z)) for z in (.95, -.3)); hit = tree.ray_cast(a, (b - a).normalized())[3]; return .95 - (hit if hit else .8)
        for i, (part, f, sd, y, r) in enumerate(MARKS):
            if sd == side: a, b = SPAN[part]; eye_mark(p, w, top, a + (b - a) * f, y, r, blend(BONE, rgb('#a8432c'), .75 if i % 4 == 3 and i > 9 else .0) * .8, i)
    return p.done(.45, .30, .5)


def railway_roof():
    p = Rock('railway_roof', 136)
    def lim(x, y): e = min(1, abs(y) / half(min(TOTAL, max(0, x)))); k = max(0, (e - .45) / .55) ** 1.6; return .03 + .40 * k, .20 + .52 * k
    def put_(x, y, z): return flat(spot(x, y), 5.58 - z)
    rows = [p.add([flat(spot(s, side * (half(s) + behind(s, side))), 5.59) for s in SUBS], [INK * .12] * len(SUBS), False) for side in (-1, 1)]
    for i in range(len(SUBS) - 1): p.tie((rows[0] + i, rows[0] + i + 1, rows[1] + i + 1, rows[1] + i))
    def edge(x, y): return (x, max(-half(x), min(half(x), y)))
    crag(p, 0, TOTAL, -3.02, 3.02, round(TOTAL * 5.2 / 2.35), lim, lambda x, y: lit(night(x, y + 4, 8.0) * .72, spot(x, y, 5.2), Vector((0, 0, -1))), 16, 1.2, .014, .40, put_=lambda x, y, z: put_(*edge(x, y), z), ridge=.06)
    return p.done(.6, .30, .4)


def rock():
    """Walls and roof take a minute to break. ROCK=some.blend keeps them there and uses them again in the next run."""
    store = os.environ.get('ROCK'); names = ['railway_walls', 'railway_roof']
    if store and os.path.exists(store):
        with bpy.data.libraries.load(store) as (_, into): into.objects = list(names)
        for o in into.objects:
            bpy.context.scene.collection.objects.link(o); o.data.materials[0] = lib.MATS['walnut']
        return list(into.objects)
    got = [railway_walls(), railway_roof()]
    if store: bpy.data.libraries.write(store, set(got))
    return got


def rail_u(way_u):
    """The rails follow the way through, a little lazier than the runner."""
    return lambda s: sum(way_u(min(TOTAL, max(0, s + d))) for d in (-1.8, -.9, 0, .9, 1.8)) / 5 * .92 + .10 * math.sin(s * .9)


def railway_ground(way_u, holes):
    p = Mine('railway_ground', 137); r = random.Random(4)
    ss = [0.0]
    while ss[-1] < TOTAL - .5: ss.append(ss[-1] + .88)
    ss[-1] = TOTAL; us = (-1, -.80, -.58, -.32, 0, .32, .58, .80, 1); rails = rail_u(way_u); rows = []
    for s in ss:
        h = half(s); pts, tones = [], []
        for i, f in enumerate(us):
            q = spot(min(TOTAL, max(0, s + (r.uniform(-.2, .2) if 0 < s < TOTAL else 0))), h * f + (r.uniform(-.16, .16) if abs(f) < 1 else .50 * f)); y = 0 if abs(f) == 1 else .004 + .006 * r.random()
            bed = math.exp(-((h * f - rails(s)) / .8) ** 2); wet = max(0, fuzz(q.x * .5, q.y * .5, 5) - .1)
            t = blend(rgb('#2f3138'), rgb('#4b3f36'), .35 + .6 * bed + .5 * fuzz(q.x * 1.3, q.y * 1.3, 2)) * r.uniform(.82, 1.18) * (1 - .9 * wet) * (.55 + .45 * min(1, (1 - abs(f)) * 5 + .1))
            pts.append(flat(q, y)); tones.append(lit(t, Vector((q.x, q.y, 0)), Vector((0, 0, 1))))
        rows.append(p.add(pts, tones, False))
    for a, b in zip(rows, rows[1:]):
        for i in range(len(us) - 1): p.tie((a + i, a + i + 1, b + i + 1, b + i))
    def solid(s): return not any(a < s < b for a, b in holes)
    # sleepers, some askew, some gone, a few of them stair treads from upstairs
    s = 1.5; k = 0
    while s < TOTAL - 1.2:
        k += 1
        if solid(s) and r.random() > .10:
            c, t, rr = frame(s); u = rails(s); slope = (rails(s + .3) - rails(s - .3)) / .6; way = (t + rr * slope).normalized(); a = r.uniform(-.10, .10) + (r.uniform(-.5, .5) if r.random() < .12 else 0)
            way = Vector((way.x * math.cos(a) - way.y * math.sin(a), way.x * math.sin(a) + way.y * math.cos(a))); across = Vector((way.y, -way.x)); m = Vector((c.x + rr.x * u, c.y + rr.y * u)); w, d = r.uniform(.60, .74), r.uniform(.085, .115); tone = (WOOD * 1.3 if k % 9 == 4 else r.choice((OLD, OLD * .8, TIMBER * .75))) * r.uniform(.8, 1.1)
            tone = lit(tone, Vector((m.x, m.y, 0)), Vector((0, 0, 1)))
            ring = lambda g, y: [flat(m + across * (x * (w + g)) + way * (z * (d + g)), y) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            a_, b_ = p.add(ring(.022, .005), [tone * .45] * 4, False), p.add(ring(0, .017), [tone * f for f in (.95, 1.1, 1.2, .9)], False)
            for i in range(4): j = (i + 1) % 4; p.tie((a_ + i, a_ + j, b_ + j, b_ + i))
            p.tie((b_, b_ + 1, b_ + 2, b_ + 3))
        s += .82
    # rails, in stretches; the ends are torn up
    cuts = [1.1] + [v for h in holes for v in h] + [TOTAL - 1.0]
    for a, b in zip(cuts[::2], cuts[1::2]):
        n = max(2, round((b - a) / .84)); line = [a + (b - a) * k / n for k in range(n + 1)]
        for g in (-.375, .375):
            strips = [((-.050, .012), (-.021, .029), RUST * .95), ((-.021, .030), (.021, .030), STEEL * 2.5), ((.021, .029), (.050, .012), RUST * 1.05)]
            for (u0, y0), (u1, y1), tone in strips:
                pts, tones = [], []
                for s in line:
                    c, t, rr = frame(s); slope = (rails(min(TOTAL, s + .3)) - rails(max(0, s - .3))) / .6; f = 1 / math.sqrt(1 + slope * slope)
                    for u, y in ((u0, y0), (u1, y1)): q = spot(s, rails(s) + (g + u) / f); pts.append(flat(q, y)); tones.append(lit(tone * (1 + .25 * math.sin(s * 5.1 + g)), Vector((q.x, q.y, 0)), Vector((0, 0, 1))))
                first = p.add(pts, tones, False)
                for i in range(n): q = first + 2 * i; p.tie((q, q + 1, q + 3, q + 2))
    return p.done(.1, 1, dirt=.12)


# ---------------------------------------------------------------- the ends
def endwall():
    p = Mine('endwall', 140, True); w = sk.DOORS + .02
    for s in (-1, 1):
        a, b = sorted((s * 1.62, s * w)); crag(p, a, b, 0, 4.2, 6, lambda x, y: (.06, .118), lambda x, y: night(x, y, 1.0 + s), 14, 1.3, .01, .3, ridge=0)
        a, b = sorted((s * 1.2, s * 2.67)); quad(p, a, b, 0, 5.5, .055, OLD * .3); a, b = sorted((s * 1.2, s * 1.64)); quad(p, a, b, 0, 3.5, .10, OLD * .5)
        with p.moved((s * 1.2, 0, 0), (0, -90 * s, 0)): quad(p, *sorted((0, s * .12)) if s > 0 else (-.12, 0), 0, 3.5, 0, OLD * .4)
    quad(p, -1.64, 1.64, 3.5, 4.25, .10, OLD * .5); p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, .10), (-1.2, 3.5, .10)], OLD * .4)
    crag(p, -w, w, 4.2, 5.5, 8, lambda x, y: (.06, .12 + .30 * min(1, (y - 4.2) / .8)), lambda x, y: night(x, y, 5.0), 10, 1.0, .012, .35, ridge=.3)
    for s in (-1, 1):
        log(p, (s * 2.07, 0, .30), (s * 2.05, 4.42, .30), .165, TIMBER, 8, 4, .150, caps='')
        for y, t in ((.75, RUST), (3.55, STEEL * 1.2)):
            with p.stand(s * 2.06, y, .30): p.turn([(.158, -.035, .8), (.174, -.028, 1.1), (.174, .028, 1.4), (.158, .035, 1.4)], t, 8)
        wedge(p, s * 1.80, 4.36, .30, .30, .10, .2, 0 if s < 0 else 180, PALE)
        stone(p, (s * 2.42, .10, .30), (.22, .20, .20), night(s, 2, 3) * 1.2)
    log(p, (-2.62, 4.58, .30), (2.62, 4.56, .30), .18, TIMBER, 9, 5, .17, caps='')
    number_plate(p, 0, 4.56, .485, .62, .20); keyhole(p, 0, 4.56, .495, .55, GOLD)
    for x, h in ((-1.1, .30), (.2, .24), (1.2, .28)): p.block(.42, h, .3, x, 4.74 + h / 2, .24, OLD * 1.1, 'BT')
    return p.done(.40, .28, dirt=.4)


def signal():
    """The departure signal over the exit: three lamps that have been on 'go' since before there was a line."""
    p = Mine('signal', 141, True)
    p.sweep(notched(2.10, .66, 0, 5.02, .10), [(0, .48), (0, .60, .8), (-.03, .64, 1.4)], INK * 2.4, cap=.9); p.face([(x, y, .48) for x, y in notched(2.10, .66, 0, 5.02, .10)[::-1]], INK)
    for x in (-.68, 0, .68):
        with p.moved((x, 5.02, .64)):
            p.turn([(.27, 0, .8), (.27, .13, .9), (.235, .13, 1.4), (.225, .02, .5)], STEEL * 1.2, 12)
            p.mat = 'glow-guide'
            if x: p.turn([(.225, .02), (.13, .065), (0, .08)], PAGE, 12)
            else: p.face([(.10 * math.cos(q), .07 + .10 * math.sin(q), .05) for q in (math.radians(k) for k in range(-50, 231, 40))] + [(-.085, -.17, .05), (.085, -.17, .05)], PAGE, False)
            p.mat = 'walnut'
            if not x: p.face([(.225 * math.cos(a), .225 * math.sin(a), .03) for a in (k / 12 * math.tau for k in range(12))], INK * .4, False)
    for s in (-1, 1): p.pipe([(s * .95, 5.30, .55), (s * 1.0, 5.52, .5)], .022, STEEL, 4)
    return p.done(.3, .3)


# ---------------------------------------------------------------- timber
def prop():
    p = Mine('prop', 150, True); z = .19
    log(p, (0, 0, z), (.02, 5.02, z), .140, blend(OLD, TIMBER, .25) * .85, 7, 4, .125, caps='')
    p.block(.36, .10, .28, 0, .05, z - .01, OLD * .8, 'BD')
    for y, t in ((.86, RUST), (3.7, RUST * .8)):
        with p.stand(.006, y, z): p.turn([(.136, -.03, .8), (.150, -.024, 1.1), (.150, .024, 1.4), (.136, .03, 1.4)], t, 7)
    with p.moved((0, 4.70, z), (38, 0, 0)): p.block(.11, .74, .11, 0, .05, .16, OLD * 1.1, '')
    stone(p, (-.24, .06, .15), (.13, .11, .12), DEEP); return p.done(.3, .3)


def cap(name, wide):
    """The beam of a frame; the lamps Seek tears down hang from these."""
    p = Mine(name, 151, True); y = 5.12
    log(p, (-wide, y + .02, 0), (0, y - .02, 0), .150, blend(OLD, TIMBER, .3) * .80, 7, 3, .158, caps='', wob=.10); log(p, (0, y - .02, 0), (wide, y + .01, 0), .158, blend(OLD, TIMBER, .2) * .80, 7, 3, .148, caps='', wob=.10)
    for x, w, h, turn in ((-1.7, .5, .26, 4), (-.35, .42, .22, -5), (1.15, .55, .27, 3)):
        with p.moved((x, y + .13 + h / 2, 0), (0, 0, turn)): p.block(w, h, .30, 0, 0, 0, OLD * rng.uniform(.8, 1.2), 'DT')
    with p.moved((.02, y - .02, 0), SIDE): p.turn([(.158, -.05, .8), (.178, -.04, 1.2), (.178, .04, 1.2), (.158, .05, 1.0)], RUST, 7)
    p.pipe([(0, y - .16, 0), (0, y - .24, .0), (.05, y - .27, 0), (.09, y - .23, 0)], .016, STEEL * 1.3, 4)
    return p.done(.35, .3)


def lagging():
    """Boards nailed over a bad place."""
    p = Mine('lagging', 152, True)
    for y, x, long, wide, turn, tone in ((.42, -.05, 2.2, .24, 2, OLD), (.95, .05, 2.35, .22, -3, TIMBER * .9), (1.50, -.1, 2.1, .25, 1.5, OLD * 1.2), (2.12, .05, 1.9, .20, 7, WOOD * 1.4)):
        with p.moved((x, y, .13), (0, 0, turn)): slat(p, long, wide, .03, tone, nails=1, grain=1)
    for x, t in ((-.75, TIMBER), (.72, PALE * .85)):
        with p.moved((x, 1.30, .162), (0, 0, 90 + 3 * x)): slat(p, 2.5, .14, .03, t, nails=2, grain=1)
    return p.done(.25, .3)


def roots():
    p = Mine('roots', 153, True)
    for k in range(7):
        x = -1.0 + .34 * k + rng.uniform(-.1, .1); z = rng.uniform(.18, .42); end = 2.85 + 1.1 * abs(math.sin(k * 1.9)); d = rng.uniform(-.3, .3)
        root(p, [(x, 5.42, z * .6), (x + d * .2, 5.0, z + .12), (x + d * .7, 4.2, z), (x + d, end, z + .06)], (.055, .030, .042, .024, .060, .034, .028)[k], ROOT_ * rng.uniform(.55, .95), 5 if k % 4 == 0 else 4, .12, 1)
    return p.done(.3, .35)


def chains():
    p = Mine('chains', 154, True)
    chain(p, [(-.22, 4.98, 0), (-.20, 3.35, 0)], .16, RUST * .9, .017); hook(p, -.23, 3.20, 0, 2.0, STEEL * 1.2)
    chain(p, [(.20, 4.98, .05), (.42, 4.30, .04), (.75, 4.05, 0), (1.05, 4.35, -.03), (1.22, 4.98, -.04)], .16, STEEL * 1.2, .017)
    return p.done(.2, .4)


def pit_lamp():
    """A miner's lamp with a cold flame on a bracket; its light stands .46 from the wall, 2.7 up."""
    p = Mine('pit_lamp', 155, True)
    p.sweep(notched(.18, .46, 0, 2.95, .03), [(0, .06), (0, .15, .8), (-.012, .165, 1.4)], OLD, cap=1)
    p.pipe([(0, 3.05, .15), (0, 3.16, .30), (0, 3.15, .47), (0, 3.06, .50), (0, 3.02, .47)], lambda t: .024 * (1.1 - .4 * t), RUST * 1.1, 5); p.pipe([(0, 2.80, .15), (0, 3.08, .38)], .016, RUST, 4)
    lamp(p, 0, 3.06, .47, 1.55, 'glow-guide')
    return p.done(.2, .4, [((0, 2.70, .47), np.array([.7, 1.2, 1.9]), 1.5, .7)])


def scree():
    p = Mine('scree', 156, True)
    for k in range(10): a = rng.uniform(.06, .19) * (1.25 if k % 4 == 0 else 1); x = -1.05 + .23 * k; stone(p, (x, a * .5, .04 + a * .55), (a, a * .85, a * .75), night(x * 4, k, 2.0) * 1.15, 7)
    return p.done(.25, .35)


def crust():
    """Smaller rock that has pushed through between the big faces."""
    p = Mine('crust', 159, True)
    for x, y, a, b, c in ((-.50, .52, .40, .30, .11), (.10, .34, .38, .26, .13), (.58, .62, .30, .34, .10), (-.12, .92, .42, .28, .12), (.36, 1.22, .30, .24, .10), (-.62, 1.16, .26, .24, .09), (-.20, 1.52, .26, .20, .08), (-.86, .78, .17, .20, .08), (.88, .30, .20, .16, .09), (.12, 1.78, .15, .13, .07)): stone(p, (x * .82, y * .86 + .02, .045), (a * 1.18, b * 1.18, c * 1.35), night(x * 2.2, y * 2.2, 6) * (.80 + .4 * rng.random()), 11, y < .4)
    return p.done(.25, .35)


def glimmer():
    """Pale blue mushrooms on fallen rock: something to run towards."""
    p = Mine('glimmer', 157, True)
    for x, y, z, a, b in ((-.34, .11, .17, .34, .20), (.22, .08, .19, .36, .16), (.60, .05, .12, .18, .11)): stone(p, (x, y, z), (a, b, a * .55), night(x, 1, 4) * 1.2, 9)
    grow = ((-.46, .26, .20, .24, .11), (-.28, .28, .24, .15, .075), (-.60, .20, .17, .11, .055), (.12, .20, .26, .20, .095), (.32, .19, .24, .11, .06), (.02, .17, .30, .08, .045), (.60, .12, .15, .10, .055))
    for x, y, z, h, r in grow: mushroom(p, x, y, z, h, r, (rng.uniform(-.2, .2), .10), sides=6 if r > .07 else 5)
    return p.done(.3, .3, [((x, y + h, z + .05), COLD, .8, .2 + r * 4) for x, y, z, h, r in grow if r > .07])


def rail_twist():
    """Rails that something has peeled off the ground and bent up the wall."""
    p = Mine('rail_twist', 158, True)
    for x, k, t in ((-.35, 1.0, STEEL * 1.5), (.30, .82, RUST * 1.2)):
        pts = curve([(x - .9, .03, .30), (x - .2, .10, .28), (x + .30 * k, .75 * k, .20), (x + .38 * k, 1.7 * k, .26), (x + .05, 2.35 * k, .34), (x - .35 * k, 2.5 * k, .30)], 2)
        p.pipe(pts, .034, t, 4); p.pipe([q + Vector((0, -.012, .045)) for q in pts], .016, t * .7, 3)
    for x, y, turn in ((-.12, .55, 24), (.16, 1.35, -8)):
        with p.moved((x, y, .30), (0, 0, turn)): slat(p, .95, .17, .06, OLD * 1.1, nails=0, back=True, grain=1)
    return p.done(.25, .3)


# ---------------------------------------------------------------- obstacles: front (+z) toward the runner, at most 1.32 to either side
def cart_over():
    p = Mine('cart_over', 160, True)
    with p.moved((-.08, .68, -.50), (0, 0, 0)), p.moved(rot=(82, 0, 3)), Within(p, Matrix.Scale(1.40, 4)), p.moved((0, -.10, 0)): cart(p, 1.66, .94, inside=INK)
    for x, y, z, a in ((-.55, .14, .20, .24), (-.12, .20, .26, .30), (.36, .15, .22, .26), (.02, .10, .44, .18), (.72, .11, .36, .19), (-.78, .10, .42, .17), (.20, .42, .06, .24), (-.30, .46, .02, .22), (-1.08, .07, .30, .13), (1.10, .07, .12, .14), (.48, .06, .52, .11), (-.42, .05, .54, .10)): stone(p, (x, y, z), (a, a * .76, a * .72), None if a > .2 else night(x, y, 1) * 1.4, 8)
    for x, y, z in ((-.30, .36, .32), (.10, .46, .28), (.50, .34, .36), (.24, .26, .50)): p.stud(x, y, z, .04, GOLD * 1.3, .8)
    return p.done(.40, .28)


def timber_fall():
    """A frame that gave way: its cap still leans on the wall to the right, the rest is a woodpile."""
    p = Mine('timber_fall', 161, True)
    log(p, (-1.18, .16, .30), (1.18, 2.75, -.12), .155, TIMBER, 8, 3, .150, 'ab'); log(p, (-.95, .14, -.36), (1.25, 1.35, .02), .145, OLD * 1.2, 7, 2)
    log(p, (1.05, 0, .28), (.72, 1.95, .16), .13, TIMBER * .85, 7, 3, caps='b'); log(p, (-1.22, .13, -.05), (.60, .14, .46), .125, OLD, 7, 3); log(p, (.15, .0, -.30), (-.28, 1.42, -.05), .115, PALE * .8, 7, 3, caps='b')
    for x, y, z, a in ((.95, .20, -.18, .34), (.52, .16, -.02, .30), (.88, .56, -.10, .26), (.10, .12, .10, .22), (1.12, .13, .44, .18), (-.42, .10, -.10, .20), (.42, .46, -.22, .24), (-.85, .07, .30, .13), (.98, .92, -.22, .22)): stone(p, (x, y, z), (a, a * .8, a * .8), night(x * 2, y * 2, 3) * 1.25, 9)
    for loc, turn, long, t in (((-.30, .62, .33), (6, 14, 38), 1.5, OLD * 1.2), ((.30, .86, .40), (-8, -6, -30), 1.3, PALE * .8), ((-.62, .34, .36), (0, 0, -12), 1.0, WOOD * 1.4)):
        with p.moved(loc, turn): slat(p, long, .20, .032, t, nails=2, back=True)
    chain(p, [(.70, 2.10, .14), (.66, 1.55, .24), (.60, 1.15, .30)], .12, RUST, .016)
    return p.done(.40, .28)


def bed_heap():
    """A room's worth of furniture tipped down the shaft: bedstead, mattress, chairs, somebody's drawers."""
    p = Mine('bed_heap', 162, True); BR = GOLD * .75
    with p.moved((-.05, .02, .16), (-13, 0, 2)):  # the headboard faces the runner
        for x in (-1.12, 1.12):
            p.pipe([(x, 0, 0), (x, 1.36, 0)], .038, BR, 6)
            with p.stand(x, 1.36, 0): p.turn([(.03, 0), (.066, .05, 1.3), (.050, .10, 1.2), (0, .125, 1.5)], BR, 7)
        p.pipe(curve([(-1.12, 1.20, 0), (-.6, 1.42, 0), (0, 1.56, 0), (.6, 1.42, 0), (1.12, 1.20, 0)], 2), .030, BR, 5); p.pipe([(-1.12, .52, 0), (1.12, .52, 0)], .026, BR, 5)
        for k in range(7): x = -.81 + .27 * k; p.pipe([(x, .52, 0), (x + (.10 if k == 4 else 0), .95, .05 if k == 4 else 0), (x, 1.52 - .30 * abs(x) ** 1.6, 0)], .013, BR * .8, 4)
        with p.moved((0, 1.02, .02)): keyhole(p, 0, 0, 0, 1.1, BR * 1.2)
    n, rows = 8, []  # the mattress, slumped over it
    for y, z, f in ((.06, .56, .0), (.22, .62, .02), (.62, .44, .05), (1.00, .24, .06), (1.24, .04, .05), (1.26, -.16, .02), (.95, -.34, .0), (.10, -.52, 0)): rows.append([(-.98 + 1.36 * i / n + .10 * y, y + f * math.sin(i * 1.3), z + .02 * math.cos(i * 2.1)) for i in range(n + 1)])
    p.grid(rows, lambda j, i: (MATTRESS if i % 2 else rgb('#6a7f96')) * (.75 + .08 * j))
    for e, turn_ in ((0, 1), (n, 0)): edge = [r[e] for r in rows]; p.face(edge if turn_ else edge[::-1], MATTRESS * .55)
    # a chest of drawers on its side, one drawer hanging out like a tongue
    with p.moved((.86, .44, -.12), (0, -14, 90)):
        p.sweep(rect(.84, .82), [(0, -.30, .7), (0, .24, 1), (.02, .26, 1.4), (.02, .29, 1.3), (-.03, .30, 1.2)], WOOD * 1.5, cap=.55); p.face([(x, y, -.30) for x, y in rect(.84, .82)[::-1]], WOOD)
        for k in range(3): p.sweep(rect(.72, .22, 0, -.26 + .26 * k), [(0, .30), (-.004, .33 + .20 * (k == 1), 1.3), (-.03, .335 + .20 * (k == 1), 1.5)], WOOD * 1.6, cap=1.1); p.stud(0, -.26 + .26 * k, .335 + .20 * (k == 1), .03, GOLD * 1.2, 1)
    for loc, turn in (((-.20, 1.36, -.24), (156, 20, 14)), ((.90, .86, .22), (96, 34, 20))):  # chairs
        q = lib.chair(); m = Matrix.Rotation(-PI / 2, 4, 'X')
        with p.moved(loc, turn): sk.graft(p, q, m)
        bpy.data.objects.remove(q)
    p.mats = ['walnut'] * len(p.mats)
    for x, z, a in ((-1.10, .48, .11), (1.14, .50, .10), (.30, .56, .09), (-.6, -.5, .16)): stone(p, (x, a * .5, z), (a, a * .8, a * .8), night(x, 1, 2) * 1.3, 7)
    return p.done(.35, .28)


def rubble_fall():
    """Here the roof came down on the line. The rails stick out like bent forks."""
    p = Mine('rubble_fall', 163, True)
    for x, y, z, a in ((.82, .30, -.10, .50), (.22, .26, .06, .46), (-.42, .20, -.04, .40), (-.92, .13, .06, .30), (.60, .80, -.16, .42), (-.02, .70, -.14, .38), (1.02, 1.16, -.26, .30), (.42, 1.24, -.22, .32), (.78, 1.62, -.30, .24), (-.52, .54, -.22, .28), (.70, .16, .42, .22), (-.12, .13, .46, .20), (-.70, .09, .40, .17), (1.12, .56, .26, .22), (-1.16, .07, -.16, .15), (.30, .10, .56, .13), (-1.12, .06, .36, .10)): stone(p, (x, y, z), (a, a * .78, a * .78), night(x * 2, y * 2.5, 7) * (1.1 + .35 * rng.random()), 10)
    for pts, t in (([(-1.25, .05, .30), (-.80, .22, .34), (-.42, .80, .30), (-.40, 1.50, .24), (-.72, 1.92, .16)], STEEL * 1.6), ([(-.75, .04, .52), (-.25, .22, .46), (.10, .90, .38), (.02, 1.52, .36), (-.22, 1.72, .34)], RUST * 1.2)):
        q = curve(pts, 2); p.pipe(q, .036, t, 4); p.pipe([v + Vector((.0, -.03, .045)) for v in q], .017, t * .7, 3)
    with p.moved((.52, .98, .36), (-24, 10, 52)): slat(p, 1.6, .20, .04, OLD * 1.2, nails=2, back=True)
    with p.moved((-.06, .46, .46), (-14, 0, -22)): slat(p, 1.2, .18, .04, PALE * .8, nails=2, back=True)
    mushroom(p, .98, .52, .36, .14, .07, (0, .2), None, 6); mushroom(p, 1.10, .50, .42, .09, .045, (.1, .2), None, 5)
    return p.done(.40, .28)


# ---------------------------------------------------------------- the carriage
CARRIAGE = (6.2, 1.35)  # length, half of the free width inside
def carriage():
    """A small saloon of the hotel's own line. It never left; the ground has come up to its floor. Velvet benches along both
    sides leave 2.7 m of floor, the doors at both ends are folded back, the luggage racks are empty."""
    p = Mine('carriage', 170, True); Z, X, x_in = 3.1, 1.95, 1.85; G = GOLD * .8; VELVET = WINE * .95
    wins = [(-2.62, -1.42), (-1.22, -.10), (.10, 1.22), (1.42, 2.62)]; sill, head, eave = 1.12, 2.10, 2.74
    for s in (-1, 1):
        x = s * (X + x_in) / 2; w = X - x_in
        skip = 'L' if s > 0 else 'R'; p.block(w, sill, 2 * Z, x, sill / 2, 0, LIVERY, 'DFB' + skip); p.block(w, eave - head, 2 * Z, x, (eave + head) / 2, 0, LIVERY * .9, 'TFB' + skip)
        with p.moved(rot=(0, -90 * s, 0)):
            quad(p, -Z, Z, 0, sill, -x_in, [rgb('#6a2c18') * v for v in (.8, .8, 1.3, 1.3)]); quad(p, -Z, Z, head, eave, -x_in, rgb('#6a2c18') * 1.2)
        edges = [-Z] + [v for q in wins for v in q] + [Z]
        for a, b in zip(edges[::2], edges[1::2]): p.block(w, head - sill, b - a, x, (sill + head) / 2, (a + b) / 2, WOOD * 1.15, 'TD')
        for turn, face, tone in ((90 * s, X, LIVERY * 1.5), (-90 * s, -x_in, WOOD * 1.35)):  # outside green and gold, inside varnished
            with p.moved((0, 0, 0), (0, turn, 0)):
                z = abs(face) if face > 0 else -x_in
                k = 1 if turn > 0 else -1
                for a, b in wins if face < 0 else wins[:1] + wins[-1:]:
                    c, l = (a + b) / 2 * -k, b - a
                    p.sweep(rect(l + .02, head - sill + .02, c, (sill + head) / 2), [(.05, z), (.05, z + .03, 1.2), (.0, z + .04, 1.5), (-.012, z - .04, .7)], G if face > 0 else WOOD * 1.7)
                    pass
                if face < 0:
                    quad(p, -Z, Z, 2.42, 2.46, z + .012, G, False)
                    for a, b in wins:  # half-drawn velvet curtains
                        c0, c1 = a * -k, b * -k; lo, hi = min(c0, c1), max(c0, c1)
                        for e, d in ((lo, 1), (hi, -1)):
                            n = 4; rows = [[(e + d * f * i / n, y, z + .07 + .03 * (i % 2)) for i in range(n + 1)][::d] for y, f in ((sill - .10, .20), (1.50, .15), (2.20, .42))]; p.grid(rows, lambda j, i: VELVET * (1.1 if i % 2 else .45), False)
        # benches
        for a, b in ((-2.92, -1.08), (-.92, .92), (1.08, 2.92)):
            m, l = (a + b) / 2, b - a
            p.block(.46, .30, l, s * 1.61, .15, m, WOOD * 1.3, 'DB')
            with p.stand(s * 1.60, 0, m): p.sweep(rect(.50, l), [(-.01, .28, .6), (0, .34, .9), (0, .42, 1.1), (-.05, .475, 1.35)], VELVET, cap=1.25)
            back = [[(s * (1.84 - .10 * math.sin(PI * j / 3) - .02), .47 + .17 * j, a + l * i / 6) for i in range(7)][::s] for j in range(4)]; p.grid(back, lambda j, i: VELVET * (.55 + .28 * j) * (1.12 if i % 2 else .85), flip=False)
            for i in range(1, 6): p.stud(s * 1.70, .69, a + l * i / 6, .022, G * 1.1, .6)
            for z in (a, b): p.block(.50, .30, .06, s * 1.60, .56, z, WOOD * 1.6, 'D')
        # empty racks
        for x_, y in ((1.52, 2.30), (1.62, 2.27), (1.72, 2.27)): p.pipe([(s * x_, y, -Z + .15), (s * x_, y, Z - .15)], .012, G * 1.2, 3)
        for a in (-2.7, -1.32, 0, 1.32, 2.7): p.pipe([(s * 1.85, 2.12, a), (s * 1.70, 2.22, a), (s * 1.52, 2.26, a), (s * 1.50, 2.37, a)], .016, G, 4)
    # roof: a shallow barrel, papered inside
    n = 8; out_ = [(X * 1.03 * math.sin(a), 2.72 + .60 * math.cos(a)) for a in (-PI / 2 + PI * k / n for k in range(n + 1))]; in_ = [(x_in * math.sin(a), 2.72 + .42 * math.cos(a)) for a in (-PI / 2 + PI * k / n for k in range(n + 1))]
    for k in range(n):
        (a, b), (c, d) = out_[k], out_[k + 1]; p.face([(a, b, Z + .12), (c, d, Z + .12), (c, d, -Z - .12), (a, b, -Z - .12)], INK * (1.6 + .3 * (k % 2)))
        (a, b), (c, d) = in_[k], in_[k + 1]
        for z0, z1 in ((-Z, -1.6), (-1.6, 0), (0, 1.6), (1.6, Z)): t = CREAM * (.38 + .08 * (k % 2)); p.face([(c, d, z1), (a, b, z1), (a, b, z0), (c, d, z0)], t)
    for z in (-1.6, 0, 1.6): p.pipe([(a, b - .012, z) for a, b in in_], .020, WOOD * 1.6, 4)
    p.pipe([(0, 3.12, -Z), (0, 3.12, Z)], .018, G, 4)
    # both ends: panels beside the opening, a painted board over it, two lamps like eyes, doors folded back
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            for s in (-1, 1):
                p.block(X - 1.32, 2.86, .10, s * (X + 1.32) / 2, 1.43, Z - .05, LIVERY * 1.2, 'DT')
                with p.moved((s * 1.62, 1.40, Z + .012), (0, 0, 0)):
                    p.sweep(rect(.50, 2.60), [(0, 0, .8), (0, .055, 1.0), (-.008, .062, 1.4)], WOOD * 1.7, cap=1)
                    p.sweep(rect(.34, .96, 0, .62), [(0, .062), (-.01, .078, 1.6), (-.03, .066, .7)], G, cap=False); p.face([(x, y, .066) for x, y in rect(.30, .92, 0, .62)], [NAVY * .35, NAVY * .35, NAVY * 1.6, NAVY * .8], False)
                    p.sweep(rect(.34, .84, 0, -.62), [(0, .062), (-.02, .078, 1.5), (-.05, .064, .7)], WOOD * 1.7, cap=1.2); p.block(.04, .22, .04, -s * .17, 0, .10, G * 1.5)
                p.pipe([(s * 1.345, .5, Z + .07), (s * 1.345, 1.9, Z + .07)], .016, G * 1.3, 4)
            top = [(a, b, Z + .002) for a, b in out_]; low = [(1.95, 2.86, Z + .002), (-1.95, 2.86, Z + .002)]
            p.face([q for q in top if q[1] > 2.87][::-1] + low[::-1], LIVERY * 1.25); q = [(a, b, Z - .10) for a, b in in_ if b > 2.87]; p.face([(-1.6, 2.86, Z - .10)] + q + [(1.6, 2.86, Z - .10)], WOOD * 1.2); p.face([(-1.32, 2.86, Z), (1.32, 2.86, Z), (1.32, 2.86, Z - .1), (-1.32, 2.86, Z - .1)][::-1], WOOD)
            p.sweep(out_ + [(1.95, 2.72), (-1.95, 2.72)][:0], [(.0, Z + .12, .8), (-.05, Z + .12, 1.2)], G, False)
            for s in (-1, 1): p.sweep([(s * 1.95, 0), (s * 1.95, 2.86)][::s], [(0, Z), (.012, Z + .02, 1.3), (-.05, Z + .02, 1.2)], G, False)
            keyhole(p, 0, 3.06, Z + .004, .72, G * 1.3)
            for s in (-1, 1):
                with p.moved((s * .72, 3.03, Z)):
                    p.turn([(.125, 0, .8), (.125, .10, 1.0), (.105, .115, 1.5), (.10, .06, .6)], G, 10); p.mat = 'glow-guide'; p.turn([(.10, .07), (.06, .10), (0, .11)], PAGE, 8); p.mat = 'walnut'
            for s in (-1, 1):  # rubble pressed in between carriage and rock
                for x, y, z, a in ((2.20, .20, 2.95, .26), (2.18, .58, 2.80, .24), (2.24, .94, 2.62, .22), (2.12, .10, 3.18, .15), (2.22, 1.26, 2.50, .20), (2.2, .5, 1.5, .28)): stone(p, (s * x, y, z), (a, a * .9, a), night(x * s, y * 3, 2 + turn) * 1.25, 7)
    # floor and its runner, level with the ground
    quad_ = lambda x0, x1, y, t: p.face([(x0, y, Z), (x1, y, Z), (x1, y, -Z), (x0, y, -Z)], t)
    for k in range(6): a = -1.85 + k * 3.7 / 6; quad_(a, a + 3.7 / 6, .012, WOOD * (1.05 if k % 2 else .8))
    for a, b, t in ((-.86, -.78, G * .5), (-.78, -.62, NAVY * .6), (-.62, .62, WINE * .75), (.62, .78, NAVY * .6), (.78, .86, G * .5)): quad_(a, b, .018, t)
    for k in range(6):
        z = -2.6 + k * 1.04
        for r, t, y in ((.40, G * .45, .021), (.30, NAVY * .7, .024), (.13, WINE * 1.1, .027)): p.face([(0, y, z + r), (r * .75, y, z), (0, y, z - r), (-r * .75, y, z)], t, False)
    for z in (-1.55, 1.55):
        with p.stand(0, 2.90, z): p.turn([(.02, .24), (.09, .21, 1.4), (.12, .13, 1.0)], G, 8); p.mat = 'glow-guide'; p.turn([(0, .0), (.075, .03), (.115, .10), (.11, .14)], PAGE, 8); p.mat = 'walnut'
    return p.done(.45, .30, [((0, 2.75, z), np.array([.7, 1.1, 1.6]), .5, 2.6) for z in (-1.55, 1.55)], dirt=.55)


# ---------------------------------------------------------------- the platform
def case(p, x, y, z, w, h, d, tone, strap=DARK * 1.2, tilt=0):
    """A suitcase standing on its long side, handle up."""
    with p.moved((x, y, z), (0, tilt, 0)):
        c = .035; line = [(-w / 2 + c, 0), (w / 2 - c, 0), (w / 2, c), (w / 2, h - c), (w / 2 - c, h), (-w / 2 + c, h), (-w / 2, h - c), (-w / 2, c)]
        p.sweep(line, [(0, -d / 2, .6), (0, d / 2 - .02, 1.0), (-.012, d / 2, 1.4)], tone, cap=1.1)
        for s in (-.27, .27): p.block(.045, h + .012, d + .014, s * w, h / 2, 0, strap, 'BD')
        for a in (-w / 2 + .035, w / 2 - .035):
            for b in (.035, h - .035): p.block(.07, .07, .008, a, b, d / 2, EDGE * 1.2, 'BTD')
        p.pipe([(-.09, h, 0), (-.075, h + .055, 0), (.075, h + .055, 0), (.09, h, 0)], .012, strap * 1.4, 4)
        for s in (-1, 1): p.stud(s * .27 * w, h * .80, d / 2 + .008, .018, GOLD * 1.4, .8)


def platform():
    """The station that was never opened. Everything that was ever left behind stands here in line at the ticket window, all
    facing the same way, a hand's breadth apart. One place in the line is still free."""
    p = Mine('platform', 171, True); w, h, d = 5.4, .40, .80
    p.block(w, h - .06, d - .10, 0, (h - .06) / 2, (d - .10) / 2, UMBER * .7, 'BDT')
    for k in range(9): a = -w / 2 + k * w / 9; p.block(w / 9 - .012, .06, d, a + w / 18, h - .03, d / 2, (OLD, TIMBER * .8, OLD * .85, OLD * 1.15)[k % 4], 'B')
    p.face([(-w / 2, h + .003, d - .14), (-w / 2, h + .003, d - .06), (w / 2, h + .003, d - .06), (w / 2, h + .003, d - .14)][::1], BONE * .8, False)
    for k in range(5): log(p, (-2.5 + 1.25 * k, 0, d - .10), (-2.5 + 1.25 * k, h - .06, d - .10), .075, TIMBER * .8, 6, 1, caps='')
    p.sweep(rect(1.0, 1.05, 2.12, 1.72), [(.10, .12, .7), (.10, .20, 1.0), (.04, .24, 1.4), (0, .20, .8), (-.01, .15, .6)], WOOD * 1.5, cap=.35)  # the ticket window, shut
    for k in range(4): p.block(.94, .215, .02, 2.12, 1.33 + .235 * k, .168 + .012 * (k % 2), LIVERY * (1.5 - .15 * (k % 2)), 'BLR')
    p.block(1.30, .06, .24, 2.12, 1.12, .24, WOOD * 1.7, 'B'); keyhole(p, 2.12, 1.70, .19, 1.1, GOLD); number_plate(p, 2.12, 2.42, .16, .62, .17, 2)
    tones = [rgb(c) for c in ('#7a4a2a', '#2f4a42', '#8a6a3c', '#5a1f22', '#3a3f55', '#6e5236', '#94835c', '#4a2c1e')]; x = 1.72
    for k, (cw, ch, cd) in enumerate(((.62, .44, .22), (.70, .50, .24), (.52, .36, .19), (.66, .46, .22), (.56, 0, 0), (.60, .42, .20), (.72, .52, .25), (.34, .24, .14))):
        if not ch: x -= cw + .055; continue
        x -= cw / 2 + .055; case(p, x, h, .46, cw, ch, cd, tones[k] * 1.25); x -= cw / 2
    return p.done(.30, .30, dirt=.4)


# ---------------------------------------------------------------- what looks back
def eyes(name, seed, spots, runs):
    """Eyes that have opened in the rock, black running out from under them."""
    p = Mine(name, seed); p.at = Matrix(); r = random.Random(seed)  # seek_hall's eyes are made in Blender axes
    for x, z, q, lid, tilt in spots:
        p.mat = 'ooze'; n = 9; ring = [(x + q * (1.5 + .5 * r.random()) * math.cos(a), -.13, z + q * (1.3 + .5 * r.random()) * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
        a, m = p.add(ring, [sk.TAR * .8] * n, False), p.add([(x, -.20, z)], [sk.TAR * 2 + rgb('#4a5a86') * .15], False)
        for k in range(n): p.tie((a + k, a + (k + 1) % n, m))
        for _ in range(runs if q > .12 else 1):
            u, long, w = x + r.uniform(-.8, .8) * q, r.uniform(.5, 1.5) * (.5 + 2 * q), r.uniform(.025, .05)
            p.pipe([(u, -.15, z - q * .6), (u + .02, -.165, z - q - long * .5), (u, -.15, z - q - long * .93), (u, -.15, z - q - long)], lambda t, w=w: w * (1 - .5 * t) * (1.5 if .5 < t < .99 else 1 if t < .9 else .2), sk.TAR * 1.3, 4)
        sk.eye(p, Vector((x, -.17, z)), Vector((0, -1, .02)), q, 'glow-eye', (r.uniform(-.2, .2), .12), lid, tilt)
    p.keen = [0] * len(p.points)
    return p.done(.2, .5, dirt=0)


# ---------------------------------------------------------------- the plan
SIZE = {'cart_over': (1.32, .66, .66), 'timber_fall': (1.32, .66, .66), 'bed_heap': (1.32, .66, .66), 'rubble_fall': (1.32, .66, .66), 'clock_fallen': (1.32, .66, .66)}
HANDS = [('leg1', 0, -1), ('bend2', 1, -1), ('platform', 0, 1), ('platform', 2, 1), ('bend3', 1, 1), ('carriage', 0, -1), ('bend4', 1, -1), ('bend4', 3, -1), ('leg4', 0, 1), ('last', 0, -1)]


def plan():
    placed, solid, blocks = [], [], []
    def put(piece, x, d, turn_=0.0, y=0.0): placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn_), 5)})
    def box(x0, x1, d0, d1):
        x0, x1, d0, d1 = max(-13, x0), min(13, x1), max(0, d0), min(L, d1)
        if x1 - x0 > .004 and d1 - d0 > .004: solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})

    def slab(s0, s1, u0, u1, fine=.34):  # as in seek_hall: a slanted block becomes a row of straight boxes
        c = [spot(s, u) for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))]; xs, ds = [q.x for q in c], [q.y for q in c]; before = len(solid); _, t, _r = frame((s0 + s1) / 2)
        if min(abs(t.x), abs(t.y)) < .02: box(min(xs), max(xs), min(ds), max(ds)); return solid[before:]
        across = max(xs) - min(xs) >= max(ds) - min(ds); lo, hi = (min(xs), max(xs)) if across else (min(ds), max(ds)); n = math.ceil((hi - lo) / fine)
        for k in range(n):
            m = lo + (hi - lo) * (k + .5) / n; cuts = []
            for a, b in zip(c, c[1:] + c[:1]):
                p0, p1 = (a.x, b.x) if across else (a.y, b.y); q0, q1 = (a.y, b.y) if across else (a.x, b.x)
                if min(p0, p1) <= m <= max(p0, p1) and p0 != p1: cuts.append(q0 + (q1 - q0) * (m - p0) / (p1 - p0))
            e = (lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n)
            if len(cuts) > 1: box(*(e + (min(cuts), max(cuts)) if across else (min(cuts), max(cuts)) + e))
        return solid[before:]

    face_on = lambda s: math.degrees(math.atan2(-frame(s)[1].x, frame(s)[1].y))
    a0, b0 = SPAN['platform']; c0 = SPAN['carriage'][0] + 5.05; c1 = c0 + CARRIAGE[0]
    OB = [('cart_over', 5.80, -1, .04), ('timber_fall', SPAN['leg1'][0] + 5.72, 1, .04), ('bed_heap', a0 + 5.72, -1, .28), ('rubble_fall', b0 - 1.35, 1, .04), ('clock_fallen', SPAN['leg4'][0] + 5.72, -1, .04), ('timber_fall', SPAN['last'][0] + 5.72, 1, .04)]
    # lamps: round the outside of every bend, beside every gap, on the way to the carriage and at the exit
    guide = [(b['s0'] + .5 * (b['s1'] - b['s0']), outer(b)) for b in BAYS if b['turn'] and (b['n'] < 4 or b['k'] in (0, 2, 4))] + [(s + .8, -side) for _, s, side, _ in OB]
    guide += [(c0 - 1.6, 1), (c1 + 1.3, -1), (2.6, 1)]
    for s, side in guide:
        x, d, a = on_wall(s, side); n = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); sk.LAMPS.append(Vector((x, d, 2.7)) + n * .5); put('pit_lamp', x, d, a)
    for x in (-2.0, 2.0): sk.LAMPS.append(Vector((x * .4, L - .8, 4.9)))
    m = spot((c0 + c1) / 2); sk.LAMPS.append(Vector((m.x, m.y, 2.9)))

    for name in ('railway_ground', 'railway_walls', 'railway_roof'): put(name, 0, 0)
    put('endwall', 0, 0, 180); put('endwall', 0, L, 0); put('signal', 0, L, 0)

    # frames
    free = lambda s, side, wide: all(abs(s - g) > wide for g, sd in guide if sd == side)
    for i, s in enumerate(STATIONS):
        if i in (0, len(STATIONS) - 1) or c0 - .5 < s < c1 + .5: continue
        inside = BAYS[i]['turn'] and BAYS[i]['part'] == BAYS[i - 1]['part']; c, t, rr = frame(s); put('cap_wide' if half(s) > 2.7 else 'cap', c.x, c.y, face_on(s) + (180 if i % 2 else 0))
        for side in (-1, 1):
            if inside and side != outer(BAYS[i]): continue
            if any(o == side and k0 - SIZE[nm][1] - .1 < s < k0 + SIZE[nm][2] + .1 for nm, k0, o, _ in OB): continue
            q = spot(s, side * half(s)); put('prop', q.x, q.y, math.degrees(math.atan2(-rr.x * side, rr.y * side)))

    # the obstacles, the carriage and the platform
    for name, s, side, off in OB:
        hw, front, back = SIZE[name]; h = half(s); u = side * (h - off - hw); q = spot(s, u); put(name, q.x, q.y, face_on(s)); inner = u - side * hw
        boxes = slab(s - front, s + back, *sorted((inner, side * (h + .1)))); blocks.append({'piece': name, 's': s, 's0': s - front, 's1': s + back, 'side': side, 'edge': inner, 'gap': (inner - side * h) / 2, 'boxes': boxes})
    q = spot((c0 + c1) / 2); put('carriage', q.x, q.y, face_on((c0 + c1) / 2)); boxes = []
    for side in (-1, 1): boxes += slab(c0 - .08, c1 + .08, *sorted((side * CARRIAGE[1], side * (sk.NARROW + .1))), .17)
    blocks.append({'piece': 'carriage', 's': (c0 + c1) / 2, 's0': c0, 's1': c1, 'side': 0, 'edge': CARRIAGE[1], 'gap': 0.0, 'boxes': boxes}); blocks.sort(key=lambda o: o['s'])
    s = a0 + 9.10; x, d, a = on_wall(s, -1); put('platform', x, d, a); slab(s - 2.7, s + 2.7, -half(s) - .1, -half(s) + .80)
    blocks[3]['gap'] = (blocks[3]['edge'] - half(s) + .80) / 2  # midway between the rubble and the edge of the platform

    # things on the rock; everything here stays within .4 m of the wall
    def hang(piece, part, f, side, y=0.0): a, b = SPAN[part]; put(piece, *on_wall(a + (b - a) * f, side), y)
    for part, f, side in (('start', .16, -1), ('leg1', .30, 1), ('platform', .20, 1), ('carriage', .14, 1), ('leg4', .22, -1), ('last', .24, 1), ('last', .74, -1), ('start', .80, 1)): hang('lagging', part, f, side)
    for part, f, side in (('start', .92, -1), ('leg1', .08, -1), ('bend2', .20, -1), ('platform', .42, 1), ('bend3', .30, 1), ('bend3', .75, 1), ('carriage', .30, -1), ('bend4', .60, -1), ('leg4', .05, 1), ('last', .36, -1), ('last', .84, 1), ('leg1', .60, -1)): hang('roots', part, f, side)
    for part, f, a in (('leg1', .45, 40), ('bend3', .5, 10), ('last', .30, 80), ('platform', .62, 120)): s = SPAN[part][0] + (SPAN[part][1] - SPAN[part][0]) * f; q = spot(s, .5); put('roots', q.x, q.y, a, .10)
    for part, f, side in (('start', .52, 1), ('bend1', .5, -1), ('bend2', .50, -1), ('platform', .30, 1), ('bend3', .10, 1), ('bend3', .60, 1), ('carriage', .95, 1), ('bend4', .28, -1), ('bend4', .92, -1), ('leg4', .30, 1), ('last', .10, -1), ('last', .93, 1)): hang('glimmer', part, f, side)
    for part, f, side in (('bend1', .7, 1), ('leg1', .52, -1), ('platform', .97, -1), ('bend4', .45, -1), ('last', .62, -1)): hang('rail_twist', part, f, side)
    for i, b in enumerate(BAYS):
        for side in (-1, 1):
            if (i + (side > 0)) % 2 or b['turn'] and side != outer(b) or c0 - 1 < middle(b) < c1 + 1 or b['part'] == 'platform' and side < 0 and b['k'] in (2, 3) or middle(b) > TOTAL - 3: continue
            put('scree', *on_wall(b['s0'] + .62 * (b['s1'] - b['s0']), side))
    r = random.Random(8)
    for i, b in enumerate(BAYS):  # at every height, never where something else hangs
        for side in (-1, 1):
            if b['turn'] and side != outer(b) or c0 - 1.5 < middle(b) < c1 + 1.5 or not 2 < middle(b) < TOTAL - 2: continue
            for y in (0,) if (i + (side > 0)) % 2 else (1.3,): put('crust', *on_wall(b['s0'] + r.uniform(.25, .75) * (b['s1'] - b['s0']), side), y + r.uniform(-.1, .5) * (y > 0))
    for s, u, a in ((6.8, .6, 250), (18.2, .9, 310), (25.4, -1.6, 70), (36.2, -.4, 15), (43.6, -1.6, 260), (64.0, 1.7, 170), (71.0, .5, 80), (83.6, -.6, 200), (3.6, -1.4, 20), (9.4, 1.0, 100), (14.0, -1.2, 60), (21.5, .8, 10), (27.0, -1.4, 200), (33.0, 1.6, 40), (40.0, -.8, 150), (47.0, 1.3, 90), (50.0, -1.3, 0), (61.5, 1.0, 220), (68.0, -1.2, 300), (74.0, .9, 30), (80.0, -1.5, 110), (87.0, 1.5, 250)): q = spot(min(s, TOTAL - 5.5), u); put('debris', q.x, q.y, a)
    for part, i_ in (('leg1', 1), ('platform', 2), ('leg4', 1), ('last', 2)): s = bay(part, i_)['s0']; c, t, rr = frame(s); put('chains', c.x, c.y, face_on(s))
    for part, f, side in (('bend3', .45, 1), ('carriage', .20, -1), ('bend4', .29, -1), ('leg4', .38, 1), ('last', .20, -1), ('last', .70, 1)): hang('eyes_few', part, f, side)
    for part, f, side in (('bend4', .74, -1), ('leg4', .60, 1), ('bend5', .5, 1), ('last', .46, -1), ('last', .87, -1)): hang('eyes_many', part, f, side)

    # walls, as in seek_hall: straight ones as one box, slanted ones as a fine staircase behind the wall line
    for side in (-1, 1):
        pts = [spot(s, side * half(s)) for s in SUBS]
        for a, v, b in zip(pts, pts[1:], pts[2:]):
            w0, w1 = (v - a).normalized(), (b - v).normalized()
            if (abs(w0.x) >= abs(w0.y)) != (abs(w1.x) >= abs(w1.y)): n = Vector((w0.y + w1.y, -w0.x - w1.x)) * side; box(*sorted((v.x, v.x + math.copysign(.5, n.x))), *sorted((v.y, v.y + math.copysign(.5, n.y))))
        i = 0
        while i < len(pts) - 1:
            j = i + 1; way = (pts[j] - pts[i]).normalized()
            while j < len(pts) - 1 and (pts[j + 1] - pts[j]).normalized().dot(way) > .99999: j += 1
            a, b = pts[i], pts[j]; n = Vector((way.y, -way.x)) * side
            if min(abs(way.x), abs(way.y)) < .01:
                if abs(n.x) > .5: box(min(a.x, b.x) + (0 if n.x > 0 else -.5), max(a.x, b.x) + (.5 if n.x > 0 else 0), min(a.y, b.y), max(a.y, b.y))
                else: box(min(a.x, b.x), max(a.x, b.x), min(a.y, b.y) + (0 if n.y > 0 else -.5), max(a.y, b.y) + (.5 if n.y > 0 else 0))
            else:
                across = abs(way.x) >= abs(way.y); k_ = max(1, math.ceil(abs(b.x - a.x if across else b.y - a.y) / .36))
                for k in range(k_):
                    p0, p1 = a.lerp(b, k / k_), a.lerp(b, (k + 1) / k_)
                    if across: base = max(p0.y, p1.y) if n.y > 0 else min(p0.y, p1.y); box(min(p0.x, p1.x), max(p0.x, p1.x), base if n.y > 0 else base - .5, base + .5 if n.y > 0 else base)
                    else: base = max(p0.x, p1.x) if n.x > 0 else min(p0.x, p1.x); box(base if n.x > 0 else base - .5, base + .5 if n.x > 0 else base, min(p0.y, p1.y), max(p0.y, p1.y))
            i = j
    for s in (-1, 1):
        for d0, d1 in ((0, .12), (L - .12, L)): box(*sorted((s * 1.82, s * (sk.DOORS + .3))), d0, d1)

    # the way through, drawn toward each gap
    marks = [(0, 0)]
    for o in blocks: marks += [(o['s0'] - 2.8, 0), (o['s0'] - .40, o['gap']), (o['s1'] + .15, o['gap']), (min(TOTAL, o['s1'] + 2.6), 0)]
    marks.append((TOTAL, 0)); marks.sort()
    def way_u(s):
        for (a, ua), (b, ub) in zip(marks, marks[1:]):
            if a <= s <= b: f = (s - a) / max(1e-6, b - a); return ua + (ub - ua) * (f * f * (3 - 2 * f))
        return 0.0
    stops = [1.5]
    while stops[-1] < TOTAL - 1.5 - 1.9: stops.append(stops[-1] + 1.3)
    stops.append(TOTAL - 1.5); route = [spot(s, way_u(s)) for s in stops]
    hands = []
    for part, k, side in HANDS:
        b = bay(part, k); s = middle(b) - .01 if not b['turn'] else b['s0'] + .3 * (b['s1'] - b['s0']); x, d, a = on_wall(s, side); hands.append({'x': round(x, 3), 'z': round(-d, 3), 'rotY': round(math.radians(a), 5), 's': s, 'side': side})
    hooks = []
    for part, k in (('bend1', 1), ('bend2', 2), ('platform', 3), ('bend4', 2), ('last', 1)):  # under the beam of a frame
        s = bay(part, k)['s0']; q = spot(s, way_u(s)); hooks.append({'x': round(q.x, 3), 'y': 4.96, 'z': round(-q.y, 3)})
    def lamp_at(s, u, y, intensity, distance): q = spot(s, u); return {'x': round(q.x, 3), 'y': y, 'z': round(-q.y, 3), 'color': '#8fd4ff', 'intensity': intensity, 'distance': distance}
    mid = lambda part: sum(SPAN[part]) / 2
    lights = [lamp_at(5.0, .8, 3.2, 1.3, 14), lamp_at(mid('leg1') + .8, -1.0, 3.1, 1.4, 14), lamp_at(mid('bend2') + .6, -1.2, 3.1, 1.6, 15), lamp_at(a0 + 9.0, .4, 3.6, 1.6, 16), lamp_at(mid('bend3'), 1.2, 3.1, 1.6, 15),
              lamp_at((c0 + c1) / 2, 0, 2.7, 1.15, 12), lamp_at(mid('bend4') + .4, -1.2, 3.1, 1.7, 16), lamp_at(TOTAL - 5.2, 0, 3.5, 2.5, 20)]
    layout = {'size': {'width': 26, 'length': 64, 'height': 5.6}, 'placements': placed, 'colliders': solid, 'route': [{'x': round(q.x, 3), 'z': round(-q.y, 3)} for q in route],
              'hands': [{k: h[k] for k in ('x', 'z', 'rotY')} for h in hands], 'chandeliers': hooks, 'wardrobes': [], 'dressers': [], 'lights': lights}
    return layout, blocks, hands, way_u, [(c0 - .5, c1 + .5)]


def game_rules(layout):
    """What the game's own test asks of a chase (tests/chase.test.js): its boxes are grown on all sides, corners included."""
    boxes, way = layout['colliders'], [(q['x'], q['z']) for q in layout['route']]
    def clear(a, b, margin):
        for o in boxes:
            go, end = 0.0, 1.0
            for f, d, lo, hi in ((a[0], b[0] - a[0], o['minX'] - margin, o['maxX'] + margin), (a[1], b[1] - a[1], o['minZ'] - margin, o['maxZ'] + margin)):
                if abs(d) < 1e-9:
                    if not lo < f < hi: break
                    continue
                u, v = (lo - f) / d, (hi - f) / d; go, end = max(go, min(u, v)), min(end, max(u, v))
                if not go < end: break
            else: return False
        return True
    tight = [(k, next((m for m in (.75, .7, .65, .6) if clear(a, b, m)), 0)) for k, (a, b) in enumerate(zip(way, way[1:]))]; low = min(m for _, m in tight); print('CHECK game: free beside the route at least', low, 'm (0.6 needed), tightest after points', [k for k, m in tight if m == low]); must(low >= .6, f'route blocked after {[k for k, m in tight if m < .6]}')
    for i, h in enumerate(layout['hands']):
        dx, dz = math.sin(h['rotY']), math.cos(h['rotY']); near = min(way, key=lambda q: math.dist(q, (h['x'], h['z']))); ok = False
        for more in (0, .6, 1.2, 1.8, 2.4):
            q = (near[0] + dx * more, near[1] + dz * more); share = max(0, min(2.25, (q[0] - h['x']) * dx + (q[1] - h['z']) * dz)); ok |= math.dist(q, (h['x'] + dx * share, h['z'] + dz * share)) >= .5 and clear(near, q, .4)
        must(ok, f'arm {i} cannot be passed')
    must(all(min(math.dist(q, (c['x'], c['z'])) for q in way) < 4 for c in layout['chandeliers']), 'a lamp hangs away from the route'); must(math.dist(way[0], (0, -1.5)) < 1 and math.dist(way[-1], (0, -62.5)) < 1, 'ends of the route')


def main():
    start(35)
    layout, blocks, hands, way_u, holes = plan()
    print('LINE', HOTEL, TOTAL, _lo, {k: [round(v, 2) for v in q] for k, q in SPAN.items()}, 'corners', [tuple(round(v, 2) for v in c) for c in sk.CORNERS])
    game_rules(layout); print('RESULT of the game rules', sk.BAD or 'passed')
    if os.environ.get('PLAN_ONLY') == 'game': return
    if not os.environ.get('QUICK'): sk.check_plan(layout, blocks, hands, way_u)
    if os.environ.get('PLAN_ONLY'): print('RESULT', sk.BAD or 'plan passed'); return
    white = '#ffffff'; rough = material('walnut', white, .82)
    lib.MATS = {'walnut': rough, 'wood': rough, 'brass': rough, 'ooze': material('ooze', white, .10, .25), 'glow-guide': material('glow-guide', '#8fd4ff', .3, emit='#8fd4ff'), 'glow-mushroom': material('glow-mushroom', '#6fc8ff', .5, emit='#6fc8ff'), 'glow-eye': material('glow-eye', '#f2f4ee', .3, emit='#eef2ff')}
    clock = sk.weld(sk.clock_fallen(), 1.0, floor=True); debris_ = debris()
    pieces = [railway_ground(way_u, holes), *rock(), endwall(), signal(), prop(), cap('cap', 2.5), cap('cap_wide', 3.05), lagging(), roots(), chains(), pit_lamp(), scree(), crust(), glimmer(), rail_twist(), cart_over(), timber_fall(), bed_heap(), rubble_fall(), clock, carriage(), platform(), debris_,
              eyes('eyes_few', 5, [(-.30, 2.55, .17, .3, 8), (.32, 2.05, .11, .3, -12), (.12, 3.0, .08, 0, 0)], 2),
              eyes('eyes_many', 9, [(-.42, 3.05, .26, .32, 8), (.42, 2.60, .19, .3, -10), (-.20, 2.20, .13, .3, 6), (.70, 3.30, .11, 0, 0), (.10, 3.55, .09, .3, 0), (-.80, 2.45, .10, 0, 0), (.36, 1.75, .11, .3, -14), (-.62, 1.60, .07, 0, 0)], 2)]
    keep = {o.name for o in pieces}
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    for o in pieces:  # nothing under the floor or behind the rock
        for v in o.data.vertices: v.co.z = max(0, v.co.z)
        o.data.update()
    ship(layout, pieces)


def ship(layout, pieces):
    out = os.path.join(lib.ROOMS, 'railway.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    with open(os.path.join(lib.ROOMS, 'railway-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    used = [s['piece'] for s in layout['placements']]; total = calls = 0
    for o in pieces:
        t, n, mats = sum(len(f.vertices) - 2 for f in o.data.polygons), used.count(o.name), [m.name for m in o.data.materials]; total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {len(o.data.vertices)} corners, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 110000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    by_name = {o.name: o for o in pieces}; sk.check_file(out, layout); sk.check_world(layout, by_name)
    print('RESULT', 'PROBLEMS: ' + '; '.join(sk.BAD) if sk.BAD else 'all checks passed')
    for i, s in enumerate(layout['placements']): obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = sk.spin(s); bpy.context.scene.collection.objects.link(obj)
    for o in pieces: bpy.data.objects.remove(o)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'railway.blend'), compress=True)


if __name__ == '__main__':
    main()
