"""Door 060, "The Long Way Round": a winding hall in green and brass at night, with three baize double doors that can be bolted. Run with

    blender --background --factory-startup --threads 4 --python blender/seek_hall.py

Same conventions as library.py, whose piece builder and check functions are reused: pieces are modelled at the origin
(metres, Z up, front toward -Y = +Z in the game). Plan positions are (x, d), d = distance from the entrance = -z, which
are also Blender's x and y. Along the hall: s = metres along its middle line, u = metres to the right of it.
Floor, walls and ceiling are three long pieces that follow the middle line; everything else is placed on them.
The doors (`crossdoor`) and the key board (`keyboard`) have parts that move, so the game puts them up itself: the layout lists
them under `crossdoors` and `keyboard`, not among the placements. The hall of the first building is seek_hall_before_doors.py.
"""
import json
import os
import struct
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *

W, L, H = lib.W, lib.L, lib.H = 26.0, 64.0, 5.6
STEP = lib.STEP = .2
PI = math.pi
WOOD, DARK, EDGE, HOLLOW = rgb('#66392a'), rgb('#43241b'), rgb('#96643f'), rgb('#1a0e0b')
PAINT, SHADE, TRIM = rgb('#3d5a47'), rgb('#263a2f'), rgb('#a5813f')  # panelling: bottle green, brass on the edges
WINE, PAPER, STRIPE, ROSE = rgb('#235a40'), rgb('#4a5433'), rgb('#606b40'), rgb('#b0934f')  # velvet and carpet, two greens of the paper, brass flowers
GOLD, CREAM, PLASTER, MARBLE = rgb('#c79a4a'), rgb('#a8946e'), rgb('#83786a'), rgb('#bdb4a4')
NAVY, LINEN, NIGHT = rgb('#2c2517'), rgb('#b9ab90'), rgb('#0d1712')
BAIZE = rgb('#23633f')
AMBER = np.array([1.5, .86, .34])
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- small helpers
def mir(pts, s): return pts if s > 0 else [(-q[0], *q[1:]) for q in reversed(pts)]
def disc(r, n=12, x=0, y=0, z=0): return [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]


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
    if os.environ.get('LOOK') and mesh.validate(verbose=True): print('NOT VALID', obj.name)
    obj.data = mesh
    bpy.data.meshes.remove(old)
    return obj


# ---------------------------------------------------------------- the middle line
BEND = 3.4  # radius of the middle line in the bends
XR, A1, A2 = 10.2, math.radians(62), math.radians(74)
_d = 11.3 + XR / math.tan(A1)
_long = (49.7 - 11.3 - 2 * XR / math.tan(A1) - 2 * XR / math.tan(A2)) / 2
CORNERS = [Vector(c) for c in ((0, 0), (0, 11.3), (XR, _d), (XR, _d + _long), (-XR, _d + _long + 2 * XR / math.tan(A2)), (-XR, 49.7 - XR / math.tan(A1)), (0, 49.7), (0, 64))]
LEGS = ['start', 'leg1', 'side_r', 'gallery', 'side_l', 'leg3', 'last']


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


PARTS, TOTAL = line()
SPAN = {p[1]: (p[2], p[3]) for p in PARTS}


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


# Bays between two pilasters: straight parts in steps of about 3 m, every bend in three.
BAYS = []
for _kind, _name, _a, _b, *_rest, _turn in PARTS:
    _n = 3 if _kind == 'bend' else max(1, round((_b - _a) / 3.2))
    BAYS += [{'s0': _a + (_b - _a) * k / _n, 's1': _a + (_b - _a) * (k + 1) / _n, 'part': _name, 'k': k, 'n': _n, 'turn': _turn} for k in range(_n)]
STATIONS = [b['s0'] for b in BAYS] + [TOTAL]
SUBS = sorted(set(STATIONS + [(b['s0'] + b['s1']) / 2 for b in BAYS]))
NARROW, WIDE, DOORS = 2.45, 3.0, 2.65  # half widths
def bay(part, k): return next(b for b in BAYS if b['part'] == part and b['k'] == k)
_h = [(0, DOORS), (bay('start', 1)['s1'], DOORS), (SPAN['start'][1], NARROW), (SPAN['gallery'][0], NARROW), (bay('gallery', 0)['s1'], WIDE), (bay('gallery', 4)['s0'], WIDE), (SPAN['gallery'][1], NARROW),
      (SPAN['last'][0], NARROW), (bay('last', 0)['s1'], DOORS), (TOTAL, DOORS)]
def half(s): return float(np.interp(s, *zip(*_h)))
def spot(s, u=0.0, y=0.0):
    c, t, r = frame(s); return Vector((c.x + r.x * u, c.y + r.y * u, y))
def middle(b): return (b['s0'] + b['s1']) / 2
def outer(b): return 0 if not b['turn'] else (1 if b['turn'] > 0 else -1)  # +1 = the right wall is the outside of the bend
def rot(s): return min(1, max(0, (s - 5) / 45))  # how far the hall has rotted


def on_wall(s, side, slide=0.0):
    """A place on the real (faceted) wall and the way it faces."""
    i = min(max(1, int(np.searchsorted(SUBS, s, 'left'))), len(SUBS) - 1)
    a, b = SUBS[i - 1], SUBS[i]
    p, q = spot(a, side * half(a)), spot(b, side * half(b))
    along = (q - p).normalized()
    n = Vector((-along.y, along.x)) * side
    c = p.lerp(q, (s - a) / (b - a)) + along * slide
    return c.x, c.y, math.degrees(math.atan2(n.x, -n.y))


# ---------------------------------------------------------------- the three long pieces
LAMPS = []  # guide lamps (Blender coordinates), filled by plan(): they are also baked into the long pieces


def pool(q, n=None, reach=5.0, power=1.5):
    """Amber light baked round the guiding lamps."""
    out = np.zeros(3)
    for spot_ in LAMPS:
        way = spot_ - q
        if way.length < reach:
            out = out + AMBER * power * (1 - way.length / reach) ** 2 * (1 if n is None else max(.15, n.dot(way.normalized())))
    return out


def stain(q, s):
    v = noise.fractal(q * .9 + Vector((3, 1, 7)), 1.0, 2.0, 3)
    r = rot(s)
    return max(.28, 1 - r * .30 + v * (.12 + .5 * r))


def toward(p, pts, tone, target, ao=True):
    """A face turned so that it looks at `target`."""
    pts = [Vector(q) for q in pts]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if n.length < 1e-9: n = (pts[2] - pts[0]).cross(pts[-1] - pts[0])
    if n.dot(Vector(target) - pts[0]) < 0:
        pts = pts[::-1]; tone = tone[::-1] if isinstance(tone, list) else tone
    p.face(pts, tone, ao)


PROFILE = [(.075, 0), (.075, .20), (.05, .235), (0, .26), (0, 1.09), (.085, 1.15), (.085, 1.20), (0, 1.24), (0, 2.7), (0, 4.26), (.065, 4.30), (.065, 4.36), (0, 4.39), (0, 4.84),
           (.10, 4.88), (.10, 4.97), (.17, 5.02), (.30, 5.19), (.36, 5.21), (.36, 5.33)]
TONES = [SHADE * 1.2, TRIM * 1.1, SHADE * .8, SHADE * 1.1, PAINT * 1.1, TRIM * 1.4, PAINT * .9, PAPER, PAPER * .8, TRIM, GOLD * .8, TRIM * .8, SHADE * .8, CREAM * .75, CREAM * .8, CREAM * 1.1, CREAM * .8, CREAM, CREAM * .7]


def hall_walls():
    p = Piece('hall_walls'); p.mat = 'wood'
    for side in (-1, 1):
        for k in range(len(PROFILE) - 1):
            rows = []
            for out, y in PROFILE[k:k + 2]:
                pts, tones = [], []
                for s in SUBS:
                    q = spot(s, side * (half(s) - out), y); c, t, r = frame(s)
                    n = Vector((-r.x * side, -r.y * side, 0))
                    v = stain(q, s)
                    if y < .3 or y > 4.8: v *= 1 - .55 * rot(s) * (.5 + .5 * math.sin(s * 1.9 + side))
                    pts.append(q); tones.append(np.clip(TONES[k] * v * (1 + pool(q, n)), 0, 1))
                rows.append(p.add(pts, tones))
            for i in range(len(SUBS) - 1):
                loop = (rows[0] + i, rows[0] + i + 1, rows[1] + i + 1, rows[1] + i)
                p.tie(loop[::-1] if side > 0 else loop)
    return p


def hall_floor():
    p = Piece('hall_floor'); p.mat = 'wood'
    r = random.Random(35)
    n = len(SUBS)
    # Boards beside the carpet, each two steps long, joints staggered.
    for side in (-1, 1):
        for k in range(4):
            i = -(k % 2)
            while i < n - 1:
                run = range(max(0, i), min(n - 1, i + 2) + 1)
                tone = rgb('#4a2a1d') * r.uniform(.62, 1.3)
                rows = []
                for f in (k / 4, (k + 1) / 4):
                    pts = [spot(SUBS[j], side * (1.28 + (half(SUBS[j]) - 1.28) * f), 0) for j in run]
                    rows.append(p.add(pts, [np.clip(tone * stain(q, SUBS[j]) * (1.5 * pool(q, Vector((0, 0, 1))) + 1), 0, 1) for q, j in zip(pts, run)]))
                for j in range(len(run) - 1):
                    loop = (rows[0] + j, rows[0] + j + 1, rows[1] + j + 1, rows[1] + j)
                    p.tie(loop[::-1] if side > 0 else loop, False)
                i += 2
    # Carpet: bands along the hall, then lozenges that point forward.
    fine = sorted(set(SUBS + [(a + b) / 2 for a, b in zip(SUBS, SUBS[1:]) if b - a > 1.2]))
    bands = [(-1.34, -1.24, DARK * .5), (-1.24, -1.12, GOLD * .85), (-1.12, -.90, NAVY * .9), (-.90, -.85, GOLD * .7), (-.85, .85, WINE * 1.15), (.85, .90, GOLD * .7), (.90, 1.12, NAVY * .9), (1.12, 1.24, GOLD * .85), (1.24, 1.34, DARK * .5)]
    for u0, u1, tone in bands:
        rows = []
        for u in (u0, u1):
            pts = [spot(s, u, .012) for s in fine]
            rows.append(p.add(pts, [np.clip(tone * stain(q, s) * (1 + 1.6 * pool(q, Vector((0, 0, 1)))), 0, 1) for q, s in zip(pts, fine)], False))
        for j in range(len(fine) - 1): p.tie((rows[1] + j, rows[1] + j + 1, rows[0] + j + 1, rows[0] + j), False)
    def flat(points, s, y, tone):
        q = [spot(s + f, u, y) for u, f in points]
        c = sum(q, Vector()) / len(q)
        toward(p, q, np.clip(tone * stain(c, s) * (1 + 1.6 * pool(c, Vector((0, 0, 1)))), 0, 1), c + Vector((0, 0, 1)), False)
    s = 1.0
    while s < TOTAL - 1.2:
        flat([(0, -.55), (.52, -.05), (.30, .20), (0, .72), (-.30, .20), (-.52, -.05)], s, .017, GOLD * .75)
        flat([(0, -.44), (.42, -.04), (.23, .16), (0, .56), (-.23, .16), (-.42, -.04)], s, .021, NAVY * .8)
        flat([(0, -.20), (.17, .02), (0, .34), (-.17, .02)], s, .025, ROSE * .9)
        for w in (-1, 1): flat([(w * .62, .52), (w * .76, .66), (w * .62, .92), (w * .48, .66)], s, .017, GOLD * .6)
        s += 1.42
    return p


def hall_ceiling():
    """Coffers between ribs that stand over the pilasters."""
    p = Piece('hall_ceiling'); p.mat = 'wood'
    low, top = 5.30, 5.57
    def rib_half(i):
        inside_bend = 0 < i < len(BAYS) and BAYS[i]['turn'] and BAYS[i - 1]['turn'] and BAYS[i]['part'] == BAYS[i - 1]['part']
        return .09 if inside_bend else .17
    def at(i, u, off, y):
        c, t, r = frame(STATIONS[i]); return Vector((c.x + r.x * u + t.x * off, c.y + r.y * u + t.y * off, y))
    for i, s in enumerate(STATIONS):
        h, w = half(s) - .1, rib_half(i)
        a = 0 if i == 0 else -w
        b = 0 if i == len(STATIONS) - 1 else w
        tone = PAINT * 1.25 * stain(at(i, 0, 0, 5), s)
        under = sum((at(i, u, 0, 0) for u in (-h, h)), Vector()) / 2
        toward(p, [at(i, -h, a, 5.18), at(i, h, a, 5.18), at(i, h, b, 5.18), at(i, -h, b, 5.18)], tone, under)
        for off in (a, b):
            if off: toward(p, [at(i, -h, off, 5.18), at(i, h, off, 5.18), at(i, h, off, low), at(i, -h, off, low)], TRIM * 1.1 * stain(at(i, 0, 0, 5), s), at(i, 0, off * 9, 5.2))
    for i, b in enumerate(BAYS):
        s0, s1 = b['s0'], b['s1']
        h = min(half(s0), half(s1)); sm = middle(b)
        w0, w1 = rib_half(i), rib_half(i + 1)
        def k(u, e, y, f=0.0):  # u across, e = 0 near, 1 far; f moves in from that edge
            c0, c1 = at(i, u * half(s0), w0, y), at(i + 1, u * half(s1), -w1, y)
            return c0.lerp(c1, f if not e else 1 - f)
        eye = spot(sm, 0, 1)
        marks = [-(h - .1) / h, -(h - .34) / h, -.96 / h, -.74 / h, .74 / h, .96 / h, (h - .34) / h, (h - .1) / h]
        for u0, u1 in ((marks[0], marks[1]), (marks[2], marks[3]), (marks[4], marks[5]), (marks[6], marks[7])):
            toward(p, [k(u0, 0, low), k(u1, 0, low), k(u1, 1, low), k(u0, 1, low)], PAINT * stain(k(u0, 0, low), sm), eye)
        for u0, u1 in ((marks[1], marks[2]), (marks[3], marks[4]), (marks[5], marks[6])):
            mid = (k(u0, 0, low) + k(u1, 1, low)) / 2
            v = stain(mid, sm)
            du, f = .10 / h, min(.3, .10 / max(.2, (k(u0, 0, low) - k(u0, 1, low)).length))
            a, c = [k(u0, 0, low), k(u1, 0, low), k(u1, 1, low), k(u0, 1, low)], [k(u0 + du, 0, top, f), k(u1 - du, 0, top, f), k(u1 - du, 1, top, f), k(u0 + du, 1, top, f)]
            for j in range(4): toward(p, [a[j], a[(j + 1) % 4], c[(j + 1) % 4], c[j]], np.clip(GOLD * .55 * v * (1 + .5 * pool(mid)), 0, 1), mid)
            toward(p, c, np.clip(rgb('#1d3026') * v * (1 + pool(mid)), 0, 1), eye)
            if u0 < 0 < u1 and s1 - s0 > 2:  # a gilded boss
                m = Vector((mid.x, mid.y, top - .01)); star = [(m + Vector((math.cos(q) * R, math.sin(q) * R, 0))) for q, R in ((j / 12 * math.tau, .30 if j % 2 else .19) for j in range(12))]
                for j in range(12): toward(p, [star[j], star[(j + 1) % 12], m - Vector((0, 0, .09))], GOLD * .8 * v * (1.2 if j % 2 else .7), m - Vector((0, 0, 2)))
    return p


