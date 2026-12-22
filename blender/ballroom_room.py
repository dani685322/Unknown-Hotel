"""The Ballroom: the clothes are still dancing. Run with

    blender --background --factory-startup --threads 2 --python blender/ballroom_room.py

Same conventions as library.py and lobby_room.py, whose piece builder, helpers and checks are reused: pieces are modelled in
metres, Z up, front toward -Y (= +Z in the game); plan positions are (x, d), d = distance from the entrance = -z. Inside
`p.wall()` coordinates are (x right, y up, z toward the viewer). Every piece is a function that can be imported.

Evening clothes without anybody in them waltz on three round floors. The people they belong to stand in the mirrors, in their
shirts and petticoats, with their hands on the glass. One gown has no partner; one mirror, beside the way out, has nobody in
it, only a nightshirt that stands there empty with its arms a little open.
"""
import json
import math
import os
import random
import shutil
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
import lobby_room as lr

W, L, H = lib.W, lib.L, lib.H = 26.0, 34.0, 8.5
STEP = lib.STEP = .25
PI = math.pi
quad, disc, scaled, aim, kite, damask, hole, fuzz, spin, must, over = lr.quad, lr.disc, lr.scaled, lr.aim, lr.kite, lr.damask, lr.hole, lr.fuzz, lr.spin, lr.must, lr.over
BAD = br.BAD
WOOD, DARK, EDGE, BLACK = rgb('#6b3722'), rgb('#35191a'), rgb('#9a5f38'), rgb('#0b090a')
PLUM, SILK, GILT, BRASS = rgb('#5e2442'), rgb('#7c3152'), rgb('#bd9044'), rgb('#cb9f4c')
IVORY, MARBLE, NIGHT, PAPER, WAX = rgb('#c4aa7c'), rgb('#cdb98f'), rgb('#26375f'), rgb('#d2c29c'), rgb('#cdb98c')
OAK, MAPLE = rgb('#7c4a2a'), rgb('#b07c48')
WARM = np.array([1.5, .92, .44])
F = .40                                   # face of the walls before the boundary
B = (L - 2 * F) / 7                       # one bay
XC = 13 - F - 2 * B                       # half width of the middle of both end walls
WALL, CROWN, CEIL = 5.96, 6.80, 8.25      # top of the wall pieces, foot of the cove, the flat ceiling
IN = 2.15                                 # the flat ceiling begins this far from the boundary
G, UNDER = 4.5, 4.12                      # floor and underside of the orchestra's gallery
BOX, BW = 1.55, 4.7                       # front of the shell's wall before the boundary, its half width
DAIS, REACH = 4.08, 3.60                  # radius of a dance floor; no dancer gets farther from its middle
CX = 6.17
RINGS = [(-CX, 9.2), (CX, 17.0), (-CX, 24.6)]
LAMPS = [IN + (L - 2 * IN) * (k + .5) / 3 for k in range(3)]
POSTS = 14
DRAFT = os.path.join(tempfile.gettempdir(), 'ballroom-room-draft')


def done(p, reach=.45, floor=.28, lamps=(), grime=.35, stand=True, tiny=.004, area=.02): return lr.done(p, reach, floor, lamps, grime, stand, tiny, area)


# ---------------------------------------------------------------- helpers
def taper(p, x, y, z, h, s=1.0, cup=None):
    """A candle and its flame, plain enough to be used by the dozen."""
    with p.moved((x, y, z)):
        p.turn([(.012 * s, -.02 * s, .7), (.040 * s, .010 * s, 1.5), (.014 * s, .012 * s, .8)], BRASS if cup is None else cup, 5); p.turn([(.016 * s, .010 * s, .8), (.015 * s, h, 1.3)], WAX, 4)
        old, p.mat = p.mat, 'glow-lamp'; p.turn([(0, h), (.016 * s, h + .032 * s), (0, h + .105 * s)], PAPER, 4); p.mat = old


