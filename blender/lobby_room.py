"""The Lobby: the first room every player sees, straight out of the lift. Run with

    blender --background --factory-startup --threads 3 --python blender/lobby_room.py

Same conventions as library.py, whose piece builder and flood fill are reused: pieces are modelled in metres, Z up, front
toward -Y (= +Z in the game); plan positions are (x, d), d = distance from the lift = -z. Inside `p.wall()` coordinates are
(x right, y up, z toward the viewer). Every piece is a function that can be imported without building the room.

The great chandelier is a key, six metres long. The gates that close both stairs have the keyhole for it.
"""
import json
import os
import shutil
import struct
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *
import dining_room as dr
import bedrooms_room as br
import kitchen_room as ki
import lostproperty_room as lp

W, L, H = lib.W, lib.L, lib.H = 24.0, 26.0, 8.0
STEP = lib.STEP = .25
PI = math.pi
disc, quad, scaled, smooth, fuzz, spin, must = dr.disc, dr.quad, dr.scaled, br.smooth, br.fuzz, br.spin, br.must
WOOD, DARK, EDGE, BLACK = rgb('#6b3322'), rgb('#3a1c16'), rgb('#9a5f38'), rgb('#0d0a09')
WINE, SILK, GILT, BRASS = rgb('#6a1a20'), rgb('#5e171d'), rgb('#b98c42'), rgb('#c79a48')
MARBLE, TEA, GREEN, LEATHER = rgb('#cbb88f'), rgb('#a98f66'), rgb('#1d3a2f'), rgb('#24402f')
PAPER, IRON, PLASTER, LEAF, NIGHT = rgb('#cfbf98'), rgb('#26211f'), rgb('#a8946c'), rgb('#2f4a2a'), rgb('#101a2a')
MOSS = rgb('#20402f')                       # the silk of the upper floor
WARM = np.array([1.5, .9, .42])
F = .26                                    # face of the walls before the boundary
B = (L - 2 * F) / 6                        # one bay of the side walls
GX, G, UNDER, CEIL = 9.2, 4.5, 4.12, 7.30  # edge of the galleries, their floor, their underside, the ceiling
D0 = F + 4 * B                             # where the stairs begin
CX, D1, WIDE = 2.9, 22.6, 2.2              # half width and front of the landing over the exit; width of a flight
XC = 12 - F - 2 * B                        # half width of the middle piece of both end walls
MED, MEDR = 7.6, 2.45                      # the emblem in the floor
DOME = (0, 13.0)
DESK = (6.35, F + 2.5 * B)
DRAFT = os.path.join(tempfile.gettempdir(), 'lobby-room-draft')
BAD = br.BAD
BAGS = [rgb(c) for c in ('#5a3420', '#6e2a24', '#3c4a36', '#7a5530', '#40281e', '#2e4048', '#8a6a42', '#54202a', '#4a3a2a')]


def done(p, reach=.45, floor=.28, lamps=(), grime=.5, stand=True, tiny=.003, area=.010):
    """Mesh, creases, lamplight, wear. Faces under `area` share their corners with neighbours that bend by less than 63 degrees."""
    p.mats = [{'silver': 'brass', 'glow-flame': 'glow-lamp'}.get(m, m) for m in p.mats]
    if stand: p.points = [Vector((q.x, q.y, max(0, q.z))) for q in p.points]
    return lp.soften(lp.weld(p.build(reach, floor, lamps), grime, .40), tiny, area)


# ---------------------------------------------------------------- helpers
def aim(p, pts, tone, eye, ao=True):
    """A face that looks toward `eye`, whichever way its corners are given."""
    q = [Vector(v) for v in pts]; n = Vector()
    for a, b in zip(q, q[1:] + q[:1]): n += a.cross(b)
    turn = n.dot(Vector(eye) - sum(q, Vector()) / len(q)) < 0
    p.face(pts[::-1] if turn else pts, (tone[::-1] if turn else tone) if isinstance(tone, list) else tone, ao)


def rail(p, path, profile, tone):
    """A moulding along a way that may climb and curve: profile [(out, up, brightness)], `out` to the right of the way."""
    pts = [Vector(q) for q in path]; n = len(pts); rings = []; way = []
    for i, q in enumerate(pts):
        a = (q - pts[i - 1]).to_2d().normalized() if i else (pts[1] - q).to_2d().normalized(); b = (pts[i + 1] - q).to_2d().normalized() if i < n - 1 else a
        way.append(Vector((a.y + b.y, -a.x - b.x)) / max(.3, 1 + a.dot(b)))
    for o, u, *_ in profile: rings.append([(q.x + m.x * o, q.y + m.y * o, q.z + u) for q, m in zip(pts, way)])
    for r, s, (_, _, *t) in zip(rings, rings[1:], profile[1:]):
        for i in range(n - 1): p.face([r[i], r[i + 1], s[i + 1], s[i]], tone * (t[0] if t else 1))


def mirror_x(p, point, face):
    """Repeats everything since `point` and `face` on the other side of x = 0."""
    first = len(p.points); old = p.points[point:first]
    p.points += [Vector((-q.x, q.y, q.z)) for q in old]; p.tones += p.tones[point:first]; p.open += p.open[point:first]
    for k in range(face, len(p.faces)): p.faces.append(tuple(i - point + first for i in reversed(p.faces[k]))); p.mats.append(p.mats[k]); p.soft.append(p.soft[k])


def bend(p, first, line):
    """Wraps flat work drawn in `p.wall()` round a curved plan. line(u) gives the place and the way toward the viewer."""
    for i in range(first, len(p.points)): q = p.points[i]; (x, y), (nx, ny) = line(q.x); p.points[i] = Vector((x - nx * q.y, y - ny * q.y, q.z))


def kite(p, x, y, z, w, h, tone, ao=False): p.face([(x, y - h, z), (x + w, y, z), (x, y + h, z), (x - w, y, z)], tone, ao)
def stone(x, y, z=0.0, tone=MARBLE):
    """Marble gone yellow, with veins."""
    k = fuzz(x * 1.1, y * 1.1 + z * .6, 3); v = max(0, 1 - abs(fuzz(x * .8 + z * .5, y * .8 + z, 9)) * 7)
    return tone * (1.0 + .45 * k) * (1 - .42 * v)


def damask(p, x, y, s, tone):
    """A woven fleuron."""
    for pts, t in (([(0, -.31), (.055, .06), (0, .33), (-.055, .06)], 1.1), ([(.025, -.13), (.16, 0), (.21, .18), (.08, .07)], .8), ([(-.025, -.13), (-.08, .07), (-.21, .18), (-.16, 0)], .8)): p.face([(x + a * s, y + b * s, .010) for a, b in pts], tone * t, False)


def hole(p, x, y, z, s, tone=BLACK):
    """A flat keyhole, s metres tall."""
    ring = [(x + .24 * s * math.cos(a), y + .22 * s + .24 * s * math.sin(a), z) for a in (math.radians(k) for k in range(-52, 233, 24))]
    p.face([(x - .20 * s, y - .54 * s, z), (x + .20 * s, y - .54 * s, z)] + ring, tone, False)


def globe(p, x, y, z, r, n=12):
    old, p.mat = p.mat, 'glow-lamp'
    with p.moved((x, y, z)): p.turn([(r * .40, -r * .92), (r * .78, -r * .63), (r * .97, -r * .25), (r * .98, .20 * r), (r * .80, r * .60), (r * .45, r * .89), (0, r)], PAPER, n)
    p.mat = old


# ---------------------------------------------------------------- walls. Frame: the wall's face at y = 0, the viewer at -Y
FIELD = [(0, 0), (-.018, .030, 1.5), (-.065, .006, .72)]


def silk_field(p, w, h, x, y, rows=3):
    """Wine-red silk in a gilt moulding."""
    p.sweep(rect(w, h, x, y), [(.032, 0, .7), (.010, .036, 1.4), (-.030, .004, .8)], GILT * .85)
    p.face([(a, b, .005) for a, b in rect(w - .06, h - .06, x, y)], [SILK * .85, SILK * .85, SILK * 1.25, SILK * 1.25])
    for j in range(rows):
        v = y - h / 2 + (j + .5) * h / rows
        for q in ((0,) if j % 2 or w < .7 else (-w * .25, w * .25)): damask(p, x + q, v, .95, GILT * .42)


def lower_wall(p, a, b, n):
    """The ground floor under the galleries, 4.12 m: panelled dado, `n` fields of silk, frieze and cornice."""
    line, w = [(a, 0), (b, 0)], (b - a) / n
    p.sweep(line, [(.07, 0, .7), (.07, .22), (.03, .27, 1.4), (0, .29, 1.3)], DARK * 1.3, False)
    p.sweep(line, [(0, 1.12, .7), (.045, 1.16, 1.2), (.065, 1.24, 1.5), (0, 1.28, 1.3)], WOOD * 1.1, False)
    top_of_wall(p, line)
    with p.wall():
        quad(p, a, b, .28, 1.13, 0, DARK); quad(p, a, b, 1.27, 3.51, 0, WOOD * .7)
        for k in range(n): x = a + (k + .5) * w; p.sweep(rect(w - .16, .66, x, .71), FIELD, WOOD, cap=1.1); silk_field(p, w - .26, 1.92, x, 2.39)


def top_of_wall(p, line):
    p.sweep(line, [(0, 3.50, .7), (.035, 3.53, 1.4), (.035, 3.60, .9), (0, 3.62, 1.2)], GILT, False)
    p.sweep(line, [(0, 3.62), (0, 3.80, .85), (.05, 3.82, 1.3), (.06, 3.90, .8), (.13, 3.96, 1.3), (.15, 4.06, 1.0), (.19, UNDER + .004, 1.2)], WOOD, False)


def upper_wall(p, a, b, door=0.0):
    """The gallery's wall, 2.8 m from its own floor: striped silk, a guest door at x = `door` (None: no door), cornice."""
    line = [(a, 0), (b, 0)]; low = .22; dw, dh = .47, 2.02
    spans = [(a, b)] if door is None else [(a, door - dw), (door + dw, b)]
    p.sweep(line, [(0, 2.36, .7), (.03, 2.39, 1.4), (.03, 2.45, .9), (0, 2.47, 1.2)], GILT, False)
    p.sweep(line, [(0, 2.47), (0, 2.56, .85), (.05, 2.58, 1.3), (.09, 2.68, .9), (.17, 2.804, 1.25)], WOOD, False)
    for u, v in spans: p.sweep([(u, 0), (v, 0)], [(0, .84, .7), (.04, .88, 1.2), (.055, .94, 1.5), (0, .97, 1.3)], WOOD * 1.1, False)
    with p.wall():
        for u, v in spans:
            quad(p, u, v, low, .85, 0, DARK * 1.2); m = max(1, round((v - u) / .30))
            for k in range(m):
                x0, x1 = u + (v - u) * k / m, u + (v - u) * (k + 1) / m; t = MOSS * (1.35 if k % 2 else .95); quad(p, x0, x1, .96, 2.37, 0, t)
                if k % 2: damask(p, (x0 + x1) / 2, 1.98 if k % 4 == 1 else 1.42, .62, GILT * .55)
        if door is None: return
        x0, x1 = door - dw, door + dw
        quad(p, x0, x1, dh, 2.37, 0, MOSS)
        p.sweep([(x1, low), (x1, dh), (x0, dh), (x0, low)], [(.13, 0, .7), (.13, .045, 1.1), (.10, .072, 1.6), (.04, .046, .8), (0, .032, 1.3), (0, -.05, .6)], WOOD * 1.1, False)
        p.sweep([(x0 - .20, dh + .13), (x1 + .20, dh + .13), (x1 + .20, dh + .19), (door + .16, dh + .30), (door - .16, dh + .30), (x0 - .20, dh + .19)], [(0, 0), (0, .09, 1.2), (-.015, .115, 1.7), (-.035, .08, .8)], WOOD * 1.1, cap=1.0)
        quad(p, x0, x1, low, dh, -.045, WOOD * 1.15)
        for y0, y1 in ((.30, .82), (.98, 1.86)):
            for x in (door - .215, door + .215): p.sweep(rect(.33, y1 - y0, x, (y0 + y1) / 2), [(0, -.044), (-.012, -.030, 1.6), (-.03, -.058, .6), (-.07, -.040, 1.35)], WOOD * 1.1, cap=1.1)
        p.face([(door - .10, 1.50, -.026), (door + .10, 1.50, -.026), (door + .10, 1.62, -.026), (door - .10, 1.62, -.026)], BRASS * 1.1, False)
        with p.moved((x1 - .06, 1.0, -.045)): p.turn([(.030, 0), (.014, .02, .8), (.034, .05, 1.3), (0, .075, 1.6)], BRASS, 6)


def bay():
    p = Piece('bay')
    with p.moved((0, -F, 0)): lower_wall(p, -B / 2 - .004, B / 2 + .004, 3)
    return done(p)


def upper():
    p = Piece('upper')
    with p.moved((0, -F, 0)): upper_wall(p, -B / 2 - .004, B / 2 + .004)
    return done(p, grime=.3, stand=False)


# ---------------------------------------------------------------- galleries. Heights from the gallery's floor
FASCIA = [(-.06, -.38, .6), (0, -.38, .7), (.02, -.35, 1.4), (.02, -.31, .9), (-.01, -.30, .8), (-.01, -.13, 1.0), (.02, -.12, 1.4), (.05, -.04, 1.2), (.06, 0, 1.6), (-.18, 0, 1.3)]
CURB = [(.05, 0), (.05, .07, 1.1), (.03, .095, 1.5), (-.03, .095, 1.4), (-.05, .07, 1.1), (-.05, 0, .7)]
HAND = [(-.040, 0), (.040, 0, .6), (.056, .040, 1.2), (.028, .078, 1.7), (-.028, .078, 1.6), (-.056, .040, 1.2), (-.040, 0, .7)]
BACK = .09  # the balusters stand this far behind the edge


def one_baluster(p, tone=GILT * .72):
    """0.80 m, from the curb to the handrail."""
    p.turn([(.036, 0, .7), (.020, .07, 1.2), (.042, .24, 1.35), (.016, .52, .85), (.030, .80, 1.2)], tone, 5)


def baluster():
    p = Piece('baluster'); one_baluster(p); return done(p, .15, .6, grime=0)


def gallery():
    """One bay of gallery between two columns: soffit, front, balustrade. Origin on the boundary, at the gallery's floor."""
    p = Piece('gallery'); y = -(12 - GX); a, b = -B / 2, B / 2; line = [(a, y), (b, y)]
    p.sweep(line, FASCIA, WOOD * 1.1, False)
    p.face([(a, y + .1, 0), (b, y + .1, 0), (b, -F, 0), (a, -F, 0)], WINE * .5, False)
    m, d = (y - F) / 2, -y - F
    with p.moved((0, m, -.38), (180, 0, 0)):
        quad(p, a, b, -d / 2, d / 2, 0, DARK * 1.2)
        for k in range(2):
            x = a + (k + .5) * B / 2; p.sweep(rect(B / 2 - .24, d - .44, x, .04), [(0, 0), (-.02, .035, 1.3), (-.06, .035, 1.1), (-.08, .004, .7)], WOOD)
            p.sweep(rect(B / 2 - .62, d - .82, x, .04), [(0, .001), (-.015, .018, 1.5), (-.03, .001, .7)], GILT * .8, cap=False)
            for q, t in ((.26, GILT * .7), (.13, WINE)): p.face([(x + q * math.cos(i * PI / 4) * (1 if i % 2 == 0 else .62), .04 + q * math.sin(i * PI / 4) * (1 if i % 2 == 0 else .62), .010 + .02 * (.26 - q)) for i in range(8)], t, False)
    with p.wall((0, y - .0, 0)):
        for k in range(12): kite(p, a + (k + .5) * B / 12, -.215, -.004 + .0, .095, .055, GILT * (1.1 if k % 2 else .8))
    inner = [(a + .19, y + BACK), (b - .19, y + BACK)]
    p.sweep(inner, CURB, WOOD, False); p.sweep(inner, [(o, u + .89, *t) for o, u, *t in HAND], WOOD * 1.25, False)
    n = 15
    for k in range(n):
        with p.moved((a + .19 + (k + .5) * (B - .38) / n, y + BACK, .092)): one_baluster(p)
    return done(p, grime=0, stand=False)


