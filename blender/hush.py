"""The Hush (file and node key: hush). The library's own hunter: blind, and it hears everything.

Tall and gaunt, 2.7 m to the top of its head, hunched on long stilt legs that bend back like a heron's. Its head is a
great dented gramophone horn of ten brass petals on a thin bent gooseneck, ribbed and black inside, torn at the lip,
with waxen ears sprouting where it is joined on - and, far down in the dark of the throat, one more, which you only meet
when it takes you. Its body is black binding leather stitched over a cage of open book covers, hung with a coat of torn,
ink-soaked pages; its arms are very long and thin and its long fingers end in brass pen nibs. A little red ink, still wet.

    blender --background --factory-startup --threads 3 --python blender/hush.py

Clips, with the Butler's names: prowl and charge walk (their strides are in OWN_STRIDE, monsterModels.js), listen (also
loops, when it stands where it heard you), grab (the fright: the camera stands 1.9 m before it, 2.5 m high) and banish
(2.4 s; it gets up again at the end, as the Butler does). Its own left is +x.
"""
import os
import random
import sys
import zlib
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guest_kit import *

pi = math.pi
begin(50)  # Door 050, the library
moves.FPS = 30  # the Butler's rate; the game blends between the pictures

LEATHER = white('leather', 0.36)
CLOTH = white('cloth', 0.84, both=True)        # parchment, thread and ribbon
METAL = white('metal', 0.30, 0.46)             # brass, and the red ink, which shines like lacquer (not too metallic: the game has nothing to mirror)
SATIN = white('satin', 0.54, 0.62)             # the inside of the bell: brass that has gone dull, its ribs still catching light
VOID = material('void', '#000000', 1.0, 1.0)   # a black metal gives back no light at all: the throat of the horn

INK, INK_LIGHT, INK_DEEP = srgb('#1c1620'), srgb('#574a62'), srgb('#08060a')
SCUFF = srgb('#3b2b21')
COVER, COVER_LIGHT, COVER_DEEP = srgb('#2e1c15'), srgb('#6e523a'), srgb('#120b08')
GILT = srgb('#b48f41')
BRASS, BRASS_DARK, BRASS_LIGHT, VERDIGRIS = srgb('#ab873b'), srgb('#3c2e18'), srgb('#f1d188'), srgb('#4f6652')
NIB, NIB_LIGHT = srgb('#c99e48'), srgb('#ffe8a4')
IVORY, IVORY_AGED, IVORY_EDGE = srgb('#a58f6c'), srgb('#6f573a'), srgb('#34251a')
PAGE_INK, SOAK = srgb('#221a28'), srgb('#130e16')
WAX, WAX_PALE, WAX_SHADE = srgb('#978567'), srgb('#bdab87'), srgb('#241719')
THREAD = srgb('#bda67f')
RED, RED_DEEP = srgb('#a20a13'), srgb('#3a0306')
PITCH = srgb('#010101')

# ================================================================ measures
PELVIS = Vector((0, 0.055, 1.420))
WAIST = Vector((0, 0.055, 1.500))
NECK = Vector((0, -0.040, 2.080))
THROAT = Vector((0, -0.240, 2.345))
SHOULDER, ELBOW, WRIST = Vector((0.270, -0.006, 2.035)), Vector((0.388, 0.080, 1.415)), Vector((0.402, -0.092, 0.705))
HIP, KNEE, HOCK, ANKLE = Vector((0.100, 0.055, 1.400)), Vector((0.142, -0.180, 1.118)), Vector((0.182, 0.272, 0.722)), Vector((0.152, 0.015, 0.068))
TARSUS = (HOCK - ANKLE).length
CLAWS = Vector((0, -0.288, -0.066))  # where the points of the claws touch the floor, seen from the ankle


def mirrored(v, s):
    return Vector((s * v.x, v.y, v.z))


def angdiff(a, b):
    return math.atan2(sin(a - b), cos(a - b))


# ================================================================ the trunk under everything
TORSO = [  # height, middle (back is +), half width, half depth in front, half depth behind
    (1.355, 0.060, 0.112, 0.076, 0.084), (1.400, 0.058, 0.138, 0.094, 0.104), (1.450, 0.056, 0.132, 0.090, 0.100),
    (1.510, 0.052, 0.084, 0.062, 0.074), (1.580, 0.046, 0.082, 0.064, 0.082), (1.660, 0.032, 0.110, 0.084, 0.106),
    (1.760, 0.014, 0.164, 0.110, 0.146), (1.860, 0.006, 0.208, 0.126, 0.182), (1.950, 0.006, 0.242, 0.134, 0.208),
    (2.020, 0.004, 0.262, 0.126, 0.212), (2.075, -0.006, 0.236, 0.106, 0.178), (2.115, -0.020, 0.164, 0.084, 0.124),
    (2.145, -0.032, 0.086, 0.060, 0.072), (2.165, -0.040, 0.040, 0.036, 0.038)]


def torso(a, z, out=0.0):
    """A point of its trunk: a = 0 in front, positive towards its left, pi at the back; `out` metres off the leather."""
    cy, rx, rf, rb = table(TORSO, z)
    s, c = sin(a), cos(a)
    ry = rf if c >= 0 else rb
    x = math.copysign(abs(s) ** 0.74, s) * rx
    y = -math.copysign(abs(c) ** 0.74, c) * ry
    n = Vector((x / (rx * rx), y / (ry * ry), 0)).normalized()
    return Vector((x, cy + y, z)) + n * out


def outside(a, z):
    return (torso(a, z, 0.02) - torso(a, z)).normalized()


def pressed(a, z):
    """Where the boards under the leather push through, and where it is stretched thin and hollow between them."""
    w = abs(angdiff(a, 0))  # 0 in front, pi behind
    d = 0.0
    for edge, low, high, h in ((1.02, 1.70, 2.05, 0.022), (2.20, 1.66, 2.08, 0.020)):
        d += h * bell(w - edge, 0.11) * ease(z, low - 0.06, low) * (1 - ease(z, high, high + 0.05))
    d += 0.012 * bell(z - 2.045, 0.024) * ease(w, 0.2, 0.5) * (1 - ease(w, 2.7, 3.0))
    d += 0.012 * bell(z - 1.700, 0.024) * ease(w, 0.3, 0.6) * (1 - ease(w, 2.6, 2.9))
    if 1.02 < w < 2.20 and 1.70 < z < 2.04:
        d -= 0.022 * sin(pi * (w - 1.02) / 1.18) * sin(pi * (z - 1.70) / 0.34)
    return d


def split(z):
    """Half width (radians) of the slit down its front, which is laced shut."""
    return 0.0 if z <= 1.60 or z >= 2.04 else 0.16 * sin(pi * (z - 1.60) / 0.44) ** 0.55


def hide(k, p):
    """Binding leather: k 0 in a fold, 0.5 flat, 1 rubbed pale on an edge."""
    k += 0.20 * noise.fractal(Vector(p) * 11, 1, 2, 3)
    c = mix(INK_DEEP, INK, k * 2) if k < 0.5 else mix(INK, INK_LIGHT, k * 2 - 1)
    return mix(c, SCUFF, 0.7 * clamp(noise.noise(Vector(p) * 4.3 + Vector((3, 1, 7))) * 2.2 - 0.45))


ANGLES = [0.0, 0.05, 0.12, 0.25, 0.48, 0.76, 1.02, 1.28, 1.60, 1.92, 2.20, 2.45, 2.72, 2.98, pi]
ANGLES += [TAU - a for a in reversed(ANGLES[1:-1])]


def leather(heights, shrink=()):
    rows, tints = [], []
    for z in heights:
        row, tint = [], []
        for a in ANGLES:
            w = abs(angdiff(a, 0))
            gap = split(z)
            d = pressed(a, z) - (0.008 if z in shrink else 0)
            open_ = gap and w < gap * 0.55
            if open_:
                d = -0.040
            elif gap and w < gap * 1.7:
                d += 0.008
            p = torso(a, z, d)
            row.append(p)
            tint.append(PITCH if open_ else hide(0.46 + 0.42 * clamp(pressed(a, z) / 0.018, -1, 1) + (0.22 if gap and w < gap * 1.7 else 0), p))
        rows.append(row)
        tints.append(tint)
    return skin('leather', LEATHER, rows, tints, True, (0, 0.03, None), (True, True))


# ================================================================ small things that are used everywhere
def stitch(p, q, r=0.0032, tone=THREAD):
    return dye(tube('stitch', CLOTH, [p, q], r, 3), tone, 0.25, 30)


def band(at, way, radius, thick, sides=12, round_=4, tone=BRASS):
    """A brass ring round something that runs along `way`."""
    way = Vector(way).normalized()
    x = way.orthogonal().normalized()
    y = way.cross(x)
    ring = [Vector(at) + (x * cos(a) + y * sin(a)) * radius for a in (k / sides * TAU for k in range(sides))]
    return paint(tube('band', METAL, ring, thick, round_, closed=True), lambda co, n: mix(tone, BRASS_LIGHT, 0.35 * bell(n.z - 0.7, 0.3)))


def disc(at, way, radius, deep, sides=8, tone=BRASS):
    """A flat brass boss: a hinge, a rivet, a book screw."""
    o = lathe('disc', METAL, [(radius * 1.0, -deep), (radius * 0.96, deep * 0.3), (radius * 0.55, deep), (0.0001, deep * 1.15)], sides)
    aim(o, Vector(at), way)
    return dye(o, tone, 0.3, 40)


def drip(at, long, r):
    """A thread of red ink with a drop on it."""
    at = Vector(at)
    end = at - Vector((0, 0, long))
    thread = tube('drip', METAL, [at, at.lerp(end, 0.5), end + Vector((0, 0, r * 1.5))], lambda t: r * (0.45 - 0.22 * sin(pi * t)), 4)
    drop = lathe('drop', METAL, [(0.0001, -1.6 * r), (0.78 * r, -1.25 * r), (r, -0.55 * r), (0.78 * r, 0.25 * r), (0.34 * r, 1.0 * r), (0.0001, 1.9 * r)], 6, tuple(end))
    return [dye(thread, RED_DEEP), paint(drop, lambda co, n: mix(RED_DEEP, RED, 0.6 + 0.4 * n.z))]


def nib(at, way, palm, length=0.140, width=0.0185, inked=True, plain=False):
    """A brass pen nib, rolled and split to its point, with a breather hole, red with ink at the tip. `plain`: a toe's."""
    way = Vector(way).normalized()
    side = way.cross(Vector(palm)).normalized()
    up = side.cross(way)
    if up.dot(Vector(palm)) > 0:
        up = -up  # the back of the nib looks away from the palm
    rows, tints = [], []
    along = ((0.0, 0.62), (0.20, 1.10), (0.55, 0.78), (0.86, 0.25), (1.0, 0.02)) if plain else ((0.0, 0.52), (0.09, 0.62), (0.19, 1.08), (0.37, 1.12), (0.58, 0.80), (0.80, 0.34), (1.0, 0.02))
    across = ((-1.0, 0.0), (0.0, 0.62), (1.0, 0.0), (0.0, 0.14)) if plain else ((-1.0, 0.0), (-0.55, 0.50), (0.0, 0.62), (0.55, 0.50), (1.0, 0.0), (0.0, 0.14))  # edge, back, slit, back, edge, belly
    for t, w in along:
        row, tint = [], []
        for k, high in across:
            row.append(Vector(at) + way * (length * t) + side * (k * width * w) + up * (high * width * w))
            c = mix(NIB, NIB_LIGHT, 0.55 * bell(t - 0.24, 0.2) * (1 - abs(k)) + 0.35 * bell(abs(k) - 1, 0.2))
            if t < 0.10 and not plain:
                c = BRASS_DARK  # the ferrule it is pushed into
            if high > 0.55 and t >= 0.30:
                c = PITCH if t < 0.45 else BRASS_DARK  # the hole, and the slit running out from it
            if inked and t >= 0.56:
                c = mix(c, RED, 0.5 if t < 0.78 else 0.92)
            tint.append(c)
        rows.append(row)
        tints.append(tint)
    nib_ = skin('nib', METAL, rows, tints, True, None, (True, False))
    return outward(nib_)


def spiral(a, t, p, turns):
    """Leather wound round a limb."""
    turn = (t * turns + a / TAU) % 1.0
    return hide(0.50 + 0.26 * bell(turn - 0.55, 0.22) - 0.42 * (bell(turn - 0.02, 0.07) + bell(turn - 0.98, 0.07)), p)


def wrapped(points, radius, sides=7, turns=3, n=8, flat=0.9):
    path = even(points, n)
    steps = []
    for i, p in enumerate(path):
        t = i / (n - 1)
        way = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        r = radius(t)
        steps.append((p, way, r, r * flat, (lambda a, q, t=t: spiral(a, t, q, turns))))
    return rings('limb', LEATHER, steps, sides)