def ell(z, rx, ry, cx=0.0, cy=0.0, n=12): return [(cx + rx * math.cos(a), cy + ry * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]


def loft(p, rings, tones, down=False, close=True, cap=None):
    """A soft skin over rings of points, each counter-clockwise seen from above; `down` if they are listed from the top."""
    n = len(rings[0]); rows = [p.add(r, t if isinstance(t, list) else [t] * n) for r, t in zip(rings, tones)]
    for a, b in zip(rows, rows[1:]):
        for i in range(n if close else n - 1): j = (i + 1) % n; q = (a + i, a + j, b + j, b + i); p.tie(q[::-1] if down else q)
    if cap is not None: q = rings[-1]; p.face(q[::-1] if down else q, cap)
    return rows


def along(p, a, b): a, b = Vector(a), Vector(b); return Within(p, Matrix.Translation(a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4())
def both(p, pts, tone, back=None): p.face(pts, tone, False); p.face(pts[::-1], (tone[::-1] if isinstance(tone, list) else tone) if back is None else back, False)


# ---------------------------------------------------------------- clothes. Everybody faces -Y and stands on z = 0
def hand(p, at, way, up, tone, s=1.0):
    """A gloved hand: `way` is where the fingers point, `up` the back of the hand."""
    v = Vector(way).normalized(); u = Vector(up); u = (u - v * u.dot(v)).normalized(); w = u.cross(v)
    with Within(p, Matrix.Translation(at) @ Matrix((w, u, v)).transposed().to_4x4()):
        rows = loft(p, [ell(z * s, a * s, b * s, 0, c * s, 6) for z, a, b, c in ((0, .025, .021, 0), (.055, .043, .018, .003), (.110, .041, .013, -.003), (.180, .020, .007, -.030))], [tone * .9, tone * 1.1, tone * 1.15, tone * .9]); p.tie(range(rows[-1], rows[-1] + 6))
        p.pipe([(.030 * s, 0, .030 * s), (.064 * s, -.012 * s, .100 * s)], lambda t: (.015 - .006 * t) * s, tone, 3)


def sleeve(p, pts, radii, tone, n=6, hollow=True):
    """A tube of cloth; one looks into its upper end."""
    p.pipe(pts, lambda t: float(np.interp(t, np.linspace(0, 1, len(radii)), radii)), tone, n)
    if hollow:
        with along(p, pts[0], pts[1]): p.face([(radii[0] * .96 * math.cos(a), radii[0] * .96 * math.sin(a), .004) for a in (-k / n * math.tau for k in range(n))], BLACK * .5, False)


def long_glove(p, shoulder, elbow, wrist, way, up, tone):
    """An opera glove. Between it and the little sleeve there is nothing."""
    s, e, w = Vector(shoulder), Vector(elbow), Vector(wrist)
    sleeve(p, [s.lerp(e, .50), e.lerp(s, .10) + (e - (s + w) / 2) * .05, e.lerp(w, .40), w], [.052, .044, .038, .026], tone, 5); hand(p, w, way, up, tone, .92)


def ribbon(p, pts, wide, tone, side=(1, 0, 0)):
    """A soft flat band, seen from both sides: a feather, a sash."""
    side = Vector(side); q = [Vector(v) for v in pts]
    for way in (1, -1):
        rows = [p.add([v - side * w * way, v + side * w * way], [tone * (.75 + .5 * k / len(q)), tone * (1.05 + .4 * k / len(q))], False) for k, (v, w) in enumerate(zip(q, wide))]
        for a, b in zip(rows, rows[1:]): p.tie((a, a + 1, b + 1, b))


def lady(p, tone, trim, sway=(0, .12), twist=.35, seed=1, big=1.0, plume=None, seated=False):
    """A ball gown that keeps the shape of whoever is not in it; the jewels stay where her head would be."""
    r = random.Random(seed); n = 20; ph = r.uniform(0, 6); base = [k / n * math.tau for k in range(n)]
    def cloth(ts, out=0.0, wave=1.0):
        rings = []
        for t in ts:
            R = .118 + out + big * .455 * (.62 * math.sin(t * PI / 2) ** .9 + .38 * t); a = (.004 + .036 * t) * wave * big; cx, cy = sway[0] * t ** 1.7, sway[1] * t ** 1.7; z = 1.02 * (1 - t) + .018; ring_ = []
            if seated: ks = (0, .12, .36, .68, 1); cy, z, R = (float(np.interp(t, ks, v)) for v in ((0, -.05, -.27, -.41, -.45), (1.02, .985, .925, .70, .385), (.118, .19, .27, .30, .36))); R += out
            for k, q in enumerate(base): f = R + (a if k % 2 else -a); ang = q + twist * t; ring_.append((cx + f * math.cos(ang), cy + f * math.sin(ang), z + (0 if seated else .045 * big * t ** 4 * max(0, math.cos(ang - ph)))))
            rings.append(ring_)
        return rings
    ts = (0, .12, .36, .68, 1.0); fold = [r.uniform(.8, 1.15) for _ in base]
    loft(p, cloth(ts), [[tone * (1 + ((1.42 if k % 2 else .42) * fold[k] - 1) * min(1, t * 3.2)) * (1.12 - .30 * t) for k in range(n)] for t in ts], True)
    loft(p, cloth((.86, 1.0), .018, 1.25), [[trim * (1.25 if k % 2 else .55) for k in range(n)], [trim * (1.0 if k % 2 else .40) for k in range(n)]], True)
    # Bodice; one looks into its neck.
    m = 12; ang = [k / m * math.tau for k in range(m)]; wave = lambda q: -.052 * max(0, -math.sin(q)) ** 2 - .030 * max(0, math.sin(q)); side = lambda q: 1.0 + .42 * max(0, -math.sin(q)) ** 3
    rows = [ell(z, a, b, 0, c, m) for z, a, b, c in ((1.005, .124, .104, 0), (1.10, .133, .112, -.002), (1.235, .172, .146, -.015))]; edge = [(.187 * math.cos(q), -.008 + .134 * math.sin(q), 1.335 + wave(q)) for q in ang]
    loft(p, rows + [edge], [[tone * s * side(q) for q in ang] for s in (.60, .85, 1.1, 1.20)])
    loft(p, [[(x * .95, y * .94, z + .004) for x, y, z in edge], [(x * .80, y * .80, 1.215) for x, y, z in edge]], [tone * .30, BLACK * .5], True, cap=BLACK * .3)
    loft(p, [[(x * 1.03, y * 1.04, z + .008) for x, y, z in edge], [(x * (1.19 if k % 2 else 1.10), y * (1.22 if k % 2 else 1.12), z - .072) for k, (x, y, z) in enumerate(edge)]], [trim * 1.25, [trim * (1.15 if k % 2 else .55) for k in range(m)]], True)
    for s in (-1, 1):  # little puffed sleeves
        with along(p, (s * .165, .0, 1.315), (s * .33, -.01, 1.225)): p.turn([(.050, -.01, .8), (.092, .050, 1.25), (.058, .125, .7)], tone * 1.1, 8, flute=.12); p.face([(.057 * math.cos(a), .057 * math.sin(a), .122) for a in (k / 6 * math.tau for k in range(6))], BLACK * .6, False)
    if not seated:  # a great bow behind
        for s in (-1, 1): both(p, [(0, .118, 1.02), (s * .15, .165, 1.10), (s * .17, .175, .96)], [trim * .5, trim * 1.1, trim * .8]); ribbon(p, [(s * .02, .125, 1.0), (s * .07, .20 + sway[1] * .15, .70)], (.018, .036), trim * .7)
    gem = PAPER * 1.35
    p.pipe([(.060 * math.cos(a), -.012 + .054 * math.sin(a), 1.425 - .030 * max(0, -math.sin(a))) for a in (k / 8 * math.tau for k in range(9))], .0065, gem, 3)
    for s in (-1, 1): x, z = s * .078, 1.540; both(p, [(x - .008, -.01, z), (x, -.01, z - .024), (x + .008, -.01, z), (x, -.01, z + .020)], gem)
    n = 7; arc = [math.pi * (1.08 + .84 * k / n) for k in range(n + 1)]
    for k in range(n): a, b, h = arc[k], arc[k + 1], .034 + .056 * math.sin(PI * (k + .5) / n); q = lambda t, u, o=1.0: (.086 * o * math.cos(t), -.004 + .092 * o * math.sin(t), 1.672 + u); both(p, [q(a, 0), q(b, 0), q((a + b) / 2, h, 1.06)], [GILT * 1.3, GILT * 1.3, GILT * 2.1])
    if plume is not None:  # an ostrich feather that curls over nothing
        s = 1 if seed % 2 else -1; ribbon(p, [(s * .070, .02, 1.690), (s * .100, .03, 1.775), (s * .098, .045, 1.855), (s * .050, .06, 1.915), (-s * .012, .07, 1.905), (-s * .040, .07, 1.862)], (.008, .026, .036, .034, .026, .006), plume, (.8, 0, .6 * s))


def shoe(p, tone):
    """A patent-leather pump, its toe to -Y."""
    rows = [p.add([(-w * math.cos(a), y, .004 + h * math.sin(a)) for a in (k / 4 * PI for k in range(5))], [tone * (.6 if k in (0, 4) else 1.5) for k in range(5)]) for y, w, h in ((.105, .034, .078), (.01, .036, .070), (-.085, .046, .044), (-.160, .016, .018))]
    for a, b in zip(rows, rows[1:]):
        for k in range(4): p.tie((a + k, b + k, b + k + 1, a + k + 1))
    p.tie(range(rows[0], rows[0] + 5)); p.face([(-.022, .015, .0765), (.022, .015, .0765), (.022, .095, .0815), (-.022, .095, .0815)], BLACK * .4, False)


BODY = ((.90, .158, .122, .008), (1.02, .146, .110, .0), (1.26, .194, .137, -.006), (1.395, .210, .122, .002), (1.452, .160, .096, .008), (1.488, .088, .076, .010))


def skin(x, z, levels=BODY, front=True):
    """The surface of a body of oval rings: the depth at x, z."""
    at = lambda k: float(np.interp(z, [q[0] for q in levels], [q[k] for q in levels])); return at(3) + (-1 if front else 1) * at(2) * math.sqrt(max(.05, 1 - (x / at(1)) ** 2))


def lord(p, tone, satin, step=.15, fly=.12, seed=1, officer=False, glass=True, seated=False):
    """A tail coat with nobody in it: one looks into the stiff collar."""
    n = 12; ang = [k / n * math.tau for k in range(n)]; lit = lambda q, z: 1.0 + 1.0 * max(0, (z - 1.36) / .12) + .5 * abs(math.cos(q)) ** 6
    loft(p, [ell(z, a, b, 0, c, n) for z, a, b, c in BODY], [[tone * lit(q, z) for q in ang] for z, *_ in BODY]); white = PAPER * 1.25
    if not officer:  # shirt front and waistcoat, lapels, tie, studs, a flower
        rows = [p.add([(-w, skin(w, z) - .007, z), (0, skin(0, z) - .011, z), (w, skin(w, z) - .007, z)], [white * f * .62, white * f, white * f * .62], False) for z, w, f in ((.97, .030, .7), (1.04, .068, .8), (1.16, .062, 1), (1.32, .078, 1), (1.42, .068, 1), (1.482, .040, 1.1))]
        for a, b in zip(rows, rows[1:]): [p.tie((a + k, a + k + 1, b + k + 1, b + k)) for k in (0, 1)]
        for s in (-1, 1): q = [(s * x, skin(x, min(z, 1.47)) - o, z) for x, z, o in ((.034, 1.478, .016), (.060, 1.10, .011), (.102, 1.25, .015), (.126, 1.375, .013), (.094, 1.405, .014), (.100, 1.440, .010))]; p.face(q[::s], [satin * k for k in (1.5, .8, 1.0, 1.3, 1.6, 1.7)][::s], False)
        p.face([(-.066, -.092, 1.462), (0, -.095, 1.483), (.066, -.092, 1.462), (.066, -.092, 1.520), (0, -.095, 1.501), (-.066, -.092, 1.520)], [white * k for k in (.85, .6, .85, 1.25, .8, 1.25)], False)
        for z in (1.35, 1.24): y = skin(0, z) - .014; p.face([(-.008, y, z), (0, y, z - .009), (.008, y, z), (0, y, z + .009)], GILT * 1.8, False)
        if seed % 2: p.face([(.130 + .025 * math.cos(a), skin(.13, 1.36) - .022, 1.350 + .025 * math.sin(a)) for a in (k / 5 * math.tau for k in range(5))], rgb('#c9b9a0') if seed % 4 == 1 else rgb('#8a1f2c') * 1.3, False)
    else:
        for k in range(5): z = 1.06 + k * .088; ribbon(p, [(x, skin(abs(x), z) - .012, z + .10 * abs(x)) for x in (-.125, 0, .125)], (.010,) * 3, BRASS * 1.4, (0, 0, 1))
        for s in (-1, 1):
            with p.moved((s * .185, .004, 1.425), (0, s * 14, 0)): p.turn([(.074, -.045, .6), (.078, 0, 1.2), (.066, .020, 1.7), (0, .028, 1.5)], BRASS * 1.2, 8)
        p.face([(-.150, skin(.15, 1.37) - .014, 1.40), (.150, skin(.15, .95) - .014, .95), (.160, skin(.15, 1.0) - .014, 1.02), (-.105, skin(.105, 1.42) - .014, 1.44)], rgb('#4a86ac'), False)
    # Collar: stiff, white, empty.
    m = 10; ang = [k / m * math.tau for k in range(m)]; tilt = [(.069 * math.cos(q), .008 + .065 * math.sin(q), 1.556 - .018 * max(0, -math.sin(q))) for q in ang]; c = white * 1.05 if not officer else tone * 1.3
    loft(p, [ell(1.476, .074, .069, 0, .008, m), tilt], [c * .80, c * 1.25]); loft(p, [[(x * .92, y * .92, z) for x, y, z in tilt], ell(1.44, .052, .048, 0, .008, m)], [c * .45, BLACK * .4], True, cap=BLACK * .25)
    # The back: seams, two buttons, the tails, flying a little.
    for s in (-1, 1):
        q = [(s * x, skin(x, z, front=False) + .004, z) for x, z in ((.125, 1.36), (.105, 1.20), (.052, 1.02))]; w = .006
        for (x0, y0, z0), (x1, y1, z1) in zip(q, q[1:]): f = [(x0 + w, y0, z0), (x0 - w, y0, z0), (x1 - w, y1, z1), (x1 + w, y1, z1)]; p.face(f, satin * 1.0, False)
        x, y, z = s * .052, skin(.052, 1.0, front=False) + .008, 1.005; p.face([(x + .012, y, z), (x, y, z + .012), (x - .012, y, z), (x, y, z - .012)], satin * 2.4 if not officer else BRASS * 1.6, False)
        cut = (0, .45, 1) if not seated else (0, .5); out = [[(s * .008, y + .014, z), (s * (.085 + .02 * t), y, z), (s * (.150 - .040 * t), y - .045 + .02 * t, z)] for t in cut for y, z in ((.108 + (.075 + fly) * t ** 1.5, 1.0 - .60 * t),)]
        for back in (0, 1):
            rows = [p.add(f, [satin * .9] * 3 if back else [tone * .8, tone * 1.8, tone * 1.1], False) for f in out]
            for a, b in zip(rows, rows[1:]):
                for i in (0, 1): f = (b + i, b + i + 1, a + i + 1, a + i); p.tie(f[::-1] if (s > 0) != bool(back) else f)
    if not seated:
        cloth = tone * .85 if not officer else rgb('#1a2036') * 1.3
        for s in (-1, 1):
            f = step * s * (1 if seed % 2 else -1); lift = .05 if f < 0 else 0
            p.pipe([(s * .075, .006, .96), (s * .082, -.015 - f * .35, .52), (s * .084, -f - .004, .080 + lift)], lambda t: .086 - .034 * t, cloth, 6)
            with p.moved((s * .084, -f - .035, lift * .55), (-22 if lift else 0, 0, s * 8)): shoe(p, BLACK * 3.5)
    if glass:  # an eyeglass on its ribbon
        s = 1 if seed % 3 else -1; q = [(s * .034 + .024 * math.cos(a), -.092, 1.672 + .024 * math.sin(a)) for a in (k / 8 * math.tau for k in range(8))]; both(p, q, [GILT * 2.0 if k % 2 else GILT * 1.4 for k in range(8)]); p.face([(s * .034 + (x - s * .034) * .74, y - .003, 1.672 + (z - 1.672) * .74) for x, y, z in q], rgb('#7f9aa2'), False)
        ribbon(p, [(s * .057, -.092, 1.665), (s * .105, -.080, 1.56), (s * .100, -.128, 1.42)], (.004,) * 3, BLACK * 4)


def coat_arm(p, shoulder, elbow, wrist, way, up, tone, glove=None):
    s, e, w = Vector(shoulder), Vector(elbow), Vector(wrist); glove = PAPER * 1.2 if glove is None else glove
    sleeve(p, [s + (s - e).normalized() * .02, s.lerp(e, .55), e + (e - (s + w) / 2) * .06, w], [.068, .065, .057, .046], tone * 1.15, 6, False)
    with along(p, w - (w - e).normalized() * .01, w + (w - e).normalized()): p.turn([(.040, 0, .8), (.043, .034, 1.1), (0, .030, .05)], PAPER * 1.2, 6)
    hand(p, w + (w - e).normalized() * .036, way, up, glove)

GOWNS = {'ivory': ('#c9b78f', '#8f6a3a'), 'rose': ('#b0606a', '#d9b7a0'), 'ice': ('#6d93ab', '#cfd3c6'), 'sea': ('#4f8a76', '#d6c48c'), 'mustard': ('#c08a34', '#6a2a30'), 'wine': ('#8a2436', '#c9a25a'), 'lilac': ('#8d76a4', '#dccfbe'), 'black': ('#33303c', '#b08a48'), 'copper': ('#b4683a', '#2e4a48'), 'white': ('#d9cfb4', '#a8bcc0')}
COATS = {'black': ('#2e2e3a', '#66667a'), 'blue': ('#25365e', '#5c74a2'), 'green': ('#234a3e', '#56866e'), 'plum': ('#4e2846', '#8e6080'), 'red': ('#9a2424', '#c06a4a'), 'grey': ('#54545e', '#8c8c98')}


def pair(p, kind, gown, coat, seed, mirror=False):
    """Two sets of clothes that hold each other. The middle of the couple is the origin."""
    g, t = (rgb(c) for c in GOWNS[gown]); c, s = (rgb(q) for q in COATS[coat]) if coat else (None, None); w = PAPER * 1.22; red = coat == 'red'
    feather = {0: PAPER * 1.3, 1: None, 2: t * 1.3}[seed % 3]
    if kind == 'waltz' or kind == 'alone':
        if coat:
            with p.moved((0, -.30, 0), (3, 0, 180)): lord(p, c, s, seed=seed, officer=red, glass=not red)
            coat_arm(p, (-.212, -.30, 1.392), (-.44, -.25, 1.20), (-.585, -.05, 1.30), (-.45, .55, .45), (-.6, -.5, .6), c); coat_arm(p, (.212, -.30, 1.392), (.43, -.06, 1.17), (.275, .285, 1.19), (-.85, .28, .1), (.4, .85, .1), c)
        with p.moved((.03, .25, 0), (4, 0, 0)): lady(p, g, t, (.05, .10), .40, seed, 1.0, feather)
        long_glove(p, (-.20, .22, 1.30), (-.40, .17, 1.18), (-.60, .035, 1.335), (-.35, -.55, .45), (-.3, .6, .7), w); long_glove(p, (.25, .23, 1.30), (.415, .06, 1.265), (.315, -.145, 1.415), (-.55, -.72, .22), (.1, -.1, 1), w)
    elif kind == 'swing':  # both hands joined, leaning away from each other
        with p.moved((0, -.40, 0), (9, 0, 180)): lord(p, c, s, .20, .20, seed, red, not red)
        with p.moved((0, .36, 0), (-9, 0, 0)): lady(p, g, t, (-.08, .14), .55, seed, .98, feather)
        y0, y1 = -.62, .575
        for q in (-1, 1): coat_arm(p, (q * .205, y0, 1.375), (q * .335, y0 + .27, 1.17), (q * .335, -.105, 1.18), (-q * .1, 1, .15), (q * .5, 0, .8), c); long_glove(p, (q * .20, y1, 1.285), (q * .34, y1 - .24, 1.13), (q * .335, .125, 1.20), (0, -1, -.1), (0, .1, 1), w)
    else:  # side by side, her hand on his, the other lifts her hem
        with p.moved((-.36, .02, 0), (0, 0, 14)): lord(p, c, s, .19, .16, seed, red, not red)
        with p.moved((.30, .04, 0), (0, 0, -10)): lady(p, g, t, (.06, .15), .30, seed, .95, feather)
        coat_arm(p, (-.16, .05, 1.392), (-.06, -.17, 1.17), (.0, -.43, 1.26), (.05, -1, .1), (0, .1, 1), c); long_glove(p, (.12, .03, 1.30), (.13, -.19, 1.16), (.035, -.40, 1.315), (-.1, -1, -.05), (0, .1, 1), w)
        coat_arm(p, (-.565, .0, 1.392), (-.655, .20, 1.16), (-.47, .26, 1.02), (1, .1, -.1), (0, 1, 0), c); long_glove(p, (.50, .07, 1.30), (.70, .02, 1.10), (.735, -.09, .86), (.1, -.3, -1), (1, 0, .2), w)


def ring(name, cast):
    """One dance floor's couples, joined; node "round_a" or "round_b" turns them. Every couple stands as far out as REACH allows."""
    p = Piece(name + '_round'); p.mat = 'cloth'; n = len(cast)
    for k, (kind, gown, coat, turn) in enumerate(cast):
        first = len(p.points); a = (k + .10 * math.sin(k * 2.3)) / n * math.tau; c, s = math.cos(a), math.sin(a)
        with p.moved(rot=(0, 0, math.degrees(a) + turn)): pair(p, kind, gown, coat, k + (0 if name.endswith('a') else 7))
        pts = np.array([tuple(q) for q in p.points[first:]]); R = 3.2
        while np.hypot(pts[:, 0] + R * c, pts[:, 1] + R * s).max() > REACH - .12 * (k % 2): R -= .01
        for i in range(first, len(p.points)): p.points[i] = p.points[i] + Vector((R * c, R * s, 0))
    return done(p, .35, .30, [((0, 0, 2.15), WARM, .55, 4.2)], grime=.10, tiny=.012, area=.05)


CAST_A = [('waltz', 'ice', 'black', 20), ('swing', 'mustard', 'blue', 75), ('waltz', 'rose', 'green', 160), ('promenade', 'ivory', 'red', 10), ('waltz', 'wine', 'black', -80), ('swing', 'sea', 'plum', 110)]
CAST_B = [('alone', 'white', None, 95), ('waltz', 'black', 'red', 40), ('promenade', 'lilac', 'black', 190), ('waltz', 'copper', 'blue', -100), ('swing', 'ivory', 'black', 80), ('waltz', 'sea', 'grey', 140)]


# ---------------------------------------------------------------- the dance floors
def dais():
    """A round floor one step high, waxed."""
    p = Piece('dais'); n = 32; r = random.Random(3); h = .12
    p.turn([(DAIS + .04, 0, .5), (DAIS + .04, .070, .9), (DAIS, .085, 1.7), (DAIS - .02, h, 1.4), (DAIS - .10, h, 1.1)], WOOD, n)
    at = lambda R, k: (R * math.cos(k / n * math.tau), R * math.sin(k / n * math.tau), h)
    for R0, R1, f in ((DAIS - .10, 3.62, lambda k: DARK * 1.4), (3.62, 3.54, lambda k: GILT * .8), (3.54, 2.45, lambda k: (OAK if k % 2 else MAPLE * .8) * r.uniform(.8, 1.1)), (2.45, 1.45, lambda k: (MAPLE * .85 if k % 2 else OAK) * r.uniform(.8, 1.1)), (1.45, 1.38, lambda k: GILT * .7)):
        for k in range(n): p.face([at(R1, k), at(R0, k), at(R0, k + 1), at(R1, k + 1)], f(k), False)
    p.face([at(1.38, k) for k in range(0, n, 2)], DARK * 1.1, False)
    for k in range(8):
        a = k / 8 * math.tau
        for s in (-1, 1): q = [(0, 0, h + .003), (.42 * math.cos(a + s * .39), .42 * math.sin(a + s * .39), h + .003), (1.30 * math.cos(a), 1.30 * math.sin(a), h + .003)]; p.face(q[::-s], (MAPLE * 1.1 if s > 0 else OAK * .9), False)
    return done(p, .2, .8, [((0, 0, 1.6), WARM, .35, 4.0)], grime=.35)


def rope():
    """One post at the rim of a dance floor and the velvet rope to the next; origin in the middle of the floor."""
    p = Piece('rope'); R = DAIS - .13; a = math.tau / POSTS; z = .12
    with p.moved((R, 0, z)): p.turn([(.115, 0, .6), (.110, .020, 1.4), (.030, .050, .9), (.019, .80, 1.2), (.038, .84, 1.6), (.018, .875, 1.0), (.042, .920, 1.7), (0, .965, 1.8)], BRASS, 6)
    q0, q1 = Vector((R, 0, z + .82)), Vector((R * math.cos(a), R * math.sin(a), z + .82)); p.pipe([q0.lerp(q1, t) - Vector((0, 0, .24 * 4 * t * (1 - t))) for t in (.015, .18, .38, .62, .82, .985)], .022, SILK * 1.2, 4)
    return done(p, .2, .55, grime=.1)


def torchere():
    """A gilt candle tree in the middle of each dance floor, 2.2 m."""
    p = Piece('torchere'); p.mat = 'walnut'
    for k in range(3):
        a = k / 3 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(.05 * c, .05 * s, .30), (.16 * c, .16 * s, .22), (.24 * c, .24 * s, .06), (.31 * c, .31 * s, .035)], lambda t: .034 - .010 * t, GILT, 5)
    p.turn([(.02, .16, .7), (.075, .24, 1.2), (.055, .32), (.028, .40, .9), (.050, .52, 1.4), (.030, .62, .9), (.024, .98), (.050, 1.05, 1.5), (.022, 1.13, .9), (.022, 1.30), (.085, 1.38, 1.3), (.095, 1.41, 1.6), (0, 1.42)], GILT, 9)
    p.turn([(.095, 1.41, 1.5), (.030, 1.46, .9), (.022, 1.62), (.050, 1.69, 1.5), (.020, 1.76, .9), (.018, 1.96), (.045, 2.00, 1.6), (.014, 2.05, .9)], GILT * 1.1, 8); taper(p, 0, 0, 2.06, .15, 1.6, GILT)
    for m, R, z0, z1, q in ((6, .33, 1.58, 1.74, 0), (3, .18, 1.84, 1.97, .5)):
        for k in range(m): a = (k + q) / m * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(x * c, x * s, z) for x, z in ((.02, z0), (R * .55, z0 - .05), (R * .95, z0 + .02), (R, z1))], lambda t: .017 - .006 * t, GILT * 1.1, 4); taper(p, R * c, R * s, z1 + .01, (.11, .16, .13, .18)[k % 4], 1.55, GILT)
    return done(p, .2, .55, [((0, 0, 2.3), WARM, .5, 1.6)], grime=.1)