# ---------------------------------------------------------------- things on the walls
def wainscot(name, broken=False):
    p = Piece(name); p.mat = 'wood'
    w, h, y = .76, .78, .675
    with p.wall():
        p.sweep(rect(w, h, 0, y), [(0, 0), (0, .03, 1.2), (-.03, .045, 1.5), (-.055, .012, .6), (-.10, .012, .7)], PAINT)
        if not broken: p.sweep(rect(w - .2, h - .2, 0, y), [(0, .012), (-.05, .04, 1.4)], PAINT, cap=1.15)
        else:  # split from top to bottom, one half pushed in
            a, b = w / 2 - .1, h / 2 - .1
            left = [(-.10, -b), (-.03, -.19), (-.12, -.06), (-.02, .05), (-.09, .17), (.0, b)]
            right = [(-.02, -b), (.09, -.20), (.03, -.05), (.17, .06), (.06, .19), (.05, b)]
            tones = [PAINT * t for t in (1.0, 1.3, .9, 1.35, 1.0, 1.2)]
            p.face([(-a, y - b, .034)] + [(q[0], y + q[1], .034 + .02 * (i % 2)) for i, q in enumerate(left)] + [(-a, y + b, .034)], [PAINT] + tones + [PAINT])
            p.face([(q[0], y + q[1], .012 + .02 * (i % 2)) for i, q in reversed(list(enumerate(right)))] + [(a, y - b, .034), (a, y + b, .034)][::1], [t * .8 for t in tones] + [PAINT, PAINT])
            p.face([(-.14, y - b, .007), (.20, y - b, .007), (.20, y + b, .007), (-.14, y + b, .007)], HOLLOW * .2, False)
            for x0, y0, x1, y1, t in ((-.03, -.19, .10, -.30, .016), (-.02, .05, .11, .0, .02), (.06, .19, -.05, .27, .014), (.03, -.05, -.06, .03, .013)):
                n = Vector((y0 - y1, x1 - x0)).normalized() * t
                p.face([(x0 - n.x, y + y0 - n.y, .04), (x1, y + y1, .10), (x0 + n.x, y + y0 + n.y, .04)], TRIM * 1.5, False)
    return p.build(.3, .3)


def damask(p, x, y, s, v=1.0):
    """One palmette with the hotel's keyhole in it."""
    leaf = [(0, -.24), (.09, -.14), (.17, -.02), (.10, .05), (.13, .17), (0, .30), (-.13, .17), (-.10, .05), (-.17, -.02), (-.09, -.14)]
    p.face([(x + a * s, y + b * s, .010) for a, b in leaf], ROSE * .50 * v, False)
    p.face([(x + a * s, y + b * s, .014) for a, b in ((-.055, -.12), (.055, -.12), (.03, .0), (.06, .06), (.03, .13), (-.03, .13), (-.06, .06), (-.03, .0))], PAPER * .55 * v, False)


def stripes(p, tone=1.0, at=lambda x, y, z: (x, y, z)):
    edges = [-.38, -.27, -.23, .23, .27, .38]
    for i in range(5):
        t = [STRIPE * .82, ROSE * .42, PAPER * 1.12, ROSE * .42, STRIPE * .82][i] * tone
        p.face([at(edges[i], 1.245, .006), at(edges[i + 1], 1.245, .006), at(edges[i + 1], 4.265, .006), at(edges[i], 4.265, .006)], [t * 1.1, t * 1.1, t * .62, t * .62], False)


def paper(name, torn=False, damp=False):
    """One breadth of wallpaper: whole, torn down to the laths, or with a damp patch."""
    p = Piece(name); p.mat = 'wood'
    with p.wall():
        stripes(p, .80 if damp else 1)
        for k in range(4):
            v = (1.15 - .14 * k) * (.8 if damp else 1)
            if torn and k in (1, 2): continue
            damask(p, 0, 1.62 + k * .75, 1.0, v)
            for x in (-.325, .325): p.face([(x, 1.88 + k * .75, .010), (x + .035, 1.98 + k * .75, .010), (x, 2.12 + k * .75, .010), (x - .035, 1.98 + k * .75, .010)], ROSE * .55 * v, False)
        if damp:  # a dry brown tide mark round a paler patch, and the damp that rises from the dado
            edge = [(-.30, 3.10), (-.12, 2.86), (.10, 3.02), (.28, 2.92), (.34, 3.30), (.24, 3.72), (.32, 4.05), (.10, 4.22), (-.16, 4.12), (-.33, 4.20), (-.26, 3.66), (-.34, 3.42)]
            p.face([(a, b, .0165) for a, b in edge], [rgb('#3a3018') * t for t in (1, 1.3, .9, 1.2, 1, .8, 1.1, .9, 1, 1.2, .9, 1.1)], False)
            p.face([(a * .86, 3.54 + (b - 3.54) * .90, .019) for a, b in edge], [PAPER * t for t in (.95, .8, 1.05, .9, 1.0, .85, .9, .75, .85, .8, 1.0, .9)], False)
            p.face([(-.38, 1.247, .016), (.38, 1.247, .016), (.38, 1.62, .016), (-.38, 1.80, .016)], [rgb('#2a2a18')] * 2 + [STRIPE * .66] * 2, False)
        if torn:
            edge = [(-.30, 2.02), (-.10, 1.80), (.10, 2.06), (.26, 1.96), (.33, 2.5), (.22, 2.9), (.31, 3.36), (.06, 3.52), (-.12, 3.40), (-.27, 3.55), (-.33, 2.95), (-.22, 2.5)]
            p.face([(a, b, .012) for a, b in edge], [PLASTER * (.5 + .25 * (i % 3)) for i in range(12)], False)
            p.face([(a * .72, 2.68 + (b - 2.68) * .74, .016) for a, b in edge], HOLLOW * .5, False)
            for k in range(7):
                y = 2.10 + k * .165
                if k != 3: p.box((.40 - .05 * (k % 3), .062, .016), (.015 * (k % 2), y, .026), EDGE * (.55 + .1 * (k % 2)), 'DLRB')
            for x0, x1, y0 in ((-.27, -.02, 2.02), (.05, .30, 3.40)):  # paper that curls away and shows its pale back
                curl = [(0, .014), (.20, .06), (.42, .19), (.50, .32), (.42, .39)]
                for (a, z0), (b, z1) in zip(curl, curl[1:]):
                    q = [(x0, y0 - a, z0), (x1, y0 - a - .03, z0), (x1 - .02, y0 - b - .03, z1), (x0 + .02, y0 - b, z1)]
                    p.face(q[::-1], STRIPE * .9, False); p.face(q, LINEN * .55, False)
            for pts in ([(.26, 1.96), (.31, 1.66), (.24, 1.45), (.33, 1.25)], [(-.12, 3.40), (-.05, 3.75), (-.14, 3.95), (-.06, 4.26)]):
                for i, ((a, b), (c, d)) in enumerate(zip(pts, pts[1:])):
                    t0, t1 = .016 - i * .005, .011 - i * .005
                    toward(p, [(a - t0, b, .013), (a + t0, b, .013), (c + t1, d, .013), (c - t1, d, .013)], HOLLOW * .4, (a, b, 1), False)
    return p.build(.25, .4)


INNER = BEND - NARROW  # radius of the wall on the inside of every bend
def corner_in():
    """Panelling and paper bent round the inside of a bend. Origin on the wall in the middle of the bend."""
    p = Piece('corner_in'); p.mat = 'wood'
    def round_(x, y, z): f = x / INNER; r = INNER + z; return (r * math.sin(f), INNER - r * math.cos(f), y)
    n = [-.50, -.38, -.27, -.23, 0, .23, .27, .38, .50]
    for i, t in enumerate((PAPER, STRIPE * .82, ROSE * .42, PAPER * 1.12, PAPER * 1.12, ROSE * .42, STRIPE * .82, PAPER)):
        p.face([round_(n[i], 1.245, .014), round_(n[i + 1], 1.245, .014), round_(n[i + 1], 4.265, .014), round_(n[i], 4.265, .014)], [t * 1.1, t * 1.1, t * .62, t * .62], False)
    for x, w in ((-.245, .42), (.245, .42)):
        f = math.degrees(x / INNER)
        with p.moved((INNER * math.sin(x / INNER), INNER - INNER * math.cos(x / INNER), 0), (0, 0, f)), p.wall():
            p.sweep(rect(w, .78, 0, .675), [(0, 0), (0, .05, 1.2), (-.03, .065, 1.5), (-.055, .032, .6), (-.09, .032, .7), (-.12, .06, 1.4)], PAINT, cap=1.15)
    for k in range(4):
        for x, up in ((0, 0), (-.335, .37), (.335, .37)):
            if up and k == 3: continue
            f = math.degrees(x / INNER)
            with p.moved((INNER * math.sin(x / INNER), INNER - INNER * math.cos(x / INNER), 0), (0, 0, f)), p.wall((0, -.022, 0)): damask(p, 0, 1.62 + k * .75 + up, 1.0 if not up else .62, 1.15 - .14 * k)
    return p.build(.3, .35)


def pilaster():
    p = Piece('pilaster'); p.mat = 'wood'
    path = [(-.19, 0), (-.19, -.11), (.19, -.11), (.19, 0)]
    p.sweep(path, [(.05, 0, 1), (.05, .30, .9), (.02, .35, 1.4), (.02, 1.10, .9), (.06, 1.14, 1.4), (.06, 1.21, 1.2), (0, 1.26, 1.5), (0, 4.20, 1), (.035, 4.25, 1.5), (0, 4.33, 1.2), (0, 4.62, .9), (.07, 4.70, 1.5), (.07, 4.80, 1.3)], PAINT, False)
    with p.wall((0, -.11, 0)):
        p.sweep(rect(.25, .62, 0, .72), [(.0, .02), (-.02, .045, 1.5), (-.05, .022, .7)], PAINT, cap=1.2)
        p.sweep(rect(.24, 2.74, 0, 2.73), [(0, .02), (-.02, .025, 1.5), (-.035, .002, .5)], PAINT, cap=.75)
        for y in (2.73,): p.sweep([(0, y - .13), (.06, y), (0, y + .13), (-.06, y)], [(0, .0), (0, .02, 1.3), (-.02, .035, 1.6)], GOLD, cap=1.2)
        for x, a in ((-.13, 24), (0, 0), (.13, -24)):  # gilded leaves of the capital
            with p.moved((x, 4.36, .0), (-14, 0, a)):
                for s in (-1, 1): p.face([(0, 0, .02), (s * .075, .13, .02), (0, .30, .05)][::s], GOLD * (1.1 if s > 0 else .75))
    # Scrolled bracket under the cornice.
    for x in (-.13,):
        with p.moved((x, 0, 4.80), (90, 0, 90)):
            p.plate([(0, 0), (-.10, 0), (-.17, .05), (-.20, .15), (-.29, .22), (-.345, .33), (-.345, .42), (0, .42)][::-1], .26, PAINT * 1.2, True)
    return p.build(.35, .3)


