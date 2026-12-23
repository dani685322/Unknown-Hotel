"""Tools for a long winding hall that you run through: a middle line, places along it, a fallen clock, and all the checks.

Used by railway_room.py, which draws the line (see `relay` there) and puts it into this module before anything else is asked
of it. A tool file: it builds nothing by itself. Same conventions as library.py, whose piece builder and check functions are
used here: metres, Z up, front toward -Y = +Z in the game. Plan positions are (x, d), d = distance from the entrance = -z.
Along the hall: s = metres along its middle line, u = metres to the right of it.
"""
import json
import os
import struct
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *

PI = math.pi
WOOD, DARK, EDGE, HOLLOW = rgb('#66392a'), rgb('#43241b'), rgb('#96643f'), rgb('#1a0e0b')
WINE, GOLD, LINEN = rgb('#7c1c28'), rgb('#c79a4a'), rgb('#b9ab90')
BLUE = np.array([.62, .92, 1.5])  # the light of the guiding lamps
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- small helpers
def disc(r, n=12, x=0, y=0, z=0): return [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]
def disc_flat(r, n): return [(x, y) for x, y, _ in disc(r, n)]


GRIME = rgb('#2a211c')
def weld(obj, grime=1.0, same=.12, floor=False):
    """Adds a little uneven grime, then shares corners of faces that meet at less than 30 degrees: rounder mouldings, small file."""
    old = obj.data
    n = len(old.vertices)
    co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col)
    co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4)
    if floor: co[:, 2] = np.maximum(co[:, 2], .004)
    mat = np.zeros(n, int)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    clean = [m.name.startswith('glow') for m in old.materials]
    groups, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        if grime and not clean[mat[v]]:
            q = Vector(co[v])
            k = min(1, max(0, .42 + .9 * noise.fractal(q * 1.7 + Vector((7.3, 1.1, 3.7)), 1.0, 2.0, 4))) * grime
            c = col[v, :3] * (1.12 - .42 * k) * (1 - .3 * grime * max(0, 1 - co[v, 2] / .4))
            col[v, :3] = c * (1 - .3 * k) + c.mean() * GRIME / GRIME.mean() * .3 * k
        c = col[v, :3]
        near = groups.setdefault((*np.round(co[v] * 2000).astype(int).tolist(), int(mat[v])), [])
        for w in near:
            if no[v] @ no[w] > .85 and np.abs(c - col[w, :3]).max() < .003 + same * col[w, :3].max(): back[v] = back[w]; break
        else:
            near.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for f in old.polygons:
        loop = [int(back[i]) for i in f.vertices]
        loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index)
    mesh = bpy.data.meshes.new(old.name + '_w')
    mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer
    obj.data = mesh
    bpy.data.meshes.remove(old)
    return obj


def graft(p, obj, matrix):
    """Copies a finished piece into another one."""
    mesh = obj.data
    layer = mesh.color_attributes['Col'].data
    with Within(p, matrix):
        first = p.add([v.co for v in mesh.vertices], [np.array(c.color[:3]) for c in layer], False)
    old = p.mat
    for f in mesh.polygons:
        p.mat = 'wood' if mesh.materials[f.material_index].name == 'walnut' else mesh.materials[f.material_index].name
        p.tie([first + i for i in f.vertices], f.use_smooth)
    p.mat = old


# ---------------------------------------------------------------- the middle line
RUN = 88.5374253449875  # metres: the length the chase was tuned for
BEND = 3.4  # radius of the middle line in the bends
NARROW, WIDE, DOORS = 2.45, 3.0, 2.65  # half widths
# Filled in by the room: corners and names of its straight parts, then what `line` makes of them, the bays between two
# frames, where they begin, the same with the middles in between, and the half width along the hall as [(s, half width)].
CORNERS, LEGS, PARTS, TOTAL, SPAN, BAYS, STATIONS, SUBS, _h = [], [], [], 0.0, {}, [], [], [], []