# ---------------------------------------------------------------- the walls. Frame: the boundary at y = 0, the viewer at -Y
MW, M0, MH = 2.50, .66, 5.02
def glass_line(w=MW, y0=M0, h=MH, n=10, rise=.90): return arch(w, h, 0, y0, n, rise)
FRAME = [(.23, 0, .6), (.21, .055, 1.0), (.14, .10, 1.6), (.085, .055, .8), (.04, .08, 1.5), (0, .035, 1.0), (0, -.30, .22)]


def plinth(p, a, b):
    line = [(a, -F), (b, -F)]
    p.sweep(line, [(.09, 0, .7), (.09, .17), (.05, .22, 1.4), (.02, .24, 1.2), (.02, .50, 1.0), (.06, .54, 1.4), (.07, .60, 1.7), (0, .63, 1.4)], DARK * 1.5, False)


def strips(p):
    """Two narrow fields of plum silk at the ends of every bay."""
    with p.wall((0, -F, 0)):
        for x in (-1.83, 1.83):
            p.sweep(rect(.52, 4.78, x, 3.27), [(.025, 0, .7), (.008, .032, 1.5), (-.030, .004, .7)], GILT * .85); quad(p, x - .235, x + .235, .91, 5.63, .004, SILK * .9)
            for k in range(4): damask(p, x, 1.50 + k * 1.18, 1.05, GILT * .42)


def cut_wall(p, hole_, a, b, y0, y1, tone):
    """The wall round an arched opening, in wall coordinates; `hole_` as `arch` gives it."""
    n = len(hole_) - 3; m = 2 + n // 2; w = hole_[1][0]
    q = [(w, y0, 0), (b, y0, 0), (b, y1, 0), (0, y1, 0)] + [(x, y, 0) for x, y in reversed(hole_[2:m + 1])]; p.face(q, [tone * (1.12 - .5 * max(0, v - 4) / 2) for _, v, _ in q])
    q = [(a, y0, 0), (-w, y0, 0)] + [(x, y, 0) for x, y in reversed(hole_[m:])] + [(0, y1, 0), (a, y1, 0)]; p.face(q, [tone * (1.12 - .5 * max(0, v - 4) / 2) for _, v, _ in q])


def beyond(p, w, y0, h, rise, eye=1.62, deep=-.30):
    """What the glass shows: mirror in mirror in mirror, a hall without end where the candles burn blue and nobody dances."""
    old, p.mat = p.mat, 'mirror'; c = np.array([.052, .088, .110]); a, top = w / 2 + .03, y0 + h + .03; z = deep
    quad(p, -a, a, y0 - .06, eye - .10, z - .004, [c * .35, c * .35, c * 1.0, c * 1.0], False)
    for k in range(8):  # the floor runs to the point where all lines meet
        x0, x1 = (-4 + k) * w / 4, (-3 + k) * w / 4; s = .30; p.face([(max(-a, min(a, x0 * 1.2)), y0 - .06, z), (max(-a, min(a, x1 * 1.2)), y0 - .06, z), (x1 * s, eye - .16, z), (x0 * s, eye - .16, z)], [c * (.55 if k % 2 else .30)] * 2 + [c * (1.6 if k % 2 else 1.1)] * 2, False)
    quad(p, -a, a, eye - .16, top, z - .002, [c * 1.0, c * 1.0, c * .28, c * .28], False)
    at = lambda s, q: [(x * s, eye + (y - eye) * s) for x, y in q]; base = arch(w, h, 0, y0, 8, rise)
    for k, s in enumerate((.60, .36, .215, .13)):
        zz = z + .012 * (k + 1); ring_ = at(s, base); m = len(ring_); g = np.array([.150, .150, .110]) * (1 + .25 * k); i0 = p.add([(x * (1 + .09 * w), eye + (y - eye) * (1 + .05 * w), zz + .012 * w) for w in (1, 0) for x, y in ring_], [g * 1.5] * m + [g * .7] * m, False); [p.tie((i0 + i, i0 + (i + 1) % m, i0 + m + (i + 1) % m, i0 + m + i)) for i in range(m)]
        q = [(x, y, zz + .003) for x, y in ring_]; p.face(q, [c * ((.55 + .75 * k) * (1.5 - (y - q[0][1]) / (h * s))) for x, y, _ in q], False)
    p.mat = 'glow-cold'; p.face([(x, y, z + .065) for x, y in at(.062, arch(w, h, 0, y0, 6, rise))], PAPER, False)
    for s, cy in ((1.0, y0 + h * .80), (.52, y0 + h * .56), (.28, y0 + h * .425)):  # cold candles, getting smaller
        for k in range(7): t = k / 6 * PI; x, y = -.52 * s * math.cos(t) * w / 2.5, cy - .13 * s * math.sin(t); e = .030 * s; p.face([(x - e * .55, y, z + .07), (x, y - e, z + .07), (x + e * .55, y, z + .07), (x, y + e * 1.9, z + .07)], PAPER, False)
    p.mat = 'mirror'
    for s, cy in ((1.0, y0 + h * .80), (.52, y0 + h * .56)): p.pipe([(-.52 * s * math.cos(t) * w / 2.5, cy - .05 * s - .13 * s * math.sin(t), z + .06) for t in (k / 6 * PI for k in range(7))], .016 * s, np.array([.22, .22, .17]), 3); p.face([(-.012 * s, cy - .1 * s, z + .055), (.012 * s, cy - .1 * s, z + .055), (.012 * s, top, z + .055), (-.012 * s, top, z + .055)], c * 1.6, False)
    p.mat = old


def crest(p, y, s=1.0):
    """A gilt shell between two scrolls, on top of a frame."""
    n = 9
    for k in range(n):
        a, b = PI * (.06 + .88 * k / n), PI * (.06 + .88 * (k + 1) / n); m = (a + b) / 2; at = lambda t, r, o: (r * math.cos(t) * s, y + r * .92 * math.sin(t) * s, o)
        p.face([at(a, .05, .10), at(a, .30, .055), at(m, .36, .115), at(m, .05, .12)], GILT * 1.35); p.face([at(m, .05, .12), at(m, .36, .115), at(b, .30, .055), at(b, .05, .10)], GILT * .75)
    for w in (-1, 1): p.pipe([(w * a * s, y + b * s, .07) for a, b in ((.22, -.02), (.46, .0), (.74, -.10), (.86, -.24), (.76, -.32), (.67, -.25))], lambda t: .046 * s * (1 - .55 * t), GILT * 1.15, 4)


def mirror():
    """A bay with one of the tall mirrors; whoever stands in it is a piece of its own."""
    p = Piece('mirror'); q = glass_line(); plinth(p, -B / 2 - .003, B / 2 + .003); strips(p)
    with p.wall((0, -F, 0)): cut_wall(p, q, -B / 2 - .003, B / 2 + .003, .62, WALL, IVORY); p.sweep(q, FRAME, GILT); beyond(p, MW, M0, MH, .90); crest(p, M0 + MH + .09, .72)
    return done(p, .4, .3, grime=.4)


def panel():
    """A bay of plum damask; wardrobes and chests stand here."""
    p = Piece('panel'); plinth(p, -B / 2 - .003, B / 2 + .003); strips(p)
    with p.wall((0, -F, 0)):
        quad(p, -B / 2 - .003, B / 2 + .003, .62, WALL, 0, [IVORY * 1.1, IVORY * 1.1, IVORY * .65, IVORY * .65])
        c, a, b, y = .22, 1.40, 2.39, 3.27; pts = [(-a + c, y - b), (a - c, y - b), (a - c, y - b + c), (a, y - b + c), (a, y + b - c), (a - c, y + b - c), (a - c, y + b), (-a + c, y + b), (-a + c, y + b - c), (-a, y + b - c), (-a, y - b + c), (-a + c, y - b + c)]
        p.sweep(pts, [(.04, 0, .7), (.018, .045, 1.5), (-.025, .040, 1.1), (-.045, .004, .6)], GILT * .85); p.face([(u, v, .005) for u, v in pts], [SILK * (1.0 - .55 * (v - y + b) / (2 * b)) for u, v in pts], False)
        for j in range(5): [damask(p, x, 1.40 + j * .94, 1.25, GILT * (.46 - .03 * j)) for x in ((-.88, 0, .88) if j % 2 == 0 else (-.44, .44))]
    return done(p, .4, .3, grime=.4)


def pilaster():
    p = Piece('pilaster'); y = -F - .10
    p.sweep([(-.27, 0), (-.27, y), (.27, y), (.27, 0)], [(.05, 0, .7), (.05, .20), (.02, .25, 1.4), (.02, .56), (.05, .60, 1.5), (.0, .66, 1.2), (.0, .74, 1.4), (-.045, .80, 1.2), (-.045, 5.10, .9), (-.02, 5.14, 1.5), (-.045, 5.18), (-.045, 5.30), (.03, 5.78, 1.2), (.05, 5.84, 1.5), (.05, WALL + .02, 1.2)], IVORY * 1.05, False)
    with p.wall((0, y + .045, 0)):
        for x in (-.13, 0, .13): quad(p, x - .034, x + .034, .98, 4.95, .002, [IVORY * .22, IVORY * .50, IVORY * .50, IVORY * .22], False)
        for x, a in ((-.13, 16), (0, 0), (.13, -16)):  # gilt leaves of the capital
            with p.moved((x, 5.22, .01), (-16, 0, a)):
                for s in (-1, 1): p.face([(0, 0, .0), (s * .085, .18, .0), (s * .05, .40, .03), (0, .50, .09)][::s], GILT * (1.2 if s > 0 else .7))
        p.sweep([(0, .30), (.10, .41), (0, .52), (-.10, .41)], [(0, .055), (0, .085, 1.2), (-.03, .10, 1.6)], GILT, cap=1.0)
    return done(p, .35, .32, grime=.35)


def crown():
    """The cornice and the cove round the whole room, in one piece; it ends at the shell's wall. In the room's own frame."""
    p = Piece('crown'); x, d0, d1 = 13 - F, F, L - F; e = BW - .01
    cut = lambda a, b, n: [a + (b - a) * k / n for k in range(n)]
    path_ = [(q, d1) for q in cut(e, x, 1)] + [(x, q) for q in cut(d1, d0, 3)] + [(q, d0) for q in cut(x, -x, 3)] + [(-x, q) for q in cut(d0, d1, 3)] + [(q, d1) for q in cut(-x, -e, 1)] + [(-e, d1)]
    p.sweep(path_, [(0, WALL - .02), (.05, WALL + .02, 1.5), (.05, WALL + .08, .9), (0, WALL + .10)], GILT, False)
    p.sweep(path_, [(0, WALL + .10), (0, 6.44)], PLUM * 1.1, False)
    p.sweep(path_, [(0, 6.44, .7), (.05, 6.47, 1.4), (.06, 6.56, .8), (.15, 6.62, 1.3), (.21, 6.71, .9), (.28, 6.76, 1.5), (.28, CROWN, 1.6), (.20, CROWN + .01, .8)], IVORY, False)
    cove = [(.20 + 1.42 * (1 - math.cos(t)), CROWN + .01 + 1.40 * math.sin(t)) for t in (k / 5 * PI / 2 for k in range(6))]
    p.sweep(path_, [(o, u, 1.15 - .14 * k) for k, (o, u) in enumerate(cove)], NIGHT * 1.25, False)
    p.sweep(path_, [(1.60, 8.21), (1.60, 8.13, .8), (1.67, 8.10, 1.5), (1.76, 8.16, 1.2), (IN - F + .01, CEIL + .004, .8)], GILT * .85, False)
    ribs = [(s * x, F + k * B, -90 * s) for s in (-1, 1) for k in range(1, 7)] + [(s * (XC + k * B), d, 180 if d < 9 else 0) for d in (F, L - F) for s in (-1, 1) for k in (0, 1) if d < 9 or k]
    for px, pd, turn in ribs:  # gilded ribs over the pilasters, a star between
        with p.moved((px, pd, 0), (0, 0, turn)):
            rows = [p.add([(-.10, -o - .010, u - .012), (0, -o - .040, u - .040), (.10, -o - .010, u - .012)], [GILT * .55, GILT * 1.35, GILT * .8]) for o, u in cove]
            for a, b in zip(rows, rows[1:]): [p.tie((a + k, a + k + 1, b + k + 1, b + k)) for k in (0, 1)]
    line = [(s * x, F + (k + .5) * B, -90 * s) for s in (-1, 1) for k in range(7)] + [(s * (XC + (k + .5) * B), d, 180 if d < 9 else 0) for d in (F, L - F) for s in (-1, 1) for k in (0, 1) if d < 9 or k] + [(0, F, 180)]
    for px, pd, turn in line:
        with p.moved((px, pd, 0), (0, 0, turn)):
            o, u = cove[1]; o2, u2 = cove[3]; way = Vector((0, -(o2 - o), u2 - u)).normalized(); mid = Vector((0, -(o + o2) / 2 - .06, (u + u2) / 2 - .05))
            tip = lambda k, R: tuple(mid + Vector((R * math.cos(k / 16 * math.tau), 0, 0)) + way * (R * math.sin(k / 16 * math.tau)))
            c = p.add([tuple(mid + Vector((0, -.05, -.05)))] + [tip(k, (.40, .10, .24, .10)[k % 4]) for k in range(16)], [GILT * 1.3] + [GILT * (.5 if k % 2 else 1.2) for k in range(16)], False)
            for k in range(16): p.tie((c, c + 1 + k, c + 1 + (k + 1) % 16))
            for q in (-1.18, 1.18):
                with p.wall((q, 0, 0)): kite(p, 0, 6.25, .006, .30, .075, GILT * .85)
    return done(p, .6, .34, grime=.4, stand=False)