def column():
    """From the floor through the gallery to the ceiling: marble gone yellow, green pedestal, gilt capitals."""
    p = Piece('column'); p.mat = 'marble'
    p.sweep(rect(.54, .54), [(0, 0, .7), (0, .12, .9), (-.03, .15, 1.4), (-.045, .16), (-.045, .90, 1.0), (-.01, .94, 1.4), (-.01, 1.02, 1.5), (-.05, 1.04, 1.2)], GREEN * 1.35, cap=1.2)
    for turn in range(0, 360, 90):
        with p.moved(rot=(0, 0, turn)), p.wall((0, -.225, 0)): p.sweep(rect(.32, .58, 0, .53), [(0, 0), (-.012, .012, 1.8), (-.03, .002, .8)], GILT * .8, cap=False)
    p.turn([(.225, 1.03), (.235, 1.07, 1.5), (.205, 1.10), (.20, 1.13, .8), (.215, 1.16, 1.4), (.186, 1.19, 1.1)], GILT, 12)
    n = 12; first = None; rings = []
    for k in range(6):
        z = 1.19 + k * .4425; r = .186 - .024 * (k / 5) ** 1.6; rings.append(p.add([(r * math.cos(a), r * math.sin(a), z) for a in (i / n * math.tau for i in range(n))], [stone(math.cos(i / n * math.tau) * 1.2, math.sin(i / n * math.tau) * 1.2, z * 1.4) * 1.05 for i in range(n)]))
    for a, b in zip(rings, rings[1:]):
        for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i))
    p.turn([(.164, 3.40), (.190, 3.43, 1.5), (.170, 3.47, .9), (.175, 3.52, .8), (.225, 3.66, 1.2), (.285, 3.80, 1.5), (.235, 3.83, .7)], GILT, 12, flute=.10)
    p.sweep(rect(.56, .56), [(-.05, 3.82, .6), (0, 3.83, .8), (0, 3.89, 1.4), (-.06, 3.92, 1.3), (-.06, 4.05), (-.01, 4.10, 1.3), (-.01, 4.13, 1.3)], MARBLE)
    p.sweep(rect(.42, .42), [(.0, 4.12), (.0, 5.36, .95), (.03, 5.40, 1.5), (.03, 5.46, 1.3), (-.02, 5.48, 1.3)], WOOD, cap=1.2)
    for turn in range(0, 360, 90):
        with p.moved(rot=(0, 0, turn)), p.wall((0, -.21, 0)): p.sweep(rect(.27, .62, 0, 4.98), [(0, 0), (-.012, .018, 1.6), (-.035, .004, .7)], GILT * .8, cap=False); kite(p, 0, 4.98, .004, .06, .17, GILT * .9)
    p.turn([(.15, 5.48), (.16, 5.52, 1.5), (.125, 5.56), (.122, 6.2), (.108, 6.86, 1.05)], MARBLE, 10)
    p.turn([(.11, 6.84), (.13, 6.87, 1.5), (.115, 6.90), (.19, 7.08, 1.4), (.20, 7.12, 1.5)], GILT, 8, flute=.10)
    p.sweep(rect(.42, .42), [(-.06, 7.10, .6), (0, 7.12), (0, 7.29, 1.1)], WOOD)
    return done(p, .4, .3)


# ---------------------------------------------------------------- floor
def floor():
    """4 x 4.33 m of inlaid marble: octagons in two tones with green corner stones."""
    p = Piece('floor'); p.mat = 'marble'; r = random.Random(8); n = 5; w, d = 4 / n, L / 6 / n; g, c = .006, .155
    quad(p, -2, 2, -L / 12, L / 12, .001, DARK * .6, False)
    for i in range(n):
        for j in range(n):
            x, y = -2 + (i + .5) * w, -L / 12 + (j + .5) * d; t = (MARBLE * .62 if (i + j) % 2 else TEA * .56) * r.uniform(.84, 1.08); a, b = w / 2 - g, d / 2 - g
            pts = [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]
            p.face([(x + u, y + v, .004) for u, v in pts], [stone(x + u + i * 7, y + v + j * 5, 0, t) for u, v in pts], False)
            for sx in (-1, 1):
                for sy in (-1, 1): q = [(x + sx * a, y + sy * b, .004), (x + sx * (a - c + .02), y + sy * b, .004), (x + sx * a, y + sy * (b - c + .02), .004)]; p.face(q if sx * sy > 0 else [q[0], q[2], q[1]], GREEN * r.uniform(.9, 1.5), False)
    return done(p, .1, 1, grime=.35)


def emblem(p, R=MEDR):
    """The hotel's keyhole in a compass star, 4.9 m across, inlaid. Upright for whoever comes from the lift."""
    n = 40; z = .008; ring = lambda r, z: [(r * math.cos(k / n * math.tau), r * math.sin(k / n * math.tau), z) for k in range(n)]
    for r0, r1, t in ((R, R - .07, GILT * .85), (R - .07, R - .40, GREEN * .95), (R - .40, R - .45, GILT * .85), (R - .45, R - 1.05, None), (R - 1.05, .92, None), (.92, .86, GILT * .9)):
        a, b = ring(r0, z), ring(r1, z)
        for k in range(n):
            j = (k + 1) % n; tone = [stone(*q[:2], 4) * .85 for q in (a[k], a[j], b[j], b[k])] if t is None else t; p.face([a[k], a[j], b[j], b[k]], tone, False)
    p.face(ring(.86, z), WINE * .8, False)
    for k in range(20): a = k / 20 * math.tau; c, s = math.cos(a), math.sin(a); q = R - .235; p.face([(c * (q + u) - s * v, s * (q + u) + c * v, z + .002) for u, v in ((-.10, 0), (0, -.13), (.10, 0), (0, .13))], GILT * .75 if k % 2 else MARBLE * .7, False)
    for m, r, w, z1, t in ((8, 1.62, .20, .010, TEA * .55), (8, 1.96, .26, .012, GREEN * 1.0)):
        for k in range(m):
            a = (k + (.5 if r < 1.9 else 0)) / m * math.tau; tip = (r * math.cos(a), r * math.sin(a), z1)
            for s in (-1, 1): q = [(.86 * math.cos(a), .86 * math.sin(a), z1), (.90 * math.cos(a + s * w), .90 * math.sin(a + s * w), z1), tip]; p.face(q[::-s], t * (1.35 if s > 0 else .8) if r < 1.9 or k % 2 else (WINE * (1.3 if s > 0 else .75)), False)
    for s, t, z1 in ((1.30, GILT * 1.0, .012), (1.08, BLACK, .015)): hole(p, 0, -.02, z1, s, t)


def ground():
    """What lies on the marble, in the room's own frame: the emblem, and the runner that leads from the lift to the exit."""
    p = Piece('ground')
    with p.moved((0, MED, 0)): emblem(p)
    hw = 1.38; bands = [(1.38, 1.33, DARK * .9, DARK * .9), (1.33, 1.25, GILT * .75, GILT * .75), (1.25, 1.00, WINE * .62, WINE * .62), (1.00, .95, GILT * .65, GILT * .65), (.95, 0, WINE * 1.05, WINE * 1.35)]
    cut = lambda x: math.sqrt((MEDR + .03) ** 2 - x * x)
    for a, b, side in ((.62, None, -1), (None, L - F - .06, 1)):
        m = 3 if a else 9
        for s in (-1, 1):
            for o, q, t0, t1 in bands:
                rows = []
                for x, t in ((o, t0), (q, t1)):
                    y0, y1 = (a, MED - cut(x)) if a else (MED + cut(x), b)
                    rows.append(p.add([(s * x, y0 + (y1 - y0) * k / m, .010 if x == hw else .018) for k in range(m + 1)], [t * (1 + .30 * fuzz(x * s * 2, (y0 + (y1 - y0) * k / m) * .8, 2)) for k in range(m + 1)], False))
                for k in range(m): f = (rows[0] + k, rows[1] + k, rows[1] + k + 1, rows[0] + k + 1); p.tie(f if s < 0 else f[::-1])
    y = 1.45
    while y < L - 1.2:
        if abs(y - MED) > MEDR + .75:
            for s in (-1, 1):  # keyhole-shaped sprays that point to the exit
                p.face([(0, y + .42, .021), (s * .30, y + .02, .021), (s * .13, y - .02, .021), (0, y + .20, .021)][::-s], GILT * .55, False)
                kite(p, s * 1.125, y, .021, .065, .15, GILT * .55)
            kite(p, 0, y - .12, .022, .10, .16, GILT * .7)
        y += 1.12
    return done(p, .1, 1, grime=.4)


# ---------------------------------------------------------------- ceiling
CW = 2 * GX / 4


def coffer():
    """One coffer over the hall, 4.6 x 4.25 m. Origin at the underside of the beams."""
    p = Piece('coffer')
    with p.moved(rot=(180, 0, 0)):
        p.sweep(rect(CW, B), [(0, 0), (-.15, 0, .9), (-.16, .03, 1.4), (-.24, .03, 1.1), (-.28, -.05, .7), (-.30, -.17, .8)], WOOD * 1.05)
        p.sweep(rect(CW - .60, B - .60), [(0, -.17), (-.13, -.17, 1.1), (-.17, -.21, 1.5), (-.19, -.29, .7), (-.31, -.32, 1.3), (-.35, -.38, .8)], PLASTER * .8)
        a, b = CW - 1.30, B - 1.30; p.face([(x, y, -.38) for x, y in rect(a, b)], SILK * .8)
        p.sweep(rect(a - .30, b - .30), [(.02, -.38), (0, -.35, 1.4), (-.04, -.38, .7)], GILT * .8, cap=False)
        for k in range(8):
            t = k * PI / 4; r = .78 if k % 2 == 0 else .50
            for s in (-1, 1): aim(p, [(0, 0, -.28), (r * math.cos(t), r * math.sin(t), -.37), (.26 * math.cos(t + s * PI / 8), .26 * math.sin(t + s * PI / 8), -.35)], GILT * (1.05 if s > 0 else .55), (0, 0, 9))
    return done(p, .7, .3, grime=0, stand=False)


def strip():
    """Ceiling over the gallery, one bay. Origin at the boundary."""
    p = Piece('strip'); d = 12 - GX
    with p.moved((0, -d / 2, 0), (180, 0, 0)):
        p.sweep(rect(B, d), [(0, 0), (-.14, 0, .9), (-.15, .03, 1.4), (-.22, .03, 1.1), (-.26, -.05, .7)], WOOD * 1.05); p.sweep(rect(B - .52, d - .52), [(0, -.05), (-.20, -.05, 1.2), (-.24, -.08, .6)], PLASTER * .7, cap=.75)
    return done(p, .6, .3, grime=0, stand=False)


def dome():
    """Two by two coffers with a shallow dome of coloured glass; night behind it. Origin at the underside of the beams."""
    p = Piece('dome'); n, R = 28, 3.72; w, d = CW, B
    ring = lambda r, z: [(r * math.cos((k + .5) / n * math.tau), r * math.sin((k + .5) / n * math.tau), z) for k in range(n)]
    def out(x, y, a=w, b=d): t = min(a / max(1e-6, abs(x)), b / max(1e-6, abs(y))); return x * t, y * t
    with p.moved(rot=(180, 0, 0)):
        p.sweep(rect(2 * w, 2 * d), [(0, 0), (-.15, 0, .9), (-.16, .03, 1.4), (-.24, .03, 1.1), (-.28, -.02, .7)], WOOD * 1.05)
        edge = ring(R + .22, -.02); a, b = w - .28, d - .28
        for k in range(n):
            q, r = edge[k], edge[(k + 1) % n]; u, v = out(*q[:2], a, b), out(*r[:2], a, b); pts = [(*u, -.02), (*v, -.02), r, q]
            if abs(abs(u[0]) - a) < 1e-6 and abs(abs(v[1]) - b) < 1e-6 or abs(abs(u[1]) - b) < 1e-6 and abs(abs(v[0]) - a) < 1e-6: pts.insert(1, (math.copysign(a, u[0]), math.copysign(b, u[1]), -.02))
            aim(p, pts, SILK * .9, (0, 0, 9))
        for sx in (-1, 1):  # gilt fleurons in the four spandrels
            for sy in (-1, 1):
                with p.moved((sx * (w - .80), sy * (d - .80), -.012), (0, 0, math.degrees(math.atan2(sy, sx)) + 90)): damask(p, 0, 0, 2.6, GILT * .8)
        prof = [(R + .24, -.02, .8), (R + .20, .06, 1.2), (R + .10, .09, 1.6), (R, .06, 1.1), (R - .03, -.12, .7), (R - .16, -.18, 1.2)]
        for i, ((r0, z0, _), (r1, z1, t)) in enumerate(zip(prof, prof[1:])):
            q, r = ring(r0, z0), ring(r1, z1)
            for k in range(n): j = (k + 1) % n; aim(p, [q[k], q[j], r[j], r[k]], (GILT if .05 < z1 or t == 1.5 else WOOD) * t, (0, 0, 99 if i < 2 else 3))
        rise = lambda r: -.18 - .44 * (1 - (r / (R - .16)) ** 2); rs = [R - .16, 2.75, 1.75, .95, .46]
        for i, (r0, r1) in enumerate(zip(rs, rs[1:])):
            q, r = ring(r0, rise(r0)), ring(r1, rise(r1))
            for k in range(n):
                j = (k + 1) % n; kind = (i, k % 4); p.mat = 'glow-night'; tone = PAPER
                if i == 0 and k % 2: p.mat, tone = 'walnut', GREEN * .8
                if i == 1 and k % 4 in (0, 3) or i == 3: p.mat, tone = 'walnut', rgb('#8a5a22') * .55
                if i == 2 and k % 4 in (1, 2): p.mat, tone = 'walnut', WINE * .55
                aim(p, [q[k], q[j], r[j], r[k]], tone, (0, 0, 3), False)
        p.mat = 'walnut'
        for k in range(0, n, 2):  # leading
            a = (k + .5) / n * math.tau; c, s = math.cos(a), math.sin(a); w_ = .035
            for r0, r1 in zip(rs[:-1], rs[1:]): aim(p, [(r0 * c - s * w_, r0 * s + c * w_, rise(r0) + .03), (r1 * c - s * w_, r1 * s + c * w_, rise(r1) + .03), (r1 * c + s * w_, r1 * s - c * w_, rise(r1) + .03), (r0 * c + s * w_, r0 * s - c * w_, rise(r0) + .03)], GILT * .5, (0, 0, 9))
        for r0 in rs[1:4]:
            q, r = ring(r0 + .03, rise(r0) + .028), ring(r0 - .03, rise(r0) + .028)
            for k in range(n): j = (k + 1) % n; aim(p, [q[k], q[j], r[j], r[k]], GILT * .5, (0, 0, 9))
        p.face([(.46 * math.cos(a), .46 * math.sin(a), rise(.46)) for a in (k / 12 * math.tau for k in range(12))], WOOD)
    return done(p, .6, .4, [((0, 0, -1.3), WARM, .5, 4.6)], grime=0, stand=False)


# ---------------------------------------------------------------- the chandelier
HANG = -.30


def keylight():
    """The great chandelier: a key, five metres long. It hangs by one ring and turns a little; that is node "sway"."""
    b = Piece('keylight'); b.mat = 'brass'; b.turn([(.05, -.36), (.10, -.33, 1.4), (.07, -.26, .9), (.30, -.14, 1.2), (.44, -.06, 1.5), (.46, 0, 1.0)], BRASS, 14, flute=.03)
    p = Piece('keylight_key'); p.mat = 'brass'; K = -1.62; g = BRASS * 1.15; size = scaled(p, 1.18); size.__enter__()
    dr.links(p, 0, 0, .02, -.44, g, .05, .20)
    with p.wall((0, 0, -.52)): p.pipe([(.10 * math.cos(a), .10 * math.sin(a), 0) for a in (k / 10 * math.tau for k in range(11))], .024, g * 1.2, 5)
    for s in (-1, 1):
        a = math.atan2(1.30, -K - .62 - .10); long = math.hypot(1.30, -K - .62 - .10)
        with p.moved((0, 0, -.60), (0, -s * math.degrees(a), 0)): dr.links(p, 0, 0, 0, -long, g * .9, .042, .19)
        with p.wall((s * 1.30, 0, K + .16)): p.pipe([(.07 * math.cos(q), .07 * math.sin(q), 0) for q in (k / 8 * math.tau for k in range(9))], .020, g, 4)
    with p.wall((0, 0, K)):
        with p.moved(rot=(0, 90, 0)):
            p.turn([(0, -1.62), (.16, -1.60, 1.3), (.16, -1.52, 1.1), (.10, -1.47, .8), (.18, -1.38, 1.5), (.18, -1.31, 1.2), (.125, -1.24, .85), (.120, 0, 1.05), (.125, 1.34, .95), (.15, 1.38, 1.5), (.15, 1.46, 1.2), (.11, 1.50, .9), (.11, 2.44, 1), (.16, 2.49, 1.5), (.16, 2.58, 1.2), (.07, 2.63, 1.0), (.09, 2.70, 1.5), (0, 2.78, 1.4)], g, 10)
        # The bow: a great quatrefoil ring round the hotel's shield.
        n = 32; r = lambda a: .70 + .10 * math.cos(4 * a); ring = [(-2.28 + r(a) * math.cos(a), r(a) * math.sin(a), 0) for a in (k / n * math.tau for k in range(n + 1))]
        p.pipe(ring, .100, g * 1.05, 6)
        for a in (90, 180, 270):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            with p.moved((-2.28 + .87 * c, .87 * s, 0), (0, 0, 0)): p.turn([(0, -.10, .7), (.085, -.05, .9), (.10, 0, 1.2), (.085, .05, 1.3), (0, .10, 1.5)], g * 1.1, 8)
        for a in (0, 90, 180, 270): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); p.pipe([(-2.28 + .30 * c, .36 * s, 0), (-2.28 + .74 * c, .74 * s, 0)], .040, g, 5)
        for turn in (0, 180):
            with p.moved((-2.28, 0, 0), (0, turn, 0)):
                shield = [(a * 2.5, b * 2.5) for a, b in ((0, -.17), (.10, -.09), (.12, .05), (.075, .15), (-.075, .15), (-.12, .05), (-.10, -.09))]
                p.sweep(shield, [(0, 0), (0, .05, 1.2), (-.03, .075, 1.5), (-.06, .055, .9)], g, cap=1.0); hole(p, 0, .01, .058, .42)
        bit = [(1.56, -.05), (2.40, -.05), (2.40, -.36), (2.22, -.36), (2.22, -.50), (2.40, -.50), (2.40, -1.02), (2.10, -1.02), (2.10, -.82), (1.88, -.82), (1.88, -1.02), (1.56, -1.02), (1.56, -.64), (1.72, -.64), (1.72, -.46), (1.56, -.46)]
        with p.moved((0, 0, -.08)): p.plate(bit, .16, g * .95, True)
    lamps, r = [], random.Random(5)
    spots = [(x, s * .52) for x in (-1.23, -.41, .41, 1.23) for s in (-1, 1)]
    for x, y in spots:
        s = 1 if y > 0 else -1
        p.pipe([(x, 0, K - .06), (x, s * .16, K - .24), (x, s * .36, K - .24), (x, y, K - .16), (x, y, K - .28)], .020, g, 4)
        with p.moved((x, y, K - .30)):
            p.turn([(.075, -.075, .8), (.090, -.045, 1.3), (.045, .0, 1.1), (.020, .04, 1.4)], g, 7)
            p.mat = 'glow-lamp'; p.turn([(.0, -.40), (.10, -.375), (.135, -.31), (.115, -.20), (.072, -.06)], PAPER, 8); p.mat = 'brass'
        lamps.append(((x * 1.18, y * 1.18, (K - .72) * 1.18), WARM, .75, 2.2))
    glass = rgb('#a89f86')
    for s in (-1, 1):  # strings of crystal from lamp to lamp
        for x in (-.82, 0, .82):
            u, v = x - .41, x + .41; q = [(u + (v - u) * t, s * .52, K - .42 - .60 * t * (1 - t)) for t in (0, .25, .5, .75, 1)]
            p.pipe(q, .012, glass, 3); dr.drop(p, x, s * .52, K - .57, .034, .17, glass * 1.2)
    p.turn([(0, K - .98, .8), (.05, K - .90, 1.4), (.02, K - .82), (.12, K - .66, 1.2), (.17, K - .54, 1.5), (.06, K - .42), (.05, K - .20), (.10, K - .12, 1.3), (.08, K - .05)], g, 9)
    for k in range(8): a = k / 8 * math.tau; dr.drop(p, .15 * math.cos(a), .15 * math.sin(a), K - .56, .026, .15, glass * 1.2)
    size.__exit__()
    return done(b, .3, .5, grime=0, stand=False), done(p, .3, .55, lamps, grime=0, stand=False, tiny=.006)