def line():
    """Straight and curved parts: (kind, name, s0, s1, start point, start direction, turn)."""
    parts, s, at = [], 0.0, CORNERS[0]
    for i in range(1, len(CORNERS)):
        a = (CORNERS[i] - CORNERS[i - 1]).normalized()
        if i < len(CORNERS) - 1:
            b = (CORNERS[i + 1] - CORNERS[i]).normalized()
            turn = math.atan2(a.x * b.y - a.y * b.x, a.dot(b))  # positive = to the left
            cut = BEND * math.tan(abs(turn) / 2)
        else: turn, cut = 0, 0
        end = CORNERS[i] - a * cut
        parts.append(('straight', LEGS[i - 1], s, s + (end - at).length, at.copy(), a, 0)); s += (end - at).length
        if turn:
            parts.append(('bend', f'bend{i}', s, s + BEND * abs(turn), end.copy(), a, turn)); s += BEND * abs(turn)
            at = CORNERS[i] + b * cut
    return parts, s


def frame(s):
    """Point, forward and right at `s`."""
    s = min(max(s, 0), TOTAL)
    kind, _, s0, s1, at, a, turn = next(p for p in PARTS if s <= p[3] + 1e-9)
    if kind == 'straight': return at + a * (s - s0), a, Vector((a.y, -a.x))
    w = turn * (s - s0) / (s1 - s0)
    t = Vector((a.x * math.cos(w) - a.y * math.sin(w), a.x * math.sin(w) + a.y * math.cos(w)))
    side = 1 if turn > 0 else -1
    centre = at + Vector((-a.y, a.x)) * side * BEND
    r = Vector((t.y, -t.x))
    return centre + r * side * BEND, t, r


def bay(part, k): return next(b for b in BAYS if b['part'] == part and b['k'] == k)
def half(s): return float(np.interp(s, *zip(*_h)))
def spot(s, u=0.0, y=0.0):
    c, t, r = frame(s); return Vector((c.x + r.x * u, c.y + r.y * u, y))
def middle(b): return (b['s0'] + b['s1']) / 2
def outer(b): return 0 if not b['turn'] else (1 if b['turn'] > 0 else -1)  # +1 = the right wall is the outside of the bend


def on_wall(s, side, slide=0.0):
    """A place on the real (faceted) wall and the way it faces."""
    i = min(max(1, int(np.searchsorted(SUBS, s, 'left'))), len(SUBS) - 1)
    a, b = SUBS[i - 1], SUBS[i]
    p, q = spot(a, side * half(a)), spot(b, side * half(b))
    along = (q - p).normalized()
    n = Vector((-along.y, along.x)) * side
    c = p.lerp(q, (s - a) / (b - a)) + along * slide
    return c.x, c.y, math.degrees(math.atan2(n.x, -n.y))


# ---------------------------------------------------------------- light that is baked in
LAMPS = []  # guide lamps (Blender coordinates), filled by the room's plan


def pool(q, n=None, reach=5.0, power=1.5):
    """Blue-white light baked round the guiding lamps."""
    out = np.zeros(3)
    for spot_ in LAMPS:
        way = spot_ - q
        if way.length < reach:
            out = out + BLUE * power * (1 - way.length / reach) ** 2 * (1 if n is None else max(.15, n.dot(way.normalized())))
    return out