def medallion():
    """The ceiling over the middle, 9.9 x 9.9 m: a round night sky with gilt stars. Origin at the flat ceiling."""
    p = Piece('medallion'); n = 28; R = 4.25; w = (L - 2 * IN) / 6; r = random.Random(9)
    ring_ = lambda q, z: [(q * math.cos((k + .5) / n * math.tau), q * math.sin((k + .5) / n * math.tau), z) for k in range(n)]
    def out(x, y): t = w / max(abs(x), abs(y)); return x * t, y * t
    edge = ring_(R + .30, 0)
    for k in range(n):
        q, s = edge[k], edge[(k + 1) % n]; u, v = out(*q[:2]), out(*s[:2]); pts = [(*u, 0), (*v, 0), s, q]
        if abs(abs(u[0]) - w) < 1e-6 and abs(abs(v[1]) - w) < 1e-6 or abs(abs(u[1]) - w) < 1e-6 and abs(abs(v[0]) - w) < 1e-6: pts.insert(1, (math.copysign(w, u[0]), math.copysign(w, u[1]), 0))
        aim(p, pts, IVORY * .62, (0, 0, -9))
    prof = [(R + .31, .0, .8, IVORY), (R + .26, -.07, 1.2, GILT), (R + .15, -.10, 1.6, GILT), (R + .06, -.05, .9, GILT), (R + .02, .03, .7, IVORY), (R - .12, .10, 1.2, IVORY), (R - .17, .20, .8, GILT)]
    for (r0, z0, *_), (r1, z1, t, c) in zip(prof, prof[1:]):
        a, b = ring_(r0, z0), ring_(r1, z1)
        for k in range(n): j = (k + 1) % n; aim(p, [a[k], a[j], b[j], b[k]], c * t * .9, (0, 0, -9))
    rows = [p.add(ring_(q, z), [NIGHT * t] * n) for q, z, t in ((R - .15, .205, .75), (2.6, .225, 1.1), (1.0, .23, 1.9))]
    for a, b in zip(rows, rows[1:]):
        for k in range(n): j = (k + 1) % n; p.tie((a + j, a + k, b + k, b + j))
    p.tie(range(rows[-1] + n - 1, rows[-1] - 1, -1))
    with p.moved((0, 0, .225), (180, 0, 0)):  # sun and stars
        for k in range(24):
            a = k / 24 * math.tau; q = (1.62, 1.12)[k % 2]
            for s in (-1, 1): aim(p, [(.30 * math.cos(a), .30 * math.sin(a), .10), (q * math.cos(a), q * math.sin(a), .012), (.62 * math.cos(a + s * PI / 24), .62 * math.sin(a + s * PI / 24), .010)], GILT * (1.15 if s > 0 else .55), (0, 0, 9), False)
        for k in range(17):
            a = k * 2.4; q = 1.95 + 2.0 * ((k * .618) % 1); x, y, s = q * math.cos(a), q * math.sin(a), r.uniform(.07, .16)
            p.face([(x + (s if i % 2 == 0 else s * .34) * math.cos(i * PI / 4 + a), y + (s if i % 2 == 0 else s * .34) * math.sin(i * PI / 4 + a), .02) for i in range(8)], GILT * r.uniform(.7, 1.3), False)
        for sx in (-1, 1):
            for sy in (-1, 1):
                with p.moved((sx * (w - 1.05), sy * (w - 1.05), .222), (0, 0, math.degrees(math.atan2(sy, sx)) + 90)): damask(p, 0, 0, 3.0, GILT * .75)
    p.sweep(rect(2 * w, 2 * w)[::-1], [(0, 0), (.0, -.05, .9), (.10, -.05, 1.3), (.16, 0, 1.1)], GILT * .7)
    return done(p, .7, .4, [((0, 0, -1.6), WARM, .5, 4.6)], grime=.3, stand=False)


def strip():
    """The ceiling beside it, 5.9 x 4.95 m."""
    p = Piece('strip'); w, d = 13 - IN - (L - 2 * IN) / 6, (L - 2 * IN) / 6
    with p.moved(rot=(180, 0, 0)):
        p.sweep(rect(w, d), [(0, 0), (-.20, 0, .9), (-.22, .05, 1.5), (-.32, .04, 1.1), (-.36, -.06, .7)], IVORY * .62); p.face([(x, y, -.06) for x, y in rect(w - .72, d - .72)], NIGHT * .9)
        p.sweep(rect(w - 1.1, d - 1.1), [(.03, -.06), (0, -.03, 1.4), (-.05, -.058, .7)], GILT * .8, cap=False)
        for k in range(8):
            a = k / 8 * math.tau; q = 1.15 if k % 2 == 0 else .62
            for s in (-1, 1): aim(p, [(0, 0, .02), (q * math.cos(a), q * math.sin(a), -.045), (.28 * math.cos(a + s * PI / 8), .28 * math.sin(a + s * PI / 8), -.045)], GILT * (1.05 if s > 0 else .5), (0, 0, 9), False)
    return done(p, .7, .4, grime=.3, stand=False)


# ---------------------------------------------------------------- floor
FW, FD, SLANT = W / 6, (L - .34) / 8, .30


def floor():
    """4.33 x 4.2 m of chevron parquet; it points to the exit."""
    p = Piece('floor'); r = random.Random(21); m, n = 6, 13; w, h = FW / m, FD / n; g = .006
    quad(p, -FW / 2, FW / 2, -FD / 2, FD / 2 + SLANT, .0, BLACK * .7, False)
    for i in range(m):
        s0, s1 = (0, SLANT) if i % 2 == 0 else (SLANT, 0); x0, x1 = -FW / 2 + i * w + g, -FW / 2 + (i + 1) * w - g
        for j in range(n):
            y = -FD / 2 + j * h; t = OAK * r.uniform(.62, 1.05) * (1.0 if i % 2 else .82); p.face([(x0, y + s0 + g, .005), (x1, y + s1 + g, .005), (x1, y + s1 + h - g, .005), (x0, y + s0 + h - g, .005)], [t * r.uniform(.8, 1.12) for _ in range(4)], False)
    return done(p, .1, 1, grime=.35)


STAR = (0, 17.0)