# ================================================================ torn leaves
def leaf(mid, across, down, away, width, length, seed, flare=0.035, curl=0.022, write=False, soak=0.0, blot=None, ragged=0.16, askew=0.0):
    """A torn page hanging by its top edge: `mid` the middle of that edge, `across` along it, `down` which way it hangs,
    `away` which way it bellies. `write`: lines of ink across it."""
    rng = random.Random(seed)
    away = Vector(away).normalized()
    down = Vector(down).normalized()
    across = Vector(across)
    across = (across - down * across.dot(down)).normalized()
    swing = Matrix.Rotation(askew, 3, away)
    down, across, mid = swing @ down, swing @ across, Vector(mid)
    cols = (0, 0.07, 0.34, 0.66, 0.93, 1.0) if write else (0, 0.09, 0.50, 0.91, 1.0)
    levels = (0, 0.09, 0.17, 0.205, 0.24, 0.35, 0.385, 0.42, 0.53, 0.565, 0.60, 0.72, 0.90, 1.0) if write else (0, 0.10, 0.50, 0.90, 1.0)
    inked = (3, 6, 9)
    bottom = [length * (1 - rng.uniform(0, ragged)) for _ in cols]
    bottom[rng.randrange(1, len(cols) - 1)] *= rng.uniform(0.70, 0.86)  # a tear that runs up into it
    tone, warm = rng.uniform(-0.20, 0.22), rng.uniform(0, 1)
    spot = mid + across * ((blot[0] - 0.5) * width) + down * (length * blot[1]) if blot else None
    rows, tints = [], []
    for i, v in enumerate(levels):
        row, tint = [], []
        for j, u in enumerate(cols):
            d = bottom[j] if v == 1 else min(v * length, bottom[j] - (1 - v) * 0.05)
            side = (u - 0.5) * width + (rng.uniform(-0.014, 0.014) * min(1.0, 3 * v) if j in (0, len(cols) - 1) else 0.0)
            p = mid + across * side + down * d + away * (flare * v * v + curl * sin(pi * u) * min(1.0, 2.5 * v) + 0.012 * sin(7 * v + seed + 2 * u) * v)
            c = mix(IVORY, mix(IVORY_AGED, SCUFF, 0.25 * warm), clamp(0.34 + tone + 1.2 * noise.fractal(p * 8 + Vector((seed, 0, 0)), 1, 2, 3)))
            if j in (0, len(cols) - 1):
                c = mix(c, IVORY_EDGE, 0.66)
            if i == len(levels) - 1:
                c = mix(c, IVORY_EDGE, 0.80)
            elif i == 0:
                c = mix(c, IVORY_EDGE, 0.55)
            if write and i in inked and 0 < j < len(cols) - 1 and noise.noise(Vector((j * 2.3, i * 1.7, seed * 0.61))) > 0.02:
                c = mix(c, PAGE_INK, 0.70)
            if soak:
                c = mix(c, SOAK, ease(v + 0.18 * noise.noise(p * 11), 1 - soak - 0.20, 1 - soak + 0.20))
            if spot:
                c = mix(c, RED_DEEP, bell((p - spot).length, blot[2]) * 0.95)
            row.append(p)
            tint.append(c)
        rows.append(row)
        tints.append(tint)
    return skin('page', CLOTH, rows, tints, False, (0, 0.05, None))


def hung(a, z, out, width, length, seed, **more):
    """A leaf stitched to the trunk by its top edge, at the angle `a` and the height `z`."""
    away = outside(a, z)
    away.z = 0
    away.normalize()
    across = torso(a + 0.22, z) - torso(a - 0.22, z)
    rng = random.Random(seed * 7)
    more.setdefault('askew', rng.uniform(-0.20, 0.20))
    return leaf(torso(a, z, out), across, (away.x * 0.07, away.y * 0.07, -1), away, width, length, seed, **more)


def ribbon(points, width, seed):
    """A red bookmark."""
    path = even(points, 9)
    rows, tints = [], []
    for i, p in enumerate(path):
        t = i / 8
        turn = Vector((cos(0.9 * sin(3 * t + seed)), sin(0.9 * sin(3 * t + seed)), 0))
        row = [p - turn * (width / 2), p + Vector((0, -0.004, 0)), p + turn * (width / 2)]
        if i == 8:
            row[1] = row[1] + Vector((0, 0, width * 1.2))  # cut like a swallow's tail
        rows.append(row)
        tints.append([mix(RED, RED_DEEP, 0.55 - 0.4 * t), RED, mix(RED, RED_DEEP, 0.55 - 0.4 * t)])
    return skin('ribbon', CLOTH, rows, tints, False, None)


# ================================================================ boards of books
LINES = (0, 0.08, 0.13, 0.18, 0.82, 0.87, 0.92, 1)