def window(name, broken=False):
    """Tall arched window onto a pale night, 1.5 clear, with velvet drapes."""
    p = Piece(name); p.mat = 'wood'
    r = random.Random(7 if broken else 3)
    y0, tall = 1.42, 2.95
    hole = arch(1.5, tall, 0, y0, 10)
    with p.wall():
        p.face([(x, y, .010) for x, y in rect(2.06, 3.26, 0, 2.86)], SHADE * .9)
        p.sweep(hole, [(.17, .01), (.17, .10, 1.2), (.10, .15, 1.6), (.03, .11, 1.1), (0, .15, 1.6), (0, .02, .5)], PAINT)
        for z0, d in ((1.30, .27), (1.22, .20)): p.box((1.96 - (.27 - d) * 2, .10, d), (0, z0, d / 2), PAINT * (1.3 if d > .25 else .9), 'D')
        for x in (-.72, .72): p.box((.13, .22, .16), (x, 1.07, .08), TRIM, 'DT')
        with p.moved((0, y0 + tall + .02, .10)): keyhole(p, 0, .02, .85, False)
        p.mat = 'glow-moon'; p.face([(x, y, .018) for x, y in hole], MARBLE, False); p.mat = 'wood'
        # Bare branches against the moon.
        for path in ([(-.75, 1.9), (-.45, 2.35), (-.25, 2.9), (.10, 3.25), (.2, 3.7)], [(-.25, 2.9), (-.40, 3.3), (-.36, 3.75)], [(-.45, 2.35), (.0, 2.5), (.35, 2.4)], [(.10, 3.25), (.45, 3.3), (.66, 3.55)]):
            for i, ((a, b), (c, d)) in enumerate(zip(path, path[1:])):
                t0, t1 = .034 - i * .008, .026 - i * .008
                n = Vector((-(d - b), c - a)).normalized()
                toward(p, [(a + n.x * t0, b + n.y * t0, .024), (a - n.x * t0, b - n.y * t0, .024), (c - n.x * t1, d - n.y * t1, .024), (c + n.x * t1, d + n.y * t1, .024)], NIGHT, (a, b, 1), False)
        firs = [(-.75, 1.42), (.75, 1.42), (.75, 1.86), (.66, 2.02), (.58, 1.80), (.45, 1.95), (.33, 1.74), (.20, 2.10), (.07, 1.72), (-.10, 1.86), (-.24, 1.70), (-.42, 2.18), (-.58, 1.78), (-.75, 1.98)]
        p.face([(a, b, .022) for a, b in firs], NIGHT * 1.3, False)
        for i, x in enumerate((-.75, -.25, .25)):  # panes: dark ones, broken ones
            for j in range(5):
                y = y0 + j * .55
                if r.random() < .22 and not (j == 4 and i != 1): p.face([(x, y, .030), (x + .5, y, .030), (x + .5, min(y + .55, y0 + 2.2 + .55), .030), (x, min(y + .55, y0 + 2.75), .030)], NIGHT * r.uniform(.8, 2.2), False)
        for x in (-.25, .25): p.box((.05, tall - .10, .055), (x, y0 + (tall - .10) / 2, .045), SHADE * 1.3, 'D')
        for j in range(1, 5): p.box((1.5, .04, .045), (0, y0 + j * .55, .040), SHADE * 1.3, 'DLR')
        if broken:
            for shape, c in (([(-.24, 2.0), (-.02, 2.12), (.21, 1.99), (.24, 2.35), (.52, 2.44), (.70, 2.78), (.42, 2.86), (.46, 3.18), (.23, 3.05), (.05, 3.30), (-.06, 2.98), (-.22, 2.90), (-.10, 2.52)], (.2, 2.6)), ([(-.72, 3.10), (-.44, 3.24), (-.28, 3.05), (-.30, 3.55), (-.46, 3.86), (-.60, 3.50), (-.73, 3.58)], (-.5, 3.4))):
                p.face([(a, b, .072) for a, b in shape], NIGHT * .5, False)
                for a, b in shape[::2]:  # cracks running on from the hole
                    far = Vector((a - c[0], b - c[1])).normalized() * .30; n = Vector((-far.y, far.x)) * .045
                    p.face([(a - n.x, b - n.y, .074), (a + far.x, b + far.y, .074), (a + n.x, b + n.y, .074)][::-1], NIGHT * .5, False)
            for x, y, a, long in ((.05, 2.15, 14, 1.95), (-.02, 3.12, -21, 2.0)):  # boards nailed across, one sprung loose
                with p.moved((x, y, .175), (0, -5 if a < 0 else 4, a)):
                    p.box((long, .17, .035), (0, 0, 0), EDGE * .75, 'D')
                    for e in (-1, 1): p.face([(e * long * .44 - .02, -.02, .019), (e * long * .44 + .02, -.02, .019), (e * long * .44 + .02, .02, .019), (e * long * .44 - .02, .02, .019)], HOLLOW, False)
        # Pelmet and drapes.
        p.sweep([(-1.03, 4.26), (1.03, 4.26), (1.03, 4.50), (-1.03, 4.50)], [(0, 0), (0, .24, 1.1), (-.04, .28, 1.5)], PAINT, cap=1.0)
        n = 14
        rows = [p.add([(-1.0 + 2.0 * i / n, y, .20 + .035 * (i % 2)) for i in range(n + 1)], [WINE * (1.25 if i % 2 else .55) for i in range(n + 1)]) for y in (4.27,)]
        rows.append(p.add([(-1.0 + 2.0 * i / n, 4.02 - .10 * abs(math.sin(i / n * PI * 3)), .20 + .035 * (i % 2)) for i in range(n + 1)], [WINE * (1.0 if i % 2 else .45) for i in range(n + 1)]))
        for i in range(n): p.tie((rows[1] + i, rows[1] + i + 1, rows[0] + i + 1, rows[0] + i))
    for w in (-1, 1):
        n, rows = 6, []
        fallen = broken and w > 0
        shape = ((4.2, .52, 1.0, .05), (3.0, .74, 1.0, .05), (2.2, .86, .98, .03), (1.0, .78, 1.02, .05), (.03, .74, 1.05, .06)) if not fallen else ((4.2, .80, 1.0, .03), (3.3, .72, .98, .05), (2.5, .60, .86, .07), (1.7, .72, .90, .05))
        for z, near, far, bulge in shape:
            rows.append(p.add([(w * (near + (far - near) * i / n), -.19 - bulge * (1 if i % 2 else -.4), z - (.25 * (i % 3) if fallen and z < 2 else 0)) for i in range(n + 1)], [WINE * (1.35 if i % 2 else .45) * (.7 + .08 * z) for i in range(n + 1)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                q = (b + i, b + i + 1, a + i + 1, a + i); p.tie(q if w > 0 else q[::-1])
        if not fallen: p.box((.32, .10, .06), (w * .90, -.20, 2.2), GOLD, 'B')
    return p.build(.35, .3, lamps=[((0, -.9, 2.8), np.array([.66, .84, .60]), 1.0, 2.6)])


def gilt(p, w, h, x=0, y=0, z=0):
    with p.moved((x, y, z)): p.sweep(rect(w, h), [(0, 0), (0, .05, .9), (-.03, .085, 1.5), (-.07, .06, 1.0), (-.09, .075, 1.6), (-.12, .03, .7)], GOLD)


def crest(p, x, y, s=1.0):
    for w in (-1, 1):
        p.pipe([(x + w * a * s, y + b * s, .05) for a, b in ((0, .02), (.10, .10), (.22, .06), (.26, -.02), (.20, -.03))], lambda t: .035 * s * (1 - .6 * t), GOLD * 1.2, 4)
    p.plate([(x + a * s, y + b * s) for a, b in ((-.07, -.02), (.07, -.02), (.09, .10), (0, .20), (-.09, .10))], .07, GOLD * 1.1)


def portrait():
    """A guest without a face: only the keyhole."""
    p = Piece('portrait'); p.mat = 'wood'
    with p.wall((0, -.02, 3.02)):
        with p.moved(rot=(0, 0, 3)):
            w, h = 1.16, 1.56
            gilt(p, w, h); crest(p, 0, h / 2, 1.0)
            back = [rgb('#1a2a28'), rgb('#1a2a28'), rgb('#5a4a34'), rgb('#40382c')]
            a, b = w / 2 - .11, h / 2 - .11
            p.face([(-a, -b, .03), (a, -b, .03), (a, b, .03), (-a, b, .03)], back, False)
            coat = [(-a, -b), (a, -b), (a * .92, -.32), (.27, -.10), (.11, .02), (-.11, .02), (-.27, -.10), (-a * .92, -.32)]
            p.face([(x, y, .036) for x, y in coat], [rgb('#120e10'), rgb('#120e10'), rgb('#2c2428'), rgb('#4a3a3c'), rgb('#2c2428'), rgb('#4a3a3c'), rgb('#5a474a'), rgb('#2c2428')], False)
            p.face([(-.09, .02, .041), (0, -.30, .041), (.09, .02, .041)], LINEN * .9, False)
            for w in (-1, 1): p.face([(0, -.08, .046), (w * .07, -.12, .046), (w * .07, -.04, .046)][::w], WINE * .7, False)
            p.face([(q[0] * .82, .20 + q[1] * 1.08, .045) for q in disc(.205, 12)], [rgb('#a88a68') * (.55 + .5 * (math.cos(i / 12 * math.tau + 2.2) * .5 + .5)) for i in range(12)], False)
            hair = [(.19, .22), (.17, .36), (.06, .46), (-.08, .46), (-.19, .36), (-.19, .20), (-.13, .33), (0, .37), (.13, .33)]
            p.face([(x, y, .05) for x, y in hair], rgb('#1c1210'), False)
            p.face([(.05 * math.cos(q), .24 + .05 * math.sin(q), .055) for q in (math.radians(k) for k in range(-60, 241, 50))] + [(-.045, .08, .055), (.045, .08, .055)], HOLLOW * .2, False)
            p.box((.30, .07, .02), (0, -h / 2 + .055, .085), GOLD * 1.3, 'D')
    return p.build(.3, .35)


def landscape():
    """The hotel on its hill at night, hanging askew."""
    p = Piece('landscape'); p.mat = 'wood'
    with p.wall((0, -.02, 2.92)):
        with p.moved(rot=(0, 0, -13)):
            w, h = 1.72, 1.12
            gilt(p, w, h)
            a, b = w / 2 - .11, h / 2 - .11
            p.face([(-a, -b, .03), (a, -b, .03), (a, b, .03), (-a, b, .03)], [rgb('#5c5638'), rgb('#7a6c40'), rgb('#16241c'), rgb('#1e2e24')], False)
            p.face([(.42 + q[0], .24 + q[1], .034) for q in disc(.11, 12)], rgb('#d8dcd0'), False)
            hill = [(-a, -b), (a, -b), (a, -.22), (.3, -.08), (-.1, .0), (-.45, -.06), (-a, -.25)]
            p.face([(x, y, .038) for x, y in hill], [rgb('#0c1410'), rgb('#0c1410'), rgb('#22342c'), rgb('#2c4036'), rgb('#22342c'), rgb('#1a2a24'), rgb('#14201c')], False)
            for x, y, ww, hh in ((-.22, -.05, .40, .20), (-.36, -.05, .10, .36), (-.10, -.05, .12, .30)):
                p.face([(x - ww / 2, y, .043), (x + ww / 2, y, .043), (x + ww / 2, y + hh, .043), (x, y + hh + .09, .043), (x - ww / 2, y + hh, .043)], rgb('#0a0b10'), False)
            for x, y in ((-.36, .16), (-.22, .02), (-.28, .02), (-.10, .10), (-.16, .02)): p.face([(q[0], q[1], .048) for q in rect(.028, .05, x, y)], rgb('#ffb454'), False)
    return p.build(.3, .35)


def frame_fallen():
    """A big frame that dropped to the skirting and leans there, its canvas ripped."""
    p = Piece('frame_fallen'); p.mat = 'wood'
    with p.moved((0, -.36, .02), (77, 0, 0)), p.moved(rot=(0, 0, 5)):
        w, h = 1.5, 1.2
        with p.moved((0, .64, 0)):
            gilt(p, w, h)
            a, b = w / 2 - .11, h / 2 - .11
            tear = [(-.30, -.30), (.02, -.12), (.30, -.36), (.20, .02), (.34, .26), (-.02, .12), (-.26, .30), (-.18, .0)]
            ring = [(-a, -b), (0, -b), (a, -b), (a, 0), (a, b), (0, b), (-a, b), (-a, 0)]
            for i in range(8):
                j = (i + 1) % 8
                p.face([(*ring[i], .03), (*ring[j], .03), (*tear[j], .05), (*tear[i], .05)], [rgb('#30403c'), rgb('#4a4434'), rgb('#6a5a3c'), rgb('#3c3a30')], False)
            p.face([(x, y, .012) for x, y in rect(1.2, .9)], HOLLOW * .3, False)
            for i in (1, 3, 5): p.face([(*tear[i], .05), (tear[i][0] * 2.2 + .05, tear[i][1] * 2 - .05, .14), (tear[(i + 1) % 8][0] * .8, tear[(i + 1) % 8][1] * .8, .05)], LINEN * .6, False); p.face([(*tear[i], .05), (tear[i][0] * 2.2 + .05, tear[i][1] * 2 - .05, .14), (tear[(i + 1) % 8][0] * .8, tear[(i + 1) % 8][1] * .8, .05)][::-1], LINEN * .4, False)
            for x in (-.75, .75): p.box((.02, h, .05), (x, 0, .0), GOLD * .5, 'TD')
    r = random.Random(5)
    for k in range(14):
        x, y, s = r.uniform(-.8, .8), r.uniform(-.75, -.42), r.uniform(.04, .11); a = r.uniform(0, 6)
        p.face([(x + s * math.cos(a + q), y + s * math.sin(a + q), .022 + .02 * (q > 1)) for q in (0, 2.2, 3.9)], rgb('#aeb8a4'), False)
    return p.build(.3, .35)


def console():
    """Half-round marble console with a mirrorless vase of dead roses."""
    p = Piece('console'); p.mat = 'wood'
    curve_ = [(-.62, 0), (-.60, -.14), (-.42, -.31), (-.16, -.39), (.16, -.39), (.42, -.31), (.60, -.14), (.62, 0)]
    p.sweep(curve_, [(-.10, .62, .6), (-.05, .66, .9), (-.05, .80, 1.1), (-.01, .82, 1.5), (-.01, .84, .8)], WOOD, False)
    p.sweep(curve_, [(-.02, .84), (.01, .855, 1.2), (.01, .885, 1.4), (-.02, .90, 1.2)], MARBLE * .8, False)
    p.face([(x * .97, y * .95, .90) for x, y in curve_], MARBLE * .85)
    for x in (-.42, .42):
        s = 1 if x > 0 else -1
        p.pipe(curve([(x, -.24, .70), (x + s * .07, -.30, .52), (x, -.22, .25), (x + s * .03, -.27, .05), (x + s * .09, -.33, .035)], 2), lambda t: .055 - .03 * math.sin(t * 2.4), WOOD * 1.2, 5)
        p.pipe([(x, -.24, .28), (0, -.12, .20)], .022, WOOD, 4)
    with p.wall((0, -.36, .73)): keyhole(p, 0, 0, .36, False)
    with p.moved((.02, -.18, .90)):
        p.turn([(.05, 0), (.075, .015, 1.3), (.035, .05), (.085, .16, 1.3), (.075, .25), (.035, .31), (.055, .36, 1.5), (.03, .36, .3)], NAVY * 1.8, 9)
        r = random.Random(2)
        for k in range(6):
            a = k / 6 * math.tau + .3; q = r.uniform(.12, .24); top = Vector((q * math.cos(a), q * .55 * math.sin(a), r.uniform(.55, .78)))
            p.pipe([(0, 0, .34), (top.x * .4, top.y * .4, .52), top], .008, rgb('#3a3a24'), 3)
            with p.moved(top): p.turn([(0, -.04), (.045, -.01, .8), (.035, .035, 1.3), (0, .03, .5)], rgb('#5a1a1c') * r.uniform(.6, 1.4), 5)
    return p.build(.35, .3)


def statue():
    """Head and shoulders sculpted as one skin; a keyhole where the face should be."""
    m = lib.MATS['wood']
    parts = [ball('a', m, (0, 0, .50), (.115, .135, .155), 3), ball('b', m, (0, -.03, .43), (.085, .10, .10), 2), tube('c', m, [(0, .02, .14), (0, 0, .28), (0, -.01, .42)], lambda t: .085 - .02 * t, 10), ball('d', m, (0, .02, .10), (.27, .125, .13), 3),
             ball('e', m, (0, -.03, .02), (.20, .11, .12), 2), ball('f', m, (0, -.137, .47), (.02, .028, .04), 2), ball('g', m, (0, .10, .56), (.08, .08, .07), 2), torus('h', m, .115, .03, (0, .015, .56), (18, 0, 0), 14, 6, (1, 1.1, 1)), torus('i', m, .15, .035, (0, -.02, .16), (28, 0, 0), 14, 6, (1.15, .85, 1))]
    return goo(parts, .022, 440, [((0, 0, -.02), (0, 0, -1))], 3)


def set_bust(p):
    """The marble bust on whatever is under p.at."""
    points, faces, _ = statue()
    def tone(q):
        return MARBLE * (.8 + .35 * noise.noise(q * 6))
    first = p.add(points, [tone(q) for q in points])
    for f in faces: p.tie([first + i for i in f])
    with p.wall((0, -.158, .50)):
        p.face([(.040 * math.cos(q), .02 + .040 * math.sin(q), 0) for q in (math.radians(k) for k in range(-60, 241, 50))] + [(-.035, -.085, .006), (.035, -.085, .006)], HOLLOW * .1, False)
    p.turn([(.13, -.10, .8), (.14, -.07, 1.2), (.08, -.03, 1.0), (.09, .0, 1.2)], MARBLE * .7, 10)


PLINTH = [(.24, 0, .9), (.24, .10, 1.1), (.20, .13, 1.4), (.155, .18, .8), (.145, .95, 1), (.17, 1.0, 1.4), (.22, 1.06, 1.0), (.22, 1.13, 1.3), (0, 1.13, 1.1)]


def bust():
    p = Piece('bust'); p.mat = 'wood'
    with p.moved((0, -.26, 0)):
        p.turn(PLINTH, rgb('#5e5148'), 12, flute=.0)
        with p.moved((0, 0, 1.23)): set_bust(p)
    return p.build(.3, .3)


def bust_fallen():
    p = Piece('bust_fallen'); p.mat = 'wood'
    with p.moved((-.70, -.25, .235), (0, 90, 4)): p.turn([(0, 0, .5)] + PLINTH, rgb('#5e5148'), 12)
    with p.moved((.86, -.33, .15), (-58, 24, 30)): set_bust(p)
    r = random.Random(6)
    for k in range(9): p.box((r.uniform(.04, .12), r.uniform(.04, .10), r.uniform(.03, .07)), (r.uniform(.35, 1.1), r.uniform(-.62, -.12), .03), MARBLE * r.uniform(.5, .9), 'D')
    return p.build(.3, .3)


def guide_lamp():
    """Gas lantern with an amber flame, 2.5 m up, reaching 0.5 m from the wall."""
    p = Piece('guide_lamp'); p.mat = 'brass'
    with p.wall((0, 0, 2.62)):
        p.sweep([(a * 1.5, b * 1.7) for a, b in ((0, -.17), (.09, -.10), (.12, .04), (.08, .14), (0, .17), (-.08, .14), (-.12, .04), (-.09, -.10))], [(0, 0), (0, .03, 1.2), (-.03, .05, 1.4)], GOLD, cap=.8)
    p.pipe(curve([(0, -.03, 2.50), (0, -.22, 2.36), (0, -.42, 2.44), (0, -.46, 2.60)], 2), .024, GOLD, 4)
    p.pipe(curve([(0, -.03, 2.76), (0, -.16, 2.70), (0, -.20, 2.56), (0, -.12, 2.52)], 1), .017, GOLD, 3)
    with p.moved((0, -.46, 2.60)):
        p.turn([(.03, 0), (.13, .06, 1.2), (.10, .09)], GOLD, 6)
        p.turn([(.225, .53, .9), (.12, .66, 1.3), (.05, .72), (.0, .84, 1.5)], GOLD, 6)
        p.turn([(.10, .52, .5), (.21, .52, .6)], GOLD, 6)
        for k in range(6):
            a = k / 6 * math.tau; c, s = math.cos(a), math.sin(a)
            p.pipe([(.12 * c, .12 * s, .08), (.205 * c, .205 * s, .53)], .011, GOLD * .9, 3)
        p.mat = 'glow-guide'
        p.turn([(.05, .10), (.165, .44), (.10, .51)], MARBLE, 6)
    return p.build(.3, .4)


def endwall():
    """The wall round a door opening of 2.4 x 3.5, flat where the game sets its casing."""
    p = Piece('endwall'); p.mat = 'wood'
    f, w = -.12, DOORS
    with p.wall((0, f, 0)):
        for s in (-1, 1):
            for x0, x1, y0, y1, tone in ((1.2, 1.62, 0, 3.5, SHADE), (1.62, w, 0, 1.24, SHADE), (1.62, w, 1.24, 3.5, PAPER)): p.face(mir([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], s), tone)
            for x in (1.88, 2.38):
                p.sweep(rect(.40, .78, s * x, .675), RAISED[:5], PAINT, cap=1.1)
                p.sweep(arch(.42, 2.75, s * x, 1.36, 6, .21), [(0, 0), (0, .03, 1.4), (-.03, .035, 1.5), (-.05, .008, .6)], TRIM); p.face([(a, b, .008) for a, b in arch(.32, 2.65, s * x, 1.41, 6, .16)], STRIPE * .8)
                for k in range(3): damask(p, s * x, 1.85 + k * .72, .62, 1.0)
        p.face([(-w, 3.5, 0), (w, 3.5, 0), (w, 5.57, 0), (-w, 5.57, 0)], SHADE * 1.1)
    for a, b in ((-w, -1.62), (1.62, w)):
        for prof in ([(.05, 0), (.05, .22), (.0, .26, 1.5)], [(0, 1.09), (.06, 1.14, 1.5), (.06, 1.20, 1.3), (0, 1.24)]): p.sweep([(a, f), (b, f)], prof, PAINT, False)
    p.sweep([(-w, f), (w, f)], [(0, 4.84), (.05, 4.88, 1.2), (.05, 4.97, 1.0), (.16, 5.19, 1.3), (.2, 5.21, 1.4), (.2, 5.33, 1.2), (0, 5.34)], CREAM * .8, False)
    for x in (-1.2, 1.2):
        s = 1 if x > 0 else -1
        p.face([(x, f, 0), (x, 0, 0), (x, 0, 3.5), (x, f, 3.5)][::-s], SHADE)
    p.face([(-1.2, f, 3.5), (1.2, f, 3.5), (1.2, 0, 3.5), (-1.2, 0, 3.5)][::-1], SHADE)
    return p.build(.4, .3)


def crown():
    """Sunburst over the exit: amber glass between gilded rays."""
    p = Piece('crown'); p.mat = 'brass'
    with p.wall((0, -.12, 4.18)):
        n, R0, R1 = 10, .42, 1.62
        up = .62
        ray = lambda a, r: (r * math.cos(a), r * math.sin(a) * up)
        ring = lambda r: [ray(k / 20 * PI, r) for k in range(21)]
        for r, t in ((R1, .06), (R0, .05)):
            a, b = ring(r + t), ring(r - t)
            for k in range(20):
                p.face([(*b[k], .09), (*a[k], .09), (*a[k + 1], .09), (*b[k + 1], .09)], GOLD * 1.2)
                p.face([(*a[k], 0), (*a[k + 1], 0), (*a[k + 1], .09), (*a[k], .09)][::-1], GOLD * .7)
        for k in range(n + 1):
            a = k / n * PI; c, s = -math.sin(a), math.cos(a) * 1
            (x0, y0), (x1, y1) = ray(a, R0), ray(a, R1)
            t = .022
            p.face([(x0 - c * t, y0 - s * t, .10), (x1 - c * t, y1 - s * t, .10), (x1 + c * t, y1 + s * t, .10), (x0 + c * t, y0 + s * t, .10)], GOLD * 1.3)
        p.box((3.42, .07, .13), (0, -.03, .065), GOLD, 'D')
        with p.moved((0, .11, .06)): keyhole(p, 0, .0, .8, False)
        p.mat = 'glow-guide'
        for k in range(n):
            a, b = (k + .10) / n * PI, (k + .90) / n * PI
            p.face([(*ray(a, R0 + .05), .05), (*ray(a, R1 - .07), .05), (*ray((a + b) / 2, R1 - .06), .05), (*ray(b, R1 - .07), .05), (*ray(b, R0 + .05), .05)], MARBLE, False)
    return p.build(.3, .4)


# ---------------------------------------------------------------- one skin over several shapes
def goo(shapes, voxel, faces, cuts, smooth=5):
    """Melts shapes into one skin and cuts it flat where it meets walls, floor or ceiling. Returns points, faces and a tree."""
    obj = fuse(shapes, 'goo', voxel, smooth, faces)
    bm = bmesh.new(); bm.from_mesh(obj.data)
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, clear_outer=True)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=list(bm.edges))
    bm.verts.ensure_lookup_table(); bm.normal_update()
    points = [v.co.copy() for v in bm.verts]; loops = [[v.index for v in f.verts] for f in bm.faces]
    bm.verts.index_update(); loops = [[v.index for v in f.verts] for f in bm.faces]
    bm.free(); bpy.data.objects.remove(obj)
    return points, loops, BVHTree.FromPolygons(points, loops)


# ---------------------------------------------------------------- doors across the hall, the key board, servants' bells
CLEAR, ARCH_DEEP, PIN = 1.2, .17, -.20  # half the clear width; half the depth of the arch; where the hinges stand before its middle
SPRING, RISE = 2.70, .75  # height of the straight sides, rise of the arch
THICK, OPEN, LEAF_OUT, BOLT_DROP = .055, 163, .76, .16  # leaf; degrees it stands open; how far an open leaf reaches from the middle of the arch
def over(x, less=0.0): return SPRING - less + (RISE) * math.sqrt(max(0, 1 - (x / CLEAR) ** 2))


def nail(p, x, y, z, r=.016, tone=1.0):
    with p.moved((x, y, z)): p.turn([(r, 0, .9), (0, r * .75, 1.5)], GOLD * tone, 5)


def mirror(p):
    p.points = [Vector((-q.x, q.y, q.z)) for q in p.points]; p.faces = [f[::-1] for f in p.faces]
    return p


def quilt(p, x0, x1, y0, less, z, rich, studs):
    """Green baize buttoned down with brass nails, as on the doors to the service stairs. The upper edge follows the arch."""
    nu, nv = 6, 14
    p.mat = 'baize'
    def at(i, j): x = x0 + (x1 - x0) * i / nu; return x, y0 + (over(CLEAR - x, less) - y0) * j / nv
    def deep(i, j): return i in (0, nu) or j in (0, nv) or (i + j) % 2 == 0
    rows = [p.add([(*at(i, j), z if deep(i, j) else z + .030) for i in range(nu + 1)], [BAIZE * rich * ((.62 if i % nu and j % nv else .85) if deep(i, j) else 1.18) for i in range(nu + 1)]) for j in range(nv + 1)]
    for a, b in zip(rows, rows[1:]):
        j = rows.index(a)
        for i in range(nu):  # the folds run from nail to nail, so the cloth stands up in diamonds
            q = (a + i, a + i + 1, b + i + 1, b + i)
            for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 == 0 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])): p.tie(f)
    p.mat = 'brass'
    for j in range(1, nv):
        for i in range(1, nu):
            if deep(i, j): nail(p, *at(i, j), z - .002, .019)
    if studs:  # a row of nails round the edge
        run = [at(0, j) for j in range(nv + 1)] + [at(i, nv) for i in range(1, nu + 1)] + [at(nu, j) for j in range(nv - 1, -1, -1)] + [at(i, 0) for i in range(nu - 1, 0, -1)]
        for (a, b), (c, d) in zip(run, run[1:] + run[:1]):
            n = max(1, round(math.dist((a, b), (c, d)) / .12))
            for k in range(n): nail(p, a + (c - a) * k / n, b + (d - b) * k / n, z - .002, .013)