def ground():
    """What is inlaid in the parquet: the star, the bands that lead to the exit, a dark border. In the room's own frame."""
    p = Piece('ground'); R = 1.98; n = 48; q = lambda r, k, z: (STAR[0] + r * math.cos(k / n * math.tau), STAR[1] + r * math.sin(k / n * math.tau), z)
    for s in (-1, 1):  # border along the walls, thresholds
        x = s * (13 - F); a, b = sorted((x, x - s * .42)); quad(p, a, b, F, L - F, .010, DARK * 1.1, False); a, b = sorted((x - s * .42, x - s * .48)); quad(p, a, b, F + .42, L - F - .42, .011, GILT * .7, False)
        d = F if s < 0 else L - F; a, b = sorted((d, d - s * .42)); quad(p, -12.6, 12.6, a, b, .010, DARK * 1.1, False); a, b = sorted((d - s * .42, d - s * .48)); quad(p, -12.12, 12.12, a, b, .011, GILT * .7, False)
        a, b = sorted((d, d + s * F)); quad(p, -1.3, 1.3, a, b, .012, WOOD * .8, False)
    for s in (-1, 1):  # two bands of maple and gilt along the way
        for x0, x1, t in ((1.84, 1.90, GILT * .7), (1.66, 1.84, MAPLE * .85), (1.60, 1.66, GILT * .7)):
            for d0, d1 in ((1.0, STAR[1] - R - .02), (STAR[1] + R + .02, L - 1.0)):
                a, b = sorted((s * x0, s * x1)); m = 4
                for k in range(m): quad(p, a, b, d0 + (d1 - d0) * k / m, d0 + (d1 - d0) * (k + 1) / m, .009, t * (1 + .25 * fuzz(x0 * 3, k * 1.7 + s, 4)), False)
        d = 1.6
        while d < L - 1.4:
            if abs(d - STAR[1]) > R + .3: kite(p, s * 1.75, d, .011, .055, .20, DARK * 1.2)
            d += 1.06
    for r0, r1, t in ((R, R - .08, lambda k: GILT * .85), (R - .08, R - .38, lambda k: DARK * 1.3), (R - .38, R - .44, lambda k: GILT * .85), (R - .44, 0.4, lambda k: MAPLE * (.72 if k // 3 % 2 else .60))):
        for k in range(n): p.face([q(r1, k, .013), q(r0, k, .013), q(r0, k + 1, .013), q(r1, k + 1, .013)], t(k), False)
    for k in range(24): a = k / 24 * math.tau; c, s = math.cos(a), math.sin(a); o = R - .23; p.face([(STAR[0] + c * (o + u) - s * v, STAR[1] + s * (o + u) + c * v, .015) for u, v in ((-.085, 0), (0, -.10), (.085, 0), (0, .10))], GILT * .8 if k % 2 else MAPLE, False)
    def rays(m, long, wide, core, z, t0, t1, off=0.0):
        for k in range(m):
            a = (k + off) / m * math.tau; tip = long(k)
            for s in (-1, 1): f = [(0, 0, z), (core * math.cos(a + s * wide), core * math.sin(a + s * wide), z), (tip * math.cos(a), tip * math.sin(a), z)]; f = [(STAR[0] + x, STAR[1] + y, w) for x, y, w in f]; p.face(f[::-s], t0 if s > 0 else t1, False)
    rays(16, lambda k: 1.42, PI / 16, .72, .015, OAK * .9, OAK * .55, .5); rays(8, lambda k: 1.52, PI / 8, .60, .017, PLUM * 1.9, PLUM * 1.0, .5); rays(4, lambda k: 1.95 if k % 2 == 0 else 8.2, PI / 4, .46, .019, MAPLE * 1.35, GILT * .65)
    p.face([(STAR[0] + .30 * math.cos(a), STAR[1] + .30 * math.sin(a), .022) for a in (k / 16 * math.tau for k in range(16))], DARK * .8, False)
    with p.moved((*STAR, 0)): hole(p, 0, -.01, .024, .36, GILT * 1.3)
    return done(p, .1, 1, grime=.35, tiny=.001, area=.002)


# ---------------------------------------------------------------- lamps
def chandelier():
    """A tent and a bowl of cut glass round a gilt crown, 12 candles; 3.6 m deep. Origin at the middle of the sky."""
    p = Piece('chandelier'); p.mat = 'walnut'; g = BRASS; ice, r = rgb('#a9aca0'), random.Random(2); Z = -2.55; R = 1.18
    p.turn([(.05, -.30, 1.0), (.16, -.24, 1.4), (.10, -.18, .9), (.34, -.08, 1.2), (.46, -.02, 1.5), (.46, .02)], g, 14)
    dr.links(p, 0, 0, -.28, -.98, g, .05, .19)
    for q, z, h, m in ((.36, -1.05, .13, 12), (R, Z, .15, 28)):
        c = [(q * math.cos(a), q * math.sin(a)) for a in (k / m * math.tau for k in range(m))]; p.sweep(c, [(-.03, z - h * .5, .6), (.015, z - h * .5, .8), (.035, z, 1.5), (.015, z + h * .5, 1.3), (-.03, z + h * .5, 1.1), (-.03, z - h * .5, .6)], g)
        for k in range(m // 2): a = (k * 2 + 1) / m * math.tau; kx, ky = math.cos(a), math.sin(a); p.face([(kx * (q - .01) - ky * v * .09, ky * (q - .01) + kx * v * .09, z + u) for v, u in ((-1, h * .5), (1, h * .5), (0, h * 1.35))], g * 1.5, False); p.face([(kx * (q - .01) - ky * v * .09, ky * (q - .01) + kx * v * .09, z + u) for v, u in ((0, h * 1.35), (1, h * .5), (-1, h * .5))], g * .8, False)
    n = 18
    for k in range(n):  # strands from the crown to the ring, and the bowl under it
        a = k / n * math.tau; c, s = math.cos(a), math.sin(a); t = ice * (1.25 if k % 2 else .8)
        for path_ in ([(.35, -1.10), (.56, -1.90), (R - .03, Z + .05)], [(R - .04, Z - .06), (.80, Z - .52), (.10, Z - .92)]):
            ribbon(p, [(q * c, q * s, z) for q, z in path_], [.010 + .052 * q for q, z in path_], t, (-s, c, 0))
        if k % 2 == 0: dr.drop(p, (R + .01) * c, (R + .01) * s, Z - .07, .024, .13, ice * 1.3); dr.drop(p, .56 * c, .56 * s, Z - .72, .024, .12, ice * 1.3)
    p.turn([(0, Z - 1.18, 1.5), (.055, Z - 1.10, 1.3), (.02, Z - 1.02), (.12, Z - .93, 1.4), (.10, Z - .88, 1.0)], g, 8)
    for k in range(12):
        a = (k + .5) / 12 * math.tau; q = R + (.20 if k % 2 else .10); z = Z + (.02 if k % 2 else .14); c, s = math.cos(a), math.sin(a)
        p.pipe([(R * c, R * s, Z - .02), (q * c, q * s, z - .10), (q * c, q * s, z)], .014, g, 3); taper(p, q * c, q * s, z + .01, r.uniform(.15, .22), 1.6, g * 1.1)
    return done(p, .3, .6, [((0, 0, Z + .1), WARM, .45, 2.2)], grime=0, stand=False, tiny=.006)


# ---------------------------------------------------------------- the people in the mirrors. Origin on the floor behind the glass; only what shows above the sill
SKIN, SHIRT, HAIR = rgb('#8d8a84'), rgb('#b4c2c6'), rgb('#2b201d')


def head(p, x, y, z, look=(0, 0), hair='long', s=1.0):
    """A pale face without much in it: two dark hollows and a closed mouth."""
    n = 10; way = lambda k: 1.7 if k % 2 else .6
    with p.moved((x, y, z), (look[1], 0, look[0])), scaled(p, s):
        rows = loft(p, [ell(h, a, b, 0, c, n) for h, a, b, c in ((-.118, .024, .022, -.050), (-.088, .046, .050, -.025), (-.03, .066, .076, -.006), (.03, .071, .083, 0), (.095, .050, .060, .004))], [SKIN * k for k in (.7, 1.0, 1.15, 1.2, 1.15)]); p.tie(range(rows[-1], rows[-1] + n))
        for q in (-1, 1):
            for a, b, o, t in ((.0245, .0185, -.0795, SKIN * .40), (.0135, .0105, -.0835, BLACK * .4)): p.face([(q * .030 + a * math.cos(u), o + .16 * abs(a * math.cos(u) * q + .030) - .004, .010 + b * math.sin(u)) for u in (k / 7 * math.tau for k in range(7))], t, False)
        p.face([(-.021, -.0760, -.055), (0, -.0825, -.0595), (.021, -.0760, -.055), (0, -.0825, -.0505)], SKIN * .30, False); p.face([(-.011, -.082, -.020), (.011, -.082, -.020), (0, -.090, .016)], SKIN * 1.45, False)
        shape = {'long': ((.130, .018, .020, .020), (.106, .062, .072, .020), (.055, .086, .086, .024), (-.02, .090, .072, .036), (-.13, .104, .058, .046), (-.26, .118, .050, .046), (-.39, .084, .026, .044)), 'short': ((.126, .018, .020, .016), (.102, .058, .070, .016), (.055, .078, .084, .018), (-.01, .076, .068, .030), (-.07, .052, .046, .034))}[hair]
        loft(p, [[(u * (1.05 if k % 2 else .97), v, w) for k, (u, v, w) in enumerate(ell(h, a, b, 0, c, n))] for h, a, b, c in shape], [[HAIR * way(k) * (1.2 - .1 * i) for k in range(n)] for i in range(len(shape))], True)

PALM = [(-.030, 0), (.030, 0), (.044, .045), (.078, .075), (.074, .098), (.046, .088), (.050, .172), (.032, .176), (.024, .108), (.018, .190), (-.002, .192), (-.006, .108), (-.020, .182), (-.038, .176), (-.032, .098), (-.050, .148), (-.064, .138), (-.048, .060)]


def palm(p, x, y, z, turn=0, tone=SKIN):
    """A hand laid flat on the glass from the other side."""
    with p.moved((x, y, z)), p.wall((0, 0, 0)), p.moved(rot=(0, 0, turn)): p.face([(a * 1.08, b * 1.08, 0) for a, b in PALM], [tone * (1.35 if b > .12 else 1.05) for a, b in PALM], False)


def limb(p, pts, r0, r1, tone, n=5): p.pipe(pts, lambda t: r0 + (r1 - r0) * t, tone, n)


def shift(p, low=.50, wide=.27, waist=.105, tone=SHIRT):
    """Petticoat, laced bodice, bare shoulders."""
    n = 12; f = lambda k: 1.35 if k % 2 else .50
    loft(p, [[(x * (1.07 if k % 2 else .94), y * (1.07 if k % 2 else .94), z) for k, (x, y, z) in enumerate(ell(h, a, b, 0, 0, n))] for h, a, b in ((low, wide, .13), (.80, wide * .80, .115), (1.02, waist, .075))], [[tone * f(k) * .9 for k in range(n)], [tone * f(k) for k in range(n)], tone * .7])
    body = ((1.01, waist + .003, .078, 0), (1.13, waist + .022, .088, -.004), (1.24, .150, .100, -.012), (1.325, .146, .084, -.006)); stay = tone * np.array([.62, .66, .80])
    loft(p, [ell(h, a, b, 0, c, n) for h, a, b, c in body], [[stay * s * (1.2 if k % 3 else .7) for k in range(n)] for s in (.7, .95, 1.1, 1.0)]); loft(p, [ell(1.318, .150, .088, 0, -.006, n), [(x, y, z + (.022 if k % 2 else .006)) for k, (x, y, z) in enumerate(ell(1.335, .149, .087, 0, -.006, n))]], [tone * 1.1, tone * 1.4])
    loft(p, [ell(h, a, b, 0, c, n) for h, a, b, c in ((1.31, .146, .074, 0), (1.378, .165, .060, .004), (1.415, .095, .05, .006), (1.44, .042, .042, .004), (1.53, .037, .039, .0))], [SKIN * .8, SKIN * 1.15, SKIN * 1.15, SKIN * .75, SKIN * .55])
    for k in range(5):
        z = 1.04 + k * .052; y = skin(.022, z, body) - .006
        for s in (-1, 1): p.face([(s * -.022, y, z), (s * .022, y, z + .024), (s * .022, y, z + .031), (s * -.022, y, z + .007)][::s], tone * 1.5, False)


LINEN = ((.70, .182, .112, 0), (.95, .160, .098, 0), (1.22, .178, .108, -.004), (1.385, .195, .080, 0), (1.44, .095, .062, .004), (1.475, .054, .052, .004))


def shirt(p, tone=SHIRT, braces=True, worn=True):
    """A shirt that hangs out, no collar, no tie; or, not `worn`, a long nightshirt that nobody is in."""
    n = 12; f = lambda k: 1.25 if k % 2 else .62
    if worn: loft(p, [ell(h, a, b, 0, 0, n) for h, a, b in ((.50, .150, .085), (.72, .150, .085))], [HAIR * 1.6, HAIR * 1.4]); body = LINEN
    else: body = ((.50, .270, .125, 0), (.75, .225, .118, 0)) + LINEN[1:-1] + ((1.478, .066, .060, .004),)
    rings = [[(x * (1.04 if k % 2 else .96), y * (1.03 if k % 2 else .97), z) for k, (x, y, z) in enumerate(ell(h, a, b, 0, c, n))] for h, a, b, c in body]; loft(p, rings, [[tone * f(k) * (.75 + .45 * i / len(body)) for k in range(n)] for i in range(len(body))])
    if worn: p.turn([(.041, 1.45, .7), (.037, 1.55, .55)], SKIN, 7)
    else:
        loft(p, [[(x * .93, y * .93, z) for x, y, z in rings[-1]], ell(1.40, .05, .045, 0, .004, n)], [tone * .30, BLACK * .4], True, cap=BLACK * .3)
        for s in (-1, 1):  # its arms are open a little
            q = [(s * .182, 0, 1.392), (s * .285, -.03, 1.20), (s * .355, -.10, 1.03)]; p.pipe(q, lambda t: .056 + .016 * t, tone * 1.05, 7)
            with along(p, q[1], q[2]): e = (Vector(q[2]) - Vector(q[1])).length; p.turn([(.076, e - .012, 1.3), (.078, e + .012, 1.6), (.062, e + .010, .4), (0, e - .03, .05)], tone, 7)
        for z in (1.36, 1.27, 1.18): y = skin(0, z, body) - .012; p.face([(-.009, y, z), (0, y, z - .010), (.009, y, z), (0, y, z + .010)], BLACK * 2, False)
    p.face([(-.010, skin(0, 1.0, body) - .008, 1.0), (.010, skin(0, 1.0, body) - .008, 1.0), (.026, skin(.02, 1.38, body) - .008, 1.38), (0, skin(0, 1.46, body) - .006, 1.462), (-.026, skin(.02, 1.38, body) - .008, 1.38)], [tone * .7, tone * .7, tone * .35, tone * .25, tone * .35], False)
    for s in (-1, 1) if braces else ():
        q = [(s * x, skin(x, z, body) - .010, z) for x, z in ((.070, .74), (.075, .95), (.090, 1.22), (.098, 1.37), (.085, 1.425))]
        for (x0, y0, z0), (x1, y1, z1) in zip(q, q[1:]): g = [(x0 - .012, y0, z0), (x0 + .012, y0, z0), (x1 + .012, y1, z1), (x1 - .012, y1, z1)]; p.face(g, HAIR * 1.8, False)

GLASS = -.170  # the glass before the middle of the figure


def ghosts():
    a = Piece('ghost_a')  # both hands on the glass
    shift(a); head(a, 0, -.015, 1.625, (6, 2)); G_ = GLASS + .012
    for s, x, z, t in ((-1, -.25, 1.36, 14), (1, .22, 1.52, -8)): limb(a, [(s * .150, 0, 1.36), (s * .275, -.045, 1.16), (x * .98, G_ + .045, z - .10), (x, G_ + .012, z + .005)], .036, .021, SKIN); palm(a, x, G_, z, t)
    b = Piece('ghost_b')  # peers out, his hands round his eyes
    shirt(b); head(b, 0, -.050, 1.630, (0, 6), 'short')
    for s in (-1, 1): limb(b, [(s * .185, 0, 1.385), (s * .270, -.070, 1.20), (s * .190, -.115, 1.36)], .052, .046, SHIRT * 1.05); limb(b, [(s * .195, -.114, 1.35), (s * .128, -.128, 1.52)], .027, .022, SKIN); hand(b, (s * .126, -.128, 1.515), (-s * .16, -.10, 1), (s, -.3, .1), SKIN * 1.2, .90)
    c = Piece('ghost_c')  # holds herself, looks at nobody
    shift(c, .50, .24, .100, SHIRT * .92); head(c, .01, -.03, 1.600, (-24, 14), 'long', .97)
    for s in (-1, 1): limb(c, [(s * .152, 0, 1.36), (s * .215, -.030, 1.12), (s * .06, -.125 - .02 * (s > 0), 1.12 + .03 * s), (-s * .110, -.115 - .02 * (s > 0), 1.19 + .02 * s)], .036, .022, SKIN); hand(c, (-s * .105, -.118 - .02 * (s > 0), 1.19 + .02 * s), (-s, .1, .35), (0, -1, .2), SKIN * 1.1, .85)
    d = Piece('ghost_d')  # one hand on the glass, the other hangs
    shirt(d, tone=SHIRT * .95, braces=False); head(d, 0, -.015, 1.655, (-8, 0), 'short', 1.03)
    limb(d, [(.185, 0, 1.385), (.300, -.045, 1.20), (.330, GLASS + .055, 1.42), (.335, GLASS + .030, 1.50)], .052, .038, SHIRT); palm(d, .335, GLASS + .012, 1.515, -6); limb(d, [(-.190, 0, 1.385), (-.245, .012, 1.13), (-.235, -.02, .90)], .052, .040, SHIRT * .95); hand(d, (-.234, -.022, .895), (.05, -.1, -1), (-1, 0, 0), SKIN, .95)
    for p in (a, b, c, d): p.mats = ['mirror'] * len(p.mats)
    return [done(p, .3, .40, grime=.15, tiny=.012, area=.05) for p in (a, b, c, d)]


# ---------------------------------------------------------------- the exit's end: gallery, orchestra, shell
def front(x): return 1.95 + 1.75 * math.cos(x / GW * PI / 2) ** .8
GW = 6.35


def low_mirror(p, x, who):
    """One of the two mirrors beside the way out. In wall coordinates."""
    with p.moved((x, 0, 0)):
        q = arch(1.70, 2.95, 0, .66, 8, .62); p.sweep(q, [(o * .8, u, *t) for o, u, *t in FRAME], GILT); beyond(p, 1.70, .66, 2.95, .62); crest(p, 3.67, .50)
        if not who:  # nobody: only a nightshirt that stands there and waits, its arms open a little
            old, p.mat = p.mat, 'mirror'
            with p.moved((0, .02, -.165), (-90, 0, 0)): shirt(p, SHIRT * 1.15, False, False)
            p.mat = old
        return q


def strings(p, s, tone, neck=1.0):
    """Violin, cello, bass: flat on its back in the drawing plane, its foot at (0, 0), scroll up. `s` is the length of the body."""
    half = [(0, 0), (.20, .01), (.30, .10), (.30, .24), (.20, .36), (.19, .52), (.235, .60), (.26, .72), (.20, .88), (.07, .95), (.045, 1.0)]
    pts = [(x * s, y * s) for x, y in half] + [(-x * s, y * s) for x, y in half[:0:-1]]; p.plate(pts, .16 * s, tone, True)
    p.box((.062 * s, .62 * s * neck, .05 * s), (0, (.95 + .29 * neck) * s, .17 * s), tone * .55, 'DB'); p.box((.075 * s, .42 * s, .02 * s), (0, .60 * s, .19 * s), BLACK * 2, 'D'); p.box((.16 * s, .025 * s, .07 * s), (0, .36 * s, .19 * s), MAPLE, 'D')
    with p.moved((-.05 * s, (1.27 + .58 * (neck - 1)) * s, .15 * s), (0, 90, 0)): p.turn([(0, 0), (.055 * s, 0, 1.4), (.055 * s, .10 * s), (0, .10 * s)], tone, 6)
    for w in (-1, 1): p.face([(w * .12 * s, .30 * s, .162 * s), (w * .15 * s, .30 * s, .162 * s), (w * .12 * s, .48 * s, .162 * s), (w * .09 * s, .48 * s, .162 * s)][::w], BLACK, False)


def harp(p):
    p.turn([(.10, .02, .7), (.12, .06, 1.3), (.045, .14), (.040, 1.62, 1.2), (.075, 1.70, 1.6), (.03, 1.76), (.07, 1.84, 1.6), (0, 1.92, 1.6)], GILT * 1.1, 8)
    p.pipe([(.02, 0, 1.70), (.20, 0, 1.76), (.40, 0, 1.58), (.62, 0, 1.52), (.80, 0, 1.64)], lambda t: .055 - .012 * t, GILT * 1.15, 5); p.pipe([(.06, 0, .10), (.40, 0, .72), (.80, 0, 1.62)], lambda t: .115 - .07 * t, WOOD * 1.4, 5); p.box((.50, .26, .10), (.12, 0, .05), WOOD, 'D')
    for k in range(9): x = .12 + k * .071; z0, z1 = float(np.interp(x, (.06, .40, .80), (.20, .82, 1.62))), float(np.interp(x, (.02, .20, .40, .62, .80), (1.68, 1.72, 1.55, 1.49, 1.6))); both(p, [(x - .004, 0, z0), (x + .004, 0, z0), (x + .004, 0, z1), (x - .004, 0, z1)], PAPER * 1.1)


def stand(p):
    """A music stand, its empty sheet toward the player at +Y, with a small light."""
    p.pipe([(0, 0, .02), (0, 0, 1.02)], .013, BRASS, 4)
    for k in range(3): a = k / 3 * math.tau + .5; ribbon(p, [(0, 0, .16), (.20 * math.cos(a), .20 * math.sin(a), .01)], (.012, .012), BRASS, (-math.sin(a), math.cos(a), 0))
    with p.moved((0, 0, 1.0), (68, 0, 180)):
        both(p, [(-.23, 0, 0), (.23, 0, 0), (.21, .20, 0), (.10, .30, 0), (0, .33, 0), (-.10, .30, 0), (-.21, .20, 0)], GILT * .75, GILT * .65); p.face([(-.19, .02, .012), (.19, .02, .012), (.18, .24, .012), (-.18, .24, .012)], PAPER * 1.1, False)
        for s in (-1, 1): p.face([(s * .05, .05, -.004), (s * .15, .06, -.004), (s * .13, .18, -.004), (s * .05, .24, -.004)][::-s], BLACK * 2, False)
    with p.moved((0, -.10, 1.34)): p.turn([(.030, .0), (.035, .02, 1.4), (0, .05, 1.5)], BRASS, 5); old, p.mat = p.mat, 'glow-lamp'; p.turn([(0, -.035), (.026, -.012), (.022, .002)], PAPER, 5); p.mat = old

def gilt_chair(p, seat=None):
    """A slight gilt ball-room chair, facing -Y."""
    t = GILT * .85; seat = SILK * 1.25 if seat is None else seat
    for x in (-.185, .185):
        p.pipe([(x, -.18, .44), (x * 1.05, -.19, .0)], lambda q: .018 - .006 * q, t, 4); p.pipe([(x * 1.06, .21, 0), (x, .185, .44), (x * .95, .205, .72), (x * .80, .245, .93)], .015, t, 4)
    p.sweep(rect(.42, .41), [(-.02, .405, .6), (0, .415, .8), (0, .445, 1.5), (-.02, .45, 1.3)], t); p.sweep(rect(.38, .37), [(0, .45), (-.02, .478, 1.2), (-.08, .49, 1.3)], seat, cap=1.25)
    p.pipe([(-.150, .245, .92), (-.09, .252, .975), (0, .256, .99), (.09, .252, .975), (.150, .245, .92)], .017, t * 1.2, 4); p.pipe([(-.172, .212, .60), (.172, .212, .60)], .010, t, 3)
    for x in (-.075, 0, .075): p.pipe([(x, .213, .60), (x * 1.05, .250, .975)], .008, t, 3)


# The players' chairs: x, distance from the back boundary, turn, what is there. The second row is raised.
PLAYERS = ((-2.7, 2.62, 24, 'c'), (-1.75, 2.95, 12, 'v'), (1.75, 2.95, -12, 'n'), (2.7, 2.62, -24, 'c'), (3.75, 2.25, -34, 'c'), (-2.2, 1.35, 10, ''), (2.2, 1.35, -10, ''))


def orchestra():
    """Everything at the exit's end. Origin on the floor, in the middle of the back boundary."""
    p = Piece('orchestra'); r = random.Random(8); e = XC + B; back = -F
    # The wall under the gallery and beside it.
    for s in (-1, 1): u, v = sorted((s * 1.64, s * (e + .003))); plinth(p, u, v); p.box((.035, .10, .63), (s * 1.6225, back - .05, .315), DARK * 1.5, 'BTD')
    with p.wall((0, back, 0)):
        for s in (-1, 1):
            u, v = sorted((s * 1.2, s * 1.64)); quad(p, u, v, 0, 3.5, 0, DARK * 1.2); p.face([(s * 1.2, 0, back), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, back)][::s], DARK)
            x = s * 3.72; q = low_mirror(p, x, s < 0)
            with p.moved((x, 0, 0)): a, b = sorted((s * (1.64 - 3.72), s * (5.10 - 3.72))); cut_wall(p, q, a, b, .62, UNDER, IVORY * .9)
            u, v = sorted((s * 5.10, s * (e + .003))); quad(p, u, v, .62, UNDER, 0, IVORY * .9)
            for x, w in ((s * 5.72, .74), (s * 7.05, 1.10)): hi = 3.86 if x * s < 6.4 else 5.66; m = (hi + .86) / 2; p.sweep(rect(w, hi - .86, x, m), [(.03, 0, .7), (.010, .036, 1.5), (-.030, .004, .7)], GILT * .85); quad(p, x - w / 2 + .03, x + w / 2 - .03, .89, hi - .03, .004, SILK * .9); [damask(p, x, y, 1.0, GILT * .42) for y in np.arange(1.4, hi - .3, .85)]
            u, v = sorted((s * (BW - .1), s * (e + .003))); quad(p, u, v, UNDER, WALL, 0, IVORY * .8)
        quad(p, -1.64, 1.64, 3.5, UNDER, 0, DARK * 1.2); p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, back), (-1.2, 3.5, back)][::-1], DARK * .7)
    # The gallery: soffit, bowed front, balustrade.
    n = 14; xs = [-GW + 2 * GW * k / n for k in range(n + 1)]; edge = [(x, -front(x)) for x in xs]; line = [(-GW, back, G), *[(x, y, G) for x, y in edge], (GW, back, G)]
    for (x0, y0), (x1, y1) in zip(edge, edge[1:]): aim(p, [(x0, back, UNDER), (x1, back, UNDER), (x1, y1 + .06, UNDER), (x0, y0 + .06, UNDER)], [PLUM * .9, PLUM * .9, PLUM * 1.5, PLUM * 1.5], (0, -1, 0)); aim(p, [(x0, back, G), (x1, back, G), (x1, y1, G), (x0, y0, G)], WOOD, (0, -1, 9), False)
    for x, w in ((-4.55, 2.5), (0, 5.4), (4.55, 2.5)):
        with p.moved((x, -1.35, UNDER), (180, 0, 0)): p.sweep(rect(w, 1.25), [(.03, 0), (0, .014, 1.5), (-.05, .001, .7)], GILT * .9, cap=False)
    lr.rail(p, line, lr.FASCIA[:4] + [(-.01, -.30, .8)], IVORY * .95); lr.rail(p, line, [(-.01, -.30), (-.01, -.12)], PLUM * 1.5); lr.rail(p, line, [(-.01, -.12, 1.0), (.03, -.10, 1.5), (.07, -.03, 1.1), (.08, 0, 1.7), (-.18, 0, 1.2)], GILT)
    for k in range(20):
        x = -GW + .2 + (2 * GW - .4) * (k + .5) / 20; t = (front(x - .05) - front(x + .05)) / .1
        with p.moved((x, -front(x) - .012, G - .21), (0, 0, math.degrees(math.atan(t)))), p.wall(): kite(p, 0, 0, 0, .15, .055, GILT * (1.2 if k % 2 else .8))
    inner = [(x, -front(x) + .10, G) for x in xs]; lr.rail(p, [(-GW + .1, back, G), *inner[1:-1], (GW - .1, back, G)], [(.05, 0), (.05, .08, 1.2), (-.05, .095, 1.5)], IVORY); lr.rail(p, [(-GW + .1, back, G), *inner[1:-1], (GW - .1, back, G)], [(o, u + .89, *t) for o, u, *t in ((-.045, 0), (.045, 0, .6), (.055, .045, 1.2), (0, .085, 1.7), (-.055, .045, 1.3))], GILT * 1.1)
    # The shell behind the players.
    y, z0, a_, b_, m = -BOX, G + .10, 4.08, 3.42, 18; top = [(a_ * math.cos(k / m * PI), z0 + b_ * math.sin(k / m * PI)) for k in range(m + 1)]
    for (x0, u0), (x1, u1) in zip(top, top[1:]): aim(p, [(x0, y, u0), (x1, y, u1), (x1, y, CEIL), (x0, y, CEIL)], [IVORY * 1.0, IVORY * 1.0, IVORY * .7, IVORY * .7], (0, -99, 5))
    for s in (-1, 1): aim(p, [(s * a_, y, G), (s * BW, y, G), (s * BW, y, CEIL), (s * a_, y, CEIL)], IVORY * .9, (0, -99, 5)); aim(p, [(s * BW, y, G), (s * BW, back, G), (s * BW, back, CEIL), (s * BW, y, CEIL)], IVORY * .75, (s * 99, -1, 5)); aim(p, [(s * a_, y, G), (s * a_, back, G), (s * a_, back, z0), (s * a_, y, z0)], GILT * .6, (0, -1, 5))
    aim(p, [(-BW, y, CEIL - .003), (BW, y, CEIL - .003), (BW, -IN - .02, CEIL - .003), (-BW, -IN - .02, CEIL - .003)], NIGHT, (0, -2, 0)); p.sweep([(-BW, y), (BW, y)], [(0, 8.0, .8), (.05, 8.06, 1.5), (.09, 8.16, 1.0), (.16, CEIL, 1.3)], GILT, False)
    cove = [(.20 + 1.42 * (1 - math.cos(t)) + F, CROWN + 1.40 * math.sin(t)) for t in (k / 6 * PI / 2 for k in range(7))]
    for s in (-1, 1): aim(p, [(s * BW, -1.5, CEIL), (s * BW, -1.5, 7.6)] + [(s * BW, -o, u) for o, u in cove if o > 1.3] + [(s * BW, -IN, 8.10), (s * BW, -IN - .02, CEIL)], IVORY * .7, (0, -2, 6))
    rows = []; q_ = 2 * 19
    for f in (.10, .30, .54, .78, 1.0):
        ring_, tones = [], []
        for k in range(q_ + 1): t = k / q_ * PI; w = k % 2; rr = f * (1.0 if w or f < .9 else .985); o = .47 + 1.06 * f ** 2.1 + (.13 * f if w else 0) * (1 if f < .95 else .15); ring_.append((a_ * rr * math.cos(t), -o, z0 + b_ * rr * math.sin(t))); tones.append(GILT * ((1.45 if w else .38) * (.60 + .55 * f)))
        rows.append(p.add(ring_, tones))
    for a, b in zip(rows, rows[1:]):
        for k in range(q_): p.tie((a + k, b + k, b + k + 1, a + k + 1))
    with p.wall((0, y, 0)): p.sweep(top, [(.30, 0, .6), (.28, .05, 1.0), (.20, .10, 1.6), (.12, .05, .8), (.06, .08, 1.4), (-.03, .02, .9), (-.05, -.04, .7)], GILT, False)
    with p.moved((0, -F - .16, z0 - .04)), p.wall(): p.sweep([(.62 * math.cos(k / 8 * PI), .56 * math.sin(k / 8 * PI)) for k in range(9)], [(0, 0, .8), (0, .16, 1.0), (-.05, .22, 1.6), (-.12, .16, .8)], GILT, cap=.9); hole(p, 0, .22, .175, .34)
    for s in (-1, 1):  # gilt sprays in the corners over the arch
        with p.moved((s * 3.92, y - .004, 7.52), (0, 0, 0)), p.wall(), p.moved(rot=(0, 0, s * -48)): damask(p, 0, 0, 1.9, GILT * 1.1)
    # The players' places. Two rows; the one behind is raised.
    p.sweep([(-3.6, back - .1), (-3.6, -1.9), (3.6, -1.9), (3.6, back - .1)], [(0, G), (0, G + .26), (-.04, G + .28, 1.4), (-.5, G + .28, 1.1)], WOOD, False); aim(p, [(-3.6, -1.9, G + .28), (3.6, -1.9, G + .28), (3.6, back, G + .28), (-3.6, back, G + .28)], WOOD * .9, (0, -1, 9), False)
    red = rgb('#8a4522')
    for x, d, turn, kind in PLAYERS:
        z = G + (.28 if d < 1.8 else 0)
        with p.moved((x, -d + .12, z), (0, 0, turn)):
            if kind == 'c':  # a cello leans on its chair
                with p.moved((.06, -.30, .10), (76, 0, 8)): strings(p, .78, red, 1.05)
            if kind == 'v':
                with p.moved((0, -.10, .50), (24, 0, 24)): strings(p, .40, red * 1.2)
        if kind:
            with p.moved((x - .55 * math.sin(math.radians(-turn)), -d - .52, z), (0, 0, turn)): stand(p)
    for x, turn in ((-3.05, 14), (3.10, -10)):  # double basses at the sides, upright
        with p.moved((x, -1.28, G + .30), (82, 0, turn)): strings(p, 1.14, red * .8, 1.02)
    with p.moved((-4.75, -2.25, G), (0, 0, -30)): harp(p)
    for x, d, q in ((-.62, 1.15, .34), (.40, 1.10, .40), (1.18, 1.35, .30)):  # kettledrums
        with p.moved((x, -d, G + .28)): p.turn([(q * .55, .20, .8), (q * .95, .46, 1.1), (q * 1.04, .68, 1.5), (q * 1.04, .73, 1.4), (q * .96, .735, 1.6)], rgb('#a0602e'), 10); p.face(disc(q * .97, 10, z=.73), PAPER * .95); [p.pipe([(q * .8 * math.cos(a), q * .8 * math.sin(a), .40), (q * .95 * math.cos(a), q * .95 * math.sin(a), 0)], .012, BRASS, 3) for a in (.5, 2.6, 4.7)]
    with p.moved((0, -3.10, G)):  # the conductor's stand; the left glove is raised, the right one beats time
        p.sweep(rect(.80, .62), [(0, 0), (0, .20), (-.03, .23, 1.5)], WOOD * 1.2, cap=1.3)
        with along(p, (-.33, .16, 1.62), (-.36, .24, 1.80)): p.turn([(.042, -.05, .7), (.046, 0, 1.1), (.036, .0, .4)], PAPER * 1.2, 7)
        hand(p, (-.36, .24, 1.80), (-.15, .10, 1), (0, -1, .1), PAPER * 1.4, 1.4)
    lamps = [((0, -1.9, 5.7), WARM, .75, 4.2)] + [((s * 2.4, -1.9, 5.6), WARM, .35, 2.8) for s in (-1, 1)] + [((s * 2.5, -2.2, 3.0), WARM, .5, 3.0) for s in (-1, 1)]
    return done(p, .45, .30, lamps, grime=.25, tiny=.006, area=.045)