# ---------------------------------------------------------------- an obstacle (front toward the runner)
def clock_fallen():
    """A longcase clock fallen against an armchair, its glass face to the runner. 2.6 x 1.3."""
    p = Piece('clock_fallen'); p.mat = 'wood'
    with p.moved((-1.26, .02, .30), (-24, 0, 0)), p.moved(rot=(0, 78, 0)):  # upright: z up, front -Y
        p.box((.56, .34, .52), (0, 0, .28), WOOD, '')
        p.sweep(rect(.60, .38), [(0, 0), (0, .09, 1), (-.03, .12, 1.5)], WOOD); p.sweep(rect(.58, .36), [(0, .52), (.02, .56, 1.5), (-.08, .64, 1.2)], WOOD)
        p.box((.40, .26, 1.02), (0, 0, 1.12), WOOD * 1.1, 'TD')
        p.sweep(rect(.42, .28), [(0, 1.56), (.10, 1.64, 1.5), (.10, 1.68, 1.3), (.08, 1.69)], WOOD)
        p.box((.56, .34, .52), (0, 0, 1.94), WOOD, 'D')
        with p.wall((0, -.13, 0)):
            p.sweep(arch(.27, .82, 0, .72, 6), [(0, 0), (0, .025, 1.4), (-.03, .025, 1.5), (-.035, .004, .5)], EDGE); p.face([(a, b, .006) for a, b in arch(.21, .76, 0, .75, 6)], HOLLOW * .5, False)
        with p.wall((0, -.17, 0)):
            p.sweep(rect(.40, .32, 0, .28), RAISED[:5], WOOD, cap=1.2)
            with p.moved((0, 1.95, 0)):
                p.sweep(disc_flat(.25, 16), [(0, 0), (0, .03, 1.1), (-.02, .045, 1.5), (-.035, .015, .8)], GOLD); p.face([(x, y, .012) for x, y in disc_flat(.22, 16)], LINEN * 1.3, False)
                for k in range(12):
                    a = k / 12 * math.tau; c, s, w = math.cos(a), math.sin(a), .007 if k % 3 else .014
                    p.face([(c * .155 + s * w, s * .155 - c * w, .018), (c * .20 + s * w, s * .20 - c * w, .018), (c * .20 - s * w, s * .20 + c * w, .018), (c * .155 - s * w, s * .155 + c * w, .018)], HOLLOW, False)
                for a, long in ((2.4, .11), (1.15, .17)):
                    c, s = math.cos(a), math.sin(a); p.face([(s * .012, -c * .012, .022), (c * long, s * long, .022), (-s * .012, c * .012, .022)], HOLLOW * .4, False)
                for pts in ([(-.02, .05), (.09, .12), (.21, .10)], [(-.02, .05), (-.10, -.06), (-.09, -.21)], [(-.02, .05), (-.12, .10), (-.20, .09)]):
                    for (a, b), (c, d) in zip(pts, pts[1:]): p.face([(a, b - .004, .026), (c, d, .026), (a, b + .006, .026)], rgb('#30343c'), False)
        with p.wall((0, -.17, 2.20)):  # swan-neck top
            for w in (-1, 1): p.pipe([(w * a, b, -.03) for a, b in ((.28, .0), (.22, .10), (.12, .13), (.06, .20), (.09, .26))], lambda t: .045 * (1 - .5 * t), EDGE, 5)
        with p.moved((0, 0, 2.20)): p.turn([(.05, 0), (.03, .05), (.055, .11, 1.4), (0, .2, 1.4)], GOLD, 7)
    # Armchair on its back under the hood.
    with p.moved((.86, .12, .02), (0, 0, -24)), p.moved((0, .10, .34), (-78, 0, 0)):
        p.box((.66, .60, .20), (0, 0, .34), WINE * .9); p.box((.52, .44, .10), (0, -.04, .48), WINE * 1.25, 'D')
        p.sweep(rect(.70, .64), [(0, .20), (0, .25, 1.4), (-.05, .26)], WOOD)
        with p.wall((0, .20, 0)):
            p.sweep(arch(.70, .78, 0, .42, 8, .26), [(0, -.10), (0, .06, 1.2), (-.05, .09, 1.6), (-.07, .06, .8), (-.12, .10, 1.2)], WINE, cap=1.3); p.face([(a, b, -.10) for a, b in reversed(arch(.70, .78, 0, .42, 8, .26))], DARK)
        for x in (-.31, .31):
            p.pipe(curve([(x, .16, .74), (x * 1.08, -.10, .72), (x * 1.08, -.30, .66), (x, -.27, .42)], 3), .05, WOOD * 1.1, 6)
            for y in (-.24, .24):
                with p.moved((x * .88, y, .22), (180, 0, 0)): p.turn([(.035, 0), (.05, .05, 1.3), (.025, .16), (.03, .20, 1.4), (0, .21)], EDGE, 6)
    r = random.Random(9)
    for k in range(12):
        x, y, s, a = r.uniform(-1.2, .5), r.uniform(-.62, -.30), r.uniform(.03, .09), r.uniform(0, 6)
        p.face([(x + s * math.cos(a + q), y + s * math.sin(a + q), .022 + .025 * (q > 1)) for q in (0, 2.0, 3.9)], rgb('#a9bccb'), False)
    return p.build(.35, .3)