def leaf(name, right):
    """One leaf, drawn shut with its hinge at the origin, then turned to where it stands open. The side with the bolt looks at whoever
    comes from the entrance while it is open, and at whoever has shut it behind him."""
    p = Piece(name); p.mat = 'wood'
    wide = CLEAR - .003
    n = 8
    edge = [(.004, .014), (wide, .014)] + [(x, over(CLEAR - x, .012)) for x in (wide + (.004 - wide) * k / n for k in range(n + 1))]  # x from the hinge, y up
    with p.moved((0, THICK + .005, 0)), p.wall(rot=180):  # the side with the bolt
        p.face([(x, y, 0) for x, y in edge], SHADE * 1.2)
        quilt(p, .085, wide - .115, .40, .085, .004, 1.0, True)
        p.mat = 'brass'
        p.sweep(rect(wide - .17, .24, wide / 2 - .005, .185), [(0, 0), (0, .006, .8), (-.012, .010, 1.4)], GOLD, cap=1.0)  # kicking plate
        for x in (.10, wide - .11):
            for y in (.09, .28): nail(p, x, y, .010, .010, 1.2)
        x = wide - .145 if not right else wide - .27
        p.sweep(rect(.085, .42, x, 1.24), [(0, .02), (0, .036, .8), (-.012, .042, 1.4)], GOLD, cap=1.0)  # finger plate with a ring
        with p.moved((x, 1.22, .045)):
            p.turn([(.022, 0), (.018, .022, 1.3), (0, .028, 1.4)], GOLD, 7)
            p.pipe([(.048 * math.sin(a), -.048 + .048 * math.cos(a), .016) for a in (k / 10 * math.tau for k in range(11))], .008, GOLD * 1.1, 4)
        if right:  # guides of the bolt
            for y in (.34, .92, 1.72): p.box((.085, .055, .012), (wide - .105, y, .010), GOLD * .8, 'D'); p.box((.062, .036, .052), (wide - .105, y, .036), GOLD, 'D')
    p.mat = 'wood'
    with p.moved((0, .005, 0)), p.wall():  # the side that lies against the arch
        p.face([(-x, y, 0) for x, y in reversed(edge)], SHADE * 1.1)
        with Within(p, Matrix.Diagonal((1, 1, 1, 1))): quilt_back(p, wide)
    p.mat = 'wood'
    for (a, b), (c, d) in zip(edge, edge[1:] + edge[:1]):  # the four edges
        p.face([(-a, THICK + .005, b), (-c, THICK + .005, d), (-c, .005, d), (-a, .005, b)], TRIM * .8)
    if right: p.box((.050, .012, SPRING + RISE - .09), (-wide + .010, -.001, (SPRING + RISE - .05) / 2), TRIM, 'B')  # covers the joint
    p.mat = 'brass'
    for z in (.38, 1.45, 2.45):
        with p.moved((0, 0, z)): p.turn([(0, -.09), (.017, -.085, .8), (.017, .085, 1.1), (0, .10, 1.5)], GOLD, 7)
        p.box((.13, .006, .10), (-.075, THICK + .008, z), GOLD * .9, 'F')
    turn_ = Matrix.Rotation(math.radians(OPEN), 4, 'Z')
    p.points = [turn_ @ q for q in p.points]
    if os.environ.get('LOOK'):
        for f in p.faces:
            if len(set(f)) != len(f): print('ODD FACE', f)
    return (p if right else mirror(p)).build(.35, .34)


def quilt_back(p, wide):
    """The plain side: baize, two crossed bands of nails."""
    p.mat = 'baize'
    pts = [(-(wide - .09), .12), (-.09, .12)] + [(-x, over(CLEAR - x, .09)) for x in (.09 + (wide - .18) * k / 7 for k in range(8))]
    p.face([(x, y, .010) for x, y in pts], [BAIZE * (.7 + .06 * (k % 3)) for k in range(len(pts))])
    p.mat = 'brass'
    for k in range(9):
        t = (k + .5) / 9
        for a, b in ((.16, wide - .16), (wide - .16, .16))[:1 if k == 4 else 2]: nail(p, -(a + (b - a) * t), .5 + 2.1 * t, .010, .018)


def bolt():
    """The big brass bolt that drops into the floor. Origin at its knob; it slides straight down by BOLT_DROP."""
    p = Piece('bolt'); p.mat = 'brass'
    with p.wall(rot=180):
        for a, b, w in ((-.90, .66, .034),): p.box((w, b - a, .030), (0, (a + b) / 2, 0), GOLD * 1.15, '')
        with p.moved((0, -.90, 0), (90, 0, 0)): p.turn([(.017, 0, 1), (.010, .05, 1.2), (0, .055, 1.2)], GOLD, 6)
        with p.moved((0, 0, .012)): p.turn([(.030, 0, .8), (.026, .012, 1.3), (.014, .020), (.014, .045), (.034, .060, 1.2), (.040, .080, 1.4), (.030, .102, 1.5), (0, .110, 1.6)], GOLD * 1.1, 10)
        for y in (-.16, .16): p.box((.046, .024, .040), (0, y, 0), GOLD * 1.2, '')
    turn_ = Matrix.Rotation(math.radians(OPEN), 4, 'Z')
    p.points = [turn_ @ q for q in p.points]
    return p.build(.12, .5)