BEAT = (.34, 3.10 - .20, G + 1.58)


def baton():
    """The conductor's right glove. It hangs in the air and beats time; node "beat", hinged at the wrist."""
    p = Piece('baton_beat'); p.mat = 'cloth'
    with along(p, (.02, -.09, -.13), (0, 0, 0)): p.turn([(.042, .06, .7), (.047, .13, 1.1), (.038, .13, .3), (.03, .08, .1)], PAPER * 1.2, 7)
    hand(p, (0, 0, 0), (-.15, .55, .75), (.3, -.6, .5), PAPER * 1.4, 1.4); p.pipe([(-.01, .06, .10), (-.14, .22, .66)], lambda t: .015 - .008 * t, PAPER * 1.4, 4)
    return done(p, .2, .6, grime=0, stand=False)


def column():
    """Carries the gallery. 4.12 m."""
    p = Piece('column'); s = MARBLE * .95
    p.sweep(rect(.46, .46), [(0, 0, .7), (0, .14), (-.03, .17, 1.4), (-.03, .60, 1.0), (0, .64, 1.5), (-.03, .68, 1.3)], DARK * 1.6, cap=1.2)
    p.turn([(.20, .68), (.205, .73, 1.5), (.175, .77, .9), (.185, .81, 1.5), (.158, .85, 1.1)], GILT, 12); p.turn([(.158, .85), (.158, 1.9, 1.05), (.138, 3.30, 1.1)], s, 14)
    p.turn([(.140, 3.30), (.165, 3.33, 1.5), (.145, 3.37, .9), (.150, 3.46, .8), (.20, 3.62, 1.3), (.26, 3.76, 1.6), (.22, 3.80, .7)], GILT, 12, flute=.10); p.sweep(rect(.52, .52), [(-.05, 3.79, .6), (0, 3.80), (0, 3.86, 1.4), (-.05, 3.90, 1.2), (-.05, 4.04), (0, 4.08, 1.4), (0, UNDER + .01, 1.2)], IVORY)
    return done(p, .4, .32)