# ---------------------------------------------------------------- the stairs. Plan: a quarter of an ellipse round (CX, D0), y = d - L
N = 24; RISE = G / N


class Sweep:
    """One edge of a flight. u runs from its head to its foot, as whoever stands in the hall sees it on the right."""

    def __init__(self, a, b):
        self.a, self.b, self.ts = a, b, np.linspace(0, PI / 2, 400)
        x, y = a * np.cos(self.ts), b * np.sin(self.ts); self.s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); self.long = float(self.s[-1])
    def t(self, u): return float(np.interp(self.long - u, self.s, self.ts))
    def at(self, t, out=0.0):
        q = Vector((-self.b * math.cos(t), -self.a * math.sin(t))).normalized(); return CX + self.a * math.cos(t) + q.x * out, D0 - L + self.b * math.sin(t) + q.y * out
    def __call__(self, u): t = self.t(u); q = Vector((-self.b * math.cos(t), -self.a * math.sin(t))).normalized(); return self.at(t), (q.x, q.y)


INNER, OUTER = Sweep(GX - WIDE - CX, D1 - D0), Sweep(GX - CX, D1 + WIDE - D0)
MIDDLE = Sweep((INNER.a + OUTER.a) / 2, (INNER.b + OUTER.b) / 2)
RISERS = [float(np.interp(k / (N - 1) * MIDDLE.long, MIDDLE.s, MIDDLE.ts)) for k in range(N)]
def climb(t): return RISE * (1 + float(np.interp(t, MIDDLE.ts, MIDDLE.s)) / MIDDLE.long * (N - 1))
def even(edge, m, out=0.0, up=lambda t: 0.0): return [(*edge.at(t, out), up(t)) for t in (edge.t(edge.long * k / m) for k in range(m + 1))]


def flight(p):
    """The right-hand flight: steps, carpet, string, panelling below it, and the wall it climbs along."""
    parts = [(0, .16, WOOD, 1), (.16, .84, WINE * 1.2, 0), (.84, 1, WOOD, 1)]
    mix = lambda f, t, z: (INNER.at(t)[0] * (1 - f) + OUTER.at(t)[0] * f, INNER.at(t)[1] * (1 - f) + OUTER.at(t)[1] * f, z)
    for k, t in enumerate(RISERS):
        z = (k + 1) * RISE
        for f0, f1, tone, ao in parts:
            aim(p, [mix(f0, t, z - RISE), mix(f1, t, z - RISE), mix(f1, t, z), mix(f0, t, z)], [tone * .65, tone * .65, tone * 1.5, tone * 1.5], (CX + 4, D0 - L - 9, z))
            if k < N - 1: aim(p, [mix(f0, t, z), mix(f1, t, z), mix(f1, RISERS[k + 1], z), mix(f0, RISERS[k + 1], z)], [tone * 1.2, tone * 1.2, tone * .6, tone * .6], (0, 0, 99))
    # The string, its handrail, and the panelling under it.
    m = 14; low = .30
    rail(p, even(INNER, m, 0, climb), [(0, -low, .7), (.03, -low + .02, 1.3), (.012, -low + .07, .9), (.012, .05, 1.0), (.045, .07, 1.5), (.045, .115, 1.3), (-.075, .12, 1.1), (-.075, -.10, .7)], WOOD * 1.15)
    rail(p, even(INNER, m, -.015, lambda t: climb(t) + .91), HAND, WOOD * 1.3)
    rail(p, even(INNER, 10), [(.05, 0, .7), (.05, .22, .9), (.02, .27, 1.4), (0, .29, 1.2)], DARK * 1.3)
    first = len(p.points); high = lambda u: climb(INNER.t(u)) - low
    with p.wall():
        n = 16
        for k in range(n): a, b = INNER.long * k / n, INNER.long * (k + 1) / n; p.face([(a, 0, 0), (b, 0, 0), (b, high(b), 0), (a, high(a), 0)], DARK * 1.1)
        w = INNER.long / 8
        for k in range(8):
            a, b = k * w + .075, (k + 1) * w - .075; ha, hb = high(a) - .13, high(b) - .13; c = (a + b) / 2
            if hb > 1.75:
                p.sweep(rect(b - a, .72, c, .73), FIELD, WOOD, cap=1.1); q = [(a, 1.24), (b, 1.24), (b, hb), (a, ha)]
                p.sweep(q, [(.0, 0, .7), (-.012, .032, 1.45), (-.045, .028, 1.1), (-.06, .004, .6)], GILT * .8, cap=False); p.face([(x + (c - x) * .10, y + (.05 if y < 1.3 else -.05), .006) for x, y in q], [SILK * .8, SILK * .8, SILK * 1.2, SILK * 1.2])
                if hb > 2.1: damask(p, c, (1.24 + hb) / 2, 1.2, GILT * .45)
            elif hb > .55: p.sweep([(a, .37), (b, .37), (b, hb), (a, ha)], FIELD, WOOD, cap=1.1)
    bend(p, first, INNER)
    # The wall beside the flight, up to the gallery.
    first = len(p.points); base = lambda u: climb(OUTER.t(u)); n = 16; top = 3.62
    with p.wall():
        for k in range(n):
            a, b = OUTER.long * k / n, OUTER.long * (k + 1) / n; ca, cb = base(a) - RISE - .05, base(b) - RISE - .05; da, db = min(top, ca + 1.15), min(top, cb + 1.15)
            if ca < UNDER: p.face([(a, min(ca, UNDER), 0), (b, cb, 0), (b, max(db, cb), 0), (a, max(da, min(ca, UNDER)), 0)], WOOD * .9)
            if db < top: p.face([(a, da, 0), (b, db, 0), (b, top, 0), (a, top, 0)], [SILK * 1.0, SILK * 1.0, SILK * 1.3, SILK * 1.3])
            if ca < UNDER and max(ca, cb) > top - .2: p.face([(a, min(UNDER, max(ca, top)), 0), (b, max(cb, top), 0), (b, UNDER, 0), (a, UNDER, 0)], WOOD * .9)
        for k in range(17):
            u = OUTER.long - .32 - k * .50
            for j in range(3):
                y = 1.95 + .62 * j + (.31 if k % 2 else 0)
                if base(u) + 1.25 < y < top - .30 and not any(abs(u - (OUTER.long - q)) < .50 and abs(y - base(OUTER.long - q) - 1.72) < .68 for q in (1.75, 3.55)): damask(p, u, y, .82, GILT * .42)
        for q, way in ((1.75, 1), (3.55, -1)): sitter(p, OUTER.long - q, base(OUTER.long - q) + 1.72, way)
        w = .80
        for k in range(12):
            b = OUTER.long - .12 - k * w; a = b - w + .12; ya, yb = base(a) + .10, base(b) + .10
            if ya + .72 < top - .15: p.sweep([(a, ya), (b, yb), (b, yb + .66), (a, ya + .66)], [(0, 0), (-.014, .028, 1.5), (-.05, .010, .8)], WOOD, cap=1.1)
    bend(p, first, OUTER)
    path_ = [q for q in even(OUTER, 15, 0, climb) if q[2] + .95 < top - .05]; rail(p, [(x, y, z + .91) for x, y, z in path_], [(0, -.05, .7), (.04, -.01, 1.2), (.06, .05, 1.5), (0, .08, 1.3)], WOOD * 1.15)
    path_ = [(x, y, 0) for x, y, z in even(OUTER, 15, 0, climb) if z < 3.66]
    rail(p, path_, [(0, 3.50, .7), (.035, 3.53, 1.4), (.035, 3.60, .9), (0, 3.62, 1.2)], GILT); rail(p, path_, [(0, 3.62), (0, 3.80, .85), (.05, 3.82, 1.3), (.06, 3.90, .8), (.13, 3.96, 1.3), (.15, 4.06, 1.0), (.10, 4.13, 1.2)], WOOD)
    rail(p, even(OUTER, 13, 0, lambda t: G), FASCIA, WOOD * 1.1); rail(p, even(OUTER, 13, -BACK, lambda t: G), [(.05, 0), (.05, .08, 1.1), (-.05, .092, 1.5)], WOOD); rail(p, even(OUTER, 13, -BACK, lambda t: G + .89), [(-.045, 0), (.045, 0, .6), (.05, .05, 1.2), (-.05, .075, 1.6)], WOOD * 1.25)
    first = len(p.points)
    with p.wall(): [kite(p, .3 + k * .55, G - .215, -.003, .095, .055, GILT * (1.1 if k % 2 else .8)) for k in range(20)]
    bend(p, first, OUTER)


def sitter(p, x, y, way):
    """A dark portrait in an oval frame: collar, shoulders, and where the face should be only varnish."""
    ring = [(x + .30 * math.cos(a), y + .40 * math.sin(a)) for a in (k / 14 * math.tau for k in range(14))]
    p.sweep(ring, [(.075, 0, .7), (.06, .05, 1.1), (.02, .060, 1.6), (-.01, .012, .8)], GILT, cap=False)
    p.face([(a, b, .013) for a, b in ring], [rgb('#3a2a1c') * (.7 + .9 * (b > y)) for a, b in ring], False)
    p.face([(x + u * .92, y + v, .016) for u, v in ((-.25, -.22), (-.12, -.36), (.12, -.36), (.25, -.22), (.16, -.06), (.06, 0), (-.06, 0), (-.16, -.06))], BLACK * 1.5, False)
    p.face([(x + .095 * math.cos(a) + .015 * way, y + .13 + .13 * math.sin(a), .018) for a in (k / 10 * math.tau for k in range(10))], rgb('#7d6446') * .8, False)
    p.face([(x - .07, y - .02, .019), (x, y - .10, .019), (x + .07, y - .02, .019), (x, y + .015, .019)], PAPER * .7, False)


def newel(p, x, y, lamp=True):
    """The post at the foot of a flight, with a globe on a brass stem."""
    with p.moved((x, y, 0)):
        p.sweep(rect(.38, .38), [(.02, 0, .7), (.02, .20), (0, .24, 1.5), (0, 1.16), (.03, 1.20, 1.4), (.04, 1.27, 1.5), (-.03, 1.30, 1.3)], WOOD * 1.1, cap=1.2)
        for turn in range(0, 360, 90):
            with p.moved(rot=(0, 0, turn)), p.wall((0, -.19, 0)): p.sweep(rect(.26, .76, 0, .72), [(0, 0), (-.01, .016, 1.6), (-.03, .004, .7), (-.05, .012, 1.3)], WOOD, cap=1.15)
        p.mat = 'walnut'
        p.turn([(.13, 1.30, .8), (.14, 1.33, 1.4), (.05, 1.40, .9), (.075, 1.50, 1.4), (.030, 1.60, .9), (.026, 1.92, 1.1), (.060, 1.96, 1.5), (.030, 2.00, .9), (.10, 2.07, 1.4), (.085, 2.09, 1.0)], BRASS * 1.2, 10)
        globe(p, 0, 0, 2.22, .18)
        p.mat = 'walnut'; p.turn([(.070, 2.37, .9), (.04, 2.41, 1.4), (0, 2.49, 1.5)], BRASS, 6); p.mat = 'walnut'


def gate(p, half):
    """Wrought iron and gilt, shut; the lock in its middle is as large as a wheel. In wall coordinates round x = 0."""
    top = lambda x: 2.18 + .50 * (1 - (x / half) ** 2); iron = IRON * 1.7
    for x in (-half + .02, half - .02): p.box((.05, 2.24, .05), (x, 1.12, .02), iron, 'BD')
    for y in (.10, .98, 1.94): p.box((2 * half, .045, .035), (0, y, .015), iron * 1.1, 'BLR')
    p.pipe([(x, top(x), .02) for x in (half * (k / 5 - 1) for k in range(11))], .024, iron, 4)
    n = 12
    for k in range(n):
        x = half * (-1 + (2 * k + 1) / n); h = top(x)
        p.pipe([(x, .06, .015), (x, h + .06, .015)], .015, iron, 4)
        with p.moved((x, h + .06, .015), (-90, 0, 0)): p.mat = 'brass'; p.turn([(.020, 0), (.036, .035, 1.3), (0, .15, 1.6)], BRASS, 4); p.mat = 'walnut'
    p.mat = 'brass'
    for s in (-1, 1):  # C-scrolls above and below the lock
        for y, f in ((.54, 1), (2.06, -1)): p.pipe([(s * (half * .78 + .11 * math.cos(a) * q), y + f * .13 * math.sin(a) * q, .035) for a, q in ((k * .75 + .4, 1 - k * .085) for k in range(9))], .015, BRASS * .9, 3)
    for q, t in ((1, .8), (.6, 1.5)): kite(p, 0, .56, .036 + .004 * (1 - q), .085 * q, .19 * q, BRASS * t)
    ring = [(.43 * math.cos(a), 1.46 + .43 * math.sin(a)) for a in (k / 20 * math.tau for k in range(20))]
    p.sweep(ring, [(.02, .0, .6), (.02, .055, 1.0), (-.03, .085, 1.6), (-.07, .060, .8), (-.085, .066, 1.3)], BRASS, cap=.95)
    for k in range(10): a = (k + .5) / 10 * math.tau; kite(p, .385 * math.cos(a), 1.46 + .385 * math.sin(a), .088, .016, .016, BRASS * 1.7)
    p.mat = 'walnut'
    hole(p, 0, 1.47, .070, .62, GILT * 1.35); hole(p, 0, 1.47, .073, .54, BLACK * .5)