def crossdoor():
    """A gilt arch across the hall, filled up to walls and ceiling, with two baize leaves folded back toward the entrance."""
    p = Piece('crossdoor'); p.mat = 'wood'
    n, out, top = 12, NARROW + .02, 5.2
    arc = [(CLEAR * math.cos(k / n * PI), SPRING + RISE * math.sin(k / n * PI)) for k in range(n + 1)]  # from right to left
    for back in (0, 1):
        with p.moved(rot=(0, 0, 180 * back)), p.wall((0, -ARCH_DEEP, 0)):
            p.mat = 'wood'
            for s in (-1, 1):
                for y0, y1, tone in ((0, 1.24, SHADE), (1.24, SPRING, PAINT * .75)): p.face(mir([(CLEAR, y0, 0), (out, y0, 0), (out, y1, 0), (CLEAR, y1, 0)], s), [tone * .8, tone * .8, tone, tone])
                p.face(mir([(CLEAR, SPRING, 0), (out, SPRING, 0), (out, top, 0), (CLEAR, top, 0)], s), PAINT * .75)
            for (a, b), (c, d) in zip(arc, arc[1:]): p.face([(c, d, 0), (a, b, 0), (a, top, 0), (c, top, 0)], PAINT * .75)
            p.box((2 * out, .07, .05), (0, 4.34, .025), TRIM * 1.1, 'BLR')
            p.box((2 * out, .10, .09), (0, 5.02, .045), CREAM * .8, 'BLR'); p.box((2 * out, .05, .05), (0, 4.90, .025), TRIM, 'BLR')
            for s in (-1, 1):
                p.sweep(rect(1.45, .34, s * 1.52, 4.62), RAISED[:5], PAINT, cap=1.1)
                if back:  # panelling that goes on from the walls; in front the open leaves cover it
                    x = s * 1.83
                    p.sweep(rect(.74, .78, x, .675), [(0, 0), (0, .03, 1.2), (-.03, .045, 1.5), (-.055, .012, .6), (-.10, .012, .7), (-.15, .04, 1.4)], PAINT, cap=1.15)
                    p.sweep(rect(.74, 2.62, x, 2.68), [(0, 0), (0, .02, 1.4), (-.025, .03, 1.6), (-.05, .006, .6)], TRIM, cap=False); p.face([(a, b, .006) for a, b in rect(.64, 2.52, x, 2.68)], STRIPE * .8)
                    for k in range(3): damask(p, x, 1.92 + k * .75, .95, 1.0)
            for y0, y1, d in ((0, .20, .024 if not back else .06), (1.15, 1.20, .024 if not back else .06)):
                for s in (-1, 1): p.box((out - CLEAR - .17, y1 - y0, d), (s * (CLEAR + .17 + out) / 2, (y0 + y1) / 2, d / 2), SHADE * 1.2 if not y0 else TRIM * 1.2, 'BDLR')
            p.mat = 'brass'
            path = [(CLEAR, 0), *arc, (-CLEAR, 0)]
            d = 1 if not back else 2.6
            p.sweep(path, [(0, 0), (0, .020 * d, 1.0), (.03, .026 * d, 1.5), (.07, .012 * d, .8), (.11, .020 * d, 1.4), (.15, .022 * d, 1.1), (.17, 0, .8)], GOLD, False)
            for k in range(11):  # beads round the arch
                a = (k + .5) / 11 * PI; nail(p, (CLEAR + .07) * math.cos(a), SPRING + (RISE + .07) * math.sin(a), .012 * d, .030, 1.1)
            p.mat = 'wood'; keyhole(p, 0, SPRING + RISE + .33, 1.15)
    p.mat = 'brass'
    rim = [(CLEAR, 0), *arc, (-CLEAR, 0)]
    for (a, b), (c, d) in zip(rim, rim[1:]):  # the inside of the arch
        toward(p, [(a, -ARCH_DEEP, b), (a, ARCH_DEEP, b), (c, ARCH_DEEP, d), (c, -ARCH_DEEP, d)], GOLD * .62, (0, 0, 1.6))
    lip = [(CLEAR - .045, 0)] + [((CLEAR - .045) * math.cos(k / n * PI), SPRING + (RISE - .045) * math.sin(k / n * PI)) for k in range(n + 1)] + [(-CLEAR + .045, 0)]
    for (a, b), (c, d), (a2, b2), (c2, d2) in zip(rim, rim[1:], lip, lip[1:]):  # the edge the shut leaves lie against
        p.face([(a, -.125, b), (c, -.125, d), (c2, -.125, d2), (a2, -.125, b2)], GOLD * .5)
        p.face([(a2, .06, b2), (c2, .06, d2), (c, .06, d), (a, .06, b)], GOLD * .5)
        toward(p, [(a2, -.125, b2), (a2, .06, b2), (c2, .06, d2), (c2, -.125, d2)], GOLD * .8, (0, 0, 1.6))
    p.box((2 * CLEAR, .20, .026), (0, -.10, .015), GOLD * .8, 'DLR')  # threshold
    arch_ = p.build(.35, .34)
    parts_ = {'crossdoor': arch_, 'leaf_left': leaf('leaf_left', False), 'leaf_right': leaf('leaf_right', True), 'bolt': bolt()}
    for name, s in (('leaf_left', -1), ('leaf_right', 1)): parts_[name].parent, parts_[name].location = arch_, (s * CLEAR, PIN, 0)
    knob = Matrix.Rotation(math.radians(OPEN), 4, 'Z') @ Vector((-(CLEAR - .003 - .105), THICK + .005 + .040, 1.12))
    parts_['bolt'].parent, parts_['bolt'].location = parts_['leaf_right'], knob
    return parts_


def keyboard():
    """The porter's key board, 1.6 x 1.1: forty hooks, all of them empty, and the master key in the middle. Origin in the middle of its back."""
    p = Piece('keyboard'); p.mat = 'wood'
    with p.wall():
        p.sweep(rect(1.6, 1.1), [(0, 0, .8), (0, .035, 1.0), (-.015, .055, 1.5), (-.045, .060, 1.2), (-.065, .040, .8), (-.080, .030, 1.4), (-.085, .016, .6)], WOOD * 1.1)
        p.mat = 'baize'; p.face([(x, y, .016) for x, y in rect(1.432, .932)], [BAIZE * .62, BAIZE * .62, BAIZE * .85, BAIZE * .85])
        for s in (-1, 1):
            for row in range(4):
                y = .355 - row * .225
                p.mat = 'wood'; p.box((.590, .050, .016), (s * .425, y, .024), EDGE * .9, 'B')
                p.mat = 'brass'
                for col in range(5):
                    x = s * (.200 + .1125 * col)
                    p.face([(x + .021 * math.cos(a), y + .052 + .021 * math.sin(a), .020) for a in (k / 6 * math.tau for k in range(6))], GOLD * (1.2 if (row + col) % 3 else .9), False)  # number disc, left blank
                    p.pipe([(x, y + .004, .030), (x, y - .004, .058), (x, y - .034, .064), (x, y - .038, .082), (x, y - .020, .090)], .0055, GOLD * 1.15, 3)
        p.mat = 'brass'
        p.sweep([(a * 1.35, b * 1.06 - .02) for a, b in ((0, -.36), (.075, -.24), (.105, .02), (.085, .26), (.045, .36), (0, .42), (-.045, .36), (-.085, .26), (-.105, .02), (-.075, -.24))], [(0, .016), (0, .024, .8), (-.012, .030, 1.5), (-.024, .022, .7)], GOLD * .9)
        p.mat = 'baize'; p.face([(a * 1.16, b * .99 - .02, .0225) for a, b in ((0, -.36), (.075, -.24), (.105, .02), (.085, .26), (.045, .36), (0, .42), (-.045, .36), (-.085, .26), (-.105, .02), (-.075, -.24))], rgb('#12140e')); p.mat = 'brass'
        p.pipe([(0, .262, .020), (0, .258, .075), (0, .235, .098), (0, .250, .122), (0, .275, .124)], .011, GOLD * 1.2, 5)  # the big hook
        with p.moved((0, .30, .022)): p.turn([(.040, 0), (.034, .010, 1.4), (0, .014, 1.2)], GOLD, 9)
        # A brass lamp over the board.
        for x in (-.26, .26): p.pipe(curve([(x, .545, .020), (x, .62, .045), (x, .665, .12), (x, .635, .19)], 2), .010, GOLD, 4)
        p.pipe([(-.36, .640, .185), (.36, .640, .185)], .034, GOLD * .9, 7)
        p.mat = 'glow-guide'; p.box((.62, .012, .036), (0, .606, .185), MARBLE, 'T')
    board = p.build(.16, .4, lamps=[((0, -.30, .60), np.array([1.5, 1.0, .5]), .9, 1.3)])
    k = Piece('master'); k.mat = 'brass'
    with k.wall():  # hangs from its bow; the origin is where the bow lies on the hook
        k.pipe([(.062 * math.cos(a), -.064 + .070 * math.sin(a), 0) for a in (q / 14 * math.tau for q in range(15))], .0125, GOLD * 1.2, 6)
        for a in (210, 330): k.pipe([(.060 * math.cos(math.radians(a)), -.064 + .068 * math.sin(math.radians(a)), 0), (0, -.064, 0)], .008, GOLD * 1.1, 4)
        k.pipe([(0, -.134, 0), (0, -.064, 0)], .009, GOLD * 1.1, 4)
        with k.moved((0, -.064, -.006)): k.turn([(.022, 0), (.020, .014, 1.4), (0, .018, 1.5)], GOLD, 8)
        with k.moved((0, -.140, 0), (90, 0, 0)):  # shank, pointing down
            k.turn([(.016, 0), (.026, .008, 1.4), (.026, .022, 1.1), (.016, .030), (.022, .042, 1.4), (.013, .052), (.012, .270), (.019, .276, 1.4), (.019, .290), (.012, .296), (.012, .335), (0, .345, 1.2)], GOLD * 1.1, 9)
        bit = [(.008, -.352), (.074, -.352), (.074, -.374), (.052, -.374), (.052, -.388), (.090, -.388), (.090, -.408), (.052, -.408), (.052, -.422), (.080, -.422), (.080, -.446), (.008, -.446)]
        with k.moved((0, 0, -.007)): k.plate(bit, .014, GOLD * 1.1, True)
    master = k.build(.05, .5)
    master.parent, master.location = board, (0, -.110, .262)
    return {'keyboard': board, 'master': master}


def ringer(p, s=1.0, n=10):
    """A servants' bell on its coiled spring. Drawn on the wall: x right, y up, z out; hangs from (0, 0, 0)."""
    p.mat = 'brass'
    p.sweep([(a * s, b * s) for a, b in ((0, -.10), (.045, -.05), (.05, .05), (0, .10), (-.05, .05), (-.045, -.05))], [(0, 0), (0, .012 * s, .9), (-.008 * s, .018 * s, 1.4)], GOLD * .9, cap=1.0)
    coil = []
    for k in range(13):  # flat spring: out of the plate, once round itself, and down to the bell
        t = k / 12; a = math.radians(-90 + 400 * t); r = .030 + .070 * t
        coil.append((0, (.085 + r * math.sin(a)) * s, (.085 + r * math.cos(a)) * s))
    end = coil[-1]
    path = [(0, .02 * s, .012 * s), (0, .035 * s, .06 * s), *coil, (0, .035 * s, .215 * s), (0, -.03 * s, .225 * s)]
    p.pipe(path, .0085 * s, rgb('#6a5a3a'), 4)
    with p.moved((0, -.03 * s, .225 * s), (-90, 0, 0)):
        p.turn([(.012 * s, .16 * s, .6), (.085 * s, .185 * s, .5), (.102 * s, .20 * s, 1.4), (.100 * s, .182 * s, 1.2), (.074 * s, .135 * s, 1.0), (.060 * s, .070 * s, 1.1), (.040 * s, .022 * s, 1.3), (.014 * s, .004 * s, 1.5), (.012 * s, -.02 * s, 1.2), (0, -.024 * s)][::-1], GOLD * 1.05, n)
        p.turn([(0, .235 * s, .8), (.020 * s, .222 * s, .9), (.020 * s, .205 * s, 1.0), (0, .19 * s)][::-1], rgb('#4a3a22'), 6)


def bell():
    p = Piece('bell'); p.mat = 'wood'
    with p.wall():
        p.sweep(rect(.26, .34), [(0, 0), (0, .02, 1.0), (-.015, .03, 1.5)], WOOD, cap=1.1)
        with p.moved((0, .03, .03)): ringer(p, 1.35, 12)
    return p.build(.2, .4)


def bellboard():
    """Seven bells in a row, one for each floor of rooms; below each its little plate, left blank."""
    p = Piece('bellboard'); p.mat = 'wood'
    with p.wall((0, 0, 3.32)):
        p.sweep(rect(2.10, .30), [(0, 0), (0, .03, 1.0), (-.02, .045, 1.5), (-.035, .035, .8)], WOOD, cap=1.1)
        for k in range(7):
            x = -.87 + .29 * k
            with p.moved((x, .06, .035), (0, 0, (-7, 4, 0, 11, -3, 6, -9)[k])): ringer(p, .78, 8)
            p.mat = 'brass'; p.box((.15, .045, .006), (x, -.105, .040), GOLD * .8, 'B')
    return p.build(.2, .4)


def whole(obj):
    """A piece with its parts in one mesh, for the checks."""
    points, faces = [], []
    def take(o, m):
        first = len(points); points.extend(m @ v.co for v in o.data.vertices); faces.extend([[i + first for i in f.vertices] for f in o.data.polygons])
        for c in o.children: take(c, m @ Matrix.Translation(c.location))
    take(obj, Matrix())
    mesh = bpy.data.meshes.new(obj.name + '_whole'); mesh.from_pydata([tuple(q) for q in points], [], faces); mesh.update()
    return bpy.data.objects.new(obj.name + '_whole', mesh)


def stand(obj, matrix, tail, parent=None):
    """Sets a piece with its parts into the scene that is saved."""
    twin = bpy.data.objects.new(obj.name + tail, obj.data); bpy.context.scene.collection.objects.link(twin)
    if parent: twin.parent, twin.location = parent, obj.location
    else: twin.matrix_world = matrix
    for c in obj.children: stand(c, None, tail, twin)