# ---------------------------------------------------------------- the entrance's end
def doorwall():
    """The middle of the wall you come in by: heavy curtains, tied back, and the hotel's crest over the door. Origin on the boundary."""
    p = Piece('doorwall'); back = -F
    for s in (-1, 1): u, v = sorted((s * 1.64, s * (XC + .003))); plinth(p, u, v); p.box((.035, .10, .63), (s * 1.6225, back - .05, .315), DARK * 1.5, 'BTD')
    with p.wall((0, back, 0)):
        for s in (-1, 1): u, v = sorted((s * 1.2, s * XC)); quad(p, u, v, 0, 3.5, 0, DARK * 1.2); p.face([(s * 1.2, 0, back), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, back)][::s], DARK)
        quad(p, -XC - .003, XC + .003, 3.5, WALL, 0, IVORY * .9); p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, back), (-1.2, 3.5, back)][::-1], DARK * .7)
        p.sweep(rect(2.7, 1.10, 0, 4.80), [(.03, 0, .7), (.010, .036, 1.5), (-.030, .004, .7)], GILT * .85); quad(p, -1.32, 1.32, 4.28, 5.32, .004, SILK); [damask(p, x, 4.8, 1.2, GILT * .45) for x in (-1.05, 1.05)]; keyhole(p, 0, 4.80, 1.9)
        n, rows = 20, []  # pelmet with a scalloped hem
        for k, (h, z) in enumerate(((WALL - .02, .16), (WALL - .12, .24), (5.50, .20))): rows.append(p.add([(-2.95 + 5.9 * i / n, h - (.20 * abs(math.sin(i / n * 5 * PI)) - .10 if k == 2 else 0), z + .03 * (i % 2)) for i in range(n + 1)], [(GILT if k < 1 else PLUM * 1.5) * (1.3 if i % 2 else .6) for i in range(n + 1)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n): p.tie((b + i, b + i + 1, a + i + 1, a + i))
    for w in (-1, 1):
        n, rows = 9, []
        for z, near, far, out in ((5.7, 1.20, 2.92, .07), (4.6, 1.62, 2.92, .07), (2.75, 2.22, 2.88, .07), (2.35, 2.28, 2.80, .05), (1.5, 2.08, 2.92, .07), (.02, 1.96, 3.00, .08)): rows.append(p.add([(w * (near + (far - near) * i / n), back - out - (.07 if i % 2 else 0), z) for i in range(n + 1)], [PLUM * (2.0 if i % 2 else .7) * (1 - .25 * (z < .5)) for i in range(n + 1)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n): q = (b + i, b + i + 1, a + i + 1, a + i); p.tie(q if w > 0 else q[::-1])
        p.pipe([(w * 2.18, back - .13, 2.66), (w * 2.32, back - .165, 2.52), (w * 2.60, back - .165, 2.52), (w * 2.90, back - .08, 2.66)], .030, GILT, 4)
        with p.moved((w * 2.46, back - .18, 2.06)): p.turn([(.055, 0, .7), (.045, .18, 1.0), (.020, .27, 1.4), (.035, .32, 1.5), (.012, .40)], GILT, 7)
    return done(p, .4, .30, grime=.35, tiny=.005, area=.03)


# ---------------------------------------------------------------- furniture
def chair():
    p = Piece('chair'); gilt_chair(p); return done(p, .25, .4, grime=.15, tiny=.006)


def fan(p, x, y, z, turn, tone, n=8, r=.23, open_=150, flat=False):
    with p.moved((x, y, z), (0, 0, turn)):
        for k in range(n): a, b = (math.radians(90 - open_ / 2 + open_ * (k + q) / n) for q in (0, 1)); q = lambda t, R, h: (R * math.cos(t), R * math.sin(t), h); f = [q(a, .05, .004), q(a, r, .004), q((a + b) / 2, r * 1.02, .016), q(b, r, .004), q(b, .05, .004)]; shade = [tone * .8, tone * (1.2 if k % 2 else .8), tone * 1.3, tone * .8, tone * .8]; p.face(f, shade, False) if flat else both(p, f, shade)


def resting():
    """A round seat where three sets of clothes sit out the dance: two gowns, one tail coat, tired. In the room's own frame."""
    p = Piece('resting'); p.mat = 'cloth'
    with p.moved((*SEAT, 0)):
        v = SILK * 1.05; m = 18
        p.turn([(1.17, .02, .5), (1.20, .06, 1.0), (1.18, .15, 1.3)], WOOD, m); p.turn([(1.175, .15), (1.185, .175, 1.6), (1.17, .20, 1.0)], GILT, m)
        p.turn([(1.18, .19, .6), (1.23, .36, 1.1), (1.23, .43, 1.35), (1.16, .475, 1.45), (.90, .475, 1.1), (.62, .45, .4)], v, m); p.turn([(.63, .44, .4), (.57, .66, .95), (.50, .92, 1.15), (.42, .995, 1.4), (.36, 1.0, 1.2)], v, m, flute=.05); p.turn([(.40, .985, .8), (.41, 1.03, 1.5), (.37, 1.10, 1.3), (0, 1.10, .9)], WOOD * 1.15, 16)
        with p.moved((0, 0, 1.10)):  # a vase of dead roses on its middle
            p.turn([(.10, 0, .7), (.12, .02, 1.3), (.05, .06), (.13, .22, 1.1), (.15, .34, 1.3), (.08, .44, .9), (.12, .50, 1.6), (.10, .49, .4), (0, .40, .1)], GILT * .9, 12); r = random.Random(4)
            for k in range(9):
                a, q, h = k * 2.4, .10 + .22 * ((k * .618) % 1), r.uniform(.72, 1.08); c, s = math.cos(a), math.sin(a); p.pipe([(.02 * c, .02 * s, .42), (q * .6 * c, q * .6 * s, h * .85), (q * 1.2 * c, q * 1.2 * s, h)], .006, rgb('#3a4226'), 3)
                with p.moved((q * 1.2 * c, q * 1.2 * s, h - .02), (r.uniform(-30, 30), r.uniform(-30, 30), 0)): p.turn([(.012, 0), (.052, .035, 1.1), (.040, .080, 1.5), (0, .055, .4)], (rgb('#7a2a34'), PAPER * .8, rgb('#5a2438'))[k % 3] * r.uniform(.8, 1.3), 6)
        w = PAPER * 1.2
        for turn, gown, seed in ((24, 'ice', 21), (-62, 'rose', 24)):
            g, t = (rgb(c) for c in GOWNS[gown])
            with p.moved(rot=(0, 0, turn)), p.moved((0, -.90, -.36)):
                lady(p, g, t, (0, 0), .1, seed, 1.0, None if seed == 21 else PAPER * 1.3, True)
                long_glove(p, (-.20, 0, 1.30), (-.28, -.06, 1.10), (-.10, -.28, 1.055), (.6, -.6, -.1), (0, .1, 1), w)
                if seed == 21:  # she cools a face that is not there
                    long_glove(p, (.20, 0, 1.30), (.33, -.12, 1.12), (.18, -.27, 1.30), (-.25, -.15, 1), (.5, -.6, .2), w)
                    with p.moved((.13, -.30, 1.42), (84, 0, 16)): fan(p, 0, 0, 0, 0, t * 1.1)
                else: long_glove(p, (.20, 0, 1.30), (.28, -.06, 1.10), (.09, -.27, 1.075), (-.7, -.5, -.1), (0, .1, 1), w)
        c, s = rgb(COATS['black'][0]), rgb(COATS['black'][1])
        with p.moved(rot=(0, 0, -138)), p.moved((0, -.80, -.42), (9, 0, 0)):
            lord(p, c, s, seed=2, seated=True, glass=False)
        with p.moved(rot=(0, 0, -138)), p.moved((0, -.80, -.42)):
            for q in (-1, 1): p.pipe([(q * .08, .02, .96), (q * .115, -.24, .965), (q * .13, -.44, .93), (q * .135, -.47, .70), (q * .14, -.48, .50)], lambda t: .088 - .030 * t, c * .9, 7)
            for q in (-1, 1):
                with p.moved((q * .14, -.52, .42), (0, 0, q * 12)): shoe(p, BLACK * 3.5)
            coat_arm(p, (-.212, -.22, 1.36), (-.30, -.36, 1.12), (-.16, -.47, 1.03), (.5, -.7, -.45), (0, -.4, 1), c); coat_arm(p, (.212, -.22, 1.36), (.32, -.30, 1.12), (.20, -.46, 1.04), (.1, -.7, -.6), (0, -.4, 1), c)
        with p.moved(rot=(0, 0, 80)), p.moved((.1, -.98, .478), (0, 0, 30)): lp.hat(p, 'top', BLACK * 3, 11)
    return done(p, .35, .32, grime=.2, tiny=.012, area=.05)


SEAT, TABLE = (5.9, 8.0), (6.6, 26.0)


def refreshments():
    """A round table nobody has cleared: a tower of glasses, each poured, a punch bowl. In the room's own frame."""
    p = Piece('refreshments'); r = random.Random(6); n = 40; rim = [q[:2] for q in disc(1.02, n)]
    with p.moved((*TABLE, 0)):
        first = dr.drape(p, rim, .78, .05, 13, 5, tone=PAPER * .80); p.face([(x, y, .782) for x, y in rim], [PAPER * (.85 + .12 * math.sin(k * 1.9)) for k in range(n)], False)
        p.face([(.62 * math.cos(a), .62 * math.sin(a), .785) for a in (k / 20 * math.tau for k in range(20))], PLUM * 1.5, False)
        ice, gold = rgb('#9aa6a2'), rgb('#c99a3a')
        def coupe(x, y, z):
            with p.moved((x, y, z)), scaled(p, 1.35): p.turn([(.040, 0, .7), (.009, .014, 1.0), (.009, .090, 1.2), (.062, .138, 1.5)], ice, 5); p.face(disc(.056, 5, z=.130), gold * r.uniform(.9, 1.3), False)
        z = .786
        for m in (4, 3, 2, 1):
            for i in range(m):
                for j in range(m - i): coupe((i + j * .5 - (m - 1) * .5) * .173, (j - (m - 1) / 3) * .150, z)
            z += .1875
        with p.moved((-.62, .30, .784)): p.turn([(.09, 0, .7), (.10, .02, 1.4), (.045, .05), (.17, .12, 1.0), (.215, .22, 1.3), (.225, .24, 1.6), (.20, .235, .5)], rgb('#a2a296'), 14); p.face(disc(.205, 14, z=.20), rgb('#6a1420'), False); p.pipe([(.04, 0, .20), (.16, .03, .27), (.30, .05, .36)], .008, rgb('#a2a296'), 4)
        for x, y, h in ((.62, .42, .30), (.78, .22, .22), (.42, .64, .36)): taper(p, x, y, .80, h, 1.9)
        for x, y in ((.72, -.30), (.52, -.66), (-.74, -.36)): coupe(x, y, .784)
        with p.moved((.20, -.76, .784), (0, 0, 24)): lp.glove(p, PAPER * 1.2, .8)
    p.mats = ['walnut' if m in ('silver', 'brass') else m for m in p.mats]
    return done(p, .35, .34, [((TABLE[0] + .6, TABLE[1] + .38, 1.7), WARM, .7, 1.5)], grime=.25, tiny=.006, area=.03)


def left_behind():
    """What lies on chairs and floor: fans, a glove, slippers danced through, petals. In the room's own frame."""
    p = Piece('left_behind'); p.mat = 'cloth'; r = random.Random(12)
    for (x, d, turn), what in zip(CHAIRS, ('fan', '', 'glove', '', '', 'fan2', '', 'hat', '', 'glove', '', 'fan', '', '')):
        if what:
            with p.moved((x, d, .492), (0, 0, turn)):
                if what[:3] == 'fan': fan(p, .0, -.12, 0, 20, (rgb('#b0606a') if what == 'fan' else rgb('#4f8a76')) * 1.1, r=.20, flat=True)
                elif what == 'hat': lp.hat(p, 'top', BLACK * 3, 11)
                else: lp.glove(p, PAPER * 1.15, .75)
    for x, d, turn in ((1.72, 6.1, 40), (1.95, 6.25, 75)):  # a pair of dancing slippers on the way
        with p.moved((x + .35, d, 0), (0, 0, turn)), scaled(p, .90): shoe(p, rgb('#b0606a') * 1.1)
    for k in range(14):
        a, q = r.uniform(0, 6.3), r.uniform(1.4, 2.6); x, d, s = SEAT[0] + q * math.cos(a), SEAT[1] + q * math.sin(a), r.uniform(.025, .045); t = r.uniform(0, 6); p.face([(x + s * math.cos(t), d + s * math.sin(t), .014), (x + s * .8 * math.cos(t + 1.8), d + s * .8 * math.sin(t + 1.8), .020), (x + s * math.cos(t + 3.3), d + s * math.sin(t + 3.3), .014), (x + s * .6 * math.cos(t + 4.9), d + s * .6 * math.sin(t + 4.9), .018)], rgb('#8a2a3a') * r.uniform(.7, 1.4), False)
    return done(p, .2, .6, grime=.1)


# ---------------------------------------------------------------- the plan
E = 13 - F
CHAIRS = [(-E + .42, 4.35, 90), (-E + .42, 5.05, 90), (-3.9, F + .42, 180), (3.9, F + .42, 180), (4.6, F + .42, 180), (9.4, F + .42, 180), (10.1, F + .42, 180), (E - .42, 11.55, -90), (E - .42, 12.25, -90), (E - .42, 21.7, -90), (E - .42, 22.4, -90), (-E + .42, 29.0, 90), (-E + .42, 29.7, 90), (E - .42, 30.0, -90), (-9.0, L - F - .42, 0), (-9.7, L - F - .42, 0), (-10.9, L - F - .42, 0)]
MIRRORS = [(-1, 0), (-1, 1), (-1, 2), (-1, 4), (-1, 5), (-1, 6), (1, 0), (1, 2), (1, 3), (1, 4), (1, 6)]
# Who stands in which mirror: (piece, along the wall from its middle, turn).
PEOPLE = [[('a', -.55, 0), ('d', .50, 0)], [('b', .05, 0), ('c', -.72, 6), ('a', .74, 0)], [('c', .50, -8), ('a', -.35, 0)], [('d', -.60, 0), ('b', .35, 0)], [('a', .05, 0), ('c', .78, 10), ('b', -.76, 0)], [('d', .45, 0), ('c', -.50, 0)],
          [('b', -.45, 0), ('a', .50, 0)], [('a', -.66, 0), ('d', .10, 0), ('c', .80, 0)], [('c', -.62, 8), ('b', .20, 0), ('a', .84, 0)], [('d', -.30, 0), ('a', .62, 0)], [('c', 0, 0)]]


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0.0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    mid = [F + (k + .5) * B for k in range(7)]; T = F + .10
    # Shell.
    for i in range(6):
        for j in range(8): put('floor', -13 + (i + .5) * FW, (j + .5) * FD + .02)
    put('ground', 0, 0); put('crown', 0, 0); put('orchestra', 0, L); put('doorwall', 0, 0, 180)
    for s in (-1, 1):
        turn = -90 * s
        for k in range(7): put('mirror' if (s, k) in MIRRORS else 'panel', s * 13, mid[k], turn)
        for k in range(1, 7): put('pilaster', s * 13, F + k * B, turn)
        for k in (0, 1): x = s * (XC + (k + .5) * B); put('panel', x, 0, 180); put('pilaster', s * (XC + k * B), 0, 180)
        put('panel', s * (XC + 1.5 * B), L); put('pilaster', s * (XC + B), L)
        for k in range(6): put('strip', s * ((L - 2 * IN) / 6 + 13 - IN) / 2, IN + (k + .5) * (L - 2 * IN) / 6, 0, CEIL)
        for x in (2.10, 5.55): put('column', s * x, L - front(x) + .42)
        for a, b in ((-.0, T),): block(*sorted((s * 13, s * (13 - T))), 0, L)
        a, b = sorted((s * 1.64, s * (13 - T))); block(a, b, 0, T); block(a, b, L - T, L)
        for x in (2.10, 5.55): d = L - front(x) + .42; block(s * x - .25, s * x + .25, d - .25, d + .25)
    for d in LAMPS: put('medallion', 0, d, 0, CEIL); put('chandelier', 0, d, 0, CEIL + .22)
    # Who stands in the mirrors.
    for (s, k), group in zip(MIRRORS, PEOPLE):
        for name, u, turn in group: put('ghost_' + name, s * (13 - .235), mid[k] - s * u, -90 * s + turn, -.02 * (len(group) % 2))
    for name, u, turn in (('a', .30, 0), ('d', -.36, 0)): put('ghost_' + name, -3.72 + u, L - .235, turn)
    # Lamps on the pilasters.
    for s in (-1, 1):
        for k in range(1, 7): put('sconce', s * (13 - F - .06), F + k * B, -90 * s, 2.75)
        put('sconce', s * XC, F + .06, 180, 2.75); put('sconce', s * (XC + B), F + .06, 180, 2.75); put('sconce', s * 1.98, L - F, 0, 2.55)
    # The dance floors.
    for i, ((x, d), speed) in enumerate(zip(RINGS, (.088, -.080, .074))):
        put('dais', x, d); put('torchere', x, d, 40 * i, .12); put('ring_b' if i == 1 else 'ring_a', x, d, (0, 60, 140)[i], .124, {'node': 'round_' + 'aba'[i], 'axis': 'y', 'speed': speed})
        for k in range(POSTS): put('rope', x, d, 360 / POSTS * (k + .5))
        n = 10; q = DAIS + .06
        for k in range(n): a, b = -q + 2 * q * k / n, -q + 2 * q * (k + 1) / n; half = math.sqrt(q * q - min(abs(a), abs(b)) ** 2 * (a * b > 0)); block(x - half, x + half, d + a, d + b)
    x, d, y = BEAT; put('baton', x, L - d, 0, y, {'node': 'beat', 'axis': 'x', 'speed': 2.1, 'swing': .38})
    # Furniture.
    put('resting', 0, 0); put('refreshments', 0, 0); put('left_behind', 0, 0)
    for (x, d), r in ((SEAT, 1.78), (TABLE, 1.17)):
        for f0, f1, w in ((-1, -.72, .70), (-.72, -.34, .94), (-.34, .34, 1), (.34, .72, .94), (.72, 1, .70)): block(x - w * r, x + w * r, d + f0 * r, d + f1 * r)
    for x, d, turn in CHAIRS: put('chair', x, d, turn)
    for x, d, turn, _ in PLAYERS: put('chair', x, L - d + .12, turn, G + (.28 if d < 1.8 else 0))
    m = 44
    for k in range(m): x = (GW - .22) * (2 * (k + .5) / m - 1); put('baluster', x, L - front(x) + .10, 0, G + .092)
    rows = {}
    for x, d, turn in CHAIRS: rows.setdefault((turn, round(d / 2.0) if abs(turn) == 90 else (x > 0) + 2 * (x > 7)), []).append((x, d))
    for (turn, _), at in rows.items():
        xs, ds = [q[0] for q in at], [q[1] for q in at]; x0, x1, d0, d1 = min(xs) - .23, max(xs) + .23, min(ds) - .23, max(ds) + .23
        if turn == 90: x0 = -E + .10
        elif turn == -90: x1 = E - .10
        elif turn == 0: d1 = L - T
        else: d0 = T
        block(x0, x1, d0, d1)

    w = 13 - T - .03 - .65; wardrobes = [{'x': w, 'z': round(-mid[1], 3), 'rotY': -1.5708}, {'x': -w, 'z': round(-mid[3], 3), 'rotY': 1.5708}, {'x': w, 'z': round(-mid[5], 3), 'rotY': -1.5708}]
    dressers = [{'x': round(-(XC + .5 * B), 3), 'z': -(T + .03 + .525), 'rotY': round(PI, 4)}, {'x': round(XC + 1.5 * B, 3), 'z': -(L - T - .03 - .525), 'rotY': 0.0}]
    lights = [{'x': x, 'y': y, 'z': round(-d, 2), 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (0, LAMPS[0], 5.2, '#ffc27c', 1.9, 19), (0, LAMPS[1], 5.2, '#ffc27c', 1.8, 19), (0, LAMPS[2], 5.2, '#ffc27c', 1.7, 18), (RINGS[0][0], RINGS[0][1], 2.45, '#ffb25a', 1.45, 9.5), (RINGS[1][0], RINGS[1][1], 2.45, '#ffb25a', 1.45, 9.5), (RINGS[2][0], RINGS[2][1], 2.45, '#ffb25a', 1.45, 9.5),
        (0, L - 2.7, 2.9, '#ffc27a', 1.8, 12), (0, L - 2.4, 6.1, '#ffc470', 1.6, 10))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -13.0}, 'lights': lights}, everything


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    spots = [(s, 1.35) for s in layout['wardrobes']] + [(s, 1.2) for s in layout['dressers']]
    fronts = [(s['x'] + math.sin(s['rotY']) * f, s['z'] + math.cos(s['rotY']) * f) for s, f in spots]
    report = {'exit reached': reached(0, -L + 1), 'fronts of wardrobes and dressers reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    clear = []
    for spots, deep, wide, need in ((layout['wardrobes'], .65, 1.0, 1.4), (layout['dressers'], .525, 1.1, 1.3)):
        for s in spots: f = deep + need / 2; zone = lib.box_of({'x': s['x'] + math.sin(s['rotY']) * f, 'z': s['z'] + math.cos(s['rotY']) * f, 'rotY': s['rotY']}, wide, need / 2 - .01); clear.append(sum(over(b, zone) for b in boxes))
    report['colliders in front of them'] = clear
    wide = flood(room >= .99, lib.cell(0, -2)); cells = np.argwhere(wide); report['exit reached on 2.2 m wide ways'] = bool(wide[lib.cell(0, -L + 2)])
    lane = min(min((b['minX'] for b in boxes if b['minX'] > 0 and over(b, {'minX': 0, 'maxX': 13, 'minZ': -d - .1, 'maxZ': -d + .1})), default=13) - max((b['maxX'] for b in boxes if b['maxX'] < 0 and over(b, {'minX': -13, 'maxX': 0, 'minZ': -d - .1, 'maxZ': -d + .1})), default=-13) for d in np.arange(.8, L - .8, .1))
    report['narrowest place of the straight way (m)'] = round(float(lane), 2)
    report['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(cells - c).T)) * STEP for c in np.argwhere(seen)), 2)
    ways = {}
    for d in (RINGS[0][1], RINGS[1][1], RINGS[2][1]): shut = boxes + [{'minX': -2.3, 'maxX': 2.3, 'minZ': -d - .3, 'maxZ': -d + .3}]; ways[f'middle shut at {d} m'] = bool(flood(lib.grid(shut) >= .4, lib.cell(0, -2))[lib.cell(0, -L + 1)])
    for side in (-1, 1): shut = boxes + [{'minX': min(2.2 * side, side * 13), 'maxX': max(2.2 * side, side * 13), 'minZ': -L + 5, 'maxZ': -5}]; ways['left side shut' if side < 0 else 'right side shut'] = bool(flood(lib.grid(shut) >= .4, lib.cell(0, -2))[lib.cell(0, -L + 1)])
    report['another way round'] = ways
    # From everywhere to the nearest wardrobe, on foot.
    dist = np.full(room.shape, np.inf); heap = [(0.0, lib.cell(*f)) for f in fronts[:3]]; free = room >= .4
    for _, c in heap: dist[c] = 0
    while heap:
        q, c = heapq.heappop(heap)
        if q > dist[c]: continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                n = (c[0] + a, c[1] + b)
                if (a or b) and 0 <= n[0] < free.shape[0] and 0 <= n[1] < free.shape[1] and free[n] and q + math.hypot(a, b) * STEP < dist[n]: dist[n] = q + math.hypot(a, b) * STEP; heapq.heappush(heap, (dist[n], n))
    report['longest way to a wardrobe (m)'] = round(float(dist[seen & np.isfinite(dist)].max()), 1)
    lost_, where, ij = 0, None, np.indices(room.shape).reshape(2, -1).T
    for c in cells[::7]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = (room >= .4) & seen & ~near; begin = max(np.argwhere(open_ & wide).tolist(), key=lambda q: min(np.hypot(*(np.array(q) - c)) * STEP, 6)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut) and len(cut) < .5 * open_.sum():
            far = float(np.hypot(*(cut - c).T).max()) * STEP - 1.15
            if far > lost_: lost_, where = far, lib.spot_of(c)
    report['deepest dead end (m)'] = (round(lost_, 2), where)
    report['colliders in the door zones'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.52}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .52, 'maxZ': -L + 4})]
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]; report['colliders overlapping'] = len(clash); report['colliders'] = len(layout['colliders'])
    e = layout['eyes']; report['free round the eyes (m)'] = round(float(clearance(e['x'], e['z'], boxes)), 2)
    must(report['exit reached'] and all(report['fronts of wardrobes and dressers reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'] and lane > 3.6, 'narrow'); must(all(ways.values()), 'only one way'); must(lost_ <= 5, 'dead end')
    must(not any(report['colliders in the door zones']) and not clash, 'colliders'); must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4 and len(layout['wardrobes']) == 3 and len(layout['dressers']) == 2, 'counts')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)
    return seen