def hall_clock(p, R=.84):
    """The lobby's clock: opal glass with a light behind it, and a keyhole where its middle should be. In wall coordinates."""
    n = 28; ring = [(R * math.cos(a), R * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    p.mat = 'walnut'
    for k in range(22):  # rays
        a = (k + .5) / 22 * math.tau; c, s = math.cos(a), math.sin(a); long = (.30 if k % 2 else .20) * (1 if s > -.5 else .55); w = .075
        for q in (-1, 1): p.face([((R - .02) * c - q * s * w, (R - .02) * s + q * c * w, .02), ((R + long) * c, (R + long) * s, .02), ((R - .02) * c, (R - .02) * s, .055)][::-q], BRASS * (1.15 if q * c + s > 0 else .6))
    p.sweep(ring, [(.03, .0, .6), (.03, .06, 1.0), (.0, .11, 1.6), (-.05, .09, .9), (-.07, .06, 1.3), (-.075, .045, .7)], BRASS, cap=False)
    p.mat = 'glow-dial'; p.face([(x * .92, y * .92, .046) for x, y in ring], PAPER, False); p.mat = 'walnut'
    for k in range(12): a = k / 12 * math.tau; c, s = math.cos(a), math.sin(a); w, r0 = (.026, .56) if k % 3 == 0 else (.014, .61); p.face([(r0 * c + s * w, r0 * s - c * w, .049), (.71 * c + s * w, .71 * s - c * w, .049), (.71 * c - s * w, .71 * s + c * w, .049), (r0 * c - s * w, r0 * s + c * w, .049)], BLACK, False)
    for a, long, w in ((math.radians(-28), .50, .030), (math.radians(118), .68, .022)):
        c, s = math.cos(a), math.sin(a); p.face([(u * c - v * s, u * s + v * c, .052) for u, v in ((.20, -w * .7), (long * .7, -w * 1.3), (long, 0), (long * .7, w * 1.3), (.20, w * .7))], BLACK, False)
    p.face([(.215 * math.cos(a), .215 * math.sin(a), .054) for a in (k / 16 * math.tau for k in range(16))], GILT * .9, False); hole(p, 0, 0, .057, .30, BLACK * .4)


def fan(p, w, h, y0, mat='glow-night', rays=7, seed=3):
    """Half-round light of coloured glass: night behind it, gilt bars before it. In wall coordinates."""
    n = 12; rim = lambda q, z: [(q * w / 2 * math.cos(k / n * PI), y0 + q * h * math.sin(k / n * PI), z) for k in range(n + 1)]
    a, b, c = rim(1, -.10), rim(.68, -.10), rim(.34, -.10)
    for k in range(n):
        for i, (u, v) in enumerate(((a, b), (b, c))):
            p.mat, t = mat, PAPER
            if i == 0 and k % 4 in (0, 3): p.mat, t = 'walnut', (rgb('#8a5a1c') if k % 8 < 4 else GREEN * 1.5)
            p.face([u[k], u[k + 1], v[k + 1], v[k]], t, False)
    p.mat = 'walnut'; p.face([*c, ], WINE * 1.1, False)
    for k in range(1, rays + 1): t = k / (rays + 1) * PI; x, y = math.cos(t), math.sin(t); s = .028; p.face([(.34 * w / 2 * x + y * s, y0 + .34 * h * y - x * s, -.07), (w / 2 * x + y * s, y0 + h * y - x * s, -.07), (w / 2 * x - y * s, y0 + h * y + x * s, -.07), (.34 * w / 2 * x - y * s, y0 + .34 * h * y + x * s, -.07)], GILT * .8)
    for q in (.34, .68):
        u, v = rim(q + .025, -.068), rim(q - .025, -.068)
        for k in range(n): p.face([u[k], u[k + 1], v[k + 1], v[k]], GILT * .8)
    out = [(x, y) for x, y, _ in rim(1, 0)]
    p.sweep(out, [(.14, 0, .7), (.13, .05, 1.2), (.07, .075, 1.6), (.02, .04, .9), (0, .05, 1.4), (0, -.10, .7)], WOOD * 1.1, False); p.box((w + .30, .09, .12), (0, y0 - .045, .06), WOOD * 1.1, 'B')
    return out


def landing(p):
    """Over the exit: soffit, front, balustrade with the clock; the way to the exit under it; the back wall."""
    y0, y1, back = D1 - L, L - F - L, -F
    line = [(-CX, y0), (CX, y0)]
    p.sweep(line, [(o, u + G, *t) for o, u, *t in FASCIA], WOOD * 1.1, False)
    p.face([(-CX, y0 + .1, G), (CX, y0 + .1, G), (CX, back, G), (-CX, back, G)], WINE * .5, False)
    with p.wall((0, y0, 0)): [kite(p, -2.72 + k * .4185, G - .215, -.004, .095, .055, GILT * (1.1 if k % 2 else .8)) for k in range(14)]
    d = y1 - y0
    with p.moved((0, (y0 + y1) / 2, UNDER), (180, 0, 0)):
        quad(p, -CX, CX, -d / 2, d / 2, 0, DARK * 1.2); p.sweep(rect(3.4, d - .5), [(0, 0), (-.02, .0, 1.3), (-.06, -.0, 1.1)], WOOD, cap=False)
        for x, w in ((-1.95, 1.45), (0, 2.1), (1.95, 1.45)): p.sweep(rect(w, d - .5, x), [(0, 0), (-.02, .018, 1.4), (-.06, .018, 1.1), (-.08, .002, .7)], WOOD); p.sweep(rect(w - .4, d - .9, x), [(0, .004), (-.03, .004, 1.2)], GILT * .85, cap=False)
    for s in (-1, 1):
        u, v = sorted((s * 1.18, s * (CX - .16))); q = [(u, y0 + BACK), (v, y0 + BACK)]; p.sweep(q, [(o, z + G, *t) for o, z, *t in CURB], WOOD, False); p.sweep(q, [(o, z + G + .89, *t) for o, z, *t in HAND], WOOD * 1.25, False)
        with p.moved((s * (CX + .02), y0 + .06, 0)):  # posts, and the pillars under them
            p.sweep(rect(.32, .32), [(0, G - .38), (0, G + 1.0), (.03, G + 1.03, 1.5), (.03, G + 1.09, 1.3), (-.03, G + 1.11, 1.2)], WOOD * 1.1, cap=1.2)
            p.turn([(.10, G + 1.11), (.05, G + 1.15, .9), (.12, G + 1.27, 1.4), (.08, G + 1.38, 1.5), (0, G + 1.44, 1.5)], GILT, 9)
            p.sweep(rect(.42, .42), [(.03, 0, .7), (.03, .22), (0, .27, 1.4), (0, 3.60), (.03, 3.64, 1.5), (0, 3.68), (.0, 3.86), (.05, 4.0, 1.4), (.05, 4.12, 1.2)], WOOD * 1.1)
            for turn in (0, -90 * s):
                with p.moved(rot=(0, 0, turn)), p.wall((0, -.21, 0)): p.sweep(rect(.26, 2.95, 0, 1.95), [(0, 0), (-.012, .018, 1.6), (-.035, .004, .7)], GILT * .85, cap=False)
        with p.moved((s * CX, (y0 + y1) / 2, 0), (0, 0, -90 * s)): lower_wall(p, -d / 2, d / 2, 2)
    with p.moved((0, y0 - .07, 5.24)), p.wall(): hall_clock(p)
    # The wall round the exit. The game's casing covers |x| < 1.5 up to 4.0.
    with p.moved((0, back, 0)):
        for s in (-1, 1):
            u, v = sorted((s * 1.64, s * CX)); lower_wall(p, u, v, 1)
            p.box((.035, .085, 3.62), (s * 1.6225, -.0425, 1.81), WOOD, 'BTD'); p.box((.035, .205, UNDER - 3.60), (s * 1.6225, -.1025, (UNDER + 3.60) / 2), WOOD, 'BT')  # closes the ends of the mouldings
        with p.wall():
            for s in (-1, 1):
                u, v = sorted((s * 1.2, s * 1.64)); quad(p, u, v, 0, 3.5, 0, DARK * 1.1); p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], DARK)
            quad(p, -1.64, 1.64, 3.5, UNDER, 0, DARK * 1.1); p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)
        # Upper floor: a fan of coloured glass behind the clock.
        w, h, z = 3.9, 1.90, 4.95; top = 6.86
        with p.moved((0, 0, G)):
            p.sweep([(-XC, 0), (XC, 0)], [(0, 2.36, .7), (.03, 2.39, 1.4), (.03, 2.45, .9), (0, 2.47, 1.2)], GILT, False); p.sweep([(-XC, 0), (XC, 0)], [(0, 2.47), (0, 2.56, .85), (.05, 2.58, 1.3), (.09, 2.68, .9), (.17, 2.804, 1.25)], WOOD, False)
        with p.wall():
            out = fan(p, w, h, z); m = len(out) // 2
            p.face([(XC, z, 0), (XC, top, 0), (0, top + .02, 0)] + [(x, y, 0) for x, y in out[m::-1]], MOSS * 1.2); p.face([(0, top + .02, 0), (-XC, top, 0), (-XC, z, 0)] + [(x, y, 0) for x, y in out[:m - 1:-1]], MOSS * 1.2)
            quad(p, -XC, XC, G + .1, z, 0, DARK * 1.2)


GATE = (GX - WIDE + .19 + GX - .25) / 2, (WIDE - .44) / 2


def stairgate():
    """The gate of either flight. Origin on the floor, in its middle."""
    p = Piece('stairgate')
    with p.wall(): gate(p, GATE[1])
    return done(p, .3, .35, [((s * 1.05, -.25, 2.25), WARM, .9, 2.2) for s in (-1, 1)], grime=.2)


def under_steps():
    """A dark slope under the steps of both flights, so that no crack between them shows the outside."""
    p = Piece('under_steps'); m = 12
    for k in range(m):
        t0, t1 = (PI / 2 * (k + q) / m for q in (0, 1)); aim(p, [(*INNER.at(t0, .01), climb(t0) - RISE - .04), (*OUTER.at(t0, -.02), climb(t0) - RISE - .04), (*OUTER.at(t1, -.02), climb(t1) - RISE - .04), (*INNER.at(t1, .01), climb(t1) - RISE - .04)], DARK * .6, (0, 0, 99), False)
    mirror_x(p, 0, 0)
    return done(p, .1, 1, grime=0)


def grandstair():
    """Everything at the exit's end of the lobby. Origin on the floor, in the middle of the back boundary."""
    p = Piece('grandstair'); y = D0 - L
    flight(p)
    newel(p, GX - WIDE, y)
    with p.moved(((GX + 12 - F) / 2, y, 0)): lower_wall(p, (GX - 12 + F) / 2, (12 - F - GX) / 2, 2)  # closes the aisle beside the stairs
    mirror_x(p, 0, 0)
    landing(p)
    lamps = [((s * (GX - WIDE), y - .1, 2.25), WARM, .8, 2.4) for s in (-1, 1)] + [((0, D1 - L - .9, 5.2), WARM, .5, 2.4)] + [((s * 2.3, -1.8, 2.6), WARM, .5, 2.6) for s in (-1, 1)]
    return done(p, .45, .28, lamps, grime=.35, tiny=.005, area=.045)


def balusters():
    """(x, d, height) of every single baluster round the stairs."""
    out = []
    for edge, m, back, up in ((OUTER, 41, -BACK, lambda t: G + .092), (INNER, 29, -.015, lambda t: climb(t) + .115)):
        for k in range(m):
            u = edge.long * (k + .5) / m; t = edge.t(u); x, y = edge.at(t, back)
            for s in (-1, 1): out.append((s * x, y + L, up(t)))
    for s in (-1, 1): out += [(s * (1.27 + k * .235), D1 + BACK, G + .092) for k in range(6)]
    return out