# ---------------------------------------------------------------- checks
def nearest_s(x, d, _cache={}):
    if not _cache:
        s = np.arange(0, TOTAL, .1); _cache['s'] = s; _cache['p'] = np.array([spot(v)[:2] for v in s])
    k = np.hypot(*(_cache['p'] - (x, d)).T); i = int(k.argmin()); return float(_cache['s'][i]), float(k[i])


def check_plan(layout, blocks, way_u):
    """The way through, measured: is it free, are the walls closed, does every obstacle leave its gap."""
    boxes = layout['colliders']
    room = lib.grid(boxes)
    seen = flood(room >= .4, lib.cell(0, -1))
    report = {'hall length (m)': round(TOTAL, 2), 'longest straight at the end (m)': round(SPAN['last'][1] - SPAN['last'][0], 2), 'bends (degrees)': [round(math.degrees(p[6])) for p in PARTS if p[6]], 'colliders': len(boxes)}
    report['exit reached'] = bool(seen[lib.cell(0, -63)])
    out = 0
    for i, j in np.argwhere(seen):
        x, z = lib.spot_of((i, j)); s, off = nearest_s(x, -z); out += off > half(s) + .02
    report['flooded cells outside the hall'] = out
    report['closest a player comes to a wall line (m)'] = round(min(half(s) - off for s, off in (nearest_s(lib.spot_of(c)[0], -lib.spot_of(c)[1]) for c in np.argwhere(seen)) if .5 < s < TOTAL - .5), 2)
    behind, slits = 0, []
    busy = [(o['s0'] - .4, o['s1'] + .4) for o in blocks]
    for s in np.arange(.05, TOTAL, .05):
        if any(a < s < b for a, b in busy): continue
        for side in (-1, 1):
            u = np.arange(half(s) - .7, half(s) + .7, .01); q = [spot(s, side * v) for v in u]
            hit = clearance([v.x for v in q], [-v.y for v in q], boxes) <= .001
            if hit.any(): behind = max(behind, float(u[int(np.argmax(hit))]) - half(s))
            else: slits.append((round(float(s), 2), side))
    report['wall colliders stand back from the drawn wall by at most (m)'] = round(behind, 2)
    report['places along the walls without a collider'] = len(slits)
    must(not slits, 'slits between the wall colliders'); must(behind <= .25, 'wall colliders too far back')
    report['flooded m2'] = round(float(seen.sum()) * lib.STEP ** 2)
    way = [(q['x'], q['z']) for q in layout['route']]
    steps = [math.dist(a, b) for a, b in zip(way, way[1:])]
    lows = [line_clear(a, b, boxes) for a, b in zip(way, way[1:])]
    k = int(np.argmin(lows))
    report.update({'route points': len(way), 'route length (m)': round(sum(steps), 1), 'route steps (m)': [round(min(steps), 2), round(max(steps), 2)], 'route clearance (m)': round(min(lows), 3), 'tightest at': way[k]})
    gaps, seen_from = [], []
    for o in blocks:
        # Free width at every depth of the obstacle, measured straight across the hall between colliders.
        best = 9
        for s in np.arange(o['s0'], o['s1'] + .01, .1):
            u = np.arange(-half(s) - .3, half(s) + .3, .02); q = [spot(s, v) for v in u]
            free = clearance([v.x for v in q], [-v.y for v in q], boxes) > .001
            i0 = int(np.argmin(abs(u - o['gap']))); a = b = i0
            while a > 0 and free[a - 1]: a -= 1
            while b < len(u) - 1 and free[b + 1]: b += 1
            best = min(best, (b - a + 1) * .02)
        gaps.append(round(best, 2))
        # How early the gap can be seen on the way there.
        g = spot((o['s0'] + o['s1']) / 2, o['gap']); early = 0
        for back in np.arange(.5, 14, .25):
            s = o['s0'] - back
            if s < .5: break
            e = spot(s, way_u(s))
            if line_clear((e.x, -e.y), (g.x, -g.y), boxes) < .05: break
            early = back
        seen_from.append(round(float(early), 1))
    report['obstacles'] = [f"{o['piece']} s {o['s']:.1f} {'right' if o['side'] > 0 else 'left'}, gap {g} m, seen from {v} m" for o, g, v in zip(blocks, gaps, seen_from)]
    ends = [0] + [p[3] for p in PARTS if p[6]]
    report['obstacle distance after a bend or door'] = [round(min(o['s0'] - e for e in ends if e <= o['s0'] + .01), 2) for o in blocks]
    report['last obstacle to exit'] = round(TOTAL - blocks[-1]['s1'], 2)
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    zones = [(-1.8, 1.8, -5, 0), (-1.8, 1.8, -64, -59)]
    report['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in zones)
    must(report['exit reached'], 'exit not reached'); must(not out, 'the flood leaves the hall'); must(min(lows) >= .8, f'route clearance {min(lows):.2f}'); must(min(gaps) >= 1.9, 'a gap is too narrow'); must(min(report['obstacle distance after a bend or door']) >= 4.99, 'obstacle too close after a bend')
    must(report['last obstacle to exit'] >= 5, 'obstacle at the exit'); must(not report['colliders in the door zones'], 'collider in a door zone'); must(85 <= TOTAL <= 95, 'length'); must(max(steps) <= 4 and min(steps) >= .95, 'route steps')
    print('CHECK plan', json.dumps(report, indent=1))


def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')


def check_world(layout, by_name):
    """Everything placed as the game does it: bounds, door zones, holes."""
    pts, tris, owner, outside, count = [], [], [], {}, 0
    for s in layout['placements']:
        mesh = by_name[s['piece']].data; m = np.array(spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -13.001 or high[0] > 13.001 or low[1] < -.001 or high[1] > 64.001 or low[2] < -.02 or high[2] > 5.601: outside.setdefault(s['piece'], []).append((low.round(2).tolist(), high.round(2).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [s['piece']] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .2, 5, .06, 4.1), 'exit zone': within(-1.79, 1.79, 59, 63.8, .06, 4.1), 'entrance casing': within(-1.59, 1.59, .125, .6, .06, 4.1), 'exit casing': within(-1.59, 1.59, 63.4, 63.875, .06, 4.1),
             'openings': within(-1.19, 1.19, -1, .2, .06, 3.49) + within(-1.19, 1.19, 63.8, 65, .06, 3.49)}
    print('CHECK door zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones')
    # Rays from the route: every one must meet the front of a face, except through the doors.
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist())
    k, golden, leaks, total = 700, PI * (3 - math.sqrt(5)), [], 0
    sides = [Vector((math.cos(a), math.sin(a), 0)) for a in np.arange(0, math.tau, math.radians(1.5))]
    ball_ = [Vector((math.cos(i * golden) * math.sqrt(1 - z * z), math.sin(i * golden) * math.sqrt(1 - z * z), z)) for i, z in ((i, 1 - 2 * (i + .5) / k) for i in range(k))]
    for q in layout['route']:
        for d in sides + ball_:
            at = Vector((q['x'], -q['z'], 1.7)); total += 1
            for _ in range(12):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    f = (0 - q['z'] * -1) and ((0 if d.y < 0 else 64) + q['z']) / d.y if d.y else 0
                    x, h = q['x'] + d.x * f, 1.7 + d.z * f
                    if not (abs(x) <= 1.22 and h <= 3.52): leaks.append([round(v, 2) for v in (q['x'], -q['z'], *d)])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the hall:', len(leaks), 'of', total, leaks[:6])


def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}; need = {s['piece'] for s in layout['placements']}
    odd = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix', 'translation', 'children'))]
    print('CHECK file: pieces missing', need - top or 'none', '| not used', top - need or 'none', '| moved, turned, scaled or nested', odd or 'none', '| images, animations:', len(head.get('images', [])), len(head.get('animations', [])), '| extensions', head.get('extensionsUsed', []), '| corners', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']))
    must(need == top and not odd, 'file nodes')