def check_world(layout, by_name, child, seen):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements']] + [(s['piece'] + '/' + s['node'], child[s['piece']].data, spin(s)) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -13.001 or high[0] > 13.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.03 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1); still = np.array(['/' not in o for o in owner])
    def within(x0, x1, d0, d1, z0, z1, only=None): k = (hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1); return sorted(set(owner[k].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .72, 4, .035, 4.1), 'entrance casing': within(-1.59, 1.59, F + .01, .72, .035, 4.1), 'entrance opening': within(-1.19, 1.19, 0, .5, .035, 3.49), 'exit zone': within(-1.79, 1.79, L - 4, L - .72, .035, 4.1), 'exit casing': within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1), 'exit opening': within(-1.19, 1.19, L - .5, L, .035, 3.49),
             'the monster\'s line, 3 m wide, 0.4 to 3.4 m': within(-1.5, 1.5, .5, L - .5, .4, 3.4), 'the way, 3.6 m wide, up to 3.4 m': within(-1.8, 1.8, .9, L - .9, .05, 3.4)}
    for i, s in enumerate(layout['wardrobes']): q = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 3.45)
    for i, s in enumerate(layout['dressers']): q = lib.box_of(s, 1.1, .525); zones[f'dresser {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    print('CHECK highest floor piece (m):', round(max(v.co.z for n in ('floor', 'ground') for v in by_name[n].data.vertices), 3))
    # How near the dancers come: from any place where a player's middle can be, 0.4 m of that is the player.
    walk = np.array([(lib.spot_of(c)[0], -lib.spot_of(c)[1]) for c in np.argwhere(seen)])
    for s in layout['moving']:
        if not s['node'].startswith('round'): continue
        co = np.array([tuple(v.co) for v in child[s['piece']].data.vertices]); r = float(np.hypot(co[:, 0], co[:, 1]).max()); fall = float((co[:, 2]).min()); near = float(np.hypot(walk[:, 0] - s['x'], walk[:, 1] + s['z']).min())
        exact = DAIS + .06 + .4  # the colliders' corners keep players at least this far from the middle
        print(f"CHECK {s['piece']} at ({s['x']}, {-s['z']}): farthest dancer {r:.2f} m from the middle, a player's middle never nearer than {near:.2f} (rim {exact:.2f}): {min(near, exact) - r - .4:.2f} m of air | once round in {math.tau / abs(s['speed']):.0f} s, {abs(s['speed']) * r:.2f} m/s at most | lowest {fall + s['y']:.3f}")
        must(min(near, exact) - r - .4 > .25, 'dancers too near')
    tree = BVHTree.FromPolygons(pts.tolist(), tris[still].tolist()); names = owner[still]; n, golden, leaks, total = 3000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, 1.2), (0, 3), (0, 7), (0, 13), (0, 17), (0, 21.5), (0, 27), (0, 30.5), (-1.2, 32.6), (1.2, 32.6), (-11, 2.4), (11, 2.6), (5, 2.4), (-5, 3), (-11.3, 10.6), (-11.3, 23.8), (-10.6, 17), (11.3, 17.2), (10.4, 7.4), (10.2, 26.5), (4, 23), (3.6, 10), (-4, 30.5), (4, 30.5), (-10, 30), (10, 30.5), (-3.6, 32.7), (3.6, 32.7)):
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(30):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0; u, v = abs(x + d.x * q), 1.7 + d.z * q
                    if not (u <= 1.23 and v <= 3.53):
                        first = tree.ray_cast(Vector((x, y, 1.7)), d); leaks.append([round(v, 2) for v in (x, y, *d)] + [str(names[first[2]]) if first[0] else 'free', [round(q, 2) for q in at]])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total)
    for l in leaks[:8]: print('  LEAK', l)
    for s in layout['moving']:
        part = child[s['piece']]; base = spin(s); centre = base.translation; hits = set()
        trees = [(q, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for q, m, mm in items if '/' not in q and q in ('dais', 'rope', 'torchere', 'orchestra', 'resting', 'refreshments', 'column') and (mm.translation - centre).length < (6 if q in ('dais', 'rope', 'torchere') else 99)]
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 16 * math.tau for k in range(16)]):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]; own = BVHTree.FromPolygons([base @ turn @ v.co for v in part.data.vertices], [tuple(f.vertices) for f in part.data.polygons]); hits |= {m for m, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing')


def materials():
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .55), 'brass': material('brass', white, .35, .4), 'marble': material('marble', white, .35), 'cloth': material('cloth', white, .62), 'mirror': material('mirror', white, .45, emit='#13242c'), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-cold': material('glow-cold', '#9cc4d8', .4, emit='#6f9db4')}


def main():
    start(1); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD = WOOD, DARK, EDGE, BRASS
    layout, boxes = plan(); seen = check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    materials()
    parts = {'ring_a': (ring('ring_a', CAST_A), 'round_a'), 'ring_b': (ring('ring_b', CAST_B), 'round_b'), 'baton': (baton(), 'beat')}
    pieces = [floor(), ground(), mirror(), panel(), pilaster(), crown(), medallion(), strip(), chandelier(), dais(), rope(), torchere(), *ghosts(), orchestra(), column(), doorwall(), chair(), resting(), refreshments(), left_behind(), lr.baluster(), lr.sconce()]
    by_name = {o.name: o for o in pieces}; child = {}
    if os.environ.get('TRIM', '1') == '1': ki.drop_unseen({'placements': layout['placements'], 'moving': []}, by_name, boxes, tuple(n for n in by_name if n not in ('orchestra', 'resting', 'refreshments', 'doorwall', 'ghost_a', 'ghost_b', 'ghost_c', 'ghost_d', 'mirror', 'torchere', 'chandelier')))
    for name, (mesh, node) in parts.items():
        root, e = bpy.data.objects.new(name, None), bpy.data.objects.new(node, None)
        for o in (root, e): bpy.context.scene.collection.objects.link(o)
        e.parent, mesh.parent = root, e; child[name] = mesh; pieces.append(root)
    bpy.context.view_layer.update()
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True); out = os.path.join(DRAFT, 'ballroom.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements']]; total = calls = 0
    for o in pieces:
        mesh = child[o.name] if o.name in child else o; copies = [s for s in layout['moving'] if s['piece'] == o.name]
        t, n, mats = sum(len(f.vertices) - 2 for f in mesh.data.polygons), used.count(o.name) + len(copies), [m.name for m in mesh.data.materials]
        total += t * n; calls += len(mats) * (len(copies) or 1); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {len(mesh.data.vertices)} corners')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    two = dict(layout); br.check_file(out, two); check_world(layout, by_name, child, seen)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'ballroom-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('ballroom.glb', 'ballroom-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements']): o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
    for i, s in enumerate(layout['moving']): o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", child[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'ballroom.blend'), compress=True)


if __name__ == '__main__':
    main()
