"""The Gazelier (file and node key: eyes). An original resident of this hotel, from Door 005.

A gas chandelier that has come down from its ceiling: tarnished brass, a lyre of three ribs round the middle burner, a
hoop with cut glass, and four billiard hoods of old tin. Under every hood burn two gas flames in frosted tulips, so that
four beams fall outward and down on the carpet: to the front, the back and both sides, a quarter turn apart. It has no
face and nothing on it looks at anybody; the tulips are fluted, open at the top and stand upright, with a long flame
low in each. Only its light is dangerous. The flames are yellow, blue at the root.

    blender --background --factory-startup --threads 3 --python blender/eyes.py

Origin: the middle of the lyre (the game hangs it 2.05 m above the floor). eye_0 is the large burner in the middle; the
pairs are 1 and 2 in front (+z in the game), 3 and 4 at +x, 5 and 6 behind, 7 and 8 at -x.
Pictures and checks: guest_preview.py. The creature that had this file name before lies in eyes_before_gas.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guest_kit import *

begin(5)
R = random.Random(5)
METAL = white('metal', 0.36, 0.55)
CUT = white('crystal', 0.06)
GLASS = material('glass', '#ffffff', 0.42, 0.0, emit='#8a6334')
GLASS.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.50
FLAME = material('glow-flame', '#ffd27a', 0.6, emit='#ffc55e')
ROOT = material('glow-root', '#4f86ff', 0.6, emit='#2f62ff')

GOLD, OLD, WORN, SOOT, GREEN = srgb('#b8934f'), srgb('#4b361b'), srgb('#ead29a'), srgb('#0d0a08'), srgb('#5f7466')
TIN, TIN_DARK, ENAMEL = srgb('#74767a'), srgb('#26272b'), srgb('#efe6d0')
ICE, ICE_DEEP = srgb('#f7f3ea'), srgb('#8b90a2')


def tarnish(co, n):
    c = mix(GOLD, OLD, 0.42 + 0.95 * noise.fractal(co * 6, 1, 2, 3))
    c = mix(c, WORN, 0.35 * clamp(n.z) * (0.5 + noise.noise(co * 11)))
    return mix(c, GREEN, 0.45 * ease(noise.noise(co * 9 + Vector((9, 0, 0))), 0.25, 0.6))


def brass(obj):
    return paint(obj, tarnish)


# ================================================================ metalwork
def twist(points, radius, turns=3.0, lobes=3, depth=0.22, closed=False):
    """A wrought bar twisted like barley sugar."""
    size = radius if callable(radius) else (lambda t: radius)
    pts = [Vector(p) for p in points]
    bm, rows, side, sides = bmesh.new(), [], None, lobes * 2
    n = len(pts)
    for i, p in enumerate(pts):
        along = (pts[(i + 1) % n if closed else min(i + 1, n - 1)] - pts[i - 1 if closed or i else 0]).normalized()
        side = Vector((0, 0, 1)) if side is None and abs(along.z) < 0.9 else side or along.orthogonal().normalized()
        side = (side - along * side.dot(along)).normalized()
        up, t = along.cross(side), i / (n if closed else n - 1)
        rows.append([bm.verts.new(p + (side * cos(a) + up * sin(a)) * size(t) * (1 + (depth if k % 2 else -depth))) for k, a in ((k, k / sides * TAU + t * turns * TAU) for k in range(sides))])
    for a, b in list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else []):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if not closed:
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return brass(add('twist', bm, METAL))


def turnery(profile, sides, loc=(0, 0, 0)):
    return brass(outward(lathe('turnery', METAL, profile, sides, loc)))


def scroll(at, heading, bend_, size, thick, turns=1.3, steps=12):
    """A curl that winds into itself."""
    h, b = Vector(heading).normalized(), Vector(bend_).normalized()
    centre, pts = Vector(at) + b * size, []
    for i in range(steps + 1):
        t = i / steps
        a, r = t * turns * TAU, size * (1 - t) ** 0.8 + size * 0.10
        pts.append(centre + (-b * cos(a) + h * sin(a)) * r)
    return brass(tube('scroll', METAL, pts, lambda t: thick * (1 - 0.45 * t), 4))


def chain(points, link=0.066, thick=0.0075, sides=7, tube_sides=3):
    path = [Vector(p) for p in points]
    walked, out, flip = 0.0, [], False
    for a, b in zip(path, path[1:]):
        gap = (b - a).length
        while walked <= gap and gap > 0:
            d = (b - a).normalized()
            ring = [(cos(k / sides * TAU) * link * 0.36, 0, sin(k / sides * TAU) * link * 0.66) for k in range(sides)]
            o = place(tube('link', METAL, ring, thick, tube_sides, closed=True), rot=(0, 0, 90 * flip + R.uniform(-12, 12)))
            out.append(brass(aim(o, a + d * walked, d)))
            flip = not flip
            walked += link * 1.0
        walked -= gap
    return out


def swag(a, b, sag, steps=14):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in (i / steps for i in range(steps + 1))]


def drop(at, size, wide=0.20):
    """A cut drop under a small gilt bead."""
    o = lathe('drop', CUT, [(0.0001, -size), (size * wide, -size * 0.64), (size * wide * 0.55, -size * 0.16), (0.0001, 0)], 5, at, (0, 0, R.uniform(0, 60)))
    sharpen(o, 8)
    o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
    paint(o, lambda co, n: mix(ICE, ICE_DEEP, 0.45 + 0.8 * n.x + 0.3 * n.z))
    return [o, dye(lathe('bead', CUT, [(0.0001, -0.010), (0.011, 0.002), (0.0001, 0.014)], 4, at), GOLD)]


# ================================================================ gas
def tulip(at, r, flutes, rows_=8):
    """A frosted glass shade like a lily: narrow at the foot, open wide at the top, its rim crimped."""
    form = [(0.42, 0.0), (0.55, 0.06), (0.61, 0.30), (0.64, 0.62), (0.70, 0.95), (0.81, 1.25), (0.99, 1.50), (1.22, 1.66), (1.30, 1.665)]
    sides = flutes * 2
    pts, tints = [], []
    for i, (q, z) in enumerate(form):
        row, tint = [], []
        for k in range(sides):
            a = k / sides * TAU
            ridge = 1 if k % 2 else -1
            crimp = 0.020 + 0.040 * ease(z, 1.0, 1.7)
            row.append(Vector(at) + Vector((cos(a) * r * q * (1 + crimp * ridge), sin(a) * r * q * (1 + crimp * ridge), r * (z + (0.05 * ridge if i == len(form) - 1 else 0)))))
            etched = 0.72 if i in (2, 3, 4) and k % 2 else 1.0  # ground lines on every second flute
            tint.append(dim(mix(srgb('#fff1d2'), srgb('#c8b08a'), 0.35 * (k % 2 == 0) + 0.4 * ease(z, 1.0, 1.7)), etched))
        pts.append(row)
        tints.append(tint)
    return skin('tulip', GLASS, pts, tints, True, tuple(Vector(at) + Vector((0, 0, r))))


def flame(at, high, turn):
    """A gas flame: a leaf that runs out into a long tip, bent a little. Its blue root is a part of its own."""
    at = Vector(at)
    side, deep = Vector((cos(turn), sin(turn), 0)), Vector((-sin(turn), cos(turn), 0))
    steps = [(0.10, 0.095, 0.085), (0.24, 0.165, 0.120), (0.40, 0.205, 0.130), (0.57, 0.180, 0.105), (0.74, 0.110, 0.065), (0.88, 0.050, 0.030), (1.0, 0.005, 0.004)]
    pts = [[at + (side * (cos(a) * w + 0.045 * sin(z * 5.0 + turn) * z) + deep * sin(a) * d + Vector((0, 0, z))) * high for a in (k / 8 * TAU for k in range(8))] for z, w, d in steps]
    light = skin('flame', FLAME, pts, [[(1, 1, 1)] * 8] * len(pts), True, None, (True, True))
    pts = [[at + (side * cos(a) * w + deep * sin(a) * d + Vector((0, 0, z))) * high for a in (k / 6 * TAU for k in range(6))] for z, w, d in ((-0.02, 0.05, 0.05), (0.06, 0.115, 0.105), (0.17, 0.165, 0.125), (0.24, 0.10, 0.07))]
    return light, skin('blue', ROOT, pts, [[(1, 1, 1)] * 6] * len(pts), True, None, (True, True))


frame, drops, burners = [], [], {}


def burner(n, at, r, flutes, high, turn):
    """Cup, gas cock, tip, tulip and flame. `at`: where the tulip stands."""
    at = Vector(at)
    k = r / 0.115
    frame.append(turnery([(0.0001, -0.105 * k), (0.012 * k, -0.100 * k), (0.012 * k, -0.075 * k), (0.022 * k, -0.066 * k), (0.017 * k, -0.050 * k), (0.030 * k, -0.034 * k), (0.056 * k, -0.012 * k), (0.060 * k, 0.004 * k), (0.054 * k, 0.012 * k), (0.030 * k, 0.004 * k), (0.012 * k, 0.010 * k), (0.009 * k, 0.050 * k), (0.0001, 0.052 * k)], 14 if n == 0 else 8, at))
    light, root = flame(at + Vector((0, 0, 0.055 * k)), high, turn)
    frame.append(root)
    burners[n] = at, [tulip(at + Vector((0, 0, 0.006)), r, flutes), light]


# ---- stem, crown and chain
STEM = [(0.0001, 0.50), (0.050, 0.505), (0.066, 0.530), (0.040, 0.560), (0.024, 0.580), (0.022, 0.640), (0.050, 0.662), (0.070, 0.690), (0.052, 0.722), (0.026, 0.742), (0.022, 0.800), (0.038, 0.815), (0.038, 0.830), (0.016, 0.846), (0.0001, 0.850)]
frame.append(turnery(STEM, 16))
frame.append(brass(place(tube('eyelet', METAL, [(cos(k / 12 * TAU) * 0.032, 0, sin(k / 12 * TAU) * 0.036) for k in range(12)], 0.008, 5, closed=True), (0, 0, 0.878))))
frame += chain([(0, 0, 0.930), (0.004, 0, 1.50)], 0.086, 0.0105, 9, 4)
# a gas cock on the stem, its lever down
frame.append(brass(cone('cock', METAL, 0.014, 0.014, 0.11, (0.0, -0.045, 0.612), (90, 0, 0), 8)))
frame.append(brass(tube('lever', METAL, [(-0.052, -0.098, 0.606), (0, -0.100, 0.614), (0.052, -0.098, 0.606)], lambda t: 0.007 + 0.006 * abs(2 * t - 1), 6)))

# ---- the lyre: three ribs from the stem round the middle burner to the boss below
BOSS = Vector((0, 0, -0.345))
for k in range(3):
    a = math.radians(90 + 45 + 120 * k)
    o = Vector((cos(a), sin(a), 0))
    line = curve([Vector((0, 0, 0.535)), o * 0.10 + Vector((0, 0, 0.520)), o * 0.265 + Vector((0, 0, 0.360)), o * 0.300 + Vector((0, 0, 0.100)), o * 0.215 + Vector((0, 0, -0.170)), o * 0.040 + BOSS], 5)
    frame.append(brass(tube('rib', METAL, line, lambda t: 0.0135 + 0.006 * abs(2 * t - 1), 6)))
    frame.append(scroll(o * 0.262 + Vector((0, 0, 0.375)), o + Vector((0, 0, 0.5)), o * -0.4 + Vector((0, 0, 1)), 0.040, 0.0095))
    frame.append(brass(tube('stay', METAL, [o * 0.300 + Vector((0, 0, 0.10)), o * 0.40 + Vector((0, 0, 0.115)), o * 0.505 + Vector((0, 0, 0.10))], 0.0095, 6)))
frame.append(turnery([(0.0001, -0.560), (0.014, -0.552), (0.024, -0.525), (0.012, -0.500), (0.030, -0.478), (0.070, -0.430), (0.082, -0.385), (0.058, -0.345), (0.072, -0.320), (0.045, -0.296), (0.0001, -0.290)], 16))
drops += drop((0, 0, -0.555), 0.200, 0.24)
burner(0, (0, 0, -0.205), 0.165, 12, 0.215, 0.5)

# ---- the hoop: two rings and a row of little posts, like a crown without points
HOOP = 0.505
ring_ = lambda z, r=HOOP, n=48: [(cos(k / n * TAU) * r, sin(k / n * TAU) * r, z) for k in range(n)]
frame.append(twist(ring_(0.100), 0.0175, 16, 2, 0.20, closed=True))
frame.append(brass(tube('ring', METAL, ring_(0.178, n=36), 0.0095, 5, closed=True)))
for k in range(20):
    a = (k + 0.5) / 20 * TAU
    frame.append(turnery([(0.0055, 0.0), (0.0110, 0.030), (0.0055, 0.060)], 4, (cos(a) * HOOP, sin(a) * HOOP, 0.110)))

# ================================================================ four arms, four hoods, four beams
OUT, LEVEL = 0.800, -0.165          # how far from the middle the tulips stand, and how high
AT, RAD = Vector((0.800, 0, -0.030)), 0.232
for q in range(4):
    a = -math.pi / 2 + q * math.pi / 2
    out, side, up = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0)), Vector((0, 0, 1))
    P = lambda o, s, z: out * o + side * s + up * z
    # the arm: down from the boss, up to its yoke
    line = curve([P(0.045, 0, -0.385), P(0.200, 0, -0.470), P(0.420, 0, -0.445), P(0.640, 0, -0.320), P(OUT - 0.02, 0, LEVEL - 0.130)], 5)
    frame.append(brass(tube('arm', METAL, line, lambda t: 0.0215 - 0.006 * t, 7)))  # plain pipe: gas runs in it
    for t in (13,):  # with a turned knob where two lengths meet
        frame.append(turnery([(0.0001, -0.026), (0.022, -0.020), (0.031, 0.0), (0.022, 0.020), (0.0001, 0.026)], 9))
        aim(frame[-1], line[t], line[t + 1] - line[t - 1])
    frame.append(scroll(P(0.36, 0, -0.455), P(1, 0, 0.1), P(0.15, 0, 1), 0.062, 0.0115))
    frame.append(turnery([(0.0001, -0.030), (0.020, -0.022), (0.030, 0.0), (0.020, 0.022), (0.0001, 0.030)], 10, P(OUT, 0, LEVEL - 0.128)))
    wide = 0.165
    frame.append(brass(tube('yoke', METAL, curve([P(OUT, -wide, LEVEL - 0.085), P(OUT, -wide * 0.86, LEVEL - 0.130), P(OUT, 0, LEVEL - 0.128), P(OUT, wide * 0.86, LEVEL - 0.130), P(OUT, wide, LEVEL - 0.085)], 3), 0.0125, 5)))
    for i, s in enumerate((-1, 1)):
        burner(1 + 2 * q + i, P(OUT, s * wide, LEVEL), 0.108, 9, 0.150, a + math.pi / 2 + 0.3 * s)
        drops += drop(P(OUT, s * wide, LEVEL - 0.105), R.uniform(0.095, 0.125))

    # the hood: old billiard tin, dark outside, enamelled inside. It opens outward and down
    dent = (0.0, 0.030, 0.0, 0.016)[q]

    def tin(shift, tone, flip):
        rows, tints = [], []
        n, m = 10, 8
        for i in range(n):
            t = i / (n - 1)
            th = math.radians(lerp(206, 34, t))
            r = RAD * (1 + 0.10 * ease(t, 0.75, 1) + 0.06 * ease(t, 0.25, 0)) - shift
            row, tint = [], []
            for j in range(m):
                u = 2 * j / (m - 1) - 1
                half = 0.385 + 0.045 * ease(t, 0.55, 1) + 0.020 * ease(t, 0.3, 0) - shift
                p = P(AT.x + cos(th) * r, u * half, AT.z + sin(th) * r)
                if dent:
                    p += (P(AT.x, u * half, AT.z) - p) * dent / RAD * 2.2 * bell(u - 0.45, 0.30) * bell(t - 0.62, 0.20)
                row.append(p)
                tint.append(tone(t, u, p))
            rows.append(row)
            tints.append(tint)
        o = skin('hood', METAL, rows, tints, False, None)
        middle = P(AT.x, 0, AT.z)
        good = sum(f.normal.dot(f.center - middle) * f.area for f in o.data.polygons)
        if (good > 0) == flip:  # the game shows only the front of a face: the outer shell looks out, the inner one in
            o.data.flip_normals()
        # its two cheeks
        ends = []
        for s in (0, m - 1):
            fan = [row[s] for row in rows]
            hub = P(AT.x + 0.03, (-1 if s == 0 else 1) * ((fan[4] - middle).dot(side) * (-1 if s == 0 else 1)), AT.z - 0.01)
            c = skin('cheek', METAL, [fan, [f.lerp(hub, 0.55) for f in fan], [hub.lerp(f, 0.03) for f in fan]], [[tone(i / (n - 1), 1.0, f) for i, f in enumerate(fan)]] * 3, False, None, smooth=flip)
            good = sum(f.normal.dot(side * (-1 if s == 0 else 1)) * f.area for f in c.data.polygons)
            if (good > 0) == flip:  # the game shows only the front of a face: the outer shell looks out, the inner one in
                c.data.flip_normals()
            ends.append(c)
        return [o, *ends]

    def outer(t, u, p):
        c = mix(TIN, TIN_DARK, 0.45 + 0.8 * noise.fractal(p * 5, 1, 2, 3))
        c = mix(c, SOOT, 0.65 * bell(t - 0.55, 0.16) * (0.35 + 0.65 * bell(abs(u) - 0.48, 0.22)))     # smoke above the flames
        return mix(c, srgb('#a8a6a0'), 0.6 * (t > 0.95 or t < 0.02))

    def inner(t, u, p):
        return mix(ENAMEL, SOOT, 0.10 + 0.42 * bell(t - 0.55, 0.16) * bell(abs(u) - 0.48, 0.20))
    hood = tin(0.0, outer, False) + tin(0.006, inner, True)
    for s in (-1, 1):  # two short chimneys on the hood
        top = P(AT.x - 0.035, s * wide, AT.z + RAD - 0.012)
        pipe_ = outward(lathe('chimney', METAL, [(0.034, 0.0), (0.030, 0.012), (0.030, 0.052), (0.042, 0.058), (0.044, 0.064), (0.016, 0.082), (0.0001, 0.084)], 8, top))
        frame.append(paint(pipe_, lambda co, n: mix(TIN, SOOT, 0.45 + 0.5 * ease(co.z - top.z, 0.03, 0.07))))
    edge = [hood[0].data.vertices[9 * 8 + j].co.copy() for j in range(8)]
    frame.append(brass(tube('bead', METAL, edge, 0.0075, 6)))
    turn = Matrix.Identity(4)
    if q == 1:  # one hood has slipped on its strap
        c = P(AT.x, 0, AT.z + RAD)
        turn = Matrix.Translation(c) @ Matrix.Rotation(math.radians(4.5), 4, out) @ Matrix.Translation(-c)
        move(hood + [frame[-1], frame[-2], frame[-3]], turn)
    frame += hood
    # two straps hold it to the hoop, a chain to the crown
    for s in (-1, 1):
        frame.append(brass(tube('strap', METAL, curve([P(HOOP * 0.97, s * 0.12, 0.110), P(0.560, s * 0.15, 0.150), P(0.640, s * 0.17, 0.165)], 2), 0.0085, 4)))
    frame += chain(swag((out * 0.060 + up * 0.690), P(AT.x - 0.06, 0, AT.z + RAD + 0.004), 0.085, 12), 0.074, 0.0070, 5, 3)
    # cut glass between this hood and the next
    for i in range(5):
        b = a + math.pi / 4 + math.radians((i - 2) * 9.5)
        drops += drop((cos(b) * HOOP, sin(b) * HOOP, 0.080), (0.105, 0.135, 0.175, 0.135, 0.105)[i])

# ================================================================ shadows, nodes
glowing = [o for o in frame if o.data.materials[0].name.startswith('glow')]
solid = [o for o in frame if o not in glowing]
bake_ao(solid + drops, 16, 0.22, 0.30, 1.1)
tally = {}
for o in frame + drops:
    k = o.name.split('.')[0]
    tally[k] = tally.get(k, 0) + count([o])
print('PARTS', tally, 'one burner', count(burners[1][1]), 'the middle one', count(burners[0][1]))
node('root', (0, 0, 0), [])
node('frame', (0, 0, 0), frame, 'root')
node('drops', (0, 0, 0.10), drops, 'root')
for n_, (at_, parts_) in sorted(burners.items()):
    node(f'eye_{n_}', at_, parts_, 'root')


# ================================================================ movement
def hung(up=0.0, tilt=0.0, roll=0.0, turn=0.0, size=1.0, x=0.0, y=0.0):
    return {'l': (x, y, up), 'r': (tilt, roll, turn), 's': (size,) * 3}


def rattle(n, k, a):
    """A tulip knocks in its cup; every one a little differently."""
    return {'r': (k * sin(a * 1.0 + n * 1.9), k * cos(a * 0.9 + n * 2.7), 0), 'l': (0, 0, 0.004 * k * abs(sin(a + n)) / 3)}


def gazelier(stage):
    # It hangs and swings a little; the glass comes late. It hardly turns by itself: the game turns it, and its beams with it.
    def hang(a):
        return {'root': hung(0.018 * sin(2 * a), 1.3 * sin(2 * a + 1), 2.3 * sin(a), 0.8 * sin(a + 2)),
                'drops': {'r': (-1.6 * sin(2 * a + 0.3), -2.6 * sin(a - 0.7), 0)}}
    play(stage, 'hang', 5.0, lambda t, g: hang(t / 5 * TAU), True)
    still = hang(0.0)

    def blend(q, k):
        """Towards the first picture of `hang`."""
        out = {}
        for name in {**still, **q}:
            out[name] = {c: tuple(lerp(v, w, k) for v, w in zip(q.get(name, {}).get(c, d), still.get(name, {}).get(c, d))) for c, d in (('l', (0, 0, 0)), ('r', (0, 0, 0)), ('s', (1, 1, 1)))}
        return out

    # It runs down on its chain, the chain pulls tight, everything on it goes on for a moment.
    down = between([
        (0.00, dict(up=(2.60,), turn=(-64,), tilt=(0,), roll=(3,))), (0.16, dict(up=(2.42,), turn=(-60,), tilt=(1,), roll=(-2,))),
        (0.52, dict(up=(0.10,), turn=(-10,), tilt=(3,), roll=(2,))), (0.60, dict(up=(-0.26,), turn=(-2,), tilt=(-3,), roll=(-3,))),
        (0.76, dict(up=(0.09,), turn=(5,), tilt=(5,), roll=(8,))), (0.92, dict(up=(-0.06,), turn=(3,), tilt=(-1,), roll=(1,))),
        (1.10, dict(up=(0.02,), turn=(-3,), tilt=(-3.5,), roll=(-6.5,))), (1.40, dict(up=(0.0,), turn=(1.5,), tilt=(1.5,), roll=(3.5,))), (1.80, dict(up=(0,), turn=(0,), tilt=(0,), roll=(0,)))])

    def descend(t, g):
        v = {k: q[0] for k, q in down(t).items()}
        hit = math.exp(-(t - 0.60) * 3.2) if t > 0.60 else 0.25 * ease(t, 0.1, 0.5)
        q = {'root': hung(v['up'], v['tilt'], v['roll'], v['turn']), 'drops': {'r': (24 * hit * sin((t - 0.60) * 13), 20 * hit * cos((t - 0.60) * 12), 0), 'l': (0, 0, 0.03 * hit * max(0, sin((t - 0.58) * 20)))},
             **{f'eye_{n}': rattle(n, 6.5 * hit, t * 46) for n in range(9)}}
        return blend(q, ease(t, 1.25, 1.80))
    play(stage, 'descend', 1.8, descend)

    # Every six seconds: a hiss, it runs up against something, shudders, and wants to go the other way.
    jolt = between([
        (0.00, dict(turn=(0,), tilt=(0,), roll=(0,), up=(0,))), (0.07, dict(turn=(6.5,), tilt=(2,), roll=(-1.5,), up=(-0.010,))),
        (0.13, dict(turn=(-4.0,), tilt=(-4.5,), roll=(4.0,), up=(-0.055,))), (0.21, dict(turn=(3.0,), tilt=(3.0,), roll=(-4.5,), up=(0.020,))),
        (0.30, dict(turn=(-2.2,), tilt=(-2.4,), roll=(3.0,), up=(-0.022,))), (0.42, dict(turn=(1.0,), tilt=(1.4,), roll=(-2.0,), up=(0.006,))),
        (0.58, dict(turn=(-0.4,), tilt=(-0.6,), roll=(1.0,), up=(0,))), (0.80, dict(turn=(0,), tilt=(0,), roll=(0,), up=(0,)))])

    def turn(t, g):
        v = {k: q[0] for k, q in jolt(t).items()}
        hit = ease(t, 0.03, 0.10) * math.exp(-max(0, t - 0.10) * 4.0)
        q = {'root': hung(v['up'], v['tilt'], v['roll'], v['turn']), 'drops': {'r': (17 * hit * sin((t - 0.05) * 21), 15 * hit * cos(t * 19), 26 * hit * sin((t - 0.02) * 15))},
             **{f'eye_{n}': rattle(n, 6.0 * hit, t * 60) for n in range(9)}}
        return blend(q, max(1 - ease(t, 0.0, 0.05), ease(t, 0.45, 0.80)))
    play(stage, 'turn', 0.8, turn)

    # It is told to go: it shakes its glass, the chain gives way, it lands on the carpet on one hood and goes out.
    fall = between([
        (0.00, dict(up=(0,), tilt=(0,), roll=(0,), turn=(0,), size=(1,), open=(0,))), (0.08, dict(up=(0.04,), tilt=(-6,), roll=(9,), turn=(8,), open=(0,))), (0.17, dict(up=(-0.03,), tilt=(7,), roll=(-11,), turn=(-9,))),
        (0.26, dict(up=(0.04,), tilt=(-6,), roll=(10,), turn=(8,))), (0.36, dict(up=(0.02,), tilt=(2,), roll=(-3,), turn=(0,), open=(0,))), (0.44, dict(up=(0.0,), tilt=(3,), roll=(4,), turn=(2,), open=(0,))),
        (0.70, dict(up=(-1.18,), tilt=(9,), roll=(15,), turn=(9,), size=(1,), open=(0.05,))), (0.78, dict(up=(-1.10,), tilt=(10,), roll=(12,), turn=(12,), size=(0.97,), open=(0.6,))),
        (0.90, dict(up=(-1.20,), tilt=(11,), roll=(17,), turn=(14,), size=(0.80,), open=(1.0,))), (1.10, dict(up=(-1.72,), tilt=(12,), roll=(20,), turn=(20,), size=(0.02,), open=(1.2,)))])

    def banish(t, g):
        v = {k: q[0] for k, q in fall(t).items()}
        hit = 0.8 if t < 0.36 else 0.3 + 0.7 * bell(t - 0.76, 0.14)
        q = {'root': hung(v['up'], v['tilt'], v['roll'], v['turn'], v['size']), 'drops': {'r': (20 * hit * sin(t * 34), 18 * hit * cos(t * 31), 0), 'l': (0, 0, 0.10 * v['open'] * (t < 0.9))}}
        for n in range(9):
            at = PLACE[f'eye_{n}'][0]
            away = Vector((at.x, at.y, 0))
            away = away.normalized() if away.length > 0.1 else Vector((0.2, -0.3, 0))
            o = v['open']
            r = rattle(n, 7 * hit, t * 58)
            hop = 0.34 * sin(clamp(o) * math.pi * 0.9) * (0.7 + 0.3 * sin(n * 2.2))
            q[f'eye_{n}'] = {'r': (r['r'][0] - away.y * 55 * o, r['r'][1] + away.x * 55 * o, 40 * o * sin(n)), 'l': tuple(away * 0.22 * o + Vector((0, 0, hop))), 's': (1 - 0.35 * clamp(o),) * 3}
        return q
    play(stage, 'banish', 1.1, banish)


if __name__ == '__main__':
    export('eyes', gazelier)