# ---------------------------------------------------------------- the lift's wall
def liftwall(high=4.5):
    """The middle of the wall behind you: a flat bed for the lift's own front, and a gilt sun over it. Origin on the boundary."""
    p = Piece('liftwall'); f = .012
    with p.wall((0, -f, 0)):
        for x0, x1, y0, y1 in ((-2.68, -.86, 0, high), (.86, 2.68, 0, high), (-.86, .86, 2.76, high)):
            nx, ny = max(1, round((x1 - x0) / .6)), max(1, round((y1 - y0) / .75))
            for i in range(nx):
                for j in range(ny): q = [(x0 + (x1 - x0) * (i + a) / nx, y0 + (y1 - y0) * (j + b) / ny) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; p.face([(a, b, 0) for a, b in q], [stone(a, b, 2, GREEN * 1.5) for a, b in q])
        for s in (-1, 1):  # a thin line of gold inlay
            for x0, x1, y0, y1 in ((1.86, 1.89, .30, high - .22), (2.42, 2.45, .30, high - .22), (1.86, 2.45, .30, .33), (1.86, 2.45, high - .25, high - .22)): u, v = sorted((s * x0, s * x1)); quad(p, u, v, y0, y1, .003, GILT * .9)
            kite(p, s * 2.155, 2.4, .004, .13, .42, GILT * .8); kite(p, s * 2.155, 2.4, .0055, .08, .30, WINE)
    for s in (-1, 1):  # pilasters at both sides of the bed
        u, v = sorted((s * (XC - .12), s * (XC + .02))); p.face([(u, -F + .01, 0), (v, -F + .01, 0), (v, -F + .01, high + .2), (u, -F + .01, high + .2)], DARK)
        x = s * (2.6 + XC) / 2; w = XC - 2.6
        p.sweep([(x - w / 2, 0), (x - w / 2, -.38), (x + w / 2, -.38), (x + w / 2, 0)], [(0, 0, .7), (0, .25), (-.03, .30, 1.4), (-.03, 1.06), (0, 1.10, 1.4), (0, 1.24, 1.2), (-.04, 1.28, 1.4), (-.04, 3.75), (0, 3.80, 1.5), (-.03, 3.86), (-.03, 4.12), (0, 4.20, 1.4), (0, high, 1.2)], WOOD * 1.05, False)
        with p.wall((x, -.34, 0)): p.sweep(rect(.42, 2.2, 0, 2.52), [(0, 0), (-.015, .022, 1.6), (-.05, .004, .6)], GILT * .85, cap=False); p.face([(a, b, .003) for a, b in rect(.34, 2.12, 0, 2.52)], SILK * 1.1); [damask(p, 0, y, .85, GILT * .5) for y in (1.9, 2.55, 3.2)]
        with p.wall((x, -.355, 0)): p.sweep(rect(.42, .60, 0, .69), FIELD, WOOD, cap=1.1)
    p.face([(-2.6, -f, high), (2.6, -f, high), (2.6, -.40, high), (-2.6, -.40, high)], DARK * .9)
    line = [(-XC, 0), (XC, 0)]; prof = [(.38, high, .7), (.42, high + .03, 1.4), (.42, high + .10, 1.0), (.36, high + .13, .8), (.36, high + .30), (.42, high + .34, 1.4), (.50, high + .42, 1.2), (.50, high + .47, 1.6), (F, high + .50, 1.3)]
    p.sweep(line, prof, WOOD * 1.1, False)
    for s in (-1, 1): aim(p, [(s * XC, -.2, high), *[(s * XC, -o, z) for o, z, *_ in prof], (s * XC, -.2, high + .50)], WOOD, (s * 9, -1, 5))
    with p.wall((0, -.36, 0)): [kite(p, -2.88 + k * .48, high + .215, .003, .15, .065, GILT * (1.0 if k % 2 else .7)) for k in range(13)]
    z = high + .50
    with p.moved((0, -F, 0)):
        with p.moved((0, 0, G)): p.sweep(line, [(0, 2.36, .7), (.03, 2.39, 1.4), (.03, 2.45, .9), (0, 2.47, 1.2)], GILT, False); p.sweep(line, [(0, 2.47), (0, 2.56, .85), (.05, 2.58, 1.3), (.09, 2.68, .9), (.17, 2.804, 1.25)], WOOD, False)
        with p.wall():
            quad(p, -XC, XC, z - .05, G + 2.37, 0, MOSS * 1.1); n = 14
            for k in range(n):
                a, b = k / n * PI, (k + 1) / n * PI; m = (a + b) / 2; q = lambda r, t, o: (r * math.cos(t), z + .03 + r * .86 * math.sin(t), o); t = GILT if k % 2 == 0 else WINE * 1.25; far = 1.86 if k % 2 == 0 else 1.70
                p.face([q(.42, a, .02), q(far - .12, a, .02), q(far, m, .07), q(.42, m, .07)], t * 1.1); p.face([q(.42, m, .07), q(far, m, .07), q(far - .12, b, .02), q(.42, b, .02)], t * .7)
            p.sweep([(.42 * math.cos(k / 12 * PI), z + .03 + .40 * math.sin(k / 12 * PI)) for k in range(13)], [(.05, .0, .7), (.04, .09, 1.2), (0, .11, 1.6), (-.03, .07, .8)], GILT, cap=.7)
            hole(p, 0, z + .19, .074, .27)
        for s in (-1, 1):
            a, b = sorted((s * XC, s * (12 - F))); side = [(a, 0), (b, 0)]
            p.sweep(side, [(0, UNDER - .05), (0, UNDER + .10, .8), (.03, UNDER + .12, 1.4), (.03, UNDER + .42, 1.0), (.07, UNDER + .45, 1.4), (.10, UNDER + .54, 1.1), (.02, UNDER + .60, 1.6), (0, UNDER + .60)], WOOD, False)
            with p.moved((0, 0, G)): p.sweep(side, [(0, 2.36, .7), (.03, 2.39, 1.4), (.03, 2.45, .9), (0, 2.47, 1.2)], GILT, False); p.sweep(side, [(0, 2.47), (0, 2.56, .85), (.05, 2.58, 1.3), (.09, 2.68, .9), (.17, 2.804, 1.25)], WOOD, False)
            with p.wall():
                quad(p, a, b, UNDER + .58, G + 2.37, 0, WOOD * .75); w = (b - a) / 3
                for k in range(3): silk_field(p, w - .34, 1.78, a + (k + .5) * w, 5.80, 2)
                for k in range(11): kite(p, a + (k + .5) * (b - a) / 11, UNDER + .27, .034, .12, .06, GILT * (1.0 if k % 2 else .7))
    return done(p, .4, .3, grime=.3, area=.045)


# ---------------------------------------------------------------- the main entrance
PORCH, DRUM, RD = -(12 - GX) + .18, -1.72, 1.36   # face of the screen, middle of the drum, its radius


def entrance():
    """Revolving door between two columns: screen, drum, fanlight, night and rain; the chain. The wings are node "wings"."""
    p = Piece('entrance'); r = random.Random(12); h = 2.56; arcp = lambda a, R=RD, z=0.0: (R * math.sin(math.radians(a)), DRUM - R * math.cos(math.radians(a)), z)
    x1 = 1.06
    with p.moved((0, PORCH, 0)):
        top_of_wall(p, [(-B / 2, 0), (B / 2, 0)])
        with p.wall():
            for s in (-1, 1):
                a, b = sorted((s * x1, s * B / 2)); c = (a + b) / 2; w = b - a
                quad(p, a, b, 0, 1.10, 0, DARK * 1.2); p.sweep(rect(w - .22, .66, c, .66), FIELD, WOOD * 1.1, cap=1.1); quad(p, a, b, 0, .22, .04, DARK); p.box((w, .07, .09), (c, 1.10, .045), WOOD * 1.2, 'BLR')
                light = arch(w - .34, 1.52, c, 1.24, 8); p.mat = 'glow-night'; p.face([(u, v, -.06) for u, v in light], PAPER, False); p.mat = 'walnut'; rain(p, r, c - w / 2 + .20, c + w / 2 - .20, 1.28, 2.45, -.056, 10)
                p.sweep(light, [(.17, 0, .7), (.12, .035, 1.3), (.04, .05, 1.6), (0, .02, .9), (0, -.06, .7)], WOOD * 1.1); quad(p, a, a + .17 - .0, 1.12, 2.9, -.001, WOOD * .9); quad(p, b - .17, b, 1.12, 2.9, -.001, WOOD * .9)
                h_ = light[2:]; m = len(h_) // 2; p.face([(b, h_[0][1], -.002), (b, 2.9, -.002), (c, 2.9, -.002)] + [(u, v, -.002) for u, v in h_[m::-1]], WOOD * .9); p.face([(c, 2.9, -.002), (a, 2.9, -.002), (a, h_[-1][1], -.002)] + [(u, v, -.002) for u, v in h_[:m - 1:-1]], WOOD * .9)
                p.mat = 'walnut'; p.box((.022, 1.5, .022), (c, 1.99, -.04), BRASS, 'BTD'); [p.box((w - .36, .022, .022), (c, y, -.04), BRASS, 'BLR') for y in (1.62, 2.02)]; p.mat = 'walnut'
            quad(p, -x1, x1, h, 2.92, -.002, WOOD); quad(p, -B / 2, B / 2, 2.88, 2.96, 0, WOOD)
            out = fan(p, 3.10, .60, 2.97); m = len(out) // 2; t = 3.52
            rain(p, r, -1.0, 1.0, 3.02, 3.34, -.095, 12)
            p.face([(B / 2, 2.95, 0), (B / 2, t, 0), (0, t + .01, 0)] + [(x, min(y, t), 0) for x, y in out[m::-1]], WOOD * .9); p.face([(0, t + .01, 0), (-B / 2, t, 0), (-B / 2, 2.95, 0)] + [(x, min(y, t), 0) for x, y in out[:m - 1:-1]], WOOD * .9)
    # Canopy and posts of the drum, which stands out from the screen.
    ring = [arcp(a)[:2] for a in range(-50, 51, 10)]
    p.sweep(ring, [(-.10, h - .06, .6), (.02, h - .06, .7), (.05, h - .03, 1.5), (.05, h + .02), (.02, h + .04, .8), (.02, h + .22, 1.0), (.06, h + .25, 1.5), (.10, h + .32, 1.3), (.10, h + .36, 1.6), (-.05, h + .38, 1.2)], WOOD * 1.2, False)
    p.face([(x * 1.02, y, h + .375) for x, y in ring], WOOD * .8)
    with p.moved((0, DRUM, h - .055), (180, 0, 0)): p.face([(x, y, 0) for x, y, _ in disc(RD, 24)], DARK, False)
    p.face([(x, DRUM + y, .010) for x, y, _ in disc(RD, 24)], IRON * 1.3, False); p.mat = 'walnut'
    q0, q1 = disc(RD + .02, 24), disc(RD - .05, 24); [p.face([(q0[k][0], DRUM + q0[k][1], .013), (q0[(k + 1) % 24][0], DRUM + q0[(k + 1) % 24][1], .013), (q1[(k + 1) % 24][0], DRUM + q1[(k + 1) % 24][1], .013), (q1[k][0], DRUM + q1[k][1], .013)], BRASS * .8, False) for k in range(24)]
    for s in (-1, 1): x, y, _ = arcp(s * 50); p.pipe([(x, y, 0), (x, y, h - .04)], .045, BRASS, 6)
    p.mat = 'walnut'
    for s in (-1, 1):  # the drum's glass sides, seen from inside
        angles = [s * a for a in (50, 66, 82, 98, 114, 130)]; eye = (0, DRUM, 1.2)
        for a, b in zip(angles, angles[1:]):
            for z0, z1, t in ((0, .82, [WOOD * .5] * 4), (.82, h, [rgb('#22303c') * .55, rgb('#22303c') * .55, rgb('#34485a') * .7, rgb('#34485a') * .7])): aim(p, [arcp(a, RD, z0), arcp(b, RD, z0), arcp(b, RD, z1), arcp(a, RD, z1)], t, eye, False)
            u, v = arcp(a - 1.2, RD - .02), arcp(a + 1.2, RD - .02); aim(p, [(u[0], u[1], 0), (v[0], v[1], 0), (v[0], v[1], h), (u[0], u[1], h)], BRASS * .7, eye, False)
        a = arcp(s * 130); aim(p, [(a[0], a[1], 0), (s * 1.45, -.02, 0), (s * 1.45, -.02, h), (a[0], a[1], h)], BLACK, eye, False)
    aim(p, [(-1.45, -.02, h - .05), (1.45, -.02, h - .05), (1.2, -.9, h - .05), (-1.2, -.9, h - .05)], BLACK, (0, -1, 0), False); aim(p, [(-1.45, -.02, .006), (1.45, -.02, .006), (1.2, -.9, .006), (-1.2, -.9, .006)], NIGHT * .6, (0, -1, 2), False)
    with p.wall((0, -.03, 0)):  # the street outside
        p.mat = 'glow-night'; quad(p, -1.5, 1.5, 0, h, 0, PAPER, False); p.mat = 'walnut'; quad(p, -1.5, 1.5, 0, .55, .004, NIGHT * .5, False)
        p.face([(-1.5, .55, .004), (1.5, .55, .004), (1.5, 1.3, .004), (.9, 1.3, .004), (.9, 1.75, .004), (.3, 1.75, .004), (.3, 1.15, .004), (-.4, 1.15, .004), (-.4, 1.55, .004), (-1.1, 1.55, .004), (-1.1, 1.0, .004), (-1.5, 1.0, .004)], NIGHT * .45, False)
        p.box((.035, 1.35, .01), (-.62, .95, .008), BLACK, 'B'); p.mat = 'glow-rain'; p.face([(-.62 + .07 * math.cos(a), 1.68 + .09 * math.sin(a), .010) for a in (k / 7 * math.tau for k in range(7))], PAPER, False)
        p.mat = 'walnut'; rain(p, r, -1.4, 1.4, .2, h - .1, .014, 26)
    for turn in (90, -90):  # closed toward the aisles
        with p.moved((math.copysign(B / 2 - .002, turn), 0, 0), (0, 0, turn)): u, v = sorted((math.copysign(.24, -turn), math.copysign(-PORCH, -turn))); lower_wall(p, u, v, 1)
    # The chain, crossed before the opening, and its lock.
    p.mat = 'walnut'; steel = rgb('#8d877c')
    for way in (-1, 1):
        m = 30; at = lambda t: (*arcp(way * (-49 + 98 * t), RD + .07)[:2], 1.78 - .95 * t - .16 * math.sin(PI * t))
        p.pipe([at(k / m) for k in range(m + 1)], lambda t: .031 if round(t * m) % 2 else .012, steel * .55, 4)
    with p.moved((0, DRUM - RD - .10, 1.17)), p.wall():
        p.sweep([(-.10, -.20), (.10, -.20), (.12, 0), (-.12, 0)], [(0, -.03), (0, .04), (-.012, .055, 1.5)], BRASS, cap=1.0); p.pipe([(-.07, 0, .01), (-.07, .09, .01), (0, .14, .01), (.07, .09, .01), (.07, 0, .01)], .016, steel, 5); hole(p, 0, -.10, .057, .11)
    p.mat = 'walnut'
    with p.moved((0, -3.64, 0)): barricade(p)
    w = Piece('entrance_wings'); w.mat = 'brass'; e = 1.24; oak = WOOD * 1.25
    for k in range(4):
        with w.moved(rot=(0, 0, 90 * k + 22)):
            for size, at, t, skip in (((.075, .052, 2.44), (e - .04, 0, 1.25), oak, 'D'), ((.06, .045, 2.44), (.07, 0, 1.25), oak, 'DL'), ((e, .045, .09), (e / 2, 0, 2.425), oak, 'LR'), ((e, .045, .10), (e / 2, 0, .08), oak, 'LRD'), ((e - .1, .030, .44), (e / 2 + .02, 0, .33), oak * .8, 'LRDT'), ((e, .05, .06), (e / 2, 0, .57), oak, 'LR')): w.box(size, at, t, skip)
            for s in (-1, 1):
                w.pipe([(.12, s * .055, 1.06), (e - .09, s * .055, 1.06)], .017, BRASS * 1.2, 5)
                w.box((e - .42, .006, .24), (e / 2 + .02, s * .017, .33), oak * 1.15, 'LRTD' + ('B' if s < 0 else 'F'))
    w.turn([(.055, .02), (.055, 2.44, 1.1)], BRASS, 8); w.turn([(.09, .012, .8), (.075, .06, 1.4), (.056, .08)], BRASS, 8)
    return done(p, .45, .28, [((0, -4.0, 2.6), WARM, .25, 3.0)], grime=.35, tiny=.006, area=.030), done(w, .25, .45, grime=0)


def rain(p, r, x0, x1, y0, y1, z, n):
    """Streaks on a pane, in wall coordinates."""
    old, p.mat = p.mat, 'glow-rain'
    for _ in range(n):
        x, y, long = r.uniform(x0, x1), r.uniform(y0 + (y1 - y0) * .3, y1), r.uniform(.10, .42); low = max(y0, y - long); w = r.uniform(.0025, .005); p.face([(x - w, low, z), (x + w, low, z), (x + .010, y, z)], PAPER, False)
    p.mat = old


# ---------------------------------------------------------------- luggage
def bags(p, r, spots):
    """[(x, y, z, turn, w, d, h, colour)]"""
    for k, (x, y, z, turn, w, d, h, c) in enumerate(spots):
        with p.moved((x, y, z), (0, 0, turn)): lp.bag(p, w, d, h, BAGS[c] * r.uniform(.9, 1.15), k % 3 != 1)


def upright(p, x, y, turn, w, d, h, c, lean=0):
    """A suitcase standing on its edge, its broad side to the front."""
    with p.moved((x, y, 0), (0, 0, turn)), p.moved((0, d / 2, 0), (90 - lean, 0, 0)), p.moved((0, h / 2, -d / 2)): lp.bag(p, w, h, d, BAGS[c], False)


def barricade(p):
    """Somebody has pushed all the luggage against the door. Origin in the middle, the room toward -Y."""
    r = random.Random(4)
    with p.moved((-.62, .06, 0), (0, 0, 4)):  # a travelling trunk
        p.sweep(rect(1.08, .62), [(-.01, .02, .5), (0, .04, .9), (0, .46), (-.005, .465, .3), (0, .47, 1.3), (0, .58, 1.1), (-.04, .64, 1.3), (-.14, .67, 1.2)], BAGS[2] * 1.1, cap=1.15)
        for x in (-.36, .36): p.sweep([(x - .035, -.31), (x + .035, -.31)], [(.012, .02, .8), (.012, .58, 1.1), (-.04, .655, 1.4), (-.14, .685, 1.2), (-.60, .685, 1)], EDGE * .8, False)
        with p.wall((0, -.325, 0)): p.box((.12, .12, .02), (0, .47, .01), BRASS, 'B'); hole(p, 0, .47, .022, .07)
    bags(p, r, [(-.72, .06, .685, -8, .74, .46, .20, 1), (-.55, .08, .89, 10, .62, .42, .17, 3), (.42, .10, 0, -6, .86, .52, .25, 0), (.50, .08, .255, 5, .76, .48, .21, 7), (.38, .10, .47, -10, .66, .44, .19, 6), (1.08, -.02, 0, 82, .62, .42, .19, 3), (1.06, .0, .195, 95, .54, .36, .16, 1)])
    upright(p, -1.22, -.12, 24, .60, .20, .46, 6, 7); upright(p, .02, -.36, -9, .66, .19, .50, 7, 9)
    with p.moved((1.06, .0, .36)): p.turn([(.15, 0, .7), (.155, .13, 1), (.166, .132, 1.5), (.166, .18, 1.1), (0, .186, 1.2)], WINE * 1.2, 11)
    with p.moved((-.10, -.02, 0), (0, 0, 20)): p.turn([(.11, 0, .7), (.17, .06), (.18, .20, 1.1), (.10, .30, 1.2), (.0, .31, 1)], BAGS[4], 9); p.pipe([(-.09, 0, .27), (-.06, 0, .42), (.06, 0, .42), (.09, 0, .27)], .012, BAGS[4] * .6, 4)
    with p.moved((.98, .30, .02), (-14, 0, 0)): lp.umbrella(p, IRON * 1.6, .92, 5, r)
    with p.moved((-.60, .1, 1.068)): lp.hat(p, 'bowler', IRON * 1.2, 9)


def trolley(p):
    """The porter's birdcage trolley, brass, half loaded."""
    r = random.Random(6); p.sweep(rect(1.14, .62), [(-.03, .20, .6), (0, .21, .8), (.012, .23, 1.4), (.012, .27, 1.2), (-.01, .285, 1.5)], WOOD, cap=False); p.face([(x, y, .285) for x, y in rect(1.12, .60)], WINE * .9)
    bags(p, r, [(-.16, 0, .287, 3, .74, .46, .24, 4), (-.12, .02, .531, -5, .60, .40, .19, 2)])
    with p.moved((.39, .0, .287), (0, 0, 90)): p.box((.44, .20, .54), (0, 0, .27), BAGS[3], 'D'); p.box((.45, .21, .02), (0, 0, .30), BAGS[4] * .6, 'TD'); p.pipe([(-.08, 0, .54), (-.06, 0, .60), (.06, 0, .60), (.08, 0, .54)], .012, BAGS[4], 4)
    p.mat = 'walnut'
    for s in (-1, 1): p.pipe([(s * .55, -.29, .24), (s * .55, -.29, 1.36), (s * .47, -.25, 1.62), (s * .25, -.13, 1.80), (0, 0, 1.86), (-s * .25, .13, 1.80), (-s * .47, .25, 1.62), (-s * .55, .29, 1.36), (-s * .55, .29, .24)], .021, BRASS, 7)
    p.turn([(.05, 1.85), (.06, 1.89, 1.4), (.03, 1.92), (.055, 1.97, 1.4), (0, 2.03, 1.6)], BRASS, 9)
    for x in (-.55, .55): p.pipe([(x, -.29, .98), (x, .29, .98)], .014, BRASS, 5)
    for x in (-.44, .44):
        for y in (-.22, .22):
            with p.moved((x, y - .02, .085), (-90, 0, 0)): p.turn([(0, 0, .8), (.03, 0, .9), (.085, .004, .5), (.085, .036, .7), (.03, .04, 1.2), (0, .04, 1.2)], BRASS, 10)
            p.box((.03, .06, .13), (x, y, .15), BRASS * .7, 'TD')


# ---------------------------------------------------------------- the front desk
RADIUS, WING, DEEP, TOP = 4.5, math.radians(41), .76, 1.08


def on(s, out=0.0):
    """A place on the desk, `s` metres along its front from the middle, `out` toward the guest: x, y, turn."""
    t = s / RADIUS; return (RADIUS + out) * math.sin(t), RADIUS - (RADIUS + out) * math.cos(t), math.degrees(t)


def desk_line(inset=0.0, n=12, m=5):
    a, q = WING, DEEP / 2; r = RADIUS - q
    front = [((RADIUS - inset) * math.sin(t), RADIUS - (RADIUS - inset) * math.cos(t)) for t in (a * (2 * k / n - 1) for k in range(n + 1))]
    back = [((RADIUS - DEEP + inset) * math.sin(t), RADIUS - (RADIUS - DEEP + inset) * math.cos(t)) for t in (a * (1 - 2 * k / n) for k in range(n + 1))]
    end = lambda s: [(s * r * math.sin(a) + (q - inset) * math.cos(f), RADIUS - r * math.cos(a) + (q - inset) * math.sin(f)) for f in ((-PI / 2 + a + PI * k / m) if s > 0 else (PI / 2 - a + PI * k / m) for k in range(1, m))]
    return front, end(1), back, end(-1)


def desk():
    """Long, curved, unmanned. The guest stands at -Y."""
    p = Piece('desk'); r = random.Random(3); front, right, back, left = desk_line(); path_ = front + right + back + left
    p.sweep(path_, [(.03, 0, .5), (.03, .11, .8), (0, .14, 1.5), (-.02, .155, .9), (-.02, .90, .9), (.02, .94, 1.3), (.05, .99, 1.1), (.075, 1.01, .8), (.075, TOP - .012, 1.5), (.06, TOP, 1.7), (-.05, TOP, 1.5), (-.055, TOP - .006, .7)], WOOD * 1.1)
    f, e, b, g = desk_line(.055); z = TOP - .006
    for k in range(len(f) - 1): p.face([(*f[k], z), (*f[k + 1], z), (*b[-2 - k], z), (*b[-1 - k], z)], LEATHER * 1.15, False)
    p.face([(*q, z) for q in [f[-1], *e, b[0]]], LEATHER * 1.15, False); p.face([(*q, z) for q in [b[-1], *g, f[0]]], LEATHER * 1.15, False)
    p.mat = 'brass'; p.sweep(path_, [(.074, 1.020), (.083, 1.028, 1.2), (.083, 1.050, 1.6), (.074, 1.058, 1.2)], BRASS)
    p.pipe([(*on(s, .15)[:2], .20) for s in (RADIUS * WING * (k / 6 - 1) for k in range(13))], .020, BRASS, 5)
    for k in range(7): x, y, turn = on(RADIUS * WING * (k / 3 - 1) * .98); q = on(RADIUS * WING * (k / 3 - 1) * .98, .15); p.pipe([(x, y, .20), (q[0], q[1], .20)], .014, BRASS, 4)
    p.mat = 'walnut'; n = 7
    for k in range(n + 1):
        x, y, turn = on(RADIUS * WING * (2 * k / n - 1))
        with p.moved((x, y, 0), (0, 0, turn)), p.wall((0, .02, 0)):
            p.sweep(rect(.15, .76, 0, .53), [(0, 0), (0, .05, 1.1), (-.03, .062, 1.4)], WOOD * 1.1, cap=1.0)
            p.sweep([(-.05, .76), (.05, .76), (.035, .66), (0, .60), (-.035, .66)], [(0, .045), (-.006, .075, 1.6)], GILT, cap=1.2)
    for k in range(n):
        x, y, turn = on(RADIUS * WING * ((2 * k + 1) / n - 1))
        with p.moved((x, y, 0), (0, 0, turn)), p.wall((0, .010, 0)):
            p.sweep(rect(.68, .62, 0, .53), [(0, 0), (-.012, .034, 1.5), (-.06, .006, .65)], WOOD * 1.1, cap=1.15)
            if k % 2: keyhole(p, 0, .53, .95, True)
            else: p.sweep([(0, .33), (.13, .53), (0, .73), (-.13, .53)], [(0, .006), (-.02, .036, 1.5), (-.05, .014, .8)], GILT * .9, cap=.7)
    for k in range(4):  # behind it: cupboards for the clerk
        s = RADIUS * WING * (k / 1.5 - 1) * .74; x, y, turn = on(s, -DEEP)
        with p.moved((x, y, 0), (0, 0, turn + 180)), p.wall((0, .01, 0)): p.sweep(rect(.86, .62, 0, .53), FIELD, WOOD, cap=.9); p.box((.03, .06, .03), (.34, .60, .03), BRASS, 'B')
    def spot(s, out=-.38, turn=0): x, y, t = on(s, out); return p.moved((x, y, TOP - .004), (0, 0, t + turn))
    with spot(0, -.20):  # the bell
        p.turn([(.074, 0, .7), (.076, .018, 1.3), (.056, .024, 1.2)], DARK, 13); p.mat = 'brass'; p.turn([(.066, .028, 1.5), (.064, .044, .9), (.048, .072, 1.3), (.016, .086, 1.5), (.007, .088), (.007, .102), (.014, .104, 1.4), (.011, .114, 1.5), (0, .116, 1.4)], BRASS * 1.2, 13); p.mat = 'walnut'
    with spot(-.86, -.36, -4), p.moved((0, .02, .045), (13, 0, 0)):  # the guest book, open: many names, then one line drawn under them
        p.box((.66, .47, .05), (0, 0, -.02), WOOD * 1.2, 'D'); p.box((.60, .42, .016), (0, 0, .013), WINE * 1.2, 'D')
        for s in (-1, 1):
            p.face([(0, -.19, .030), (s * .14, -.19, .050), (s * .285, -.19, .030), (s * .285, .19, .030), (s * .14, .19, .050), (0, .19, .030)][::s], [PAPER * .55, PAPER * 1.15, PAPER, PAPER, PAPER * 1.15, PAPER * .55], False)
            p.face([(0, -.19, .021), (s * .285, -.19, .021), (s * .285, -.19, .030), (s * .14, -.19, .050), (0, -.19, .030)][::s], PAPER * .7, False)
            for j in range(8 if s < 0 else 4):
                y = .150 - j * .036; long = .06 + r.uniform(.03, .10); x0 = .045; q = [(s * x0, y, .0400), (s * (x0 + .09), y, .0475), (s * (x0 + .09), y + .006, .0475), (s * x0, y + .006, .0400)]; p.face(q[::s], IRON, False); q = [(s * .155, y, .0495), (s * (.155 + long * .7), y, .0405), (s * (.155 + long * .7), y + .006, .0405), (s * .155, y + .006, .0495)]; p.face(q[::s], IRON, False)
        p.pipe([(.20, -.10, .055), (.31, .06, .075)], .006, BLACK * 2, 4)
    with spot(-.36, -.46): p.turn([(.05, 0, .8), (.055, .02, 1.3), (.030, .045), (.034, .075, 1.2), (.020, .08, .9), (0, .06, .2)], rgb('#24384a'), 8); p.pipe([(.0, 0, .06), (-.07, .05, .26)], lambda t: .004 + .012 * t, PAPER, 3)
    for s, w in ((-2.45, 1), (2.45, 1)):  # lamps
        with spot(s, -.38):
            p.mat = 'brass'; p.turn([(.12, 0, .7), (.125, .02, 1.4), (.05, .05), (.025, .10, .9), (.045, .19, 1.4), (.020, .27, .9), (.018, .44, 1.1), (.05, .47, 1.5), (.03, .49)], BRASS, 11); p.mat = 'walnut'
            p.turn([(.205, .45, 1.5), (.20, .47, 1.1), (.165, .60, 1.0), (.09, .68, 1.3), (.05, .70, 1.6)], rgb('#1f6a48'), 14); p.mat = 'glow-lamp'; p.turn([(0, .448), (.12, .449), (.198, .455)], PAPER, 14); p.turn([(.052, .70), (.045, .76), (0, .775)], PAPER, 8); p.mat = 'walnut'
    with spot(1.30, -.42, 12):  # telephone, its receiver on the hook
        p.turn([(.085, 0, .7), (.09, .02, 1.3), (.035, .045), (.024, .08), (.022, .24, 1.1), (.035, .26, 1.5), (0, .27)], IRON * 1.5, 10); p.mat = 'brass'
        with p.moved((0, -.03, .28), (68, 0, 0)): p.turn([(.018, 0), (.022, .04), (.050, .09, 1.4), (.046, .09, .4), (0, .05, .3)], BRASS, 9)
        p.mat = 'walnut'; p.pipe([(.03, 0, .22), (.075, 0, .21)], .008, BRASS, 4)
        with p.moved((.085, 0, .09)): p.turn([(.030, 0, .9), (.032, .025, 1.3), (.015, .05), (.014, .12), (.024, .14, 1.3), (.026, .165, 1.4), (0, .17)], IRON * 1.6, 7)
    with spot(.62, -.44, -8): lp.letters(p, r)
    with spot(1.95, -.30, 6):  # a tray with one key less than it has room for
        p.box((.30, .18, .02), (0, 0, .010), WOOD * 1.2, 'D'); p.box((.28, .16, .004), (0, 0, .021), WINE, 'D')
    with spot(-1.72, -.44):  # roses, long dead
        p.turn([(.045, 0, .8), (.06, .03, 1.2), (.040, .12), (.030, .19, 1.1), (.045, .23, 1.5), (.03, .22, .3)], GREEN * 2.2, 9)
        for k in range(5):
            a = k * 1.26; c, s = math.cos(a), math.sin(a); o = .05 + .03 * (k % 3); h = .36 + .05 * (k % 3) - .04 * (k == 4); p.pipe([(0, 0, .18), (o * c * .6, o * s * .6, h - .06), (o * 1.6 * c, o * 1.6 * s, h)], .004, LEAF * .7, 3)
            with p.moved((o * 1.6 * c, o * 1.6 * s, h - .02), (25 * s, -25 * c, 0)): p.turn([(.008, 0), (.032, .02, 1.2), (.026, .05, 1.5), (0, .035, .4)], WINE * r.uniform(.7, 1.4), 6)
    lamps = [((*on(s, -.38)[:2], TOP + .42), np.array([1.2, 1.1, .5]), 1.1, 1.5) for s in (-2.45, 2.45)]
    return done(p, .4, .3, lamps, grime=.3, tiny=.005, area=.030)


HOLES = (12, 5)


def roomkey(p, x, y, z, turn, s, tone):
    """Flat, hanging down from its bow, in wall coordinates."""
    with p.moved((x, y, z), (0, 0, turn)):
        p.face([(.031 * s * math.cos(a), -.03 * s + .031 * s * math.sin(a), 0) for a in (k / 7 * math.tau for k in range(7))], tone * 1.2, False); p.face([(.015 * s * math.cos(a), -.03 * s + .015 * s * math.sin(a), .002) for a in (k / 4 * math.tau for k in range(4))], BLACK, False)
        p.face([(q * s, v * s, 0) for q, v in ((-.006, -.16), (.034, -.16), (.034, -.118), (.006, -.118), (.006, -.055), (-.006, -.055))], tone, False)


def rack():
    """The keys of the house, behind the desk: sixty pigeonholes. All guests are in - or all are out. One key is missing."""
    p = Piece('rack'); r = random.Random(9); w, hh = .325, .375; nx, ny = HOLES; half = nx * w / 2; z0 = 1.16; z1 = z0 + ny * hh; back, face_ = -F - .02, -F - .30
    lit, dim = WOOD * 1.1, DARK * .7
    # Cupboards below, frieze and crown above.
    p.sweep([(-half - .13, 0), (-half - .13, face_ - .10), (half + .13, face_ - .10), (half + .13, 0)], [(.03, 0, .6), (.03, .16), (0, .20, 1.4), (0, .98), (.03, 1.01, 1.5), (.05, 1.06, 1.4), (.05, 1.10, 1.6), (-.13, 1.105, 1.2), (-.13, z0, .8)], WOOD, False)
    with p.wall((0, face_ - .10, 0)):
        for k in range(6): x = -half + (k + .5) * 2 * half / 6; p.sweep(rect(.56, .60, x, .59), FIELD, WOOD, cap=1.1); p.box((.05, .028, .024), (x, .82, .030), BRASS, 'B')
    p.sweep([(-half - .02, face_ - .03), (half + .02, face_ - .03)], [(0, z1, .8), (.03, z1 + .03, 1.5), (.03, z1 + .17, .9), (.07, z1 + .21, 1.4), (.13, z1 + .33, .9), (.17, z1 + .36, 1.6), (.17, z1 + .42, 1.2), (-.30, z1 + .44, 1.1)], WOOD * 1.1, False)
    with p.wall((0, face_ - .06, 0)):
        for k in range(13): kite(p, -half + (k + .5) * 2 * half / 13, z1 + .10, .004, .10, .045, GILT * (1.0 if k % 2 else .75))
        p.sweep([(-.62, z1 + .40), (.62, z1 + .40), (.40, z1 + .50), (.24, z1 + .74), (0, z1 + .82), (-.24, z1 + .74), (-.40, z1 + .50)], [(0, .0), (0, .10, 1.2), (-.02, .125, 1.7), (-.045, .09, .8)], WOOD * 1.15, cap=1.0); keyhole(p, 0, z1 + .56, 1.0)
    for s in (-1, 1): p.box((.15, .34, ny * hh + .10), (s * (half + .055), face_ + .14, z0 + ny * hh / 2), WOOD * 1.1, 'BTD')
    p.face([(-half, back, z0), (half, back, z0), (half, back, z1), (-half, back, z1)], DARK * .9, False)
    for k in range(nx + 1):
        x, e = -half + k * w, .012
        for s in (-1, 1):
            if (k, s) in ((0, -1), (nx, 1)): continue
            q, t = [(x + s * e, face_, z0), (x + s * e, back, z0), (x + s * e, back, z1), (x + s * e, face_, z1)], [lit, dim, dim, lit]; p.face(q if s > 0 else q[::-1], t if s > 0 else t[::-1], False)
        p.face([(x - e, face_, z0), (x + e, face_, z0), (x + e, face_, z1), (x - e, face_, z1)], EDGE)
    for k in range(ny + 1):
        z, e = z0 + k * hh, .013; p.face([(-half, face_ - .005, z - e), (half, face_ - .005, z - e), (half, face_ - .005, z + e), (-half, face_ - .005, z + e)], EDGE * 1.2, False)
        if k < ny: p.face([(-half, face_ - .005, z + e), (half, face_ - .005, z + e), (half, back, z + e), (-half, back, z + e)], [lit * 1.2, lit * 1.2, dim, dim], False)
        if k: p.face([(-half, back, z - e), (half, back, z - e), (half, face_ - .005, z - e), (-half, face_ - .005, z - e)], [dim * .7, dim * .7, lit * .6, lit * .6], False)
    with p.wall((0, face_ - .008, 0)):
        for i in range(nx):
            for j in range(ny):
                x, y = -half + (i + .5) * w, z0 + (j + 1) * hh
                if (i, j) == (4, 2): kite(p, x, y - .004, .001, .018, .018, BRASS * 1.6); continue  # the one that is not there
                roomkey(p, x, y - .022, .004, r.uniform(-5, 5), 1.38, BRASS * r.uniform(.75, 1.25)); q = r.uniform(-.008, .008)
                p.face([(x - .026 + q, y - .345, .008), (x + .026 + q, y - .345, .008), (x, y - .250, .008)], WINE * r.uniform(1.1, 1.9), False)
    with p.wall((0, back - .01, 0)):  # letters nobody has fetched
        for k in range(17): i, j = r.randrange(nx), r.randrange(ny); x, y = -half + (i + .5) * w, z0 + j * hh + .02; a = r.uniform(-.03, .03); p.face([(x - .10, y, .07), (x + .08, y + a, .07), (x + .08, y + a + .13, .02), (x - .10, y + .13, .02)], PAPER * r.uniform(.6, 1.0), False)
    with p.moved((0, -F, 0)):  # what shows of the wall above
        top_of_wall(p, [(-B / 2, 0), (B / 2, 0)])
        with p.wall(): quad(p, -B / 2, B / 2, 1.0, 3.51, 0, SILK * .9)
    lamps = [((x, -1.3, 2.7), WARM, .55, 2.6) for x in (-1.2, 1.2)]
    return done(p, .3, .4, lamps, grime=.3)


# ---------------------------------------------------------------- by the fire
def hotel_picture(p, w, h):
    """The house at night, as the painter saw it: every window dark but one. In wall coordinates round (0, 0)."""
    P = lambda pts, z, t: p.face([(x * w / 2, y * h / 2, z) for x, y in pts], t, False)
    P([(-1, -1), (1, -1), (1, 1), (-1, 1)], .004, [rgb('#1a2128'), rgb('#1a2128'), rgb('#33434c'), rgb('#2a3942')]); P([(-1, -1), (1, -1), (1, -.55), (.3, -.62), (-1, -.5)], .006, rgb('#161a14'))
    P([(.42 + .13 * math.cos(a), .62 + .17 * math.sin(a)) for a in (k / 10 * math.tau for k in range(10))], .006, rgb('#a8a07c'))
    wall = rgb('#4a3a30')
    P([(-.62, -.58), (.50, -.62), (.50, .10), (-.62, .10)], .008, [wall, wall * .7, wall * .8, wall * 1.2]); P([(-.70, .10), (.56, .10), (.38, .34), (-.52, .34)], .009, rgb('#2a2024')); P([(-.20, -.60), (.08, -.60), (.08, .42), (-.06, .74), (-.20, .42)], .011, [wall * 1.2, wall, wall, wall * 1.4, wall * 1.4])
    for i in range(9):
        for j in range(3):
            x = -.54 + i * .115; x += 0
            if -.24 < x < .10: continue
            P([(x, -.46 + j * .19), (x + .05, -.46 + j * .19), (x + .05, -.34 + j * .19), (x, -.34 + j * .19)], .012, rgb('#d8a850') if (i, j) == (7, 2) else rgb('#17171c'))
    P([(-.11, -.60), (-.01, -.60), (-.01, -.36), (-.06, -.30), (-.11, -.36)], .013, rgb('#6a4a26')); P([(-.10, .16), (-.02, .16), (-.02, .30), (-.06, .36), (-.10, .30)], .013, rgb('#17171c'))
    P([(-.09, -1), (.04, -1), (-.03, -.60), (-.09, -.60)], .009, rgb('#4a4438'))


def fireplace():
    """A bay with its chimney piece: marble gone yellow, mahogany above, a fire that somebody keeps going. Origin on the boundary."""
    p = Piece('fireplace'); r = random.Random(3); cream = MARBLE * .82
    with p.moved((0, -F, 0)):
        for s in (-1, 1): u, v = sorted((s * 1.52, s * B / 2)); lower_wall(p, u, v, 1)
    b = -F - .34  # the chimney breast
    for path_ in ([(-1.54, -F), (-1.54, b), (-1.20, b)], [(1.20, b), (1.54, b), (1.54, -F)]): p.sweep(path_, [(.03, 0, .7), (.03, .25), (0, .30, 1.4), (0, 1.50)], WOOD, False)
    p.sweep([(-1.54, -F), (-1.54, b), (1.54, b), (1.54, -F)], [(0, 1.49), (0, 3.50), (.035, 3.53, 1.5), (.035, 3.60), (0, 3.62), (0, 3.80, .85), (.05, 3.82, 1.3), (.06, 3.90, .8), (.13, 3.96, 1.3), (.15, 4.06), (.15, UNDER + .004, 1.2)], WOOD, False)
    mouth = arch(1.30, 1.12, 0, .06, 10, .28)
    with p.wall((0, b - .03, 0)):
        right = [(.65, .06, 0), (1.30, .06, 0), (1.30, 1.50, 0), (0, 1.50, 0)] + [(x, y, 0) for x, y in reversed(mouth[2:8])]; tones = [stone(x, y, 1, cream) for x, y, _ in right]
        p.face(right[:-1] if right[-1][:2] == right[0][:2] else right, tones[:-1] if right[-1][:2] == right[0][:2] else tones); q = [(-x, y, z) for x, y, z in reversed(right)]; q = q[1:] if q[0][:2] == q[-1][:2] else q; p.face(q, [stone(x, y, 1, cream) for x, y, _ in q])
        p.sweep(mouth, [(.11, 0), (.11, .05, 1.2), (.04, .08, 1.5), (0, .05, 1.1), (0, -.40, .35)], cream); p.face([(x, y, -.36) for x, y in rect(1.5, 1.3, 0, .65)], BLACK * 1.5, False)
        for s in (-1, 1): p.face([(s * 1.30, .06, 0), (s * 1.30, .06, -.05), (s * 1.30, 1.5, -.05), (s * 1.30, 1.5, 0)][::-s], cream)
        with p.moved((0, 0, .055)): keyhole(p, 0, 1.33, .72, True)
    for s in (-1, 1):
        with p.moved((s * 1.03, b - .14, 0)): p.box((.30, .26, .28), (0, 0, .16), cream, 'D'); p.turn([(.115, .30), (.125, .33, 1.5), (.095, .38), (.092, .9), (.082, 1.22), (.11, 1.26, 1.6), (.10, 1.31), (.145, 1.44, 1.4)], cream * 1.15, 12); p.box((.32, .28, .06), (0, 0, 1.47), cream * 1.1, 'T')
    p.sweep([(-1.50, b), (-1.50, b - .32), (1.50, b - .32), (1.50, b)], [(-.10, 1.48, .7), (-.02, 1.52, 1.1), (.03, 1.58, 1.4), (.03, 1.64, 1.6), (-.02, 1.655, 1.5)], cream, False); p.face([(-1.5, b - .31, 1.655), (1.5, b - .31, 1.655), (1.5, b, 1.655), (-1.5, b, 1.655)], cream * 1.4); p.face([(-1.42, b, 1.485), (1.42, b, 1.485), (1.42, b - .22, 1.485), (-1.42, b - .22, 1.485)], cream * .6)
    with p.wall((0, b, 0)):
        with p.moved((0, 2.58, .0)): hotel_picture(p, 1.72, 1.22)
        p.sweep(rect(1.72, 1.22, 0, 2.58), [(.16, 0, .6), (.16, .05, .9), (.10, .10, 1.5), (.06, .06, .8), (.03, .08, 1.5), (0, .03, .8), (-.01, .012, .6)], GILT)
        for x in (-1.24, 1.24): p.sweep(rect(.34, 1.58, x, 2.62), [(0, 0), (-.014, .024, 1.5), (-.04, .004, .6)], GILT * .8, cap=False); p.face([(u, v, .004) for u, v in rect(.27, 1.50, x, 2.62)], SILK * 1.2); [damask(p, x, y, .7, GILT * .5) for y in (2.15, 2.62, 3.09)]
    p.box((3.0, .95, .05), (0, b - .52, .025), GREEN * 1.6, 'DB')
    p.mat = 'walnut'  # fender, dogs, irons
    p.pipe([(-1.12, b - .10, .22), (-1.12, b - .86, .22), (1.12, b - .86, .22), (1.12, b - .10, .22)], .022, BRASS, 5); p.pipe([(-1.12, b - .10, .10), (-1.12, b - .86, .10), (1.12, b - .86, .10), (1.12, b - .10, .10)], .013, BRASS, 4)
    for x in (-1.12, 1.12):
        with p.moved((x, b - .86, .05)): p.turn([(.045, 0), (.03, .04, 1.2), (.03, .18), (.05, .22, 1.4), (0, .29, 1.5)], BRASS, 7)
    for x in (-.38, .38):
        with p.moved((x, b - .10, .05)): p.turn([(.05, 0), (.025, .05), (.025, .26), (.055, .33, 1.4), (0, .40, 1.5)], BRASS, 7)
    for x, tall in ((-1.22, .40), (1.22, .40)):
        with p.moved((x, b - .16, 1.656)): p.turn([(.07, 0, .7), (.075, .015, 1.4), (.02, .04), (.028, tall * .5, 1.3), (.016, tall * .7), (.045, tall, 1.4), (.02, tall + .01)], BRASS, 8); p.turn([(.017, tall), (.016, tall + .10, 1.2), (0, tall + .10)], PAPER, 5)
    p.mat = 'walnut'
    with p.moved((.92, b - .16, 1.656), (0, 0, -8)): lp.little_clock(p, r)
    for x, y, z, a in ((0, .10, .14, 4), (.05, -.0, .16, -8), (0, .05, .28, 12)):
        with p.moved((x, b + y, z), (0, 90, a)): p.turn([(0, -.40), (.06, -.40, 1.6), (.055, .40), (0, .40, 1.6)], IRON * 1.2, 7)
    p.mat = 'glow-fire'
    for k in range(9): x, tall = -.36 + k * .09, r.uniform(.24, .52) * (1 - abs(k - 4) * .12); p.pipe([(x + .04 * math.sin(k + 5 * t), b + .10 + .03 * (k % 3), .22 + tall * t) for t in (0, .3, .65, 1)], lambda t: .07 * (1 - t) ** .7 + .002, EDGE, 4)
    p.mat = 'walnut'
    return done(p, .4, .3, [((0, b - .75, .55), np.array([1.6, .65, .2]), 1.9, 2.2)], grime=.3, tiny=.006, area=.030)


def settee(p, n=28):
    """Round settee, two and a half metres across, wine-red plush; a palm stands on its middle (1.10 high)."""
    p.turn([(1.16, .02, .5), (1.20, .05, .9), (1.20, .13, 1.0), (1.17, .15, 1.4)], WOOD, n)
    p.turn([(1.165, .15), (1.18, .17, 1.4), (1.17, .20, 1.0)], GILT, n)
    p.turn([(1.18, .19, .6), (1.20, .30, .9), (1.23, .37, 1.1), (1.24, .42, 1.3), (1.19, .465, 1.45), (.98, .48, 1.2), (.72, .465, .8), (.62, .45, .45)], WINE * 1.25, n)
    p.turn([(.64, .44, .4), (.60, .54, .9), (.55, .74, 1.0), (.50, .92, 1.15), (.44, .99, 1.4), (.36, 1.0, 1.2)], WINE * 1.25, 24, flute=.055)
    p.turn([(.40, .985, .8), (.41, 1.02, 1.4), (.38, 1.05, 1.0), (.40, 1.08, 1.5), (.37, 1.10, 1.3), (0, 1.10, .9)], WOOD * 1.15, 20)
    for k in range(6):
        a = (k + .5) / 6 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(1.235 * c, 1.235 * s, .40), (1.18 * c, 1.18 * s, .478), (.95 * c, .95 * s, .492), (.66 * c, .66 * s, .47)], .011, GILT * .8, 3)
        with p.moved((1.08 * c, 1.08 * s, 0)): p.turn([(.03, 0), (.045, .02), (.03, .05)], GILT, 5)