def pack(path_):
    """Rewrites the vertex colours with 8 bits a channel, as items.py does: a tenth of the file, and nothing to see."""
    data = open(path_, 'rb').read(); size = struct.unpack('<I', data[12:16])[0]; doc, blob = json.loads(data[20:20 + size]), data[28 + size:]
    colours = {q['attributes']['COLOR_0'] for m in doc['meshes'] for q in m['primitives']}; faces = {q['indices'] for m in doc['meshes'] for q in m['primitives']}
    shared = [bytearray(), bytearray(), bytearray()]  # floats, colours, indices
    for i, a in enumerate(doc['accessors']):
        first = doc['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0); wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        kind = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]; values = np.frombuffer(blob, kind, a['count'] * wide, first)
        if i in colours and kind != 'u1':
            values = np.round(np.clip(values / (65535 if kind == '<u2' else 1), 0, 1) * 255).astype('u1'); a['componentType'], a['normalized'] = 5121, True
        k = 2 if i in faces else 1 if i in colours else 0
        if k == 2 and kind == 'u1': values, a['componentType'] = values.astype('<u2'), 5123
        a['bufferView'], a['byteOffset'] = k, len(shared[k]); raw = values.tobytes(); shared[k] += raw + bytes(-len(raw) % 4)
    out, doc['bufferViews'] = bytearray(), []
    for part, target in zip(shared, (34962, 34962, 34963)): doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(part), 'target': target}); out += part
    doc['buffers'] = [{'byteLength': len(out)}]; text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    with open(path_, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(out)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(out), 0x004E4942) + bytes(out))

# ---------------------------------------------------------------- obstacles (front toward the runner)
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


def turn(loc, x=0, y=0, z=0): return Matrix.Translation(loc) @ Matrix.Rotation(math.radians(z), 4, 'Z') @ Matrix.Rotation(math.radians(y), 4, 'Y') @ Matrix.Rotation(math.radians(x), 4, 'X')


def flat_book(p, turn_, w, d, h, tone):
    with p.moved(rot=(0, 0, turn_)):
        p.box((w, d, h), (0, 0, h / 2), PAGE * .8, 'TDL'); p.box((w + .02, d + .02, .010), (0, 0, h), tone, 'D'); p.face([(-w / 2 - .01, d / 2, 0), (-w / 2 - .01, -d / 2, 0), (-w / 2 - .01, -d / 2, h), (-w / 2 - .01, d / 2, h)], tone * .8)


def loose_books(p, spots, seed):
    r = random.Random(seed)
    for x, y, z, tilt in spots:
        with p.moved((x, y, z), (tilt, r.uniform(-12, 12), 0)): flat_book(p, r.uniform(0, 180), r.uniform(.20, .26), r.uniform(.28, .34), r.uniform(.05, .08), rgb(r.choice(SPINES)) * 1.2)