def cover(surf, thick, caps=(), seed=1, leaves=True, foxed=0.0, gilt=True, cloth=False):
    """One board of an open book. surf(u, v) -> (point it lies on, way out). Under its edge show the pale pages."""
    LINES_ = LINES if gilt else (0, 0.12, 0.88, 1)
    EDGE_ = len(LINES_) - 1
    rows, tints = [], []
    for j, v in enumerate(LINES_):
        row, tint = [], []
        for i, u in enumerate(LINES_):
            p, n = surf(u, v)
            row.append(p + n * (thick + 0.006 * sin(pi * u) * sin(pi * v)))
            line = gilt and ((i in (2, EDGE_ - 2) and 2 <= j <= EDGE_ - 2) or (j in (2, EDGE_ - 2) and 2 <= i <= EDGE_ - 2))
            c = mix(COVER, COVER_DEEP, clamp(0.45 + 1.5 * noise.fractal(p * 15 + Vector((seed, 0, 0)), 1, 2, 3)))
            if i in (0, EDGE_) or j in (0, EDGE_):
                c = mix(COVER, COVER_LIGHT, 0.65 + 0.4 * noise.noise(p * 30))
            elif line:
                c = mix(GILT, c, clamp(noise.noise(p * 22) * 1.4))  # the gilding is half worn away
            tint.append(c)
        rows.append(row)
        tints.append(tint)
    loop = [(u, 0) for u in LINES_] + [(1, v) for v in LINES_[1:]] + [(u, 1) for u in LINES_[-2::-1]] + [(0, v) for v in LINES_[-2:0:-1]]
    middle = sum((p for row in rows for p in row), Vector()) / len(LINES_) ** 2
    out_ = surf(0.5, 0.5)[1]
    out = [skin('cover', CLOTH if cloth else LEATHER, rows, tints, False, tuple(middle - out_))]
    if leaves:
        top, mid, low, c_top, c_mid, c_low = [], [], [], [], [], []
        for k, (u, v) in enumerate(loop):
            p, n = surf(u, v)
            inward = middle - p
            inward -= n * inward.dot(n)
            inward.normalize()
            top.append(p + n * thick)
            mid.append(p + n * (thick * 0.62) + inward * 0.001)
            low.append(p - n * 0.004 + inward * 0.008)
            stripe = mix(IVORY, IVORY_EDGE, foxed + 0.15 + 0.6 * abs(noise.noise(Vector((k * 1.9, seed, 0)))))
            c_top.append(mix(COVER, COVER_LIGHT, 0.6))
            c_mid.append(stripe)
            c_low.append(mix(stripe, IVORY_EDGE, 0.6))
        out.append(skin('boards', LEATHER, [top, mid], [c_top, c_top], True, tuple(middle)))
        out.append(skin('pageblock', CLOTH, [[p - (p - middle).normalized() * 0.003 for p in mid], low], [c_mid, c_low], True, tuple(middle)))
    for cu, cv in caps:
        du, dv = (-0.26 if cu else 0.26), (-0.22 if cv else 0.22)
        corner = [surf(cu, cv), surf(cu + du, cv), surf(cu, cv + dv)]
        tri = [p + n * (thick + 0.0060) for p, n in corner]
        base = [p + n * (thick - 0.006) for p, n in corner]
        tri[0] += (tri[0] - middle).normalized() * 0.005
        base[0] += (base[0] - middle).normalized() * 0.007
        bm = bmesh.new()
        v_ = [bm.verts.new(p) for p in tri + base]
        for f in ((0, 1, 2), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
            bm.faces.new([v_[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        cap = add('cap', bm, METAL, False)
        out.append(paint(cap, lambda co, n, c_=tri[0]: mix(mix(BRASS, BRASS_DARK, clamp(noise.noise(co * 60) + 0.2)), BRASS_LIGHT, bell((co - c_).length, 0.014))))
    return out


def on_trunk(a0, a1, z0, z1, out0, out1, tilt=0.0):
    """A board that hugs the trunk, from angle a0 (u = 0) to a1, lifted from out0 to out1."""
    def surf(u, v):
        a, z = lerp(a0, a1, u), lerp(z0, z1, v) + tilt * u
        return torso(a, z, lerp(out0, out1, u) + max(0.0, pressed(a, z))), outside(a, z)
    return surf


def in_the_air(p00, p10, p01, p11, up):
    """A board that stands off from it: corners at (u, v), bent a little."""
    def surf(u, v):
        p = p00.lerp(p10, u).lerp(p01.lerp(p11, u), v)
        n = (p10.lerp(p11, v) - p00.lerp(p01, v)).cross(p01.lerp(p11, u) - p00.lerp(p10, u)).normalized()
        if n.dot(up) < 0:
            n = -n
        return p + n * (0.012 * sin(pi * v)), n
    return surf


# ================================================================ the trunk: leather, boards, lacing
def make_trunk():
    hips = [leather((1.355, 1.400, 1.450, 1.505, 1.540))]
    body = [leather((1.485, 1.515, 1.575, 1.645, 1.710, 1.780, 1.850, 1.920, 1.980, 2.035, 2.080, 2.118, 2.145, 2.165), (1.485, 1.515))]
    # an open book across its back, its spine for a backbone
    for s in (-1, 1):
        body += cover(on_trunk(pi - s * 0.12, pi - s * 1.10, 1.680, 2.060, 0.014, 0.052, 0.020), 0.022, ((1, 0), (1, 1)), 3 + s, gilt=False)
    for z in (1.750, 1.870, 1.990):  # the raised bands of the spine
        ring = [torso(pi + d, z, 0.034 - 0.45 * d * d) for d in (-0.20, -0.08, 0.08, 0.20)]
        body.append(paint(tube('raised', LEATHER, ring, lambda t: 0.015 - 0.005 * abs(t - 0.5), 5), lambda co, n: mix(COVER, GILT, 0.8 * bell(n.z - 0.6, 0.35))))
    body.append(paint(tube('backbone', LEATHER, [torso(pi, z, 0.016) for z in (1.68, 1.82, 1.96, 2.07)], 0.024, 6), lambda co, n: mix(COVER_DEEP, COVER, 0.6)))
    # two great boards over its breast, hinged at its sides, the front edges standing off like doors left ajar
    for s in (-1, 1):
        surf = on_trunk(s * 0.20, s * 1.38, 1.690 if s > 0 else 1.670, 2.030 if s > 0 else 2.015, 0.064, 0.010, -0.015)
        body += cover(surf, 0.020, ((0, 0), (0, 1), (1, 1)) if s > 0 else ((0, 0), (0, 1)), 8 + s)
    # a title slip, pasted on one of them and half torn off
    surf = on_trunk(-0.20, -1.38, 1.670, 2.015, 0.064, 0.010, -0.015)
    slip = [[surf(u, v)[0] + surf(u, v)[1] * 0.0265 for u in (0.28, 0.50, 0.74)] for v in (0.70, 0.76, 0.80, 0.86)]
    body.append(skin('slip', CLOTH, slip, [[mix(IVORY, IVORY_EDGE, 0.2 + 0.4 * (j == 2)) if i not in (1, 2) else (PAGE_INK if j < 2 and i == 1 else IVORY_AGED) for j in range(3)] for i in range(4)], False, (0, 0.05, None)))
    surf = on_trunk(0.20, 1.38, 1.690, 2.030, 0.064, 0.010, -0.015)  # and a stamped lozenge on the other
    at, way = surf(0.50, 0.50)
    up_, across_ = (surf(0.50, 0.70)[0] - at).normalized(), (surf(0.70, 0.50)[0] - at).normalized()
    lozenge = [at + way * 0.031] + [at + way * 0.024 + d for d in (up_ * 0.052, across_ * 0.032, up_ * -0.052, across_ * -0.032)]
    bm = bmesh.new()
    v_ = [bm.verts.new(q) for q in lozenge]
    for k in range(4):
        bm.faces.new((v_[0], v_[1 + k], v_[1 + (k + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    body.append(paint(add('lozenge', bm, METAL, False), lambda co, n: mix(BRASS, BRASS_DARK, clamp(noise.noise(co * 45) * 1.5 + 0.2))))
    # a great book thrown open over each shoulder, cocked up like a vulture's shoulders
    for s in (-1, 1):
        S0, S1 = mirrored(Vector((0.206, -0.112, 2.140)), s), mirrored(Vector((0.220, 0.116, 2.175)), s)
        E0, E1 = mirrored(Vector((0.448, -0.150, 2.130)), s), mirrored(Vector((0.428, 0.172, 2.245)), s)
        I0, I1 = mirrored(Vector((0.090, -0.070, 2.150)), s), mirrored(Vector((0.100, 0.100, 2.205)), s)
        up = Vector((s * 0.3, 0, 1))
        body += cover(in_the_air(S0, S1, E0, E1, up), 0.022, ((0, 1), (1, 1)), 12 + s, foxed=0.6, cloth=True)
        body += cover(in_the_air(S0, S1, I0, I1, Vector((0, 0, 1))), 0.016, (), 15 + s, False, gilt=False, cloth=True)
        body.append(paint(tube('hinge', LEATHER, [S0 + Vector((0, -0.008, 0.012)), S0.lerp(S1, 0.5) + Vector((0, 0, 0.020)), S1 + Vector((0, 0.008, 0.012))], 0.020, 6), lambda co, n: mix(COVER, GILT, 0.6 * bell(n.z - 0.7, 0.3))))
        for k in range(3):  # loose leaves slipping out from under the outer board
            top = (S0.lerp(E0, 0.80), S1.lerp(E1, 0.74), S0.lerp(E0, 0.45).lerp(S1.lerp(E1, 0.45), 0.55))[k] + Vector((0, 0, -0.016 - 0.006 * k))
            body.append(leaf(top, (0, 1, 0), (s * (0.45 + 0.22 * k), -0.06 + 0.1 * k, -0.80), (s * 0.7, 0, 0.7), 0.14 - 0.012 * k, 0.20 + 0.05 * k, 130 + s + 4 * k, flare=0.012, curl=0.012, ragged=0.34, soak=0.30))
    body.append(ribbon([Vector((0.300, -0.120, 2.120)), Vector((0.346, -0.176, 2.00)), Vector((0.318, -0.186, 1.84)), Vector((0.334, -0.170, 1.66))], 0.022, 4))
    # torn leaves bristling up its hunched back, like the ruff of a carrion bird
    for k, (a, z, long, seed) in enumerate(((pi - 0.55, 2.06, 0.22, 91), (pi + 0.50, 2.07, 0.27, 92), (pi - 0.08, 2.09, 0.31, 93), (pi + 0.20, 2.03, 0.22, 94), (pi - 0.95, 2.05, 0.19, 95), (pi + 0.98, 2.05, 0.17, 96))):
        away = outside(a, z)
        away.z = 0
        away.normalize()
        body.append(leaf(torso(a, z, 0.030), torso(a + 0.3, z) - torso(a - 0.3, z), (away.x * 0.42 + 0.02 * k, away.y * 0.30 + 0.16, 1.0), away + Vector((0, 0, -0.2)), 0.096, long, seed, flare=0.050, curl=0.018, ragged=0.55, soak=0.42))

    # the lacing: the slit down its front is pulled together with crossed thread
    zs = [1.645 + 0.0625 * k for k in range(7)]
    for z0, z1 in zip(zs, zs[1:]):
        for s in (-1, 1):
            body.append(stitch(torso(s * (split(z0) * 1.25 + 0.08), z0, 0.016), torso(-s * (split(z1) * 1.25 + 0.08), z1, 0.016), 0.0046))
    # ladder stitches down its sides, and a patch let into the small of its back
    for s in (-1, 1):
        for k in range(6):
            z = 1.545 + 0.052 * k
            a0, a1 = 1.45, 1.75
            body.append(stitch(torso(s * a0, z, 0.005 + pressed(a0, z)), torso(s * a1, z + 0.016, 0.005 + pressed(a1, z + 0.016)), 0.0040))
    patch_ = [[torso(a, z, 0.008 + pressed(a, z)) for a in (2.36, 2.62, 2.90)] for z in (1.545, 1.610, 1.675)]
    body.append(skin('patch', LEATHER, patch_, [[mix(SCUFF, INK, 0.25 + 0.5 * noise.noise(p * 20)) for p in row] for row in patch_], False, (0, 0.03, None)))
    for a, z, da, dz in [(a, z, 0, 0.026) for z in (1.545, 1.675) for a in (2.45, 2.63, 2.81)] + [(a, 1.61, 0.10, 0) for a in (2.36, 2.90)]:
        body.append(stitch(torso(a - da / 2, z - dz / 2, 0.015 + pressed(a, z)), torso(a + da / 2, z + dz / 2, 0.015 + pressed(a, z))))
    # binding twine round the waist
    ring = [torso(a, 1.516 + 0.014 * sin(a * 2), 0.008) for a in (k / 18 * TAU for k in range(18))]
    hips.append(dye(tube('twine', CLOTH, ring, 0.0085, 4, closed=True), THREAD, 0.5, 25))
    hips.append(dye(tube('knot', CLOTH, [torso(0.5, 1.520, 0.014), torso(0.62, 1.45, 0.026), torso(0.60, 1.37, 0.022)], 0.0058, 4), THREAD, 0.4))
    # a wax seal over the top of the lacing: somebody shut it
    at, way = torso(0, 2.032, 0.028), outside(0, 2.03)
    seal = lathe('seal', LEATHER, [(0.044, -0.008), (0.042, 0.005), (0.032, 0.011), (0.023, 0.006), (0.015, 0.012), (0.0001, 0.013)], 9)
    for v in seal.data.vertices:
        if math.hypot(v.co.x, v.co.y) > 0.038:  # wax that was pressed, not turned
            k = 1 + 0.24 * noise.noise(Vector((v.co.x * 70, v.co.y * 70, 0)))
            v.co.x, v.co.y = v.co.x * k, v.co.y * k
    aim(seal, at, way)
    body.append(paint(seal, lambda co, n: mix(RED_DEEP, RED, 0.45 + 0.55 * max(0, n.z))))
    body += drip(at + Vector((0.008, -0.012, -0.034)), 0.052, 0.0095)
    # a ragged collar of leaves round the foot of the neck
    for k, (a, long, seed) in enumerate(((0.55, 0.17, 71), (-0.62, 0.21, 72), (1.35, 0.22, 73), (-1.38, 0.17, 74), (2.20, 0.19, 75), (-2.10, 0.17, 76))):
        away = outside(a, 2.10)
        body.append(leaf(torso(a, 2.140, 0.006), torso(a + 0.3, 2.14) - torso(a - 0.3, 2.14), away * 0.85 + Vector((0, 0, -0.55)), Vector((0, 0, 1)) + away * 0.4, 0.12, long, seed, flare=-0.02, curl=0.018, ragged=0.42, soak=0.2))
    return hips, body


def make_coat():
    """The pages, by the node that will swing them: tier over tier, like slates on a roof. Ink-soaked and ragged below."""
    return {
        'coatBack': [hung(2.42, 2.040, 0.058, 0.180, 0.40, 11, write=True, soak=0.2), hung(3.86, 2.030, 0.058, 0.170, 0.37, 13, soak=0.34),
                     hung(2.25, 1.815, 0.090, 0.170, 0.48, 14, soak=0.42, flare=0.05, ragged=0.24), hung(2.66, 1.780, 0.102, 0.150, 0.55, 15, blot=(0.4, 0.5, 0.055), soak=0.34, flare=0.07, askew=0.14, ragged=0.24),
                     hung(3.64, 1.765, 0.098, 0.160, 0.47, 16, soak=0.30, flare=0.07, askew=-0.18, ragged=0.24), hung(4.02, 1.800, 0.084, 0.160, 0.52, 17, write=True, soak=0.3, flare=0.05, ragged=0.22)],
        'coatLeft': [hung(1.90, 1.985, 0.058, 0.170, 0.37, 21, write=True, soak=0.18), hung(2.16, 1.775, 0.086, 0.190, 0.46, 22, soak=0.40), hung(1.52, 1.755, 0.062, 0.140, 0.36, 23, blot=(0.6, 0.45, 0.045), soak=0.3),
                     hung(1.90, 1.575, 0.100, 0.170, 0.46, 24, write=True, soak=0.34, flare=0.07, ragged=0.24), hung(1.36, 1.510, 0.074, 0.140, 0.34, 25, soak=0.34, flare=0.05)],
        'coatRight': [hung(-1.92, 1.965, 0.058, 0.160, 0.40, 31, write=True, blot=(0.5, 0.62, 0.055)), hung(-2.20, 1.755, 0.086, 0.180, 0.46, 32, soak=0.36), hung(-1.54, 1.720, 0.062, 0.140, 0.42, 33, soak=0.42),
                      hung(-1.95, 1.545, 0.100, 0.165, 0.40, 34, write=True, flare=0.07, soak=0.3), hung(-1.40, 1.495, 0.074, 0.150, 0.30, 35, flare=0.05, soak=0.34)],
        'skirtBack': [hung(2.36, 1.530, 0.094, 0.180, 0.56, 41, flare=0.08, soak=0.42, ragged=0.30), hung(2.92, 1.545, 0.120, 0.190, 0.66, 42, soak=0.46, flare=0.09, ragged=0.30), hung(3.42, 1.535, 0.112, 0.185, 0.58, 43, soak=0.40, flare=0.09, ragged=0.30),
                      hung(3.96, 1.520, 0.090, 0.170, 0.60, 44, flare=0.07, soak=0.36, ragged=0.28), hung(2.70, 1.270, 0.156, 0.160, 0.52, 45, soak=0.55, flare=0.09, ragged=0.34), hung(3.50, 1.245, 0.156, 0.150, 0.56, 46, soak=0.50, flare=0.09, blot=(0.3, 0.6, 0.05), ragged=0.34)],
        'skirtLeft': [hung(0.78, 1.462, 0.060, 0.135, 0.36, 51, write=True, flare=0.05, soak=0.3), hung(1.18, 1.360, 0.090, 0.130, 0.38, 52, flare=0.08, soak=0.46, ragged=0.30)],
        'skirtRight': [hung(-0.88, 1.450, 0.060, 0.140, 0.42, 61, flare=0.05, blot=(0.5, 0.8, 0.045), soak=0.3), hung(-1.26, 1.340, 0.090, 0.125, 0.32, 62, write=True, flare=0.08, soak=0.4)],
    }


def make_ribbons():
    return [ribbon([Vector((0.014, -0.114, 1.700)), Vector((0.022, -0.158, 1.55)), Vector((0.040, -0.140, 1.34)), Vector((0.030, -0.152, 1.08))], 0.024, 1),
            ribbon([Vector((-0.022, -0.112, 1.735)), Vector((-0.052, -0.160, 1.62)), Vector((-0.062, -0.138, 1.40))], 0.019, 2),
            ribbon([Vector((0.002, -0.114, 1.665)), Vector((-0.010, -0.148, 1.56)), Vector((-0.006, -0.140, 1.47))], 0.015, 3)]


# ================================================================ the neck: a long bent gooseneck, ridged like a lamp's
NECK_PATH = curve([NECK + Vector((0, 0.018, -0.030)), Vector((0, -0.058, 2.192)), Vector((0, -0.102, 2.290)), Vector((0, -0.168, 2.338)), THROAT + Vector((0, 0.012, -0.004))], 6)


def make_neck():
    steps = []
    n = len(NECK_PATH)
    for i, p in enumerate(NECK_PATH):
        t = i / (n - 1)
        way = NECK_PATH[min(i + 1, n - 1)] - NECK_PATH[max(i - 1, 0)]
        ridge = 1.0 if i % 2 else 0.0
        r = 0.027 + 0.012 * ridge + 0.010 * bell(t, 0.1)
        steps.append((p, way, r, r, (lambda a, q, k=ridge: hide(0.30 + 0.50 * k, q))))
    out = [rings('gooseneck', LEATHER, steps, 8)]
    for i, r in ((2, 0.050), (n - 4, 0.045)):
        out.append(band(NECK_PATH[i], NECK_PATH[i + 1] - NECK_PATH[i - 1], r, 0.0095, 10, 3))
    out.append(stitch(NECK_PATH[3] + Vector((0.038, 0, 0)), NECK_PATH[n // 2] + Vector((-0.010, -0.040, 0.010)), 0.0050))
    out.append(stitch(NECK_PATH[n // 2] + Vector((-0.010, -0.040, 0.010)), NECK_PATH[n - 5] + Vector((-0.038, -0.006, 0.010)), 0.0050))
    return out


# ================================================================ the head: a gramophone horn of ten brass petals
AXIS = curve([THROAT + Vector((0, 0.008, -0.006)), Vector((0, -0.326, 2.366)), Vector((0, -0.442, 2.381)), Vector((0, -0.572, 2.378)), Vector((0, -0.704, 2.361)), Vector((0, -0.830, 2.332))], 12)
WALK = [0.0]
for a_, b_ in zip(AXIS, AXIS[1:]):
    WALK.append(WALK[-1] + (b_ - a_).length)
FLARE = [(0, 0.038), (0.12, 0.043), (0.28, 0.058), (0.46, 0.084), (0.62, 0.120), (0.74, 0.160), (0.84, 0.208), (0.92, 0.266), (0.97, 0.316), (1.0, 0.354)]
PETALS, A0 = 10, math.radians(72)  # a petal's middle points straight up, another straight down
SPLIT_A = math.radians(-50)  # the rim is torn here
FOLD_A = math.radians(135)  # and one petal is bent back
DENTS = [(0.80, 2.05, 0.040, 0.080, 0.34), (0.66, -0.30, 0.024, 0.065, 0.42), (0.90, 0.55, 0.032, 0.055, 0.24), (0.52, 3.6, 0.016, 0.08, 0.5)]  # where, round, deep, long, wide
COLUMNS = (0.0, 0.14, 0.50, 0.86, 1.0)  # across one petal, from seam to seam


def horn_at(u):
    d = u * WALK[-1]
    i = next((i for i in range(len(WALK) - 1) if WALK[i + 1] >= d), len(WALK) - 2)
    t = (d - WALK[i]) / (WALK[i + 1] - WALK[i])
    way = (AXIS[min(i + 2, len(AXIS) - 1)] - AXIS[max(i - 1, 0)]).normalized()
    return AXIS[i].lerp(AXIS[i + 1], t), way


def horn_frame(u):
    c, way = horn_at(u)
    side = (Vector((1, 0, 0)) - way * way.x).normalized()
    return c, way, side, way.cross(side)


def petal(a):
    return ((a - A0) / (TAU / PETALS)) % 1.0


def lobe(a):
    """0 in a seam, 1 along the middle of a petal."""
    return max(0.0, sin(pi * petal(a))) ** 0.55


def horn_radius(u, a):
    r = table(FLARE, u)[0]
    r *= 1 + (0.02 + 0.075 * ease(u, 0.45, 1.0)) * (lobe(a) - 0.62)  # the petals swell between their seams
    for u0, a0, deep, du, da in DENTS:
        r -= deep * bell(u - u0, du) * bell(angdiff(a, a0), da)
    r += 0.009 * ease(u, 0.84, 1.0) * (sin(2 * a + 0.7) + 0.6 * sin(3 * a + 2.0))  # bent out of true
    return r + 0.030 * ease(u, 0.86, 1.0) ** 2 * bell(angdiff(a, FOLD_A), 0.30)


def horn_along(u, a):
    """How far the brass runs forward (+) or back: the scalloped tips of the petals, and the one bent back."""
    d = 0.040 * (lobe(a) - 0.55) * ease(u, 0.74, 1.0) ** 2
    return d - 0.095 * ease(u, 0.84, 1.0) ** 2 * bell(angdiff(a, FOLD_A), 0.30)


def torn(a):
    """How far out the brass reaches at this angle (1: the whole rim)."""
    w = abs(angdiff(a, SPLIT_A)) / math.radians(16)
    return 1.0 if w >= 1 else 1.0 - 0.25 * (1 - w) ** 0.7 - 0.02 * noise.noise(Vector((a * 37, 0, 0)))


def horn_point(u, a, off=0.0):
    if u > 0.60:
        u = 0.60 + (u - 0.60) / 0.40 * (torn(a) - 0.60)
    c, way, side, up = horn_frame(u)
    r = horn_radius(u, a) + off
    return c + side * (cos(a) * r) + up * (sin(a) * r) + way * horn_along(u, a)


def petal_angles(k):
    cols = list(COLUMNS)
    split_t = petal(SPLIT_A)
    if abs(angdiff(A0 + (k + 0.5) * TAU / PETALS, SPLIT_A)) <= pi / PETALS + 1e-6:
        cols = sorted(cols + [split_t])
    return [A0 + (k + t) * TAU / PETALS for t in cols]


def seam_near(a):
    t = petal(a)
    return min(t, 1 - t)


def brass(u, a, p):
    c = mix(BRASS, BRASS_DARK, clamp(0.22 + 1.2 * noise.fractal(p * 8, 1, 2, 3)))
    c = mix(c, BRASS_DARK, 0.55 * clamp(noise.noise(p * 3.1 + Vector((1, 4, 2))) * 2.2 - 0.2))  # great blooms of tarnish
    c = mix(c, VERDIGRIS, clamp(noise.noise(p * 7 + Vector((5, 2, 9))) * 2.4 - 0.55) * (1 - ease(u, 0.35, 0.95)) * 0.80)
    c = mix(c, BRASS_LIGHT, 0.30 * bell(seam_near(a) - 0.5, 0.22) * ease(u, 0.45, 0.9))  # the swell of each petal catches the light
    for u0, a0, deep, du, da in DENTS:
        c = mix(c, BRASS_DARK, 0.85 * bell(u - u0, du * 0.8) * bell(angdiff(a, a0), da * 0.8) * min(1, deep * 30))
    c = mix(c, BRASS_LIGHT, 0.45 * bell(u - 0.975, 0.03))
    if seam_near(a) < 0.03:  # the seams between its petals
        c = dim(c, 0.28)
    return mix(c, PITCH, 0.6 * bell(angdiff(a, SPLIT_A), 0.10) * ease(u, 0.55, 0.75))  # and the tear running back from the rim


def lining(u, a, p):
    """The inside: black, warming to tarnished brass only near the lip; the seams stand up as thin ribs that catch the light."""
    k = ease(u, 0.68, 1.0)
    c = mix(PITCH, BRASS_DARK, 0.75 * k ** 2.2)
    c = mix(c, BRASS, ease(u, 0.945, 1.0) * (0.55 + 0.45 * clamp(noise.noise(p * 14))))
    if seam_near(a) < 0.03:
        c = mix(c, BRASS_LIGHT, 0.34 * ease(u, 0.66, 1.0))
    return mix(c, RED_DEEP, 0.9 * bell(angdiff(a, -pi / 2), 0.20) * ease(u, 0.70, 0.95))  # the ink has run down inside


def shell(us, angles, off, tone, mat, inward=False, name='trumpet', smooth=True, wrap=False, caps=(False, False)):
    rows, tints = [], []
    for u in (reversed(us) if inward else us):
        row = [horn_point(u, a, off) for a in angles]
        rows.append(row)
        tints.append([tone(u, a, p) for a, p in zip(angles, row)])
    return skin(name, mat, rows, tints, wrap, None, caps, smooth)


def horn_normal(u, a):
    """Straight out of the brass (the bell flares so fast that this is far from straight out of the axis)."""
    round_ = horn_point(u, a + 0.01) - horn_point(u, a - 0.01)
    along = horn_point(min(1.0, u + 0.01), a) - horn_point(u - 0.01, a)
    return round_.cross(along).normalized()


LINING = -0.013  # how far the inside stands within the brass
BELL = 0.64  # where the black of the throat gives way to the ribbed bell


def make_horn():
    """Gives (every part of the trumpet, the black of its throat among them; that black alone, which stays unshaded)."""
    every = sorted({round((a - A0) % TAU, 5) for k in range(PETALS) for a in petal_angles(k)})
    every = [A0 + a for a in every if a < TAU - 1e-4]
    out = []
    for k in range(PETALS):
        angles = petal_angles(k)
        out.append(shell((0.0, 0.08, 0.18, 0.30, 0.42, 0.54, BELL, 0.74, 0.82, 0.88, 0.93, 0.965, 1.0), angles, 0.0, brass, METAL))
        out.append(shell((BELL, 0.74, 0.82, 0.88, 0.93, 0.965, 1.0), angles, LINING, lining, SATIN, True, 'lining'))
    void = shell((0.40, 0.52, BELL + 0.001), every, LINING, lambda u, a, p: PITCH, VOID, True, 'throat', True, True, (False, True))
    out.append(void)
    rim = [horn_point(1.0, a) for a in every]
    out.append(paint(tube('rim', METAL, rim, 0.0180, 4, closed=True), lambda co, n: mix(mix(BRASS, BRASS_DARK, clamp(1.6 * noise.fractal(co * 9, 1, 2, 3) + 0.20)), BRASS_LIGHT, clamp(0.55 * n.z + 0.10))))
    c, way = horn_at(0.015)
    out.append(band(c, way, 0.048, 0.012, 14, 4))
    c, way = horn_at(0.34)
    out.append(band(c, way, horn_radius(0.34, 0) + 0.004, 0.0075, 14, 4))
    for k in range(0, PETALS, 2):  # a rivet beside every other seam
        u, a = (0.74, A0 + (k + 0.09) * TAU / PETALS) if k % 4 else (0.92, A0 + (k + 0.93) * TAU / PETALS)
        if torn(a) < 0.999:
            continue
        way = horn_normal(u, a)
        out.append(disc(horn_point(u, a) + way * 0.001, way, 0.0085, 0.0040, 5, BRASS_LIGHT if k % 3 == 0 else BRASS))
    # red ink, run round to the lowest place and dropping from it
    low = [horn_point(1.0, math.radians(a)) + Vector((0, 0, -0.014)) for a in (-104, -90, -70)]
    out += drip(low[0], 0.075, 0.0100) + drip(low[1], 0.200, 0.0135) + drip(low[2] + Vector((0, 0.012, 0.004)), 0.060, 0.0085)
    smear = [[horn_point(u, math.radians(a), 0.0030) for a in (-99, -90, -81)] for u in (0.86, 0.91, 0.95, 0.98, 1.0)]
    out.append(skin('smear', METAL, smear, [[mix(RED_DEEP, RED, clamp(0.3 + noise.noise(p * 25))) if j == 1 or i == 4 else brass(0.9, -1.5, p) for j, p in enumerate(row)] for i, row in enumerate(smear)], False, None))
    return out, void


def make_crumpled():
    """The same trumpet, crushed like a tin can (shown for a while when it is beaten)."""
    def crushed(u, k, sides, off):
        a = k / sides * TAU
        c, way, side, up = horn_frame(u)
        jag = noise.noise(Vector((cos(a) * 2.1, sin(a) * 2.1, u * 4.0)))
        r = table(FLARE, u)[0] * (0.90 + 0.66 * jag - 0.34 * (k % 2) * u) * (1 - 0.30 * ease(u, 0.66, 1.0)) + off
        c = THROAT.lerp(c, 0.84) + Vector((0.070 * u * u, -0.02 * u, -0.10 * u * u))
        return c + side * (cos(a) * r) + up * (sin(a) * r * lerp(0.90, 0.36, u)) + way * (0.120 * noise.noise(Vector((a * 1.7, u * 5, 3))) * u)
    sides = 16
    rows = [[crushed(u, k, sides, 0) for k in range(sides)] for u in (0.0, 0.3, 0.52, 0.70, 0.84, 0.93, 1.0)]
    skin_ = skin('crushed', METAL, rows, [[mix(mix(BRASS, BRASS_DARK, clamp(0.25 + 1.7 * noise.noise(p * 13))), BRASS_LIGHT, clamp(noise.noise(p * 19) * 2.4 - 0.5)) for p in row] for row in rows], True, None, (False, False), False)
    inner = [[crushed(u, k, sides, -0.010) for k in range(sides)] for u in (1.0, 0.84, 0.52)]
    void = skin('crushedIn', VOID, inner, [[PITCH] * sides for _ in inner], True, None, (False, True), True)
    return [skin_, void]


# ================================================================ small ears, sprouting where the horn is joined on
EARS = [  # where they root ('horn': how far along the trumpet, 'neck': which point of it), round (degrees), height, width, laid back, on a stalk
    ('horn', 0.050, 96, 0.190, 0.118, 0.30, 0.0), ('horn', 0.150, 50, 0.122, 0.078, 0.14, 0.030), ('neck', 21, 150, 0.170, 0.104, 0.26, 0.055),
    ('horn', 0.020, -8, 0.160, 0.098, 0.30, 0.0), ('neck', 19, 212, 0.128, 0.080, 0.18, 0.0), ('horn', 0.125, 200, 0.096, 0.060, 0.28, 0.0),
    ('neck', 22, 26, 0.104, 0.066, 0.42, 0.040), ('neck', 18, 102, 0.115, 0.070, 0.52, 0.080), ('horn', 0.230, 126, 0.080, 0.050, 0.08, 0.0),
    ('neck', 20, -40, 0.090, 0.057, 0.34, 0.025)]
OUTLINE = [(-0.19, 0.08), (-0.31, 0.33), (-0.13, 0.49), (0.18, 0.51), (0.43, 0.32), (0.44, 0.02), (0.28, -0.20), (0.18, -0.38), (-0.02, -0.50), (-0.22, -0.40), (-0.24, -0.14)]


def ear(height, width, seed, pale=WAX_PALE, wax=WAX):
    """A small ear of waxed paper: its outline, the thin rolled rim, the fold inside that, and the little dark way in.
    Its cup faces -Y, its top is +Z."""
    def at(x, z, y):
        return Vector((x * width, y * height, (z + 0.50) * height))
    hole = (-0.07, -0.07)  # the way in lies low and to the front, not in the middle
    rows, tints = [], []
    for k, depth, tone in ((0.30, 0.100, WAX_SHADE), (1.0, -0.010, wax)):
        row = [at(hole[0] + (x - hole[0]) * k, hole[1] + (z - hole[1]) * k, depth) for x, z in OUTLINE]
        rows.append(row)
        tints.append([mix(tone, SCUFF, clamp(noise.noise(p * 31 + Vector((seed, 0, 0))) * 1.4 - 0.3)) for p in row])
    cup = skin('ear', CLOTH, rows, tints, True, tuple(at(0, 0, 1.2)), (True, False))
    helix = tube('helix', CLOTH, [at(x * 0.96, z * 0.96, -0.030) for x, z in OUTLINE[1:9]], lambda t: height * (0.036 + 0.022 * sin(pi * t)), 3)
    fold = [at(x, z, 0.000) for x, z in ((-0.06, 0.28), (0.21, 0.12), (0.06, -0.20))]
    anti = tube('fold', CLOTH, fold, lambda t: height * (0.028 + 0.030 * sin(pi * t)), 3)
    tragus = tube('tragus', CLOTH, [at(-0.25, -0.03, -0.012), at(-0.11, -0.13, -0.036)], height * 0.048, 3)
    stalk = tube('stalk', CLOTH, [Vector((0, 0.030 * height, -0.16 * height)), Vector((0, 0.04 * height, 0.12 * height))], width * 0.18, 4)
    return [cup, dye(helix, pale, 0.25), dye(anti, pale, 0.35), dye(tragus, wax, 0.25), dye(stalk, mix(WAX_SHADE, wax, 0.45), 0.3)]


def make_ears():
    out = []
    for k, (on, where_, deg, height, width, back, stalk) in enumerate(EARS):
        if on == 'horn':
            c, way, side, up = horn_frame(where_)
            thick = table(FLARE, where_)[0]
        else:
            c, way = NECK_PATH[where_], (NECK_PATH[where_ + 1] - NECK_PATH[where_ - 1]).normalized()
            side = (Vector((1, 0, 0)) - way * way.x).normalized()
            up, thick = way.cross(side), 0.040
            if up.z < 0:
                up = -up
        a = math.radians(deg)
        radial = side * cos(a) + up * sin(a)
        long = (radial * (1 - back * 0.45) - way * back).normalized()
        face = way * 0.75 + Vector((0.6 if cos(a) > 0 else -0.6, -0.1, 0))  # the cups open forward and to the sides
        face = (face - long * face.dot(long)).normalized()
        frame_ = Matrix(((-face).cross(long), -face, long)).transposed().to_4x4()
        root = c + radial * (thick - 0.008)
        if stalk:
            top = root + radial * stalk + Vector((0, 0, 0.3 * stalk))
            stem = tube('stem', CLOTH, [root - radial * 0.02, root.lerp(top, 0.55) - way * stalk * 0.35, top], lambda t: width * (0.14 - 0.06 * t), 5)
            out.append(dye(stem, mix(WAX_SHADE, WAX, 0.40), 0.3))
            root = top
        out += move(ear(height, width, k), Matrix.Translation(root) @ frame_)
    return out


DEEP = 0.72  # how far down the throat the last ear waits


def make_deep_ear():
    """One ear more, at the bottom of the black, turned towards whoever looks in."""
    c, way, side, up = horn_frame(DEEP)
    height, width = 0.134, 0.090
    frame_ = Matrix((side, -way, up)).transposed().to_4x4()
    parts = ear(height, width, 40, pale=srgb('#cdbb93'), wax=srgb('#9f8a69'))
    move(parts, Matrix.Translation(c - up * (height * 0.5)) @ frame_)
    return c, parts


# ================================================================ arms: long, thin, and nibs for nails
KNUCKLE, JOINT = -0.150, -0.292
HAND_TILT = Matrix.Rotation(math.radians(-13), 4, 'X')  # the hand goes on the way the forearm goes
FINGERS = [(-0.046, -0.30, 0.104, 0.074), (-0.016, -0.10, 0.128, 0.088), (0.016, 0.09, 0.120, 0.084), (0.046, 0.32, 0.092, 0.066)]  # where on the hand, spread, middle joint, last joint


def make_hand(s):
    """Built for its left hand, the wrist at the origin, the fingers down, the palm towards -X. Gives (palm, roots, tips)."""
    palm, roots, tips = [], [], []
    down = (0, 0, -1)
    steps = [((0, 0.000, 0.012), down, 0.016, 0.024), ((0, 0.000, -0.045), down, 0.018, 0.040), ((0, 0.000, -0.115), down, 0.014, 0.056), ((0, 0.000, -0.158), down, 0.010, 0.050)]
    palm.append(rings('palm', LEATHER, [(p, w, rx, ry, (lambda a, q: hide(0.46 + 0.2 * bell(cos(a) - 1, 0.3), q))) for p, w, rx, ry in steps], 8))
    for k, (y, spread, l2, l3) in enumerate(FINGERS):
        d1 = Vector((0, sin(spread), -cos(spread)))
        d2 = Matrix.Rotation(math.radians(14), 3, 'Y') @ d1
        d3 = Matrix.Rotation(math.radians(34), 3, 'Y') @ d1
        K = Vector((0.001, y, KNUCKLE))
        J1 = K + d1 * ((JOINT - KNUCKLE) / d1.z)
        J2 = J1 + d2 * l2
        J3 = J2 + d3 * l3
        palm.append(paint(tube('tendon', LEATHER, [Vector((0.012, y * 0.45, -0.005)), Vector((0.019, y * 0.8, -0.082)), K + Vector((0.007, 0, 0.006))], 0.0062, 4), lambda co, n: hide(0.68, co)))
        root = tube('finger', LEATHER, [K - d1 * 0.012, K + d1 * 0.012, K.lerp(J1, 0.55), J1 - d1 * 0.012, J1 + d1 * 0.004], lambda t: table([(0, 0.0134), (0.25, 0.0190), (0.5, 0.0108), (0.75, 0.0154), (1, 0.0142)], t)[0], 5)
        roots.append(paint(root, lambda co, n, K=K, J1=J1: hide(0.45 + 0.50 * (bell((co - K).length, 0.020) + bell((co - J1).length, 0.020)), co)))
        tip = tube('finger', LEATHER, [J1 - d2 * 0.004, J1.lerp(J2, 0.5), J2 - d2 * 0.008, J2 + d3 * 0.008, J2.lerp(J3, 0.55), J3], lambda t: table([(0, 0.0150), (0.2, 0.0096), (0.4, 0.0144), (0.6, 0.0128), (0.8, 0.0084), (1, 0.0102)], t)[0], 5)
        tips.append(paint(tip, lambda co, n, J2=J2: hide(0.45 + 0.50 * bell((co - J2).length, 0.018), co)))
        tips.append(band(J3 - d3 * 0.008, d3, 0.0112, 0.0048, 6, 3))
        tips.append(nib(J3 - d3 * 0.006, d3, (-1, 0, 0), 0.142, 0.0180))
        if (k, s) in ((1, 1), (2, -1), (0, -1)):  # ink that has run to the point
            tips += drip(J3 + d3 * 0.134 + Vector((0, 0, 0.004)), 0.034 + 0.3 * abs(y), 0.0075)
    K = Vector((-0.006, -0.032, -0.034))
    d1, d2 = Vector((-0.38, -0.62, -0.69)).normalized(), Vector((-0.50, -0.20, -0.84)).normalized()
    J1 = K + d1 * 0.094
    J2 = J1 + d2 * 0.085
    palm.append(paint(tube('thumb', LEATHER, [K - d1 * 0.01, K.lerp(J1, 0.5), J1 - d1 * 0.010, J1 + d2 * 0.012, J1.lerp(J2, 0.6), J2], lambda t: table([(0, 0.0190), (0.2, 0.0125), (0.4, 0.0170), (0.6, 0.0142), (0.8, 0.0096), (1, 0.0114)], t)[0], 5), lambda co, n: hide(0.45 + 0.45 * bell((co - J1).length, 0.020), co)))
    palm.append(band(J2 - d2 * 0.008, d2, 0.0118, 0.0048, 6, 3))
    palm.append(nib(J2 - d2 * 0.006, d2, (-0.3, 0.9, 0), 0.118, 0.0170))
    return palm, roots, tips


def make_arm(s):
    sh, el, wr = (mirrored(v, s) for v in (SHOULDER, ELBOW, WRIST))
    upper = [wrapped([sh, sh.lerp(el, 0.45) + Vector((s * 0.014, 0.016, 0)), el], lambda t: 0.054 - 0.026 * t + 0.010 * bell(t - 0.22, 0.17), 7, 3, 7)]
    fore = [wrapped([el, el.lerp(wr, 0.35) + Vector((0, -0.006, 0)), el.lerp(wr, 0.75), wr], lambda t: 0.035 - 0.015 * t + 0.014 * bell(t - 1, 0.10) + 0.009 * bell(t - 0.10, 0.12), 7, 5, 10),
            dye(ball('elbow', LEATHER, el + Vector((0, 0.008, 0)), 0.043, 1), INK, 0.3)]
    for k in (-1, 1):
        fore.append(disc(el + Vector((k * 0.040, 0.004, 0)), (k, 0, 0), 0.028, 0.009, 7))
    spur = tube('spur', METAL, [el + Vector((0, 0.034, 0.004)), el + Vector((0, 0.086, 0.030)), el + Vector((0, 0.118, 0.078))], lambda t: 0.015 * (1 - t) + 0.0008, 4)
    fore.append(paint(spur, lambda co, n: mix(BRASS_DARK, BRASS, 0.5)))
    for k, (t0, long, seed) in enumerate(((0.04, 0.30, 81), (0.34, 0.24, 84), (0.64, 0.15, 87))):
        a, b = el.lerp(wr, t0) + Vector((s * 0.026, 0.014, 0)), el.lerp(wr, t0 + 0.22) + Vector((s * 0.022, 0.012, 0))
        fore.append(leaf(a.lerp(b, 0.5), b - a, (s * 0.10, 0.22, -1), (s, 0.3, 0), (b - a).length * 1.10, long, seed + (0 if s > 0 else 30), flare=0.02, curl=0.014, ragged=0.48, soak=0.34, askew=0.0))
    palm, roots, tips = make_hand(s)
    put = Matrix.Translation(wr) @ HAND_TILT @ Matrix.Diagonal((s, 1, 1, 1))
    for group in (palm, roots, tips):
        move(group, put)
    return sh, el, wr, upper, fore, palm, roots, tips


# ================================================================ legs: the knee goes the wrong way
TOES = [(-0.46, 0.190), (0.02, 0.236), (0.50, 0.182), (pi - 0.15, 0.112)]  # round from straight ahead (outwards +), how long


def make_leg(s):
    hip, knee, hock, ankle = (mirrored(v, s) for v in (HIP, KNEE, HOCK, ANKLE))
    thigh = [wrapped([hip + Vector((0, 0, 0.03)), hip.lerp(knee, 0.5) + Vector((0, -0.012, 0)), knee], lambda t: 0.070 - 0.032 * t, 7, 2, 6)]
    shin = [wrapped([knee, knee.lerp(hock, 0.35) + Vector((0, 0.022, 0.012)), hock], lambda t: 0.043 - 0.018 * t + 0.016 * bell(t - 0.22, 0.2), 7, 3, 8),
            dye(ball('knee', LEATHER, knee, 0.044, 1), INK, 0.3)]
    stilt = [wrapped([hock, hock.lerp(ankle, 0.5) + Vector((0, 0.008, 0)), ankle + Vector((0, 0, 0.012))], lambda t: 0.031 - 0.009 * t + 0.005 * bell(t, 0.1), 7, 6, 9),
             dye(ball('hock', LEATHER, hock, 0.046, 1), INK, 0.3)]
    for k in (-1, 1):
        stilt.append(disc(hock + Vector((k * 0.042, 0, 0)), (k, 0, 0), 0.037, 0.012, 8))
    spur = tube('spur', METAL, [hock + Vector((0, 0.028, 0.004)), hock + Vector((0, 0.094, 0.012)), hock + Vector((0, 0.150, 0.064))], lambda t: 0.020 * (1 - t) + 0.0008, 5)
    stilt.append(paint(spur, lambda co, n: mix(BRASS_DARK, BRASS_LIGHT, clamp((co.y - hock.y - 0.04) * 8))))
    for t in (0.18, 0.84):
        p = hock.lerp(ankle, t) + Vector((0, 0.008 * sin(pi * t), 0))
        stilt.append(band(p, ankle - hock, 0.032 - 0.007 * t, 0.0075, 8, 3))
    foot = [dye(ball('ankle', LEATHER, ankle, (0.036, 0.044, 0.030), 1), INK, 0.3)]
    for ang, long in TOES:
        d = Vector((s * sin(ang), -cos(ang), 0))
        pts = [ankle + Vector((0, 0, -0.004)), ankle + d * long * 0.36 + Vector((0, 0, -0.012)), ankle + d * long * 0.70 + Vector((0, 0, -0.044)), ankle + d * long + Vector((0, 0, -0.048))]
        foot.append(paint(tube('toe', LEATHER, pts, lambda t: 0.024 - 0.012 * t + 0.004 * bell(t - 0.34, 0.1), 5), lambda co, n: hide(0.45 + 0.3 * n.z, co)))
        tip = ankle + d * (long - 0.006) + Vector((0, 0, -0.047))
        foot.append(nib(tip, d + Vector((0, 0, -0.30)), (0, 0, -1), 0.062, 0.0105, False, plain=True))
    return hip, knee, hock, ankle, thigh, shin, stilt, foot


# ================================================================ the leaves it keeps inside, which fly when it is beaten
LOOSE = [  # where it lies inside the chest, how far it flies, where it comes down, when, how it tumbles
    ((0.055, 0.000, 1.865), (0.95, -0.45, 2.55), (1.05, -0.70, 0.065), 0.46, (150, 230, 90)),
    ((-0.060, 0.022, 1.800), (-1.05, -0.10, 2.25), (-1.15, -0.25, 0.07), 0.50, (-200, 120, -140)),
    ((0.000, 0.042, 1.935), (0.15, -1.00, 2.90), (-0.35, -1.20, 0.065), 0.42, (110, -190, 200)),
    ((0.040, 0.060, 1.720), (0.75, 0.55, 2.30), (0.80, 0.75, 0.065), 0.54, (-90, 260, 60)),
    ((-0.030, 0.050, 1.990), (-0.60, -0.70, 3.05), (-0.85, -0.90, 0.07), 0.44, (220, 60, -210)),
]


def make_loose(k):
    """Two sheets side by side, so that in the air and on the floor they read as pages, not as a lump."""
    at = Vector(LOOSE[k][0])
    out = []
    for j, (dx, dy, dz, turn) in enumerate(((-0.052, -0.012, 0.030, 0.42), (0.056, 0.012, -0.040, -0.55))):
        out.append(leaf(at + Vector((dx, dy, 0.082 + dz)), (1, 0, 0), (0, 0, -1), (0, -1, 0), 0.108 - 0.012 * j, 0.180 - 0.024 * j, 90 + k * 3 + j, flare=0.012, curl=0.012, ragged=0.36, askew=turn, write=j == 0 and k < 3, soak=0.10 + 0.24 * j))
    return out


# ================================================================ putting it together
hips_parts, body_parts = make_trunk()
coat = make_coat()
ribbons = make_ribbons()
neck_parts = make_neck()
horn_parts, void_ = make_horn()
deep_at, deep_parts = make_deep_ear()
crumpled_parts = make_crumpled()
ear_parts = make_ears()
arms, legs = {s: make_arm(s) for s in (-1, 1)}, {s: make_leg(s) for s in (-1, 1)}
loose = [make_loose(k) for k in range(len(LOOSE))]

limbs = [o for v in arms.values() for group in v[3:] for o in group] + [o for v in legs.values() for group in v[4:] for o in group]
everything = hips_parts + body_parts + [o for group in coat.values() for o in group] + ribbons + neck_parts + horn_parts + ear_parts + limbs
bake_ao(everything, 18, 0.15, 0.40, 1.0)
bake_ao(crumpled_parts, 14, 0.15, 0.45, 1.0)
bake_ao(deep_parts, 14, 0.05, 0.35, 1.0)
for o in deep_parts:  # far down, in the shadow of the bell
    paint(o, lambda co, n: 0.58)
for k, group in enumerate(loose):
    bake_ao(group, 10, 0.05, 0.75, 1.0)
paint(void_, lambda co, n: 0.0)  # black stays black
# the crushed trumpet waits inside the whole one, and the last ear down its throat, both a thousand times too small to see
for parts, at_ in ((crumpled_parts, THROAT), (deep_parts, deep_at)):
    for o in parts:
        o.data.transform(Matrix.Translation(at_) @ Matrix.Scale(0.001, 4) @ Matrix.Translation(-at_))

NAMES = {1: 'left', -1: 'right'}  # its own left and right
node('root', (0, 0, 0), [])
node('pelvis', PELVIS, hips_parts, 'root')
node('spine', WAIST, [], 'pelvis')
node('body', WAIST, body_parts, 'spine')
node('ribbons', (0, -0.115, 1.72), ribbons, 'spine')
node('coatBack', (0, 0.175, 2.01), coat['coatBack'], 'spine')
node('coatLeft', (0.21, 0.040, 1.95), coat['coatLeft'], 'spine')
node('coatRight', (-0.21, 0.040, 1.95), coat['coatRight'], 'spine')
node('neck', NECK, [], 'spine')
node('neckTube', NECK, neck_parts, 'neck')  # stretches after the head when that is thrust forward
node('head', THROAT, [], 'neck')
node('horn', THROAT, horn_parts, 'head')
node('deepEar', deep_at, deep_parts, 'horn')
node('crumpled', THROAT, crumpled_parts, 'head')
node('ears', horn_at(0.045)[0], ear_parts, 'head')
for k, group in enumerate(loose):
    node(f'loose{k}', LOOSE[k][0], group, 'spine')
for s_, side_ in NAMES.items():
    sh_, el_, wr_, upper_, fore_, palm_, roots_, tips_ = arms[s_]
    node(f'{side_}Arm', sh_, upper_, 'spine')
    node(f'{side_}Forearm', el_, fore_, f'{side_}Arm')
    node(f'{side_}Hand', wr_, palm_, f'{side_}Forearm')
    node(f'{side_}Fingers', wr_ + HAND_TILT @ Vector((0, 0, KNUCKLE)), roots_, f'{side_}Hand')
    node(f'{side_}Tips', wr_ + HAND_TILT @ Vector((0, 0, JOINT)), tips_, f'{side_}Fingers')
    hip_, knee_, hock_, ankle_, thigh_, shin_, stilt_, foot_ = legs[s_]
    node(f'{side_}Leg', hip_, thigh_, 'pelvis')
    node(f'{side_}Shin', knee_, shin_, f'{side_}Leg')
    node(f'{side_}Stilt', hock_, stilt_, f'{side_}Shin')
    node(f'{side_}Foot', ankle_, foot_, f'{side_}Stilt')
node('skirtBack', (0, 0.150, 1.46), coat['skirtBack'], 'pelvis')
node('skirtLeft', (0.10, -0.020, 1.45), coat['skirtLeft'], 'pelvis')
node('skirtRight', (-0.10, -0.020, 1.45), coat['skirtRight'], 'pelvis')

# ================================================================ movement
HAND_D0 = HAND_TILT.to_3x3() @ Vector((0, 0, -1))
FINGER_AXIS = HAND_TILT.to_3x3() @ Vector((0, 1, 0))
REST_FORWARD = math.degrees(math.atan2(-(KNEE - HIP).y, -(KNEE - HIP).z))  # how far the thigh points forward at rest

STAND = dict(
    hips=(0.0, 0.0, -0.050), sway=(0, 0, 0), lean=(8, 0, 0), neck=(0, 0, 0), horn=(6, 11, -7), out=(0, 0, 0), size=(1.0,),
    leftFoot=(-0.150, 0.0, 0.0, 25.0), rightFoot=(0.090, 0.0, 0.0, 19.0), spread=(0.012,), toeOut=(6,),
    leftHand=(0.125, -0.215, -1.215), rightHand=(-0.105, -0.180, -1.228), leftElbow=(0.8, 0.9, 0.0), rightElbow=(-0.8, 0.9, 0.0),
    leftWrist=(0, 0, 0), rightWrist=(0, 0, 0), leftAim=(0, 0, -1, -1, 0, 0, 0), rightAim=(0, 0, -1, 1, 0, 0, 0),
    leftCurl=(6, 10), rightCurl=(10, 16),
    back=(3,), side=(2,), front=(0,), ribbon=(0,), ears=(0, 0, 0), flare=(1.0,), bell=(1.0,), deep=(0, 0, 0), met=(0,), near=(0,),
)


def basis(d, n):
    d = Vector(d).normalized()
    n = Vector(n)
    n = (n - d * n.dot(d)).normalized()
    return Matrix((d, n, d.cross(n))).transposed()


def pose(q, angles):
    """One picture of the whole body from a few settings. Feet: (forward and back, up, how far rolled over the toes, how the
    long bone leans); hands: from the shoulder, in the room."""
    q = {**STAND, **q}
    out = {}
    pelvis, turn_p = PELVIS + Vector(q['hips']), turned(q['sway'])
    out['pelvis'] = {'l': tuple(q['hips']), 'r': angles('pelvis', turn_p)}
    waist = pelvis + turn_p @ (WAIST - PELVIS)
    turn_s = turned(q['lean'])  # in the room
    out['spine'] = {'r': angles('spine', turn_p.transposed() @ turn_s)}
    turn_n = turn_s @ turned(q['neck'])
    out['neck'] = {'r': angles('neck', turned(q['neck']))}
    turn_h = turned(q['horn'])  # the trumpet is held level in the room, as a listening bird holds its head
    out['head'] = {'r': angles('head', turn_n.transposed() @ turn_h), 'l': tuple(turn_n.transposed() @ Vector(q['out'])), 's': (q['size'][0],) * 3}
    out['neckTube'] = gooseneck(angles, out['head']['l'])
    out['ears'] = {'r': tuple(q['ears']), 's': (q['flare'][0],) * 3}
    out['horn'] = {'s': (q['bell'][0], 1.0 / q['bell'][0] ** 0.35, q['bell'][0])}  # it flares when it screams
    out['deepEar'] = {'r': tuple(q['deep'])}
    if q['met'][0]:  # you are looking down its throat
        near = q['near'][0]
        out['deepEar']['s'] = (1000.0 * (1 + 0.45 * near),) * 3
        out['deepEar']['l'] = (0.0, -0.17 * near, 0.0)

    for s, side in NAMES.items():
        a, b, c = (mirrored(v, s) for v in (SHOULDER, ELBOW, WRIST))
        start_ = waist + turn_s @ (a - WAIST)
        r1, r2 = reach(start_, a, b, c, start_ + Vector(q[side + 'Hand']), q[side + 'Elbow'], side + ' hand')
        out[f'{side}Arm'] = {'r': angles(f'{side}Arm', turn_s.transposed() @ r1)}
        out[f'{side}Forearm'] = {'r': angles(f'{side}Forearm', r1.transposed() @ r2)}
        turn_w = r2 @ turned(q[side + 'Wrist'])
        aim_ = q[side + 'Aim']
        if aim_[6] > 0.001:  # the hand is pointed: fingers along the first way, palm towards the second
            want = basis(aim_[0:3], aim_[3:6]) @ basis(HAND_D0, (-s, 0, 0)).transposed()
            turn_w = turn_w.to_quaternion().slerp(want.to_quaternion(), clamp(aim_[6])).to_matrix()
        out[f'{side}Hand'] = {'r': angles(f'{side}Hand', r2.transposed() @ turn_w)}
        c1, c2 = q[side + 'Curl']
        out[f'{side}Fingers'] = {'r': angles(f'{side}Fingers', Matrix.Rotation(math.radians(s * c1), 3, FINGER_AXIS))}
        out[f'{side}Tips'] = {'r': angles(f'{side}Tips', Matrix.Rotation(math.radians(s * c2), 3, FINGER_AXIS))}

    forward = {}
    for s, side in NAMES.items():
        hip, knee, hock, ankle = (mirrored(v, s) for v in (HIP, KNEE, HOCK, ANKLE))
        y, z, pitch, lean = q[side + 'Foot']
        goal = Vector((ankle.x + s * q['spread'][0], ankle.y + y, ankle.z + z))
        t = math.radians(lean)
        start_ = pelvis + turn_p @ (hip - PELVIS)
        r1, r2 = reach(start_, hip, knee, hock, goal + Vector((0, sin(t), cos(t))) * TARSUS, (0.05 * s, -1, 0), side + ' foot')
        at = start_ + r1 @ (knee - hip) + r2 @ (hock - knee)
        turn_t = (ankle - hock).rotation_difference(goal - at).to_matrix()
        out[f'{side}Leg'] = {'r': angles(f'{side}Leg', turn_p.transposed() @ r1)}
        out[f'{side}Shin'] = {'r': angles(f'{side}Shin', r1.transposed() @ r2)}
        out[f'{side}Stilt'] = {'r': angles(f'{side}Stilt', r2.transposed() @ turn_t)}
        out[f'{side}Foot'] = {'r': angles(f'{side}Foot', turn_t.transposed() @ turned((pitch, 0, s * q['toeOut'][0])))}
        way = r1 @ (knee - hip)
        forward[side] = math.degrees(math.atan2(-way.y, -way.z)) - REST_FORWARD

    # the leaves hang by their own weight, not with the back
    heavy = turn_s.to_quaternion().slerp(Matrix.Identity(3).to_quaternion(), 0.62).to_matrix()
    back, side_, front, ribbon_ = q['back'][0], q['side'][0], q['front'][0], q['ribbon'][0]
    for name, turn in (('coatBack', (back, 0, 0)), ('coatLeft', (back * 0.45, -side_, 0)), ('coatRight', (back * 0.45, side_, 0))):
        out[name] = {'r': angles(name, turn_s.transposed() @ heavy @ turned(turn))}
    out['ribbons'] = {'r': angles('ribbons', turn_s.transposed() @ turned((-ribbon_, ribbon_ * 0.25, 0)))}
    behind = max(0.0, -forward['left'], -forward['right'])
    out['skirtBack'] = {'r': angles('skirtBack', turn_p.transposed() @ turned((back * 0.7 + behind * 0.35, 0, 0)))}
    for side, name, s in (('left', 'skirtLeft', 1), ('right', 'skirtRight', -1)):
        out[name] = {'r': angles(name, turn_p.transposed() @ turned((-(max(0.0, forward[side]) * 0.85 + front), -s * side_ * 0.5, 0)))}
    return out


def gooseneck(angles, shift):
    """The neck goes where the head goes: `shift` is how far the head has left its mount, seen by the neck."""
    rest = THROAT - NECK
    to = rest + Vector(shift)
    long = to.length / rest.length
    return {'r': angles('neckTube', rest.rotation_difference(to).to_matrix()), 's': (1.0 / long ** 0.4, long, long)}


def turn_n_of(q):
    q = {**STAND, **q}
    return turned(q['lean']) @ turned(q['neck'])


def where(q):
    """For a setting: where the trunk and the trumpet are."""
    q = {**STAND, **q}
    pelvis, turn_p, turn_s = PELVIS + Vector(q['hips']), turned(q['sway']), turned(q['lean'])
    waist = pelvis + turn_p @ (WAIST - PELVIS)
    turn_n = turn_s @ turned(q['neck'])
    throat = waist + turn_s @ (NECK - WAIST) + turn_n @ (THROAT - NECK)
    mouth = throat + turned(q['horn']) @ ((horn_at(1.0)[0] - THROAT) * q['size'][0]) + Vector(q['out'])
    shoulders = {side: waist + turn_s @ (mirrored(SHOULDER, s) - WAIST) for s, side in NAMES.items()}
    return waist, turn_s, mouth, shoulders


# ---------------------------------------------------------------- walking
def rolled(y, pitch):
    """Where the ankle goes (against its resting place) when the claws stand at `y` and the foot rolls forward over them."""
    a = math.radians(pitch)
    rel = -CLAWS  # from the claws to the ankle
    return y + CLAWS.y + rel.y * cos(a) - rel.z * sin(a), rel.y * sin(a) + rel.z * cos(a) - rel.z, pitch


def step(phase, gait, hover=0.0):
    """One foot through one cycle. While it stands, the floor carries it back at exactly the speed of the game.
    `hover`: how much it hangs in the air at the top of the step, like a heron's, before it stabs down."""
    stride, stand, middle, lift, push, land, off, flick = gait
    phase %= 1.0

    def standing(u):
        pitch = push * max(0.0, (u - 0.60) / 0.40) ** 1.7
        return (*rolled(middle + stride * stand * (u - 0.5), pitch), lerp(land, off, ease(u, 0.05, 1.0)))
    if phase <= stand:
        return standing(phase / stand)
    k = (phase - stand) / (1 - stand)
    k += hover * sin(TAU * k) * sin(pi * k) ** 2
    a, b = standing(1.0), standing(0.0)
    drift = stride * (1 - stand) * 0.45
    h = (2 * k ** 3 - 3 * k * k + 1, k ** 3 - 2 * k * k + k, 3 * k * k - 2 * k ** 3, k ** 3 - k * k)
    y = h[0] * a[0] + h[1] * drift + h[2] * b[0] + h[3] * drift
    z = lerp(a[1], b[1], ease(k)) + lift * sin(pi * min(1.0, k * 1.06)) ** 0.85 * (1.0 if k < 0.943 else 0.0)
    pitch = lerp(a[2], b[2], ease(k, 0.0, 0.8)) + 26 * sin(pi * ease(k, 0.0, 0.85))  # the toes hang as it lifts them
    lean = lerp(a[3], b[3], ease(k)) + flick * sin(pi * ease(k, 0.0, 0.86))
    tip = math.radians(pitch)
    lowest = min(ANKLE.z + z + rel.y * sin(tip) + rel.z * cos(tip) for rel in (CLAWS, Vector((0, 0.10, -0.06))))  # claws in front, the back toe behind
    return y, z + max(0.0, 0.015 * sin(pi * k) ** 0.5 - lowest), pitch, lean


PROWL_GAIT = (3.0, 0.55, 0.020, 0.345, 30.0, 31.0, 3.0, 36.0)   # stride of a cycle, part of it standing, middle, lift, push, lean landing, leaving, flick
CHARGE_GAIT = (4.0, 0.37, 0.060, 0.460, 44.0, 34.0, -6.0, 48.0)


def sweep(p):
    """Where the trumpet listens during the prowl (-1 its right, 1 its left): held, then snapped across, and it quivers."""
    p %= 1.0
    v = -1.0 + 2.0 * ease(p, 0.40, 0.455) - 2.0 * ease(p, 0.90, 0.955)
    for at, sign in ((0.455, 1.0), (0.955, -1.0)):
        since = (p - at) % 1.0
        if since < 0.25:
            v += sign * 0.17 * math.exp(-26 * since) * sin(105 * since)
    return v


def prowl_q(p):
    """A slow, long, high-stepping stalk, each foot hanging a moment before it comes down; the hands feel ahead, and the
    trumpet is held to one side, listening, then snaps to the other."""
    f = 2 * p
    a = f * TAU
    slow = p * TAU
    over = cos(TAU * (f - 0.275))  # +1 while the left foot bears it, -1 the right
    bob = 0.026 * cos(2 * TAU * (f - 0.275))
    s = sweep(p)
    s_late = sweep(p - 0.035)  # the body comes after the head
    reach_ = cos(a)
    up_l, up_r = max(0.0, s_late) ** 2, max(0.0, -s_late) ** 2  # the hand on the side it listens to comes up
    tap = sin(TAU * p * 11)
    return dict(
        hips=(0.036 * over, -0.012 * sin(2 * a), -0.092 + bob), sway=(0, 3.5 * over, -6.5 * sin(a - 0.3)),
        lean=(15 + 2.2 * cos(2 * a - 1.0), -2.2 * over, 4.5 * sin(a - 0.3)), neck=(3.0 + 5.0 * sin(2 * a + 0.9), 4.0 * s, 10.0 * s),
        horn=(9 + 3 * sin(2 * a + 2.0), 6 + 17 * s_late, 33 * s), out=(0, -0.030 * sin(2 * a + 0.2), -0.6 * bob),
        leftFoot=step(f, PROWL_GAIT, 0.13), rightFoot=step(f + 0.5, PROWL_GAIT, 0.13),
        leftHand=(0.170 + 0.03 * sin(a) + 0.08 * up_l, -0.420 + 0.180 * reach_ - 0.20 * up_l, -1.130 + 0.060 * sin(2 * a) + 0.40 * up_l),
        rightHand=(-0.160 + 0.03 * sin(a) - 0.08 * up_r, -0.420 - 0.180 * reach_ - 0.20 * up_r, -1.130 - 0.060 * sin(2 * a) + 0.40 * up_r),
        leftWrist=(-18 - 12 * sin(a + 0.6), 0, 0), rightWrist=(-18 + 12 * sin(a + 0.6), 0, 0),
        leftCurl=(2 + 18 * sin(a + 1.0) + 14 * up_l * tap, 10 + 22 * sin(a + 1.6) + 20 * up_l * tap),
        rightCurl=(2 - 18 * sin(a + 1.0) - 14 * up_r * tap, 10 - 22 * sin(a + 1.6) - 20 * up_r * tap),
        back=(8 + 4.5 * sin(2 * a - 1.3),), side=(5 + 3 * sin(2 * a - 0.9),), front=(2 + 2 * sin(2 * a),), ribbon=(4 + 6 * sin(2 * a - 1.8),),
        ears=(4 * sin(3 * slow) - 10 * (s - s_late), 4 * sin(2 * slow + 1), 6 * sin(5 * slow)), flare=(1.0 + 0.05 * sin(4 * slow) + 0.14 * abs(s - s_late),),
    )


def charge_q(p):
    """It has heard you: huge bounding strides, bent almost double, the trumpet thrust out in front and shuddering, the
    arms raking the air one after the other."""
    f = 2 * p
    a = f * TAU
    bob = -0.055 * cos(2 * TAU * (f - 0.185))
    over = cos(TAU * (f - 0.185))
    return dict(
        hips=(0.022 * over, -0.03, -0.205 + bob), sway=(6, 3.5 * over, -9.0 * sin(a)), lean=(40 + 4 * sin(2 * a + 0.5), 0, 7 * sin(a)),
        neck=(10 - 6 * sin(2 * a + 0.9), 0, -5 * sin(a)), horn=(-1 + 3 * sin(2 * a + 1.5) + 2.0 * sin(9 * a), 7 * sin(a) + 3.0 * sin(7 * a), 6 * sin(a)),
        out=(0, -0.070, -0.4 * bob),
        leftFoot=step(f, CHARGE_GAIT, 0.05), rightFoot=step(f + 0.5, CHARGE_GAIT, 0.05), toeOut=(3,),
        leftHand=(0.330 + 0.160 * sin(a), -0.720 + 0.360 * cos(a), -0.410 + 0.380 * sin(a)),
        rightHand=(-0.330 + 0.160 * sin(a), -0.720 - 0.360 * cos(a), -0.410 - 0.380 * sin(a)),
        leftElbow=(0.7, 0.2, -0.3), rightElbow=(-0.7, 0.2, -0.3),
        leftWrist=(-18, 0, 0), rightWrist=(-18, 0, 0),
        leftAim=(0.14, -0.95, -0.22 + 0.3 * sin(a), -0.7, 0, -0.7, 0.75), rightAim=(-0.14, -0.95, -0.22 - 0.3 * sin(a), 0.7, 0, -0.7, 0.75),
        leftCurl=(-14 + 22 * sin(a + 0.5), 6 + 30 * sin(a + 1.0)), rightCurl=(-14 - 22 * sin(a + 0.5), 6 - 30 * sin(a + 1.0)),
        back=(48 + 8 * sin(2 * a - 1.0) + 3 * sin(6 * a),), side=(24 + 7 * sin(2 * a),), front=(6,), ribbon=(36 + 9 * sin(4 * a),),
        ears=(-18, 0, 5 * sin(4 * a)), flare=(1.16,), bell=(1.06 + 0.035 * sin(11 * a),),
    )


# ---------------------------------------------------------------- the clips
def add_(q, key, more):
    q[key] = tuple(x + y for x, y in zip(q[key], more))


def creature(stage):
    play(stage, 'prowl', 2.4, lambda t, g: pose(prowl_q(t / 2.4), g), True)
    play(stage, 'charge', 1.6, lambda t, g: pose(charge_q(t / 1.6), g), True)

    # ---- it stops dead, taller. Nothing moves at all. The trumpet creeps round, further, further - and snaps the other way.
    stiff = {'hips': (0, 0.020, -0.030), 'lean': (3, 0, 0), 'neck': (-6, 0, 0), 'horn': (-2, 8, -6), 'leftHand': (0.160, -0.215, -1.200), 'rightHand': (-0.150, -0.190, -1.210),
             'leftCurl': (-13, -11), 'rightCurl': (-11, -9), 'back': (11,), 'side': (7,), 'ribbon': (-8,), 'front': (5,), 'flare': (1.20,)}
    hear = between([
        (0.00, {**STAND}),
        (0.11, stiff),
        (0.20, {'back': (1,), 'side': (2,), 'ribbon': (3,), 'front': (0,)}),
        (0.30, {'back': (4,), 'ribbon': (0,)}),
        (0.56, {}),
        (0.92, {'horn': (-4, -10, 24), 'neck': (-8, -4, 8), 'lean': (4, -1, 3)}),
        (1.34, {'horn': (-3, -30, 56), 'neck': (-4, -9, 17), 'lean': (6, -3, 7), 'flare': (1.14,), 'leftHand': (0.180, -0.200, -1.170)}),
        (1.43, {'horn': (-4, -33, 59)}),
        (1.50, {'horn': (19, 33, -55), 'neck': (20, 9, -19), 'lean': (16, 4, -10), 'out': (0, -0.085, -0.035), 'hips': (0, -0.040, -0.085),
                'rightHand': (-0.340, -0.860, -0.420), 'rightElbow': (-0.8, 0.3, -0.6), 'rightCurl': (-22, -18), 'leftHand': (0.180, -0.020, -1.160),
                'rightAim': (-0.30, -0.90, -0.32, 0.2, 0.3, -0.93, 1.0), 'leftCurl': (20, 34), 'flare': (1.50,), 'bell': (1.10,), 'back': (-9,), 'ribbon': (-9,)}),
        (1.60, {'horn': (12, 25, -46), 'back': (12,), 'ribbon': (8,), 'bell': (1.0,)}),
        (1.68, {'horn': (15, 29, -50), 'bell': (1.0,)}),
        (2.04, {'horn': (14, 30, -52), 'rightHand': (-0.320, -0.900, -0.440), 'neck': (19, 9, -18), 'back': (3,), 'flare': (1.30,)}),
        (2.40, {**STAND})])

    def listen(t, g):
        q = hear(t)
        after = t - 1.50
        if after > 0 and t < 2.3:
            shake = math.exp(-9 * after)
            add_(q, 'horn', (4.5 * sin(62 * after) * shake, 3.5 * sin(51 * after) * shake, 5.5 * sin(70 * after) * shake))
            drum = ease(t, 1.66, 1.76) * (1 - ease(t, 2.04, 2.18))
            add_(q, 'rightCurl', (14 * sin(31 * t) * drum, 24 * sin(31 * t + 1.3) * drum))
            add_(q, 'ears', (10 * sin(40 * after) * shake, 0, 12 * sin(47 * after) * shake))
        add_(q, 'ears', (0, 6 * sin(TAU * t / 0.8) * sin(pi * t / 2.4), 0))  # only its ears move while it waits
        return pose(q, g)
    play(stage, 'listen', 2.4, listen)

    # ---- the fright. The camera stands 1.9 m before it and 2.5 m high. It opens its arms as wide as they go, throws itself
    # ---- at you, the hands clap shut either side of your head and the trumpet comes down over your face.
    def aim_at(s, w, up=0.10, inward=0.36):
        return (-s * inward, -0.90, up, -s * 0.86, 0.45, -0.20, w)
    lunge = between([
        (0.00, {**STAND, 'hips': (0, 0.08, -0.200), 'lean': (16, 0, 0), 'neck': (-12, 0, 0), 'horn': (-10, 4, 0), 'size': (1.0,),
                'leftFoot': (-0.34, 0, 0, 34), 'rightFoot': (0.30, 0, 0, 8), 'leftElbow': (1.0, 0.3, 0.5), 'rightElbow': (-1.0, 0.3, 0.5),
                'leftCurl': (-22, -18), 'rightCurl': (-22, -18), 'back': (20,), 'side': (8,), 'flare': (1.10,), 'leftAim': (0.85, -0.45, 0.30, -0.3, -0.9, 0, 0.8), 'rightAim': (-0.85, -0.45, 0.30, 0.3, -0.9, 0, 0.8)}),
        (0.08, {'hips': (0, -0.16, -0.190), 'lean': (28, 0, 0), 'neck': (2, 0, 0), 'back': (46,), 'side': (24,), 'flare': (1.30,)}),
        (0.19, {'hips': (0, -0.40, -0.110), 'lean': (26, 0, 0), 'neck': (13, 0, 0), 'horn': (-7, 2, 0), 'size': (1.08,), 'flare': (1.55,), 'rightFoot': (0.08, 0.075, 14.0, 24),
                'leftAim': aim_at(1, 1, 0.20, -0.10), 'rightAim': aim_at(-1, 1, 0.05, -0.10), 'leftCurl': (-20, -16), 'rightCurl': (-20, -16), 'back': (30,), 'side': (28,), 'bell': (1.0,)}),
        (0.27, {'leftCurl': (0, 14), 'rightCurl': (-2, 12), 'bell': (1.16,), 'leftAim': aim_at(1, 1), 'rightAim': aim_at(-1, 1)}),
        (0.34, {'bell': (1.02,), 'horn': (-7, 7, 2)}),
        (0.50, {'leftCurl': (6, 20), 'rightCurl': (2, 18), 'horn': (-7, 19, 4), 'back': (10,), 'side': (12,), 'bell': (1.10,)}),
        (0.66, {'leftCurl': (12, 28), 'rightCurl': (8, 26), 'horn': (-6, 30, 5), 'hips': (0, -0.45, -0.115), 'bell': (1.06,)}),
        (0.85, {'leftCurl': (10, 24), 'rightCurl': (8, 22), 'horn': (-6, 40, 6), 'hips': (0, -0.48, -0.115), 'flare': (1.60,), 'back': (4,), 'side': (6,), 'bell': (1.14,)})])
    mouth_path = between([(0.00, {'at': (0, -0.66, 2.34)}), (0.08, {'at': (0, -0.88, 2.45)}), (0.20, {'at': (0, -1.120, 2.490)}), (0.34, {'at': (0, -1.130, 2.490)}), (0.55, {'at': (0, -1.170, 2.500)}),
                          (0.62, {'at': (0, -1.150, 2.500)}), (0.72, {'at': (0, -1.420, 2.500)}), (0.85, {'at': (0, -1.455, 2.500)})])
    hands_path = between([(0.00, {'at': (0.78, -0.30, 2.32)}), (0.09, {'at': (0.90, -0.66, 2.45)}), (0.20, {'at': (0.860, -0.920, 2.520)}), (0.30, {'at': (0.700, -1.060, 2.490)}),
                          (0.45, {'at': (0.740, -1.040, 2.490)}), (0.62, {'at': (0.720, -1.070, 2.470)}), (0.74, {'at': (0.695, -1.220, 2.460)}), (0.85, {'at': (0.690, -1.245, 2.450)})])

    def grab(t, g):
        q = lunge(t)
        k = ease(t, 0.22, 0.34)
        add_(q, 'horn', (1.8 * sin(71 * t) * k, 2.6 * sin(53 * t) * k, 2.0 * sin(62 * t) * k))  # it trembles with listening
        add_(q, 'ears', (0, 8 * sin(48 * t) * k, 7 * sin(57 * t) * k))
        add_(q, 'bell', (0.030 * sin(2 * pi * 11 * t) * k,))
        twitch = bell(t - 0.44, 0.022) - 0.8 * bell(t - 0.55, 0.020) + bell(t - 0.71, 0.018) + 0.6 * bell(t - 0.80, 0.016)
        q['deep'] = (0, 16 * twitch, -22 * twitch)  # the ear inside turns towards your breathing
        q['met'] = (1,)
        q['near'] = (ease(t, 0.60, 0.80),)
        _, _, mouth, shoulders = where(q)
        want = Vector(mouth_path(t)['at'])
        q['out'] = tuple((want - mouth) * ease(t, 0.0, 0.14))
        x, y, z = hands_path(t)['at']
        for s, side in NAMES.items():
            tremble = Vector((0.008 * sin(59 * t + s), 0.0, 0.008 * sin(67 * t))) * k
            apart = Vector((s * 0.015, -0.010, 0.080)) if s > 0 else Vector((s * -0.010, 0.012, -0.075))  # one comes over, one under
            q[side + 'Hand'] = tuple(Vector((s * x, y, z)) + apart + tremble - shoulders[side])
        return pose(q, g)
    play(stage, 'grab', 0.85, grab)

    # ---- beaten: the trumpet crumples, its leaves fly, it folds down into a heap; then it all goes back and it stands up.
    fold = between([
        (0.00, {**STAND}),
        (0.13, {'hips': (0, 0.10, -0.030), 'lean': (-11, 0, 0), 'neck': (-22, 0, 0), 'horn': (-36, 0, 0), 'leftHand': (0.470, -0.320, -0.360), 'rightHand': (-0.430, -0.280, -0.440),
                'leftElbow': (1.0, 0.3, -0.4), 'rightElbow': (-1.0, 0.3, -0.4), 'leftCurl': (-20, -14), 'rightCurl': (-20, -14), 'back': (-9,), 'flare': (1.55,), 'ribbon': (-14,), 'bell': (1.22,)}),
        (0.38, {'hips': (0, 0.13, -0.100), 'lean': (-6, 0, 0), 'neck': (-14, -10, 8), 'horn': (-22, 18, -22), 'back': (14,), 'side': (12,), 'bell': (1.0,)}),
        (0.56, {'hips': (0, 0.10, -0.270), 'lean': (16, 0, 0), 'neck': (30, 0, 0), 'horn': (28, -10, 6), 'leftHand': (0.370, -0.400, -0.900), 'rightHand': (-0.350, -0.350, -0.960),
                'leftCurl': (30, 40), 'rightCurl': (26, 36), 'back': (50,), 'side': (44,), 'front': (38,), 'ribbon': (40,), 'flare': (0.85,)}),
        (0.98, {'hips': (0, 0.06, -0.620), 'lean': (30, 3, 0), 'neck': (30, 4, 0), 'horn': (42, -14, 10), 'leftHand': (0.340, -0.600, -0.800), 'rightHand': (-0.310, -0.580, -0.820),
                'leftFoot': (-0.16, 0, 0, 62), 'rightFoot': (0.10, 0, 0, 66), 'back': (64,), 'side': (26,), 'front': (40,), 'ribbon': (10,)}),
        (1.36, {'hips': (0, 0.05, -0.790), 'lean': (46, 5, 0), 'neck': (30, 8, 0), 'horn': (44, -20, 24), 'leftHand': (0.420, -0.800, -0.360), 'rightHand': (-0.390, -0.760, -0.380),
                'leftElbow': (1.0, 0.5, 0.3), 'rightElbow': (-1.0, 0.5, 0.3), 'leftCurl': (24, 20), 'rightCurl': (20, 24), 'leftFoot': (-0.18, 0, 0, 74), 'rightFoot': (0.10, 0, 0, 78),
                'back': (72,), 'side': (16,), 'front': (58,), 'ribbon': (0,), 'leftAim': (0.2, -0.96, -0.10, 0, 0, -1, 0.9), 'rightAim': (-0.2, -0.96, -0.10, 0, 0, -1, 0.9), 'flare': (0.8,)}),
        (1.72, {'hips': (0, 0.05, -0.800), 'lean': (47, 5, 0), 'neck': (31, 8, 0), 'horn': (46, -20, 24), 'back': (72,), 'front': (58,)}),
        (1.98, {'hips': (0, 0.04, -0.470), 'lean': (28, 0, 0), 'neck': (6, -6, 0), 'horn': (16, 12, -26), 'leftHand': (0.300, -0.580, -0.780), 'rightHand': (-0.280, -0.540, -0.800),
                'leftElbow': (0.8, 0.9, 0.0), 'rightElbow': (-0.8, 0.9, 0.0), 'leftCurl': (10, 16), 'rightCurl': (12, 18), 'back': (34,), 'side': (10,), 'front': (20,),
                'leftFoot': (-0.12, 0, 0, 42), 'rightFoot': (0.12, 0, 0, 44), 'leftAim': (0, 0, -1, -1, 0, 0, 0), 'rightAim': (0, 0, -1, 1, 0, 0, 0), 'flare': (1.3,)}),
        (2.18, {'hips': (0, 0.0, -0.110), 'lean': (3, 0, 0), 'neck': (-10, 4, 0), 'horn': (-10, -8, 16), 'back': (10,), 'flare': (1.0,)}),
        (2.40, {**prowl_q(0.0)})])

    def banish(t, g):
        q = fold(t)
        shudder = ease(t, 0.10, 0.18) * (1 - ease(t, 0.62, 0.80))
        add_(q, 'horn', (7 * sin(73 * t) * shudder, 9 * sin(59 * t) * shudder, 8 * sin(67 * t) * shudder))
        add_(q, 'neck', (3 * sin(64 * t) * shudder, 0, 3 * sin(55 * t) * shudder))
        twitch = bell(t - 1.56, 0.035) + 0.7 * bell(t - 1.70, 0.025)
        add_(q, 'horn', (-9 * twitch, 0, 7 * twitch))
        add_(q, 'leftCurl', (-22 * twitch, -18 * twitch))
        add_(q, 'ears', (16 * twitch, 0, -12 * twitch))
        out = pose(q, g)
        # the trumpet: squashed, swapped for the crushed one, and popped back
        horn = table([(0.0, 1, 1, 1), (0.40, 1, 1, 1), (0.47, 1.14, 0.90, 0.82), (0.505, 0.90, 0.58, 0.74)], t)
        crushed = 0.5084 <= t < 1.925
        if crushed:
            horn = (0.001, 0.001, 0.001)
        elif t >= 1.925:
            k = table([(1.925, 0.70), (2.00, 1.24), (2.08, 0.90), (2.17, 1.04), (2.25, 1.0)], t)[0]
            horn = (k, k, k)
        flare = out['horn']['s']
        out['horn'] = {'s': (horn[0] * flare[0], horn[1] * flare[1], horn[2] * flare[2])}
        wobble = 1 + 0.16 * sin(46 * (t - 0.51)) * math.exp(-7 * max(0, t - 0.51))
        out['crumpled'] = {'s': (1000 * wobble, 1000 / wobble, 1000 * wobble) if crushed else (1, 1, 1)}
        if crushed:  # it lies on the floor, it does not sink into it
            _, _, mouth, _ = where(q)
            lift = turn_n_of(q).transposed() @ Vector((0, 0, max(0.0, 0.27 - mouth.z)))
            out['head']['l'] = tuple(Vector(out['head']['l']) + lift)
            out['neckTube'] = gooseneck(g, out['head']['l'])
        # the leaves that fly out of it, and come back
        waist, turn_s, _, _ = where(q)
        for k, (rest, apex, floor, when, tumble) in enumerate(LOOSE):
            home = waist + turn_s @ (Vector(rest) - WAIST)
            world, turn, size = home, turn_s, 1.0
            if t > when:
                u = t - when
                up = 1 - (1 - clamp(u / 0.34)) ** 2
                fall = ease(u, 0.26, 0.95)
                flutter = Vector((0.12 * sin(11 * u + k), 0.09 * sin(9 * u + 2 * k), 0)) * sin(pi * fall)
                world = home.lerp(Vector(apex), up).lerp(Vector(floor), fall) + flutter
                loose_turn = turned([x * min(1.0, u / 0.9) for x in tumble])
                flat = turned((-90, 0, 40 * k - 30))
                turn = turn_s.to_quaternion().slerp(loose_turn.to_quaternion(), ease(u, 0.0, 0.2)).slerp(flat.to_quaternion(), ease(u, 0.55, 0.95)).to_matrix()
                size = 1.0 + 0.85 * ease(u, 0.0, 0.18)
                home_again = ease(t, 1.74 + 0.035 * k, 2.22)
                if home_again > 0:
                    world = world.lerp(home, home_again) + Vector((0, 0, 0.55 * sin(pi * home_again)))
                    turn = turn.to_quaternion().slerp(turn_s.to_quaternion(), home_again).to_matrix()
                    size = lerp(size, 1.0, ease(home_again, 0.55, 1.0))
            out[f'loose{k}'] = {'l': tuple(turn_s.transposed() @ (world - waist) - (Vector(rest) - WAIST)), 'r': g(f'loose{k}', turn_s.transposed() @ turn), 's': (size,) * 3}
        return out
    play(stage, 'banish', 2.4, banish)


def round_off(path):
    """Rounds the vertex and clip data off (to half a millimetre, about a degree of a normal, a twentieth of a degree of a
    turn) without changing any format: the one-file game packs every model with gzip, and round numbers pack far smaller."""
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    size = struct.unpack_from('<I', data, 12)[0]
    doc, start, done = json.loads(bytes(data[20:20 + size])), 28 + size, set()

    def numbers(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        kind = {5123: np.uint16, 5126: np.float32, 5122: np.int16}[a['componentType']]
        return a, np.frombuffer(data, kind, a['count'] * {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']], start + v.get('byteOffset', 0) + a.get('byteOffset', 0))
    for mesh in doc['meshes']:
        for part in mesh['primitives']:
            for name, i in part['attributes'].items():
                if i in done:
                    continue
                done.add(i)
                a, values = numbers(i)
                if name == 'COLOR_0':
                    values[:] = np.minimum(65504, (values.astype(np.uint32) + 16) // 32 * 32)
                elif name == 'NORMAL':
                    values[:] = np.round(values * 64) / 64
                elif np.abs(values).max() > 0.01:  # not what waits a thousand times too small
                    values[:] = np.round(values * 2048) / 2048
                    rows = values.reshape(-1, 3)
                    a['min'], a['max'] = [float(x) for x in rows.min(0)], [float(x) for x in rows.max(0)]
    for anim in doc['animations']:
        for sampler in anim['samplers']:
            i = sampler['output']
            if i in done:
                continue
            done.add(i)
            a, values = numbers(i)
            if a['componentType'] == 5122:  # turns, as 16 bits
                values[:] = np.clip(np.round(values.astype(np.float64) / 16) * 16, -32767, 32767)
            else:  # places and sizes (the hidden things are a thousandfold, so this is fine for them too)
                values[:] = np.round(values * 2048) / 2048
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    blob = bytes(data[start:])
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def export_model(clips, exact):
    """guest_kit.export without keeping a .blend beside the script, and rounded off at the end."""
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for obj in meshes:
        paint(obj)
    for obj in bpy.data.objects:
        if 'hinge' in obj:
            del obj['hinge']
    print('TRIANGLES', {o.parent.name: count([o]) for o in meshes})
    clips(moves.Stage())
    bpy.context.scene.frame_set(0)
    path = os.path.join(MODELS, 'hush.glb')
    fresh = path + '.new.glb'  # the game never sees a half-written file
    bpy.ops.export_scene.gltf(filepath=fresh, export_format='GLB', export_yup=True, export_apply=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK',
                              export_anim_slide_to_zero=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False,
                              export_morph=False, export_extras=False, export_cameras=False, export_lights=False,
                              export_optimize_animation_keep_anim_object=True)
    slim(fresh, exact)
    round_off(fresh)
    os.replace(fresh, path)
    with open(path, 'rb') as f:
        packed = len(zlib.compress(f.read(), 9))
    print(f'MODEL hush: {count(meshes)} triangles, {sum(len(o.data.materials) for o in meshes)} draw calls, {os.path.getsize(path) / 1024:.0f} KB, {packed / 1024:.0f} KB packed')


export_model(creature, lambda clip, name: name.endswith(('Leg', 'Shin', 'Stilt', 'Foot', 'pelvis')) and clip in ('prowl', 'charge'))