def palm():
    """A parlour palm in a brass tub, 1.75 m."""
    p = Piece('palm'); r = random.Random(11)
    p.turn([(.17, 0, .6), (.20, .03, 1.2), (.24, .20, 1.0), (.25, .31, 1.1), (.27, .33, 1.6), (.245, .345, 1.3), (.22, .33, .5), (0, .30, .2)], BRASS * .8, 14); p.turn([(.2445, .235, 1.6), (.250, .255, 1.7), (.2475, .275, 1.4)], BRASS, 14)
    for k in range(10):
        a = k * 2.4 + r.uniform(-.2, .2); c, s = math.cos(a), math.sin(a); long, up = r.uniform(.72, 1.02), r.uniform(.78, 1.30); m = 5; tone = LEAF * r.uniform(.75, 1.35)
        q = lambda t: Vector((c * long * t ** 1.35, s * long * t ** 1.35, .30 + up * math.sin(t * 2.35) / .95)); side = Vector((-s, c, 0))
        p.pipe([q(t) for t in (0, .25, .5, .75, 1)], lambda t: .011 * (1 - .8 * t), LEAF * .9, 3)
        for j in range(m):
            t = .26 + .72 * j / (m - 1); at, on_ = q(t), (q(min(1, t + .04)) - q(t - .04)).normalized(); wide = .37 * math.sin(PI * min(1, .30 + .66 * (j / (m - 1)))) + .06
            for w in (-1, 1):
                tip = at + side * w * wide * .86 + on_ * wide * .62 - Vector((0, 0, wide * .42)); mid = (at + tip) / 2; e = on_ * .042; f = [tuple(at), tuple(mid - e + Vector((0, 0, .015))), tuple(tip), tuple(mid + e + Vector((0, 0, .015)))]
                p.face(f, [tone * .7, tone * 1.0, tone * 1.5, tone * 1.25], False); p.face(f[::-1], [tone * .45, tone * .6, tone * .9, tone * .7], False)
    return done(p, .3, .5, grime=.2, tiny=.02)