def table_over():
    """A dining table on its side like a barricade, its cloth dragged down, one chair thrown over it. 2.5 x 1.3."""
    p = Piece('table_over'); p.mat = 'wood'
    top = 1.14
    with p.moved((0, -.16, .03), (84, 0, 0)):
        with p.moved((0, .60, 0)):
            p.sweep(rect(2.46, top), [(-.10, -.10, .5), (-.02, -.08, .8), (0, -.05, 1.5), (0, -.01, 1.6), (-.03, .008, 1.4), (-.13, .008, 1.1), (-.14, .002, .5)], WOOD)
            p.sweep(rect(2.18, top - .28), [(0, .002), (-.03, .002, 1), (-.04, .004, 1.3)], GOLD * .8, cap=False)
            p.face([(x, y, .004) for x, y in rect(2.10, top - .36)], WOOD * 1.35)
            p.sweep(disc_flat(.30, 12), [(0, .006), (-.035, .008, 1)], GOLD * .7); p.face([(x, y, .009) for x, y in disc_flat(.26, 12)], DARK * 1.3)
            for k in range(5):  # scratches
                x = -.75 + k * .10; p.face([(x, .30, .012), (x + .02, .30, .012), (x + .17, -.28, .012)][::-1], EDGE * 1.8, False)
            p.face([(x, y, -.10) for x, y in reversed(rect(2.26, top - .2))], DARK * .7)
            for x in (-1.08, 1.08):
                for y in (-.44, .42):
                    if (x, y) == (1.08, .42): continue
                    with p.moved((x, y, -.09), (180, 0, 0)): p.turn([(.06, 0), (.06, .10, 1.2), (.035, .14), (.07, .24, 1.4), (.045, .36), (.03, .56), (.05, .60, 1.4), (.0, .66)], WOOD * 1.1, 7)
    # The cloth.
    n, rows = 10, []
    for z, y, spread, fold in ((1.00, .02, .0, .0), (1.19, -.12, .0, .01), (1.05, -.27, .04, .02), (.70, -.29, .16, .04), (.36, -.32, .30, .06), (.10, -.40, .44, .07), (.030, -.62, .55, .03)):
        rows.append(p.add([(.30 + (.62 + spread) * (i / n - .30), y - fold * (1 if i % 2 else -.6) - .02, max(.028, z + (.18 * (i / n) ** 2 if .05 < z < .9 else 0))) for i in range(n + 1)], [rgb('#c8b48c') * (1.0 if i % 2 else .42) * (1.05 - .25 * (z < .3)) for i in range(n + 1)]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((b + i, b + i + 1, a + i + 1, a + i))
    graft(p, lib.chair(), turn((-.78, -.36, .27), 0, 96, 18))
    for x, y, s in ((-.25, -.52, .11), (.02, -.44, .08), (-1.12, -.45, .09)):  # plates
        with p.moved((x, y, .02), (8, 5, 0)): p.turn([(s * .5, 0, .8), (s, .02, 1.3), (s * .9, .022, 1.1), (s * .5, .008, .8), (0, .008, .9)], MARBLE, 9)
    return p.build(.35, .3)


def disc_flat(r, n): return [(x, y) for x, y, _ in disc(r, n)]


def bookcase_fallen():
    """A tall case lying on its side across the hall, books pouring out toward the runner. 2.9 x 1.4."""
    p = Piece('bookcase_fallen'); p.mat = 'wood'
    r = random.Random(17); lib.rng.seed(17)
    long, h, y0, y1 = 2.5, 1.02, -.02, .44
    with p.moved((-.08, 0, .035), (0, -1.6, 0)):
        for z in (.03, h - .03): p.box((long, y1 - y0, .06), (0, (y0 + y1) / 2, z), WOOD * 1.1, 'LR')
        with p.wall((0, y0, 0)):
            for z in (.03, h - .03): p.box((long, .10, .03), (0, z, .015), EDGE, 'D')
        p.face([(-long / 2, y1 - .03, .05), (long / 2, y1 - .03, .05), (long / 2, y1 - .03, h - .05), (-long / 2, y1 - .03, h - .05)], HOLLOW * .7, False)
        p.face([(-long / 2, y1, 0), (long / 2, y1, 0), (long / 2, y1, h), (-long / 2, y1, h)][::-1], DARK)
        with p.moved((0, y1, 0), (0, 0, 180)), p.wall():
            for x in (-.94, -.31, .31, .94): p.face([(x - .295, .05, .012), (x + .295, .05, .012), (x + .295, h - .05, .012), (x - .295, h - .05, .012)], [DARK * t for t in ((1.7, 1.4, 1.9, 1.5) if x > 0 else (1.4, 1.8, 1.5, 1.7))])
            for z in (.10, h - .10): p.box((long, .11, .03), (0, z, .022), WOOD, 'D')
            with p.moved((0, h / 2, .02), (0, 0, 17)): p.box((2.3, .10, .025), (0, 0, .012), WOOD * .9, 'D')
        xs = [-long / 2 + .03 + k * (long - .06) / 5 for k in range(6)]
        for k, x in enumerate(xs): p.box((.05, y1 - y0 - .04, h - .1), (x, (y0 + y1) / 2 - .01, h / 2), EDGE * .9 if 0 < k < 5 else WOOD, 'BTD')
        for a, b in zip(xs, xs[1:]):  # what stayed in lies in heaps
            z = .07
            for _ in range(r.randint(4, 7)):
                hh = r.uniform(.05, .085); w = r.uniform(.26, .36)
                with p.moved(((a + b) / 2 + r.uniform(-.03, .03), .14 + r.uniform(-.04, .05), z), (0, r.uniform(-7, 7), 0)): p.box((w, .26, hh), (0, 0, hh / 2), rgb(r.choice(SPINES)) * r.uniform(.8, 1.3), 'BD')
                z += hh + .008
        # Cornice end and plinth end.
        with p.moved((long / 2, (y0 + y1) / 2, h / 2), (0, 90, 0)): p.sweep(rect(h + .02, y1 - y0 + .02), [(0, -.03, .8), (.04, .02, 1.5), (.04, .09, .9), (.09, .14, 1.5), (.09, .19, 1.2), (-.05, .20, 1.3)], WOOD, cap=.8)
        with p.moved((-long / 2, (y0 + y1) / 2, h / 2), (0, -90, 0)): p.sweep(rect(h + .02, y1 - y0 + .02), [(.02, -.05, .8), (.03, .10, 1.1), (-.02, .13, 1.5)], WOOD, cap=.7)
    spots = [(-1.1, -.22, .02, 0), (-.85, -.42, .02, 0), (-.62, -.20, .03, 24), (-.35, -.34, .02, 0), (-.30, -.30, .09, 10), (-.02, -.18, .06, 34), (.15, -.50, .02, 0), (.42, -.26, .02, 0), (.46, -.24, .09, 8), (.72, -.44, .02, 0), (.95, -.18, .05, 28), (1.12, -.52, .02, 0), (-.1, -.68, .02, 0), (-1.22, -.60, .02, 0)]
    loose_books(p, spots, 3)
    for k in range(7):  # loose pages
        x, y, a = r.uniform(-1.3, 1.3), r.uniform(-.88, -.5), r.uniform(0, 3); c, s = math.cos(a) * .13, math.sin(a) * .13
        p.face([(x - c, y - s, .03), (x + s * .7, y - c * .7, .035), (x + c, y + s, .05), (x - s * .7, y + c * .7, .03)], PAGE * 1.1, False)
    return p.build(.3, .3)


def trolley():
    """The porter's birdcage trolley on its side, trunks spilled from it. 2.6 x 1.3."""
    p = Piece('trolley'); p.mat = 'brass'
    with p.moved((-1.12, .10, .40), (0, 82, 0)):  # built upright, then thrown over to the right
        p.mat = 'wood'
        p.box((.70, 1.14, .05), (0, 0, .16), DARK * 1.3); p.box((.64, 1.08, .02), (0, 0, .20), WINE * 1.2, 'D')
        p.mat = 'brass'
        p.sweep(rect(.74, 1.18), [(0, .12), (.02, .15, 1.4), (.02, .18, 1.5), (0, .20, 1.2)], GOLD)
        for a in (-.32, .32):
            for b in (-.54, .54):
                p.pipe(curve([(a, b, .18), (a, b, 1.0), (a * .92, b * .90, 1.42), (a * .5, b * .45, 1.66), (0, 0, 1.72)], 3), .023, GOLD, 5)
                with p.moved((a, b, .06), (90, 0, 20)): p.turn([(0, -.025, 1), (.065, -.025, .8), (.065, .025, .5), (0, .025, 1)], rgb('#2a2626'), 8)
        for z, a, b in ((.62, .32, .54), (1.05, .318, .535)): p.pipe([(-a, -b, z), (-a, b, z)], .015, GOLD, 4); p.pipe([(-a, b, z), (a, b, z)], .015, GOLD, 4)
        with p.moved((0, 0, 1.70)): p.turn([(.05, 0), (.07, .04, 1.4), (.03, .08), (.06, .13, 1.4), (0, .19, 1.4)], GOLD, 8)
    p.mat = 'wood'
    def trunk(size, at, rot_, tone, open_=False):
        w, d, h = size
        with p.moved(at, rot_):
            p.box((w, d, h), (0, 0, h / 2), tone, 'D')
            for x in (-w * .30, w * .30): p.box((.055, d + .024, h + .016), (x, 0, h / 2), DARK * .8, 'D')
            for x in (-w / 2 + .03, w / 2 - .03):
                for y in (-d / 2 + .03, d / 2 - .03): p.box((.075, .075, h + .02), (x, y, h / 2), EDGE, 'D')
            p.mat = 'brass'; p.box((.09, .03, .10), (0, -d / 2 - .01, h * .62), GOLD, 'B'); p.mat = 'wood'
            p.pipe([(-.10, -d / 2 - .012, h * .34), (-.06, -d / 2 - .05, h * .28), (.06, -d / 2 - .05, h * .28), (.10, -d / 2 - .012, h * .34)], .013, DARK, 4)
    trunk((.92, .52, .46), (.80, -.10, .015), (0, 0, -14), rgb('#5c3a26'))
    trunk((.66, .40, .26), (.74, -.06, .49), (4, -5, 16), rgb('#2c4640'))
    trunk((.60, .24, .42), (-.20, -.42, .02), (-20, 0, 9), rgb('#7a5030'))
    with p.moved((.10, .32, .02), (0, 0, 30)): p.turn([(.20, 0, .8), (.20, .16, 1), (.22, .165, 1.4), (.22, .20, 1.4), (0, .21, 1.1)], rgb('#6a5a30'), 12)  # hat box
    for x, y, a, tone in ((.18, -.50, 20, LINEN * .8), (.42, -.58, -35, WINE)):  # clothes
        q = [(x + .24 * math.cos(math.radians(a + k * 45)) * (1.2 if k % 2 else .8), y + .14 * math.sin(math.radians(a + k * 45)), .03 + .05 * (k % 3)) for k in range(8)]
        for k in range(8): p.face([q[k], q[(k + 1) % 8], (x, y, .12)], tone * (.6 + .15 * (k % 4)))
    return p.build(.35, .3)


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
        p.face([(x + s * math.cos(a + q), y + s * math.sin(a + q), .022 + .025 * (q > 1)) for q in (0, 2.0, 3.9)], rgb('#b4bca8'), False)
    return p.build(.35, .3)


def chandelier_down():
    """The hall's great chandelier where it fell: rings bent, chain across the boards. About 2.7 across."""
    p = Piece('chandelier_down'); p.mat = 'brass'
    r = random.Random(14)
    with p.moved((0, 0, .50), (17, -13, 0)):
        p.turn([(0, -.32), (.09, -.28, 1.3), (.05, -.18), (.17, -.04, 1.3), (.13, .08), (.05, .14), (.08, .24, 1.3), (.04, .34), (.04, .74), (.10, .80, 1.4), (0, .86)], GOLD, 9)
        for R, z, thick, lamps in ((1.22, 0, .055, 10), (.68, .42, .042, 6)):
            n = 20; bent = lambda a: 1 + (.10 * math.sin(3 * a + 1) if R > 1 else .05 * math.sin(2 * a))
            ring = [(R * bent(a) * math.cos(a), R * bent(a) * math.sin(a), z + (.06 * math.sin(2 * a) if R > 1 else 0)) for a in (k / n * math.tau for k in range(n))]
            p.pipe(ring + ring[:1], thick * .6, GOLD, 5)
            for k in range(lamps):
                a = (k + .5) / lamps * math.tau
                c, s = math.cos(a), math.sin(a); q = Vector((R * bent(a) * c, R * bent(a) * s, z + (.06 * math.sin(2 * a) if R > 1 else 0)))
                p.pipe(curve([(.06 * c, .06 * s, z + .02), (R * .45 * c, R * .45 * s, z - .16), (R * .82 * c, R * .82 * s, z - .10), q], 1), .020, GOLD * .9, 3)
                with p.moved(q, (r.uniform(-14, 14), r.uniform(-14, 14), 0)):
                    p.turn([(.02, .02), (.078, .06, 1.4), (.03, .065, .6)], GOLD, 5)
                    if k % 3 != 1: p.turn([(.024, .06, .9), (.022, r.uniform(.12, .22), 1.1), (0, .23, .5)], LINEN * 1.2, 4)
                # Crystal drops.
                with p.moved(q - Vector((0, 0, .06))): p.turn([(0, -.17, 1.6), (.028, -.10, .9), (0, 0, 1.4)], rgb('#d2c9a2'), 4)
    chain = curve([(.10, .02, 1.22), (.35, .10, .95), (.62, .42, .42), (.95, .72, .06), (1.25, .60, .05), (1.32, .25, .05)], 5)
    for k, (a, b) in enumerate(zip(chain, chain[1:])):
        c = Vector(a).lerp(Vector(b), .5); way = (Vector(b) - Vector(a)).to_track_quat('X', 'Z').to_matrix().to_4x4()
        with Within(p, Matrix.Translation(c) @ way @ Matrix.Rotation(PI / 2 * (k % 2), 4, 'X')): p.box((.085, .042, .014), (0, 0, 0), GOLD * .9)
    for k in range(26):
        a, q, s = r.uniform(0, 6.3), r.uniform(.3, 1.3), r.uniform(.03, .08)
        x, y, z = q * math.cos(a), q * math.sin(a), .03
        p.face([(x + s * math.cos(a + t), y + s * math.sin(a + t), z + (.03 if t > 3 else 0)) for t in (0, 2.1, 4.0)], rgb('#d2c9a2'), False)
    return p.build(.3, .35)


def litter():
    """Fallen plaster, torn paper and glass, flat enough to run over."""
    p = Piece('litter'); p.mat = 'wood'
    r = random.Random(23)
    for k in range(8):
        x, y, s = r.gauss(0, .5), r.gauss(0, .33), r.uniform(.04, .12)
        with p.moved((x, y, .012), (0, 0, r.uniform(0, 90))): p.box((s, s * .7, s * .35), (0, 0, s * .17), PLASTER * r.uniform(.6, 1.1), 'D')
    for k in range(5):
        x, y, a = r.gauss(0, .5), r.gauss(0, .35), r.uniform(0, 3); c, s = math.cos(a) * .17, math.sin(a) * .17
        q = [(x - c, y - s, .025), (x + s * .5, y - c * .5, .028), (x + c, y + s, .055), (x - s * .5, y + c * .5, .028)]
        p.face(q, STRIPE * r.uniform(.7, 1.2) if k % 2 else PAGE * .9, False)
    for k in range(14):
        x, y, s, a = r.gauss(0, .55), r.gauss(0, .4), r.uniform(.03, .08), r.uniform(0, 6)
        p.face([(x + s * math.cos(a + q), y + s * math.sin(a + q), .02 + .02 * (q > 1)) for q in (0, 2.0, 3.9)], rgb('#b4bca8'), False)
    return p.build(.15, .5)


# ---------------------------------------------------------------- the plan
# Obstacles: piece, middle s, side (+1 = stands on the right, the gap is left), half width, half depth in front, half depth behind, distance from its wall.
SIZE = {'trolley': (1.32, .66, .74), 'table_over': (1.27, .66, .66), 'clock_fallen': (1.32, .66, .66), 'bookcase_fallen': (1.47, .80, .50), 'chandelier_down': (1.38, 1.30, 1.25)}
FEATURES = {
    ('start', -1): ['portrait', 'window', 'keyboard'], ('start', 1): ['window', 'landscape', 'window'],
    ('leg1', -1): ['bellboard', 'torn'], ('leg1', 1): ['window', 'portrait'],
    ('side_r', -1): ['landscape', 'torn'], ('side_r', 1): ['torn', 'window'],  # flat things only where the leaves of a crossdoor lie
    ('gallery', -1): ['portrait', 'window', 'bellboard', 'window_broken', 'torn'], ('gallery', 1): ['torn', 'window', 'landscape', 'portrait', 'window_broken'],
    ('side_l', -1): ['portrait', 'window_broken'], ('side_l', 1): ['torn', 'landscape'],
    ('leg3', -1): ['torn', 'window_broken'], ('leg3', 1): ['landscape', 'torn'],
    ('last', -1): ['landscape', 'window_broken', 'torn', 'portrait'], ('last', 1): ['torn', 'bellboard', 'landscape', 'window']}
DOOR_LEGS = ('side_r', 'side_l', 'leg3')  # a crossdoor stands in the middle of each
KEYS_AT, KEYS_HIGH = 8.12, 1.86  # the key board: metres along the hall, on the left; height of its middle


def plan():
    placed, solid, blocks, r = [], [], [], random.Random(35)

    def put(piece, x, d, turn_=0.0, y=0.0): placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn_), 5)})

    def box(x0, x1, d0, d1):
        x0, x1, d0, d1 = max(-W / 2, x0), min(W / 2, x1), max(0, d0), min(L, d1)
        if x1 - x0 > .004 and d1 - d0 > .004: solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})

    def slab(s0, s1, u0, u1, fine=.34):
        """Solid block given along the hall; a slanted one becomes a row of straight boxes."""
        c = [spot(s, u) for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))]
        xs, ds = [q.x for q in c], [q.y for q in c]
        before = len(solid)
        _, t, _r = frame((s0 + s1) / 2)
        if min(abs(t.x), abs(t.y)) < .02: box(min(xs), max(xs), min(ds), max(ds))
        else:
            across = max(xs) - min(xs) >= max(ds) - min(ds)
            lo, hi = (min(xs), max(xs)) if across else (min(ds), max(ds))
            n = math.ceil((hi - lo) / fine)
            for k in range(n):
                m = lo + (hi - lo) * (k + .5) / n
                cuts = []
                for a, b in zip(c, c[1:] + c[:1]):
                    p0, p1 = (a.x, b.x) if across else (a.y, b.y); q0, q1 = (a.y, b.y) if across else (a.x, b.x)
                    if min(p0, p1) <= m <= max(p0, p1) and p0 != p1: cuts.append(q0 + (q1 - q0) * (m - p0) / (p1 - p0))
                e = (lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n)
                if len(cuts) > 1: box(*(e + (min(cuts), max(cuts)) if across else (min(cuts), max(cuts)) + e))
        return solid[before:]

    # Lamps first: outside of every bend, beside every gap, and at the exit.
    guide = []
    for b in BAYS:
        if b['turn']: guide.append((middle(b), outer(b)))
    a0, b0 = SPAN['gallery']
    OB = [('trolley', 6.55, -1, .04), ('table_over', SPAN['leg1'][0] + 5.75, 1, .04), ('clock_fallen', SPAN['side_r'][0] + 5.75, -1, .04), ('bookcase_fallen', a0 + 5.90, 1, .30), ('chandelier_down', b0 - 1.75, -1, .45),
          ('table_over', SPAN['side_l'][0] + 5.75, 1, .04), ('trolley', SPAN['leg3'][0] + 6.05, -1, .04), ('bookcase_fallen', SPAN['last'][0] + 6.10, 1, .04)]
    for name, s, side, _ in OB: guide.append((s + .55, -side))
    for s, side in guide:
        x, d, a = on_wall(s, side); n = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
        LAMPS.append(Vector((x, d, 2.85)) + n * .46); put('guide_lamp', x, d, a)
    for x in (-2.12, 2.12): put('guide_lamp', x, L - .12, 0); LAMPS.append(Vector((x, L - .6, 2.85)))

    x, d, a = on_wall(KEYS_AT, -1); n = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); LAMPS.append(Vector((x, d, 2.62)) + n * .30)
    keyboard_at = {'x': round(x + n.x * .012, 3), 'y': KEYS_HIGH, 'z': round(-(d + n.y * .012), 3), 'rotY': round(math.radians(a), 5)}
    doors_at = [bay(part, 1)['s0'] for part in DOOR_LEGS]

    # Shell and the two end walls.
    for name in ('hall_floor', 'hall_walls', 'hall_ceiling'): put(name, 0, 0)
    put('endwall', 0, 0, 180); put('endwall', 0, L, 0); put('crown', 0, L, 0)

    # Pilasters at every station; the middle ones on the inside of a bend are left out.
    for i, s in enumerate(STATIONS):
        mid = 0 < i < len(BAYS) and BAYS[i]['turn'] and BAYS[i]['part'] == BAYS[i - 1]['part']
        for side in (-1, 1):
            if mid and side != outer(BAYS[i]): continue
            if i in (0, len(STATIONS) - 1) or any(abs(s - q) < .01 for q in doors_at): continue
            c, t, rr = frame(s); q = spot(s, side * half(s))
            put('pilaster', q.x, q.y, math.degrees(math.atan2(-rr.x * side, rr.y * side)))

    # Bays.
    for b in BAYS:
        m = middle(b)
        for side in (-1, 1):
            if b['turn'] and side != outer(b): continue
            kind = 'lamp' if b['turn'] else FEATURES[b['part'], side][b['k']]
            long = (spot(b['s1'], side * half(b['s1'])) - spot(b['s0'], side * half(b['s0']))).length
            if b['turn']: at = [((b['s0'] + m) / 2, .06), ((m + b['s1']) / 2, -.06)]
            else:
                n = int((long - .42) / .78); pitch = (long - .42) / n
                at = [(m, (k - (n - 1) / 2) * pitch) for k in range(n)]
            x, d, a = on_wall(m - .01, side)
            for k, (s, slide) in enumerate(at):
                px, pd, pa = on_wall(s, side, slide)
                bad = r.random() < .04 + .34 * rot(m)
                put('wainscot_broken' if bad else 'wainscot', px, pd, pa)
                if kind.startswith('window') and abs(slide) < 1.1: continue
                tear = kind == 'torn' and k != 1 or (kind == 'lamp' and r.random() < .4 * rot(m))
                put('paper_torn' if tear else 'paper_damp' if r.random() < 1.15 * rot(m) - .22 else 'paper', px, pd, pa)
            if kind.startswith(('window', 'portrait', 'landscape', 'bellboard')): put(kind, x, d, a)
    for i in range(1, 7):
        b = bay(f'bend{i}', 1); side = -outer(b); m = middle(b); c, t, rr = frame(m); q = spot(m, side * half(m))
        put('corner_in', q.x, q.y, math.degrees(math.atan2(-rr.x * side, rr.y * side)))
    # Furniture along the walls: piece, s, side, half width, depth.
    for name, s, side, hw, deep in (('console', middle(bay('start', 0)), -1, .62, .40), ('bust', middle(bay('start', 1)), 1, .26, .50), ('bust', middle(bay('gallery', 0)), -1, .26, .50), ('bust_fallen', middle(bay('gallery', 2)), 1, 1.1, .55),
                                    ('frame_fallen', middle(bay('gallery', 1)), -1, .8, .36), ('bust', TOTAL - .75, -1, .26, .50), ('bust', TOTAL - .75, 1, .26, .50), ('frame_fallen', middle(bay('last', 0)) + .2, 1, .8, .36)):
        x, d, a = on_wall(s, side); put(name, x, d, a)
        h = half(s); slab(s - hw, s + hw, *sorted((side * (h - deep), side * (h + .1))))
    for b in BAYS:  # a servants' bell over every bend, above the lamp you run toward
        if b['turn'] and b['k'] == 1: put('bell', *on_wall(middle(b) - .01, outer(b)), 4.12)
    for s, u, a in ((8.6, -1.6, 0), (17.0, -1.7, 50), (20.4, 1.3, 90), (26.0, 1.2, 20), (31.8, -1.2, 140), (36.0, 2.0, 70), (45.6, -2.2, 30), (47.6, -2.0, 200), (56.6, -1.1, 0), (59.0, 1.3, 120), (66.4, 1.5, 60), (72.6, -1.3, 10), (78.4, 1.8, 300), (81.0, -1.9, 150)):
        q = spot(s, u); put('litter', q.x, q.y, a)

    # Obstacles.
    for name, s, side, off in OB:
        hw, front, back = SIZE[name]; h = half(s); u = side * (h - off - hw)
        c, t, rr = frame(s); q = spot(s, u); put(name, q.x, q.y, math.degrees(math.atan2(-t.x, t.y)))
        inner = u - side * hw
        boxes = slab(s - front, s + back, *sorted((inner, side * (h + .1))))
        blocks.append({'piece': name, 's': s, 's0': s - front, 's1': s + back, 'side': side, 'edge': inner, 'gap': (inner - side * h) / 2, 'boxes': boxes})

    # The crossdoors: the wall pieces beside them always stand there; the boxes of the shut leaves are only listed.
    crossdoors = []
    for s in doors_at:
        c, t, rr = frame(s); h = half(s)
        beside = [q for side in (-1, 1) for q in slab(s - LEAF_OUT, s + ARCH_DEEP + .01, *sorted((side * (CLEAR + .02), side * (h + .1))), .12)]
        before = len(solid); shut = slab(s + PIN - .01, s + ARCH_DEEP + .01, -CLEAR - .06, CLEAR + .06, .12)
        del solid[before:]
        crossdoors.append({'x': round(c.x, 3), 'z': round(-c.y, 3), 'rotY': round(math.atan2(-t.x, t.y) + 0.0, 5), 'halfWidth': CLEAR, 'wallToWall': round(2 * h, 3), 'out': {'x': round(-t.x + 0.0, 5), 'z': round(t.y, 5)},
                           'shut': {'leaf_left': round(math.radians(OPEN), 5), 'leaf_right': round(-math.radians(OPEN), 5), 'bolt': -BOLT_DROP}, 'colliders': shut, 'beside': beside, 's': s})

    # Walls: straight ones as one box, slanted ones as a fine staircase behind the wall line.
    for side in (-1, 1):
        pts = [spot(s, side * half(s)) for s in SUBS]
        for a, v, b in zip(pts, pts[1:], pts[2:]):  # where the staircase changes from columns to rows, a box closes the corner
            w0, w1 = (v - a).normalized(), (b - v).normalized()
            if (abs(w0.x) >= abs(w0.y)) != (abs(w1.x) >= abs(w1.y)):
                n = Vector((w0.y + w1.y, -w0.x - w1.x)) * side
                box(*sorted((v.x, v.x + math.copysign(.5, n.x))), *sorted((v.y, v.y + math.copysign(.5, n.y))))
        i = 0
        while i < len(pts) - 1:
            j = i + 1
            way = (pts[j] - pts[i]).normalized()
            while j < len(pts) - 1 and (pts[j + 1] - pts[j]).normalized().dot(way) > .99999: j += 1
            a, b = pts[i], pts[j]
            n = Vector((way.y, -way.x)) * side  # outward
            if min(abs(way.x), abs(way.y)) < .01:
                box(min(a.x, b.x) + (0 if n.x > 0 else -.5), max(a.x, b.x) + (.5 if n.x > 0 else 0), min(a.y, b.y), max(a.y, b.y)) if abs(n.x) > .5 else None
            else:
                across = abs(way.x) >= abs(way.y)
                k_ = max(1, math.ceil(abs(b.x - a.x if across else b.y - a.y) / .36))
                for k in range(k_):
                    p0, p1 = a.lerp(b, k / k_), a.lerp(b, (k + 1) / k_)
                    if across:
                        base = max(p0.y, p1.y) if n.y > 0 else min(p0.y, p1.y)
                        box(min(p0.x, p1.x), max(p0.x, p1.x), base if n.y > 0 else base - .5, base + .5 if n.y > 0 else base)
                    else:
                        base = max(p0.x, p1.x) if n.x > 0 else min(p0.x, p1.x)
                        box(base if n.x > 0 else base - .5, base + .5 if n.x > 0 else base, min(p0.y, p1.y), max(p0.y, p1.y))
            i = j
    for s in (-1, 1):
        for d0, d1 in ((0, .12), (L - .12, L)): box(*sorted((s * 1.82, s * (DOORS + .3))), d0, d1)

    # The way through: the middle line, drawn toward each gap.
    marks = [(0, 0)]
    for q in doors_at:  # through the door already a little toward the next gap
        ahead = next((o for o in blocks if q < o['s0'] < q + 3), None); lean = math.copysign(.20, ahead['gap']) if ahead else 0
        marks += [(q - .5, lean * .8), (q + .2, lean)]
    for o in blocks: marks += [(o['s0'] - 2.6, 0)] * (not any(q < o['s0'] < q + 3 for q in doors_at)) + [ (o['s0'] - .15, o['gap']), (o['s1'] + .15, o['gap']), (o['s1'] + 2.6, 0)]
    marks.append((TOTAL, 0)); marks.sort()
    def way_u(s):
        for (a, ua), (b, ub) in zip(marks, marks[1:]):
            if a <= s <= b:
                f = (s - a) / max(1e-6, b - a); return ua + (ub - ua) * (f * f * (3 - 2 * f))
        return 0.0
    stops, fixed = [1.5], [q + .3 for q in doors_at] + [TOTAL - 1.5]  # one stop right behind every door, so the way never cuts its corner
    for a, b in zip([1.5] + fixed, fixed):
        n = round((b - a) / 1.3); stops += [a + (b - a) * (k + 1) / n for k in range(n)]
    route = [spot(s, way_u(s)) for s in stops]

    def lamp_at(s, u, y, color, intensity, distance): q = spot(s, u); return {'x': round(q.x, 3), 'y': y, 'z': round(-q.y, 3), 'color': color, 'intensity': intensity, 'distance': distance}
    lights = [lamp_at(5.6, 0, 3.8, '#ffc27a', 1.30, 14), lamp_at(middle(bay('bend1', 1)), -1.2, 3.1, '#ffb45a', 1.5, 14), lamp_at(middle(bay('bend2', 1)) + 1.0, 1.0, 3.1, '#ffb45a', 1.5, 15), lamp_at(middle(bay('gallery', 1)) + 1, 0, 4.0, '#b9c27a', 1.35, 17),
              lamp_at(middle(bay('bend4', 1)) - .8, -1.0, 3.1, '#ffb45a', 1.6, 16), lamp_at(middle(bay('side_l', 1)) + 1.6, 0, 3.8, '#b9c27a', 1.15, 13), lamp_at(middle(bay('bend6', 1)) - .6, 1.0, 3.1, '#ffb45a', 1.6, 15), lamp_at(TOTAL - 3.6, 0, 3.4, '#ffb45a', 2.6, 20)]
    layout = {'size': {'width': int(W), 'length': int(L), 'height': H}, 'placements': placed, 'colliders': solid, 'route': [{'x': round(q.x, 3), 'z': round(-q.y, 3)} for q in route],
              'keyboard': keyboard_at, 'crossdoors': [{k: v for k, v in q.items() if k != 's'} for q in crossdoors], 'wardrobes': [], 'dressers': [], 'lights': lights}
    return layout, blocks, crossdoors, way_u