def sconce():
    """A wall lamp with two tulips. Origin on the wall, at the height of its plate."""
    p = Piece('sconce'); p.mat = 'walnut'
    with p.wall(): p.sweep([(0, -.20), (.06, -.10), (.085, .04), (.045, .16), (0, .21), (-.045, .16), (-.085, .04), (-.06, -.10)], [(0, 0), (0, .02, 1.1), (-.02, .035, 1.6)], BRASS, cap=1.0)
    for s in (-1, 1):
        p.pipe([(0, -.03, -.06), (s * .07, -.12, -.12), (s * .15, -.16, -.05), (s * .16, -.16, .02)], .011, BRASS, 4)
        with p.moved((s * .16, -.16, .02)): p.turn([(.012, 0), (.045, .015, 1.4), (.030, .03)], BRASS, 7); p.mat = 'glow-lamp'; p.turn([(.030, .03), (.062, .09), (.058, .14), (.030, .185), (0, .19)], PAPER, 7); p.mat = 'walnut'
    return done(p, .2, .6, grime=0, stand=False)


# ---------------------------------------------------------------- what is quietly wrong
def shoes(name, tones):
    """A pair of shoes standing at the gallery's edge, toes to -Y, just over it."""
    p = Piece(name)
    for s, t in zip((-1, 1), tones):
        with p.moved((s * .115, 0, 0), (0, 0, s * 4)), scaled(p, 1.22): lp.shoe(p, t, name.endswith('b'))
    return done(p, .15, .5, grime=.1)


# ---------------------------------------------------------------- small things, in the room's own frame
def newspaper(p, x, d, z, turn, open_=False):
    with p.moved((x, d, z), (0, 0, turn)):
        w = .30 if open_ else .21
        p.box((w * 2 if open_ else w, .30, .012), (0, 0, .006), PAPER * .8, 'D')
        for i in range(4 if open_ else 2):
            u = (-w if open_ else -w / 2) + .02 + i * (.147 if open_ else .098); p.face([(u, .09, .0135), (u + .075, .09, .0135), (u + .075, .125, .0135), (u, .125, .0135)], IRON * 2, False) if i == 0 else None
            for j in range(3): y = .05 - j * .068; p.face([(u, y, .0135), (u + .08, y, .0135), (u + .08, y + .016, .0135), (u, y + .016, .0135)], IRON * 5, False)


def side_table(p, x, d, r):
    with p.moved((x, d, 0)):
        p.turn([(.20, 0, .6), (.19, .03, 1.3), (.05, .07), (.04, .12), (.065, .28, 1.2), (.035, .42), (.05, .54, 1.2), (.09, .60), (.30, .615, .8), (.315, .635, 1.5), (.30, .655, 1.3), (0, .655, 1.1)], WOOD * 1.1, 14)
        with p.moved((.06, .04, .655)):
            p.turn([(.075, 0, .8), (.08, .015, 1.4), (.025, .04), (.045, .12, 1.3), (.018, .20), (.016, .30)], BRASS, 9); p.turn([(.175, .27, .8), (.160, .32, 1.1), (.085, .47, 1.3), (.075, .475, 1.5)], rgb('#a8622a') * 1.3, 12, flute=.05); p.turn([(.07, .473), (0, .48)], PAPER * 1.6, 8)
        with p.moved((-.13, -.10, .655)): p.turn([(.035, 0, .8), (.060, .008, 1.3), (.018, .008, .8), (.020, .014), (.036, .052, 1.3), (.031, .050, .6), (0, .040, .3)], PAPER, 8)


def things():
    """Newspapers left behind, a reading lamp, umbrellas, letter box, notice board, bells of the rooms."""
    p = Piece('things'); r = random.Random(15)
    newspaper(p, -8.62, 5.38, .497, 60); newspaper(p, SETTEE[0] + .15, SETTEE[1] - .92, .492, 12, True); newspaper(p, SETTEE[0] + 1.55, SETTEE[1] - .75, .022, 35)
    side_table(p, 7.42, 2.95, r)
    with p.moved((*SETTEE, 0)): settee(p)
    with p.moved((*TROLLEY[:2], 0), (0, 0, TROLLEY[2])): trolley(p)
    with p.moved((-9.72, 13.75, 0)):  # umbrella stand
        p.turn([(.15, 0, .7), (.19, .015), (.195, .04, 1.4), (.165, .07), (.155, .30), (.175, .56, 1.1), (.185, .585, 1.6), (.165, .575, .5), (.14, .30, .2)], BRASS * .8, 14)
        for k, (t, h) in enumerate(((WINE * 1.1, .92), (IRON * 1.5, .98), (GREEN * 1.6, .88))): a = k * 2.1; q = p.moved((.05 * math.cos(a), .05 * math.sin(a), .05), (-9 * math.sin(a), 9 * math.cos(a), 0)); q.__enter__(); lp.umbrella(p, t, h, 6, r); q.__exit__()
    # Left wall, last bay: notice board and the row of bells.
    with p.moved((-12 + F, F + 3.5 * B, 0), (0, 0, 90)), p.wall((0, -.03, 0)):
        p.sweep(rect(1.30, 1.10, .55, 2.35), [(.06, -.03, .7), (.06, .03, 1.2), (.02, .055, 1.6), (0, .02, .8)], WOOD * 1.2, cap=False); p.face([(a, b, .014) for a, b in rect(1.28, 1.08, .55, 2.35)], GREEN * 1.5, False)
        for x, y, w, h, a, t in ((.18, 2.60, .30, .36, 3, 1.0), (.60, 2.62, .24, .30, -5, .8), (.95, 2.50, .26, .40, 4, .95), (.24, 2.12, .34, .24, -3, .75), (.72, 2.14, .26, .32, 6, 1.05)):
            with p.moved((x, y, .018), (0, 0, a)): quad(p, -w / 2, w / 2, -h / 2, h / 2, 0, PAPER * t, False); [quad(p, -w * .36, w * (.36 - .1 * (j % 2)), h * .24 - j * .07, h * .24 - j * .07 + .014, .001, IRON * 3, False) for j in range(int(h / .10))]; kite(p, 0, h * .42, .004, .012, .012, BRASS * 1.4)
    with p.moved((12 - F, F + 1.5 * B, 0), (0, 0, -90)), p.wall((0, -.02, 0)):  # an old mirror over the second chest
        q = arch(1.20, 1.62, 0, 1.66, 10, .50); p.sweep(q, [(.13, -.02, .7), (.12, .04, 1.1), (.07, .08, 1.6), (.03, .04, .8), (0, .055, 1.4), (-.01, .012, .7)], GILT, cap=False)
        p.face([(a, b, .010) for a, b in q], [np.array([.060, .050, .040]) * (.6 + 1.2 * (b - 1.66) / 1.62) for a, b in q], False); [p.face([(x, 1.80, .012), (x + w, 1.80, .012), (x + w + .40, 3.0, .012), (x + .40, 3.0, .012)], np.array([.13, .11, .085]), False) for x, w in ((-.42, .16), (-.18, .05))]
    return done(p, .3, .35, [((7.48, 2.99, 1.25), WARM, .7, 1.4)], grime=.3, tiny=.006, area=.030)


# ---------------------------------------------------------------- the plan
SETTEE = (-5.2, 8.5)
FIRE = F + 1.5 * B
CHAIRS = [(-8.55, FIRE - 1.12, 62), (-8.55, FIRE + 1.12, 118), (6.45, 3.0, 118), (8.35, 2.7, -150)]
PALMS = [(*SETTEE, 1.10), (8.45, 1.15, 0), (-8.3, 1.15, 0), (-8.45, 13.95, 0), (8.55, 14.35, 0)]
TROLLEY = (5.0, 14.95, -28)
CLOCK = (12 - F - .40, 14.0)
SHOES = [(-1, 5.75), (-1, 7.35), (-1, 9.7), (-1, 10.55), (-1, 12.2), (-1, 14.4), (-1, 15.7), (1, 5.4), (1, 6.5), (1, 9.4), (1, 11.6), (1, 14.0), (1, 15.2), (1, 16.3)]


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0.0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    mid = [F + (k + .5) * B for k in range(6)]; T = F + .06; E = 12 - T
    # Shell.
    for i in range(6):
        for j in range(6): put('floor', -10 + 4 * i, L / 12 + L / 6 * j, 180 * ((i + j) % 2))
    put('ground', 0, 0)
    for s, turn in ((-1, 90), (1, -90)):
        for k in ((0, 3) if s < 0 else (0, 1, 3)): put('bay', s * 12, mid[k], turn)
        for k in range(6): put('upper', s * 12, mid[k], turn, G); put('strip', s * 12, mid[k], turn, CEIL)
        for k in range(4): put('gallery', s * 12, mid[k], turn, G)
        for k in range(1, 5): put('column', s * GX, F + k * B)
        for k in (0, 1): x = s * (XC + (k + .5) * B); put('bay', x, 0, 180); put('upper', x, L, 0, G)
        put('stairgate', s * GATE[0], D0 - .13)
    put('liftwall', 0, 0, 180); put('grandstair', 0, L)
    for x, d, y in balusters(): put('baluster', x, d, 0, y)
    for i in range(4):
        for j in range(6):
            if not (i in (1, 2) and j in (2, 3)): put('coffer', -GX + (i + .5) * CW, mid[j], 0, CEIL)
    put('dome', *DOME, 0, CEIL); put('keylight', *DOME, 0, CEIL + .60, {'node': 'sway', 'axis': 'y', 'speed': .32, 'swing': .16})
    block(-12, -E, 0, L); block(E, 12, 0, L)
    for s in (-1, 1):
        a, b = sorted((s * 2.6, s * XC)); block(a, b, 0, .42); a, b = sorted((s * XC, s * E)); block(a, b, 0, T)
        a, b = sorted((s * 1.62, s * (CX - .06))); block(a, b, L - T, L)
        n = 10; ts = [k / n * PI / 2 for k in range(n + 1)]  # the stairs, in slices
        for t0, t1 in zip(ts, ts[1:]): a, b = sorted((s * (INNER.at((t0 + t1) / 2)[0] - .05), s * E)); block(a, b, INNER.at(t0)[1] + L, INNER.at(t1)[1] + L)
        a, b = sorted((s * (CX - .06), s * E)); block(a, b, D1, L)
        a, b = sorted((s * (GX - WIDE - .22), s * (GX + .12))); block(a, b, D0 - .27, D0)
        for k in (1, 2, 3): block(s * GX - .27, s * GX + .27, F + k * B - .27, F + k * B + .27)
    # Lamps on the walls.
    for x, d, turn, y in [(-12 + F, 3.95, 90, 2.5), (-12 + F, mid[3] - 1.2, 90, 2.45), (12 - F, mid[0], -90, 2.5), (12 - F, mid[3] + .9, -90, 2.5)] + [(s * (CX - 0), D1 + 1.62, -90 * s, 2.42) for s in (-1, 1)] + [(s * (12 - F), F + k * B, -90 * s, G + 1.72) for s in (-1, 1) for k in range(1, 6)] + [(-(GX + 12 - F) / 2, D0, 0, 2.45)]: put('sconce', x, d, turn, y)
    # The entrance.
    put('entrance', -12, mid[2], 90, 0, {'node': 'wings', 'axis': 'y', 'speed': .25}); block(-E, -9.47, mid[2] - B / 2, mid[2] + B / 2); block(-9.47, -8.80, mid[2] - 1.40, mid[2] + 1.40)
    block(-8.80, -7.94, mid[2] - 1.42, mid[2] + 1.42)
    # The desk and the keys.
    put('desk', DESK[0], DESK[1], -90); put('rack', 12, mid[2], -90); block(12 - F - .46, E, mid[2] - 2.12, mid[2] + 2.12)
    front, right, back, left = desk_line(-.09, 24); room = lambda q: (DESK[0] + q[1], DESK[1] - q[0]); lo, hi = (min(room(q)[1] for q in front + right + back + left), max(room(q)[1] for q in front + right + back + left)); n = 12
    ring = [Vector(q) for q in front + right + back + left]; dense = [room(a.lerp(b, t / 8)) for a, b in zip(ring, ring[1:] + ring[:1]) for t in range(8)]
    for k in range(n): a, b = lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n; xs = [x for x, d in dense if a - .02 <= d <= b + .02]; block(min(xs), max(xs), a, b)
    put('tallclock', *CLOCK, -90, 0, {'node': 'pendulum', 'axis': 'z', 'speed': 3.14, 'swing': .12}); block(CLOCK[0] - .02, E, CLOCK[1] - .36, CLOCK[1] + .36)
    # The fire, places to sit, palms.
    put('fireplace', -12, FIRE, 90); block(-E, -10.42, FIRE - 1.55, FIRE + 1.55)
    for x, d, turn in CHAIRS: put('armchair', x, d, turn); block(x - .48, x + .48, d - .48, d + .48)
    x, d = SETTEE
    for u, a, b in ((.62, -1.24, -.86), (1.06, -.86, -.45), (1.25, -.45, .45), (1.06, .45, .86), (.62, .86, 1.24)): block(x - u, x + u, d + a, d + b)
    for k, (x, d, y) in enumerate(PALMS):
        put('palm', x, d, 67 * k, y)
        if not y: block(x - .27, x + .27, d - .27, d + .27)
    x, d, turn = TROLLEY; block(x - .66, x + .66, d - .50, d + .50)
    put('things', 0, 0); block(7.42 - .32, 7.42 + .32, 2.95 - .32, 2.95 + .32); block(-9.92, -9.52, 13.55, 13.95)
    # Upstairs, along the balustrade: shoes, two by two, every pair turned to the lift.
    for k, (s, d) in enumerate(SHOES): bay_ = int((d - F) / B); q = (B - .38) / 15; d = F + bay_ * B + .19 + (int((d - F - bay_ * B - .19) / q) + .5) * q; x = s * (GX - .02); put('shoes_b' if k % 3 == 1 else 'shoes_a', x, d, math.degrees(math.atan2(-x, d)), G)
    for k, x in enumerate((-2.45, -1.55, 1.72, 2.35)): put('shoes_b' if k == 1 else 'shoes_a', x, D1 - .02, math.degrees(math.atan2(-x, D1)), G)

    wardrobes = [{'x': -E + .67, 'z': -2.25, 'rotY': 1.5708}, {'x': 10.50, 'z': -(D0 - .72), 'rotY': 0.0}]
    dressers = [{'x': -10.575, 'z': -(D0 - .60), 'rotY': 0.0}, {'x': E - .55, 'z': -mid[1], 'rotY': -1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (0, 13.0, 4.75, '#ffbe70', 1.75, 21), (0, 23.6, 3.2, '#ffc27a', 1.55, 11), (-10.1, round(FIRE, 2), 1.1, '#ff8038', 1.5, 9), (8.9, round(DESK[1], 2), 2.7, '#ffb860', 1.35, 11),
        (0, 4.2, 5.0, '#ffb866', 1.25, 15), (-8.7, 14.6, 2.9, '#ffb45c', 1.15, 11), (0, 20.6, 6.0, '#ffbe74', 1.3, 13), (8.2, 3.6, 2.6, '#ffb45c', .95, 11))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -11.5}, 'lights': lights}, everything


# ---------------------------------------------------------------- checks
over = lp.over


def lift_bounds():
    """What the game's own lift takes up in this room, read from its file: x0, x1, y0, y1, d0, d1 of the front in the lobby."""
    raw = open(os.path.join(ROOMS, 'arrival.glb'), 'rb').read(); head = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]]); lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    def walk(i, at):
        nonlocal lo, hi
        n = head['nodes'][i]; at = at + np.array(n.get('translation', (0, 0, 0)))
        for q in head['meshes'][n['mesh']]['primitives'] if 'mesh' in n else (): a = head['accessors'][q['attributes']['POSITION']]; lo, hi = np.minimum(lo, at + a['min']), np.maximum(hi, at + a['max'])
        for c in n.get('children', []): walk(c, at)
    for i in head['scenes'][0]['nodes']:
        if head['nodes'][i]['name'] == 'lift_front': walk(i, np.zeros(3))
    return [round(float(v), 3) for v in (-hi[0], -lo[0], lo[1], hi[1], lo[2], hi[2])]


def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -2.5))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * f, s['z'] + math.cos(s['rotY']) * f) for spots, f in ((layout['wardrobes'], 1.35), (layout['dressers'], 1.2)) for s in spots]
    report = {'exit reached': reached(0, -L + 1), 'fronts of wardrobes and dressers reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    clear = []
    for spots, deep, wide, need in ((layout['wardrobes'], .65, 1.0, 1.4), (layout['dressers'], .525, 1.1, 1.3)):
        for s in spots: f = deep + need / 2; zone = lib.box_of({'x': s['x'] + math.sin(s['rotY']) * f, 'z': s['z'] + math.cos(s['rotY']) * f, 'rotY': s['rotY']}, wide, need / 2 - .01); clear.append(sum(over(b, zone) for b in boxes))
    report['colliders in front of them'] = clear
    wide = flood(room >= .99, lib.cell(0, -2.5)); spots = np.argwhere(wide)
    report['exit reached on 2.2 m wide ways'] = bool(wide[lib.cell(0, -L + 2)])
    lane = min(min((b['minX'] for b in boxes if b['minX'] > 0 and over(b, {'minX': 0, 'maxX': 12, 'minZ': -d - .1, 'maxZ': -d + .1})), default=12) - max((b['maxX'] for b in boxes if b['maxX'] < 0 and over(b, {'minX': -12, 'maxX': 0, 'minZ': -d - .1, 'maxZ': -d + .1})), default=-12) for d in np.arange(.8, L - .8, .1))
    report['narrowest place of the straight way (m)'] = round(float(lane), 2)
    report['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2)
    ways = {}
    for d in (6.4, 10.9, 14.5):
        for side in (-1, 1): shut = boxes + [{'minX': min(0, side * 12), 'maxX': max(0, side * 12), 'minZ': -d - .3, 'maxZ': -d + .3}]; ways[f'{d} m, {"left" if side < 0 else "right"} half shut'] = bool(flood(lib.grid(shut) >= .4, lib.cell(0, -2))[lib.cell(0, -L + 1)])
    report['another way round'] = ways
    lost_, where, ij = 0, None, np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = (room >= .4) & seen & ~near; begin = max(np.argwhere(open_ & wide).tolist(), key=lambda q: min(np.hypot(*(np.array(q) - c)) * STEP, 6)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut) and len(cut) < .5 * open_.sum():
            far = float(np.hypot(*(cut - c).T).max()) * STEP - 1.15
            if far > lost_: lost_, where = far, lib.spot_of(c)
    report['deepest dead end (m)'] = (round(lost_, 2), where)
    report['colliders in the lift zone and the exit zone'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -2, 'maxX': 2, 'minZ': -5, 'maxZ': 0}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .321, 'maxZ': -L + 4})]
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]; report['colliders overlapping'] = len(clash); report['colliders'] = len(layout['colliders'])
    e = layout['eyes']; report['free round the eyes (m)'] = round(float(clearance(e['x'], e['z'], boxes)), 2)
    must(report['exit reached'] and all(report['fronts of wardrobes and dressers reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'] and lane > 3.6, 'narrow'); must(all(ways.values()), 'only one way'); must(lost_ <= 5, 'dead end')
    must(not any(report['colliders in the lift zone and the exit zone']) and not clash, 'colliders'); must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4 and len(layout['wardrobes']) == 2 and len(layout['dressers']) == 2, 'counts')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)


def check_world(layout, by_name, child):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] + layout['moving']] + [(s['piece'] + '/' + s['node'], child[s['piece']][0].data, spin(s) @ Matrix.Translation(child[s['piece']][1])) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -12.001 or high[0] > 12.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    b = lift_bounds(); print('CHECK the lift\'s front (x, y, d from-to):', b); top = b[3] + .3
    zones = {'before the lift, 4 x 5 m': within(-1.99, 1.99, .021, 5, .035, 4.2), 'bed of the lift (|x| < 2.6)': within(-2.59, 2.59, .021, 1.5, .03, top - .01), "lift's opening": within(-.859, .859, -1, 1.5, .03, 2.759), 'exit zone': within(-1.79, 1.79, L - 4, L - .48, .035, 4.1), 'exit casing': within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1), 'exit opening': within(-1.19, 1.19, L - .25, L + 1, .035, 3.49), 'heads, 1.2 m each side of the middle': within(-1.2, 1.2, .5, L - .5, .05, 4.1)}
    for i, s in enumerate(layout['wardrobes']): q = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 3.45)
    for i, s in enumerate(layout['dressers']): q = lib.box_of(s, 1.1, .525); zones[f'dresser {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    flat = [n for n in ('floor', 'ground')]; print('CHECK highest floor piece (m):', round(max(v.co.z for n in flat for v in by_name[n].data.vertices), 3))
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); n, golden, leaks, total = 4000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, 1.2), (0, 2.5), (0, 13), (0, 17.5), (0, 20), (0, 22.6), (-1.2, 24), (1.2, 24.6), (0, 24.5), (-9.9, 1.0), (3, 1.2), (-3.4, 1.4), (-10.4, 8.0), (-10.3, 4.4), (-7, 2), (-7, 14.8), (10.5, 5.2), (10, 11), (10.4, 14.6), (5, 16.2), (-5, 16.4), (4.5, 19.5), (-4.4, 19.5), (7.4, 5.4), (-6.8, 8.7)):
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0; u, v = abs(x + d.x * q), 1.7 + d.z * q
                    if not (d.y > 0 and u <= 1.22 and v <= 3.52 or d.y < 0 and u <= .88 and v <= 2.78): leaks.append([round(v, 2) for v in (x, y, *d)] + [owner[tree.ray_cast(Vector((x, y, 1.7)), d)[2]] if tree.ray_cast(Vector((x, y, 1.7)), d)[0] else 'free'])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:6])
    for s in layout['moving']:
        part, at = child[s['piece']]; base = spin(s) @ Matrix.Translation(at); centre = base.translation; hits, lowest = set(), 9
        trees = [(q, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for q, m, mm in items if '/' not in q and q not in ('floor', 'coffer', 'baluster', 'upper', 'strip', 'gallery') and ((mm.translation - centre).length < 9)]
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 24 * math.tau for k in range(24)]):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]
            q = [base @ turn @ v.co for v in part.data.vertices]; lowest = min(lowest, min(v.z for v in q)); own = BVHTree.FromPolygons(q, [tuple(f.vertices) for f in part.data.polygons]); hits |= {m for m, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(lowest, 3))
    pairs = [s for s in layout['placements'] if s['piece'].startswith('shoes')]; print('CHECK shoes:', len(pairs), 'pairs, all turned to the lift within', round(max(abs(math.degrees(math.atan2(-s['x'], -s['z']) - s['rotY'])) for s in pairs), 2), 'degrees')


def furniture():
    """The bedrooms' armchair in dark green leather, and their long-case clock."""
    br.TEAL, br.WOOD, br.DARK, br.EDGE, br.BRASS, br.CREAM = LEATHER * 1.35, WOOD * 1.1, DARK, EDGE, BRASS, PAPER * .9
    lp.WOOD, lp.DARK, lp.EDGE, lp.BRASS = WOOD * 1.1, DARK, EDGE, BRASS
    return br.armchair(), lp.tallclock()


def materials():
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .58), 'brass': material('brass', white, .32, .45), 'marble': material('marble', white, .30), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-dial': material('glow-dial', '#c9a468', .5, emit='#c08f4a'),
                'glow-fire': material('glow-fire', '#ff8a34', .5, emit='#ff7a24'), 'glow-night': material('glow-night', '#152335', .3, emit='#1b2f47'), 'glow-rain': material('glow-rain', '#a9c8ee', .3, emit='#6f8db8')}


def main():
    start(1); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD = WOOD, DARK, EDGE, BRASS
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    materials(); high = lift_bounds()[3] + .3
    key, door, (chair_, clock_) = keylight(), entrance(), furniture()
    pieces = [floor(), ground(), bay(), upper(), gallery(), column(), coffer(), strip(), dome(), grandstair(), stairgate(), baluster(), liftwall(high), desk(), rack(), fireplace(), chair_, palm(), sconce(),
              shoes('shoes_a', (rgb('#6a4a34'), rgb('#6a4a34'))), shoes('shoes_b', (rgb('#a88a64'), rgb('#a88a64'))), things(), key[0], door[0], clock_[0]]
    child = {'keylight': (key[1], (0, 0, HANG)), 'entrance': (door[1], (0, DRUM, 0)), 'tallclock': (clock_[1], (0, .040, 1.52))}
    for root, node in (('keylight', 'sway'), ('entrance', 'wings'), ('tallclock', 'pendulum')):
        e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = next(o for o in pieces if o.name == root), child[root][1]; child[root][0].parent = e
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if os.environ.get('TRIM', '1') == '1': ki.drop_unseen(layout, by_name, boxes, ('floor', 'ground', 'bay', 'upper', 'coffer', 'strip', 'dome', 'gallery', 'column', 'baluster', 'liftwall', 'armchair', 'sconce', 'keylight', 'palm', 'shoes_a', 'shoes_b'))
    join([by_name['grandstair'], under_steps()], 'grandstair')
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True)
    out = os.path.join(DRAFT, 'lobby.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child[o.name][0]] if o.name in child else [])
        t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {sum(len(q.data.vertices) for q in parts)} corners')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 105000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.3, f'{mb:.2f} MB')
    br.check_file(out, layout); check_world(layout, by_name, child)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'lobby-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('lobby.glb', 'lobby-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        if s['piece'] in child: part, at = child[s['piece']]; q = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", part.data); q.matrix_world = spin(s) @ Matrix.Translation(at); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'lobby.blend'), compress=True)


if __name__ == '__main__':
    main()