# ---------------------------------------------------------------- checks
def nearest_s(x, d, _cache={}):
    if not _cache:
        s = np.arange(0, TOTAL, .1); _cache['s'] = s; _cache['p'] = np.array([spot(v)[:2] for v in s])
    k = np.hypot(*(_cache['p'] - (x, d)).T); i = int(k.argmin()); return float(_cache['s'][i]), float(k[i])


def check_plan(layout, blocks, doors, way_u):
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
    report['flooded m2'] = round(float(seen.sum()) * STEP ** 2)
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
    report['crossdoors'] = check_doors(layout, doors, way_u)
    key = layout['keyboard']; free = np.argwhere(seen); far = min(math.dist(lib.spot_of(c), (key['x'], key['z'])) for c in free)
    report['nearest standing place to the master key (m)'] = round(far, 2); must(far <= 1.5, 'the key board is out of reach')
    must(report['exit reached'], 'exit not reached'); must(not out, 'the flood leaves the hall'); must(min(lows) >= .8, f'route clearance {min(lows):.2f}'); must(min(gaps) >= 1.9, 'a gap is too narrow'); must(min(report['obstacle distance after a bend or door']) >= 4.99, 'obstacle too close after a bend')
    must(report['last obstacle to exit'] >= 5, 'obstacle at the exit'); must(not report['colliders in the door zones'], 'collider in a door zone'); must(85 <= TOTAL <= 95, 'length'); must(max(steps) <= 4 and min(steps) >= .95, 'route steps')
    print('CHECK plan', json.dumps(report, indent=1))


def check_doors(layout, doors, way_u):
    """Open, a crossdoor leaves its lane free; shut, it closes the hall from wall to wall."""
    out, boxes = [], layout['colliders']
    for i, o in enumerate(doors):
        s, h = o['s'], half(o['s'])
        lane = 9
        for q in np.arange(s - LEAF_OUT - .2, s + .5, .05):  # free width along the whole depth of arch and leaves
            u = np.arange(-h - .2, h + .2, .01); at = [spot(q, v) for v in u]
            free = clearance([v.x for v in at], [-v.y for v in at], boxes) > .001
            a = b = int(np.argmin(abs(u)))
            while a > 0 and free[a - 1]: a -= 1
            while b < len(u) - 1 and free[b + 1]: b += 1
            lane = min(lane, (b - a) * .01)
        shut = boxes + o['colliders']
        room = lib.grid(shut)
        thin = room > .001  # even something without any width must not slip through
        ahead, back = spot(s - 1.2), spot(s + 1.2)
        one, two = flood(thin, lib.cell(ahead.x, -ahead.y)), flood(thin, lib.cell(back.x, -back.y))
        slit = 0
        for v in np.arange(-h + .005, h, .01):  # look straight along the hall, line by line, 1 cm apart
            a, b = spot(s - .9, v), spot(s + .5, v); slit += line_clear((a.x, -a.y), (b.x, -b.y), shut) > .0005
        must(lane >= 2.3, f'crossdoor {i}: lane {lane:.2f}'); must(one[lib.cell(ahead.x, -ahead.y)] and two[lib.cell(back.x, -back.y)], f'crossdoor {i}: check started inside a box')
        must(not (one & two).any() and not slit, f'crossdoor {i} does not close the hall'); must(o['wallToWall'] >= 2 * h - .001, 'wall to wall')
        out.append(f"s {s:.2f}: hall {2 * h:.2f} m wide, lane when open {lane:.2f} m, route passes {way_u(s):.2f} m from its middle, shut: ways round it {int((one & two).any())}, slits {slit}")
    return out


def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')


def check_world(layout, by_name):
    """Everything placed as the game does it: bounds, door zones, holes."""
    pts, tris, owner, outside, count = [], [], [], {}, 0
    movable = [{'piece': 'crossdoor*', 'y': 0, **{k: q[k] for k in ('x', 'z', 'rotY')}} for q in layout['crossdoors']] + [{'piece': 'keyboard*', **layout['keyboard']}]
    for s in layout['placements'] + movable:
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


FAMILY = {'crossdoor': None, 'leaf_left': 'crossdoor', 'leaf_right': 'crossdoor', 'bolt': 'leaf_right', 'keyboard': None, 'master': 'keyboard'}
def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}; need = {s['piece'] for s in layout['placements']} | {'crossdoor', 'keyboard'}
    parent = {nodes[c]['name']: n['name'] for n in nodes for c in n.get('children', [])}
    odd = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix')) or n['name'] not in FAMILY and any(k in n for k in ('translation', 'children')) or n['name'] in top and 'translation' in n]
    print('CHECK file: pieces missing', need - top or 'none', '| not used', top - need or 'none', '| moved, turned, scaled or nested where they should not be', odd or 'none', '| images, animations:', len(head.get('images', [])), len(head.get('animations', [])), '| extensions', head.get('extensionsUsed', []), '| corners', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']))
    for n in nodes:
        if n['name'] in FAMILY: print('  NODE', n['name'], 'in', parent.get(n['name'], 'the file'), 'pivot', [round(v, 4) for v in n.get('translation', (0, 0, 0))])
    must(need == top and not odd, 'file nodes'); must(all(parent.get(k) == v for k, v in FAMILY.items()), 'nodes of the doors or the key board')
    must(b'Users' not in raw, 'a folder name in the file')
    return head


def check_leaves(parts):
    """The leaves lie clear of the lane when open and meet in the middle when shut."""
    points = lambda o: np.array([v.co for v in o.data.vertices])
    for name, side in (('leaf_left', -1), ('leaf_right', 1)):
        leaf = parts[name]; pin = np.array(leaf.location); q = points(leaf)
        if side > 0: q = np.concatenate([q, points(parts['bolt']) + np.array(parts['bolt'].location)])
        inside = (q[:, 0] + pin[0]) * side
        wall = NARROW - inside.max()
        a = math.radians(-OPEN * side); turned = np.stack([q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a), q[:, 2]], 1) + pin
        far = (turned[:, 0] * side).min()
        print(f'CHECK {name}: open it keeps {inside.min():.3f} m from the middle, {wall:.3f} m from the wall line, stands {-(q[:, 1] + pin[1]).min():.3f} m before the arch; shut it spans {far:.3f} to {(turned[:, 0] * side).max():.3f}, depth {turned[:, 1].min():.3f} to {turned[:, 1].max():.3f}, height {q[:, 2].min():.3f} to {q[:, 2].max():.3f}')
        must(inside.min() >= CLEAR - .03, name + ' stands in the lane'); must(wall >= .085, name + ' cuts into the wall'); must(far <= .006 and turned[:, 0].max() <= CLEAR + .03 or side < 0, name + ' does not reach the middle')
        must(-(q[:, 1] + pin[1]).min() <= LEAF_OUT, name + ' reaches out of its collider')


def look_through(layout, by_name, parts, doors):
    """Lines straight through every shut door: each must meet a leaf, the arch or the hall itself."""
    tree_pts, tris, count = [], [], 0
    def take(mesh, m):
        nonlocal count
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); m = np.array(m)
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        tree_pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]); tris.append(t.reshape(-1, 3) + count); count += len(mesh.vertices)
    for name in ('hall_walls', 'hall_floor', 'hall_ceiling'): take(by_name[name].data, Matrix())
    for q in layout['crossdoors']:
        m = spin({**q, 'y': 0}); take(parts['crossdoor'].data, m)
        for name, side in (('leaf_left', -1), ('leaf_right', 1)): take(parts[name].data, m @ Matrix.Translation(parts[name].location) @ Matrix.Rotation(math.radians(-OPEN * side), 4, 'Z'))
    tree = BVHTree.FromPolygons(np.concatenate(tree_pts).tolist(), np.concatenate(tris).tolist())
    for i, o in enumerate(doors):
        c, t, rr = frame(o['s']); gaps = []
        for u in np.arange(-NARROW + .02, NARROW, .02):
            for z in np.arange(.03, 5.17, .05):
                at = spot(o['s'] - .5, u, z)
                if tree.ray_cast(at, Vector((t.x, t.y, 0)), 1.0)[0] is None: gaps.append((round(float(u), 2), round(float(z), 2)))
        print(f'CHECK looking through shut crossdoor {i}: {len(gaps)} open lines', gaps[:8]); must(len(gaps) == 0, f'crossdoor {i} has gaps')


def main():
    start(35)
    layout, blocks, doors, way_u = plan()
    check_plan(layout, blocks, doors, way_u)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    lib.MATS = {'wood': material('wood', white, .66), 'walnut': material('walnut', white, .66), 'brass': material('brass', white, .34, .45), 'baize': material('baize', white, .95), 'glow-moon': material('glow-moon', '#8fa58c', .3, emit='#6f8a70'),
                'glow-guide': material('glow-guide', '#ffb45a', .3, emit='#ffb45a')}
    long = [hall_floor().build(.5, .45), hall_walls().build(.4, .35), hall_ceiling().build(.5, .35)]
    pieces = long + [endwall(), crown(), pilaster(), wainscot('wainscot'), wainscot('wainscot_broken', True), paper('paper'), paper('paper_torn', True), paper('paper_damp', damp=True), corner_in(), window('window'), window('window_broken', True), portrait(), landscape(), frame_fallen(), console(), bust(), bust_fallen(), guide_lamp(),
                     bell(), bellboard(), table_over(), bookcase_fallen(), trolley(), clock_fallen(), chandelier_down(), litter()]
    parts = {**crossdoor(), **keyboard()}
    pieces += [parts['crossdoor'], parts['keyboard']]
    keep = {o.name for o in pieces} | set(parts)
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    for o in pieces + [q for q in parts.values() if q.parent]: weld(o, *((0, .03) if o.name.startswith('hall_') else (.35,) if o.name in FAMILY else ()), floor=o.name in SIZE or o.name == 'bust_fallen')
    os.makedirs(ROOMS, exist_ok=True)
    out = os.path.join(ROOMS, 'seek.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    pack(out)
    with open(os.path.join(ROOMS, 'seek-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    used = [s['piece'] for s in layout['placements']]
    total = calls = 0
    for o in pieces + [q for q in parts.values() if q.parent]:
        t, n, mats = sum(len(f.vertices) - 2 for f in o.data.polygons), used.count(o.name) or (3 if o.name in ('crossdoor', 'leaf_left', 'leaf_right', 'bolt') else 1), [m.name for m in o.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {len(o.data.vertices)} corners, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces')
    must(total <= 122000, f'{total} triangles'); must(calls <= 52, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    by_name = {o.name: o for o in pieces}
    by_name['crossdoor*'], by_name['keyboard*'] = whole(parts['crossdoor']), whole(parts['keyboard'])
    check_file(out, layout); check_leaves(parts); check_world(layout, by_name); look_through(layout, by_name, parts, doors)
    print('RESULT', 'PROBLEMS: ' + '; '.join(BAD) if BAD else 'all checks passed')
    for i, s in enumerate(layout['placements']):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for i, q in enumerate(layout['crossdoors']): stand(parts['crossdoor'], spin({**q, 'y': 0}), f'.{i}')
    stand(parts['keyboard'], spin(layout['keyboard']), '.0')
    for o in [*by_name.values(), *[q for q in parts.values() if q.parent]]: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'seek-hall.blend'), compress=True)


if __name__ == '__main__':
    main()
