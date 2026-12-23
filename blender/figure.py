"""The Butler (file and node key: figure). An original resident of this hotel, Door 031, 'Dinner Is Served'.

A butler in perfect livery: buttoned black tailcoat, striped waistcoat, wing collar, white gloves, pressed trousers and
polished shoes, 2.45 m tall and as narrow as a door. Above the collar he has one plain round brass gramophone horn, clean,
smooth, black inside, and nothing in it. On his left hand a silver tray with a hand bell and a folded napkin, which never
tilts. Nothing about him is torn, hurt or dirty; that is what is wrong with him.

    blender --background --factory-startup --threads 3 --python blender/figure.py

How it moves: hips, back and horn are set by hand; hands and shoes are put in their places and the joints between them are
worked out, so that a shoe that stands does not slide and the tray stays level whatever he does. His own left is +x.
Pictures and checks: guest_preview.py. The creature that had this file name before lies in figure_before_livery.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guest_kit import *

begin(31)
moves.FPS = 60  # twice as many pictures as the others, so that a standing shoe keeps to the carpet between two of them
CLOTH = white('cloth', 0.86, both=True)
LEATHER = white('leather', 0.24)
METAL = white('metal', 0.25, 0.62)
VOID = material('void', '#000000', 1.0, 1.0)  # a black metal gives back no light at all: the inside of the horn

COAL, COAL_LIGHT, COAL_DEEP = srgb('#1d1d24'), srgb('#3b3b48'), srgb('#08080b')
SATIN, SATIN_LIGHT = srgb('#33333f'), srgb('#6a6a7c')
GREY, GREY_LIGHT, GREY_DEEP = srgb('#33343c'), srgb('#5e606c'), srgb('#131318')
LINEN, LINEN_DEEP = srgb('#f7f2e6'), srgb('#a9a294')
STRAW, STRIPE = srgb('#d9bf7c'), srgb('#1d1c1c')
BRASS, BRASS_DEEP, BRASS_LIGHT = srgb('#dfa63e'), srgb('#7d5014'), srgb('#ffe3a0')
SILVER, SILVER_DEEP = srgb('#dcdce0'), srgb('#6d6d78')
PITCH = srgb('#010101')
POLISH, POLISH_LIGHT = srgb('#0b0a0b'), srgb('#4d4848')

# ================================================================ measures
WAIST = Vector((0, 0.0, 1.27))                      # he bends here, and only here
NECK = Vector((0, 0.004, 1.945))
HIP, KNEE, ANKLE = Vector((0.088, 0.0, 1.235)), Vector((0.090, -0.014, 0.665)), Vector((0.090, 0.012, 0.105))
SHOULDER, ELBOW, WRIST = Vector((0.202, 0.0, 1.780)), Vector((0.246, 0.024, 1.425)), Vector((0.236, -0.016, 1.075))
TRAY_WRIST = Vector((0.222, -0.330, 1.418))         # his left forearm lies level, palm up
TRAY = Vector((0.205, -0.440, 1.462))
HEEL, BALL, TIP = Vector((0, 0.088, -0.105)), Vector((0, -0.150, -0.105)), Vector((0, -0.252, -0.094))


def side_of(v, s):
    return Vector((s * v.x, v.y, v.z))


# ================================================================ the figure under the coat
SECTION = [  # height, how far forward, half width, half depth
    (1.10, 0.004, 0.136, 0.100), (1.20, 0.004, 0.142, 0.106), (1.30, 0.000, 0.131, 0.094), (1.40, -0.004, 0.140, 0.100), (1.52, -0.010, 0.163, 0.116),
    (1.64, -0.010, 0.182, 0.126), (1.74, -0.004, 0.204, 0.122), (1.80, 0.003, 0.204, 0.104), (1.835, 0.006, 0.170, 0.088), (1.862, 0.008, 0.124, 0.078), (1.895, 0.008, 0.080, 0.068), (1.93, 0.006, 0.062, 0.062)]


def body(a, z, out=0.0):
    """A point of him: a = 0 in front, positive towards his left; `out` metres off the skin."""
    fwd, rx, ry = table(SECTION, z)
    s, c = sin(a), cos(a)
    x, y = math.copysign(abs(s) ** 0.88, s) * rx, -math.copysign(abs(c) ** 0.88, c) * ry
    n = Vector((x / (rx * rx), y / (ry * ry), 0)).normalized()
    drop = 0.0
    if z > 1.80:  # shoulders slope away from the neck
        drop = 0.012 * abs(s)
    return Vector((x, y + fwd, z - drop)) + n * out


def outside(a, z):
    return (body(a, z, 0.02) - body(a, z)).normalized()


def cloth(base, light, deep, k, p=None):
    """k: 0 in a fold, 0.5 flat cloth, 1 on an edge."""
    if p is not None:
        k += 0.10 * noise.fractal(Vector(p) * 9, 1, 2, 2)
    return mix(deep, base, k * 2) if k < 0.5 else mix(base, light, k * 2 - 1)


def patch(rows, base, light, deep, out, shade=None, mat=None, lift=None):
    """Cloth that lies on him. rows: [[(a, z), ...], ...]"""
    pts, tints = [], []
    for i, row in enumerate(rows):
        line = [body(a, z, out + (lift(i, j) if lift else 0)) for j, (a, z) in enumerate(row)]
        pts.append(line)
        tints.append([cloth(base, light, deep, 0.5 + (shade(i, j) if shade else 0), p) for j, p in enumerate(line)])
    return skin('patch', mat or CLOTH, pts, tints, False, (0, 0, None))


def opening(z):
    """Half the angle by which the coat stands open at this height."""
    if z >= 1.47:
        return 0.86 * clamp((z - 1.47) / 0.40) ** 0.72
    if z <= 1.315:
        return 0.80 * clamp((1.315 - z) / 0.055) ** 0.9
    return 0.0


jacket, brass = [], []

# ---- trousers, upper part: flat in front and as wide as the two legs, which grow out of it; plain cloth down to the fork
rows, tints = [], []
for z, r, wide_, deep_ in ((1.345, 0.072, 0.82, 1), (1.300, 0.076, 0.82, 1), (1.255, 0.0785, 0.86, 1), (1.205, 0.0785, 1, 1), (1.180, 0.0780, 0.90, 1), (1.155, 0.0775, 0.58, 0.98), (1.130, 0.0770, 0.30, 0.95), (1.105, 0.0770, 0.12, 0.90), (1.085, 0.0760, 0.03, 0.80)):
    row = []
    for k in range(32):  # further down only a narrow strip is left, which goes back between the legs
        a = k / 32 * TAU
        x = math.copysign(0.088 * ease(abs(sin(a)), 0.0, 0.72), sin(a)) + sin(a) * r * 0.90
        y = -math.copysign(abs(cos(a)) ** 0.55, cos(a)) * r * 0.985
        row.append(Vector((x * wide_, y * deep_, z)))
    rows.append(row)
    tints.append([cloth(GREY, GREY_LIGHT, GREY_DEEP, 0.72 if p.y < 0 else 0.42, p) for p in row])
seat = [skin('seat', CLOTH, rows, tints, True, (0, 0, None), (True, True))]
# ---- shirt: starched, a row of studs, two pressed pleats a side
rows = [[(lerp(-0.80, 0.80, j / 12) * clamp(0.35 + (z - 1.50) * 2.3, 0.35, 1), z) for j in range(13)] for z in (1.905, 1.86, 1.80, 1.72, 1.64, 1.56, 1.50)]
jacket.append(patch(rows, LINEN, LINEN, LINEN_DEEP, 0.002, lambda i, j: -0.22 * (j in (3, 5, 7, 9)) + 0.1, lift=lambda i, j: -0.002 * (j in (3, 5, 7, 9))))
for z in (1.735, 1.675):
    b = lathe('stud', METAL, [(0.0062, -0.001), (0.0052, 0.003), (0.0001, 0.0045)], 8)
    aim(b, body(0, z, 0.004), (0, -1, 0.05))
    brass.append(dye(b, BRASS))


# ---- waistcoat: upright stripes, straw and black, each a strip of its own so that its edges stay sharp
def neckline(z):
    return 0.74 * clamp((z - 1.615) / 0.24) ** 0.8


count_ = 22
for k in range(count_):
    a0, a1 = (lerp(-1.02, 1.02, (k + q) / count_) for q in (0, 1))
    mid = (a0 + a1) / 2

    tone = STRAW if k % 2 else STRIPE
    def ends(a):
        return 1.615 + 0.24 * clamp(abs(a) / 0.74) ** 1.25, 1.225 - 0.055 * bell(abs(a) - 0.20, 0.13) + 0.020 * abs(a)
    pts = [[body(a, lerp(*ends(a), t), 0.0085) for a in (a0, a1)] for t in (0, 0.07, 0.2, 0.4, 0.6, 0.8, 0.93, 1)]
    jacket.append(skin('stripe', CLOTH, pts, [[dim(tone, 0.55 if i in (0, 7) else 0.95 + 0.08 * noise.noise(p * 14)) for p in row] for i, row in enumerate(pts)], False, (0, 0, None)))
for z in (1.585, 1.535, 1.485, 1.262, 1.212):
    b = lathe('button', METAL, [(0.0085, -0.001), (0.0075, 0.004), (0.0001, 0.006)], 8)
    aim(b, body(0, z, 0.010), outside(0, z))
    brass.append(dye(b, BRASS))

# ---- coat: cut to the waist in front, buttoned over the breast
levels = [1.905, 1.875, 1.855, 1.835, 1.815, 1.79, 1.74, 1.67, 1.60, 1.535, 1.47, 1.42, 1.37, 1.315, 1.295, 1.275, 1.262]
rows, tints = [], []
for z in levels:
    gap = max(opening(z), 0.012)
    row, tint = [], []
    for j in range(31):
        a = lerp(gap, TAU - gap, j / 30)
        p = body(a, z, 0.017 + 0.004 * bell(z - 1.30, 0.03))
        seam = max(bell(abs(abs(a - math.pi) - 0.62), 0.05), bell(a - math.pi, 0.04))
        row.append(p)
        k = 0.44 - 0.20 * seam + 0.16 * bell(z - 1.80, 0.10) + (0.38 if j in (0, 30) else 0) + 0.25 * (z == levels[-1])
        tint.append(cloth(COAL, COAL_LIGHT, COAL_DEEP, k, p))
    rows.append(row)
    tints.append(tint)
jacket.append(skin('coat', CLOTH, rows, tints, False, (0, 0, None)))
for s in (-1, 1):  # the edge turned in, so that it has thickness
    line = [z for z in levels if z >= 1.47]
    jacket.append(patch([[(s * (opening(z) + d), z) for d in (0.0, 0.05)] for z in line], COAL, COAL_LIGHT, COAL_DEEP, 0.017, lambda i, j: -0.45 * j, lift=lambda i, j: -0.012 * j))
    # satin lapels with a peak
    rows = []
    n = 12
    for i in range(n):
        t = i / (n - 1)
        z = lerp(1.885, 1.462, t)
        wide = table([(0, 0.40), (0.20, 0.46), (0.32, 0.62), (0.36, 0.80), (0.42, 0.66), (0.70, 0.36), (1, 0.03)], t)[0]
        rows.append([(s * (opening(z) + wide * u), z + (0.030 * u if 0.3 < t < 0.4 else 0)) for u in (-0.02, 0.10, 0.55, 1.0)])
    jacket.append(patch(rows, SATIN, SATIN_LIGHT, COAL, 0.019, lambda i, j: (0.30, 0.34, 0.05, 0.10)[j], lift=lambda i, j: (0.004, 0.012, 0.012, 0.002)[j]))
    for i, z in enumerate((1.445, 1.388, 1.331)):  # two rows of three, polished
        for wide in (0.30 + 0.02 * i,):
            b = lathe('button', METAL, [(0.0155, -0.002), (0.0150, 0.004), (0.0105, 0.0075), (0.0001, 0.0085)], 12)
            aim(b, body(s * wide, z, 0.018), outside(s * wide, z))
            brass.append(paint(b, lambda co, n_: BRASS))
    for i in range(2):  # and two at the back of the waist
        pass
    b = lathe('button', METAL, [(0.0155, -0.002), (0.0150, 0.004), (0.0001, 0.0085)], 10)
    aim(b, body(math.pi - s * 0.62, 1.315, 0.020), outside(math.pi - s * 0.62, 1.315))
    brass.append(dye(b, BRASS))
# coat collar behind the neck
rows, tints = [], []
for z, out in ((1.868, 0.022), (1.905, 0.030), (1.928, 0.034), (1.918, 0.042), (1.876, 0.046)):
    row = [body(lerp(0.95, TAU - 0.95, j / 16), min(z, 1.905), out - 0.010) + Vector((0, 0, max(0, z - 1.905))) for j in range(17)]
    rows.append(row)
    tints.append([cloth(SATIN, SATIN_LIGHT, COAL, 0.62 if z > 1.9 else 0.35, p) for p in row])
jacket.append(skin('collar', CLOTH, rows, tints, False, None))
# a white handkerchief, folded square
jacket.append(patch([[(0.88 + 0.22 * u, 1.655 + 0.018 * v) for u in (0, 0.5, 1)] for v in (0, 1)], LINEN, LINEN, LINEN_DEEP, 0.0225, lambda i, j: 0.1))

# ---- wing collar and tie, tied round a pipe
rows, tints = [], []
for z, r in ((1.892, 0.064), (1.93, 0.0625), (1.966, 0.0615), (1.968, 0.0575), (1.92, 0.0565)):
    row, tint = [], []
    for j in range(25):
        a = lerp(0.20, TAU - 0.20, j / 24)
        p = Vector((sin(a) * r, 0.006 - cos(a) * r, z - 0.010 * cos(a)))

        row.append(p)
        tint.append(dim(LINEN, 0.6 if r < 0.057 else 0.98))
    rows.append(row)
    tints.append(tint)
jacket.append(skin('wing', CLOTH, rows, tints, False, None))
for s in (-1, 1):  # its two corners, bent over
    line = [[Vector((sin(a * s) * r, 0.006 - cos(a) * r, z)) for a, r, z in row] for row in (((0.20, 0.0622, 1.9565), (0.45, 0.0622, 1.9570), (0.72, 0.0622, 1.9580)), ((0.20, 0.0680, 1.950), (0.40, 0.0690, 1.945), (0.60, 0.0670, 1.952)), ((0.215, 0.0730, 1.925), (0.26, 0.0725, 1.927), (0.30, 0.0720, 1.930)))]
    jacket.append(skin('corner', CLOTH, line, [[dim(LINEN, 0.99 - 0.12 * i) for _ in range(3)] for i in range(3)], False, (0, 0, None)))
    at = Vector((0, -0.074, 1.900))
    rows = [[at + Vector((s * x, -0.010 - 0.010 * b, q * h)) for q, b in ((-1, 0), (-0.45, 1), (0, 0.3), (0.45, 1), (1, 0))] for x, h in ((0.0, 0.009), (0.028, 0.019), (0.066, 0.028), (0.074, 0.024))]
    jacket.append(skin('bow', CLOTH, rows, [[dim(SATIN, (0.7, 1.3, 1.5, 1.0)[i] * (0.6 if j == 2 else 1)) for j in range(5)] for i in range(4)], False, (at.x, at.y + 0.2, at.z)))
jacket.append(dye(ball('knot', CLOTH, (0, -0.092, 1.900), (0.012, 0.010, 0.013), 1), dim(SATIN, 1.3)))
# watch chain across the waistcoat, exactly level
chain = [body(a, 1.243 - 0.012 * (1 - (a / 0.42) ** 2), 0.014) for a in (lerp(-0.42, 0.42, k / 14) for k in range(15))]
brass.append(dye(tube('chain', METAL, chain, lambda t: 0.0030 + 0.0012 * (round(t * 14) % 2), 5), BRASS))

# ---- tails: two panels, pressed, to the hollow of the knee
tails = {}
for s in (-1, 1):
    rows, tints = [], []
    for i in range(9):
        v = i / 8
        row, tint = [], []
        for j in range(8):
            u = j / 7
            a = math.pi - s * lerp(-0.03, 1.12 - 0.50 * v ** 1.6, u)
            p = body(a, 1.275, 0.022)
            low = 0.690 - 0.030 * u ** 2 * v ** 3  # cut straight, a little shorter towards the side
            p.x += s * 0.022 * v * u
            p.y += 0.040 * ease(v) * (0.4 + 0.6 * sin(math.pi * u))
            p.z = 1.300 - low * v
            row.append(p)
            tint.append(cloth(COAL, COAL_LIGHT, COAL_DEEP, 0.44 + (0.35 if j in (0, 7) or i == 8 else 0), p))
        rows.append(row)
        tints.append(tint)
    tails[s] = [skin('tail', CLOTH, rows, tints, False, (0, -0.4, None))]


# ================================================================ the head: a horn, and nothing in it
AXIS = curve([(0, 0.004, 1.90), (0, 0.010, 1.985), (0, 0.004, 2.085), (0, -0.052, 2.165), (0, -0.160, 2.197), (0, -0.280, 2.199), (0, -0.395, 2.196)], 14)
walk_ = [0.0]
for a_, b_ in zip(AXIS, AXIS[1:]):
    walk_.append(walk_[-1] + (b_ - a_).length)
FLARE = [(0, 0.036), (0.18, 0.034), (0.34, 0.036), (0.48, 0.045), (0.60, 0.060), (0.70, 0.081), (0.78, 0.106), (0.85, 0.137), (0.91, 0.173), (0.96, 0.212), (1.0, 0.250)]


def horn_at(u):
    d = u * walk_[-1]
    i = next((i for i in range(len(walk_) - 1) if walk_[i + 1] >= d), len(walk_) - 2)
    t = (d - walk_[i]) / (walk_[i + 1] - walk_[i])
    way = (AXIS[min(i + 2, len(AXIS) - 1)] - AXIS[max(i - 1, 0)]).normalized()
    return AXIS[i].lerp(AXIS[i + 1], t), way


def horn(us, off, tone, mat, sides, caps=(False, False)):
    steps = []
    for u in us:
        c, way = horn_at(u)
        r = table(FLARE, u)[0] + off
        steps.append((c, way, r, r, (lambda a, p, u=u: tone(a, p, u))))
    return rings('horn', mat, steps, sides, caps)


def shine(a, p, u):
    c = mix(BRASS, BRASS_DEEP, 0.12 + 0.25 * noise.noise(p * 7))
    c = mix(c, BRASS_LIGHT, 0.55 * bell(u - 0.985, 0.02))
    return dim(c, 0.55) if u in (0.475, 0.735) else c


head = [horn((0.0, 0.08, 0.16, 0.24, 0.32, 0.40, 0.465, 0.475, 0.485, 0.56, 0.64, 0.725, 0.735, 0.745, 0.80, 0.85, 0.89, 0.93, 0.965, 1.0), 0.0, shine, METAL, 36)]
head.append(paint(tube('stem', METAL, [(0, 0.004, z) for z in (1.85, 1.915)], 0.0345, 12), lambda co, n: BRASS))  # it goes on inside the collar
inside = lambda a, p, u: mix(PITCH, srgb('#0c0703'), ease(u, 0.95, 1.0))
void = horn((1.0, 0.965, 0.93, 0.88, 0.82, 0.76, 0.70), -0.0035, inside, VOID, 36, (False, True))
head.append(void)
c_, way_ = horn_at(1.0)
rim_ = [c_ + way_ * 0.001 + (Vector((1, 0, 0)) * cos(a) + way_.cross(Vector((1, 0, 0))) * sin(a)) * 0.2505 for a in (k / 48 * TAU for k in range(48))]
head.append(paint(tube('rim', METAL, rim_, 0.0078, 7, closed=True), lambda co, n: mix(BRASS, BRASS_LIGHT, 0.45)))
for u, r, thick in ((0.195, 0.0405, 0.0065), (0.225, 0.0390, 0.0035), (0.475, 0.047, 0.0050)):  # ferrules
    c, way = horn_at(u)
    x = Vector((1, 0, 0))
    head.append(paint(tube('ferrule', METAL, [c + (x * cos(a) + way.cross(x) * sin(a)) * r for a in (k / 22 * TAU for k in range(22))], thick, 6, closed=True), lambda co, n: mix(BRASS, BRASS_LIGHT, 0.2)))


# ================================================================ gloves
def glove(s, flat):
    """A white glove. Built with the wrist at the origin, fingers along -Z, the back of the hand towards +X, the thumb in
    front (-Y); the caller turns it. `flat`: stretched to carry a tray; otherwise at rest."""
    parts = [ball('palm', CLOTH, (0, 0.002, -0.062), (0.0175, 0.041, 0.056), 2), ball('wrist', CLOTH, (0, 0, 0.004), (0.0235, 0.029, 0.034), 2)]
    for i in range(4):
        across = (-0.0315, -0.0105, 0.0105, 0.0305)[i]
        long = (0.088, 0.098, 0.092, 0.074)[i]
        fan = across * (0.75 if flat else 0.10)
        bend_ = 0.004 if flat else 0.020 + 0.004 * i
        root = Vector((0.0, across, -0.098 - 0.006 * (1 - abs(i - 1.4) / 1.6)))
        pts = [root + Vector((0, 0, 0.03)), root, root + Vector((-bend_ * 0.5, fan * 0.5, -long * 0.5)), root + Vector((-bend_ * 1.9, fan, -long * 0.97))]
        r = (0.0112, 0.0116, 0.0112, 0.0098)[i]
        parts.append(tube('finger', CLOTH, curve(pts, 4), lambda t, r=r: r * (1.06 - 0.24 * t), 7))
        parts.append(ball('tip', CLOTH, pts[-1], r * 0.86, 1))
    out = -0.062 if flat else -0.046
    pts = [Vector((-0.002, -0.018, -0.020)), Vector((-0.008, -0.036, -0.052)), Vector((-0.012, out, -0.086)), Vector((-0.012, out - 0.004, -0.116))]
    parts.append(tube('thumb', CLOTH, curve(pts, 4), lambda t: 0.0142 - 0.0036 * t, 7))
    parts.append(ball('tip', CLOTH, pts[-1], 0.0106, 1))
    hand = fuse(parts, 'glove', 0.0052, 2, 900)
    creases = (-0.024, 0.0, 0.024)

    def shade(co, n):
        k = 1.0
        if n.x > 0.3 and -0.098 < co.z < -0.040:  # three seams on the back of the hand
            k -= 0.40 * max(bell(co.y - q, 0.0028) for q in (-0.018, 0.001, 0.020))
        k -= 0.35 * bell(co.z - 0.018, 0.006)
        return dim(LINEN, k)
    paint(hand, shade)
    if s < 0:
        pass
    return hand


# ================================================================ arms
def sleeve(points, r0, r1, sides=14, n=8, cuff=True):
    path = even(points, n)
    steps = []
    for i, p in enumerate(path):
        t = i / (n - 1)
        way = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        r = lerp(r0, r1, ease(t))
        steps.append((p, way, r * 0.94, r, (lambda a, q, t=t: cloth(COAL, COAL_LIGHT, COAL_DEEP, 0.46 + 0.10 * sin(a * 2 + t * 4), q))))
    return steps


def arm(s):
    """Gives shoulder, elbow, wrist and the parts of upper arm and forearm."""
    carries = s > 0
    sh, el, wr = side_of(SHOULDER, s), side_of(ELBOW, s), TRAY_WRIST.copy() if carries else side_of(WRIST, s)
    down = (el - sh).normalized()
    upper = sleeve([sh + Vector((-s * 0.012, 0, 0.018)), sh.lerp(el, 0.3), sh.lerp(el, 0.65), el + down * 0.010], 0.066, 0.053)
    c, way, rx, ry, color = upper[0]
    upper.insert(0, (sh + Vector((-s * 0.034, 0, 0.044)), way, 0.026, 0.034, color))  # the top of the shoulder is round
    upper.insert(1, (sh + Vector((-s * 0.024, 0, 0.035)), way, 0.049, 0.055, color))
    high = [rings('upper', CLOTH, upper, 14)]
    along = (wr - el).normalized()
    fore = sleeve([el - along * 0.012, el.lerp(wr, 0.35), el.lerp(wr, 0.7), wr - along * 0.030], 0.053, 0.042)
    ref = (0, 1, 0) if not carries else (1, 0, 0)
    c, way, rx, ry, color = fore[-1]
    edge = cloth(COAL, COAL_LIGHT, COAL_DEEP, 0.95)
    end = wr - along * 0.030
    fore += [(end + along * 0.001, along, 0.0415, 0.0425, edge), (end, along, 0.036, 0.037, COAL_DEEP)]
    low = [rings('fore', CLOTH, fore, 14), ball('elbow', CLOTH, el, 0.0525, 2)]
    paint(low[1], lambda co, n: cloth(COAL, COAL_LIGHT, COAL_DEEP, 0.46, co))
    cuff = [(end - along * 0.02, along, 0.0335, 0.0345, dim(LINEN, 0.5)), (end + along * 0.004, along, 0.0350, 0.0360, LINEN), (end + along * 0.020, along, 0.0355, 0.0365, LINEN), (end + along * 0.021, along, 0.0315, 0.0325, dim(LINEN, 0.7)), (end + along * 0.004, along, 0.028, 0.029, dim(LINEN, 0.35))]
    low.append(rings('cuff', CLOTH, cuff, 14))
    for q in (0.030, 0.052):  # two small buttons at each cuff
        b = lathe('button', METAL, [(0.0075, -0.001), (0.006, 0.0035), (0.0001, 0.005)], 7)
        outer = Vector((s, 0, 0)) if not carries else Vector((1, 0, 0))
        aim(b, end - along * q + outer * 0.0405 + Vector((0, 0.012 if not carries else 0, 0 if not carries else -0.008)), outer)
        low.append(dye(b, BRASS))
    hand = glove(s, carries)
    if carries:  # palm up, fingers forward, thumb outward
        turn = Matrix((Vector((0, 0, -1)), Vector((-1, 0, 0)), Vector((0, 1, 0)))).transposed().to_4x4()  # back of the hand down, thumb towards +x
        move([hand], Matrix.Translation(wr + Vector((0, 0, 0.004))) @ turn)
    else:  # thumb in front, palm to his thigh
        turn = Matrix.Diagonal((s, 1, 1, 1))
        move([hand], Matrix.Translation(wr) @ along.to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(0, 4, 'Z') @ turn if False else Matrix.Translation(wr) @ Matrix.Rotation(math.radians(-6), 4, 'X') @ turn)
    low.append(hand)
    return sh, el, wr, high, low


# ================================================================ legs
def leg(s):
    hip, knee, ankle = (side_of(v, s) for v in (HIP, KNEE, ANKLE))

    def tone(k):
        def f(a, p):  # pressed: one sharp crease in front and one behind; satin braid outside
            crease = bell(abs(cos(a + math.pi / 2)) - 0, 0.16) if False else bell(abs(sin(a)) - 1, 0.10)
            braid = cos(a) * s > 0.93
            return dim(SATIN_LIGHT, 0.55) if braid else cloth(GREY, GREY_LIGHT, GREY_DEEP, 0.42 + 0.50 * crease + k, p)
        return f

    def cut(p, way, r, k=0.0, deep=1.0):
        return p, way, r, r * deep, tone(k)

    def crease(steps, sides=16):
        o = rings('leg', CLOTH, steps, sides)
        return o
    down = knee - hip
    thigh = [cut(hip.lerp(knee, t), down, r) for t, r in ((-0.10, 0.060), (-0.04, 0.074), (0.06, 0.0815), (0.30, 0.080), (0.60, 0.074), (0.88, 0.0685), (1.0, 0.066), (1.05, 0.058))]
    low = ankle - knee
    end = 0.945
    shin = [cut(knee.lerp(ankle, t), low, r, k) for t, r, k in ((-0.05, 0.058, 0), (0.0, 0.0655, 0), (0.12, 0.0665, 0), (0.40, 0.0655, 0), (0.70, 0.065, 0), (0.80, 0.067, -0.12), (0.87, 0.070, 0.05), (end, 0.0765, 0.25))]
    at = knee.lerp(ankle, end)
    shin += [(at + Vector((0, 0, 0.001)), low, 0.062, 0.062, GREY_DEEP), (at + Vector((0, 0, 0.05)), low, 0.050, 0.050, PITCH)]
    legs_ = crease(thigh), crease(shin)
    for o in legs_:  # the crease itself
        for v in o.data.vertices:
            c = hip.lerp(knee, clamp((hip.z - v.co.z) / (hip.z - knee.z))) if o is legs_[0] else knee.lerp(ankle, clamp((knee.z - v.co.z) / (knee.z - ankle.z)))
            dx, dy = v.co.x - c.x, v.co.y - c.y
            r = math.hypot(dx, dy)
            if r > 0.03:
                q = abs(dy) / r
                v.co.y = c.y + dy * (1 + 0.13 * bell(q - 1, 0.05))
                v.co.x = c.x + dx * 0.93
        o.data.update()
    # the shoe
    base = Vector((ankle.x, ankle.y, 0))
    cuts = [(0.088, 0.027, 0.056, 0), (0.076, 0.038, 0.086, 0), (0.030, 0.042, 0.100, 0), (-0.030, 0.041, 0.092, 0.010), (-0.085, 0.046, 0.074, 0.006), (-0.140, 0.050, 0.060, 0), (-0.190, 0.046, 0.052, 0.001), (-0.226, 0.034, 0.044, 0.006), (-0.246, 0.018, 0.034, 0.010), (-0.252, 0.006, 0.026, 0.012)]
    rows, tints = [], []
    for dy, w, h, z in cuts:
        ring = [(-0.90, 0.0), (-1.0, 0.16), (-1.0, 0.36), (-0.80, 0.74), (-0.42, 0.95), (0, 1.0), (0.42, 0.95), (0.80, 0.74), (1.0, 0.36), (1.0, 0.16), (0.90, 0.0)]
        rows.append([base + Vector((u * w + s * 0.008 * bell(dy + 0.13, 0.08), dy, z + v * (h - z))) for u, v in ring])
        tint = []
        for u, v in ring:
            k = 0.18 + 0.55 * bell(dy + 0.200, 0.030) * bell(u, 0.6) + 0.25 * bell(dy - 0.05, 0.03) * bell(abs(u) - 0.8, 0.3)
            if abs(dy + 0.140) < 0.003:
                k = 0.0  # the seam of the toe cap
            tint.append(dim(POLISH, 0.7) if v < 0.2 else mix(POLISH, POLISH_LIGHT, k))
        tints.append(tint)
    shoe = [skin('shoe', LEATHER, rows, tints, True, tuple(base + Vector((0, -0.08, 0.04))), (True, True))]
    shoe.append(rings('ankle', LEATHER, [(base + Vector((0, 0.012, z)), (0, 0, 1), rx, ry, dim(POLISH, 0.9)) for z, rx, ry in ((0.060, 0.034, 0.050), (0.135, 0.032, 0.040))], 10))
    return hip, knee, ankle, [legs_[0]], [legs_[1]], shoe


# ================================================================ tray, bell and napkin
def tray():
    at = TRAY
    top = [(0.0001, 0.0), (0.060, 0.0), (0.118, 0.0), (0.122, 0.0015), (0.126, 0.0), (0.150, 0.0015), (0.166, 0.011), (0.171, 0.0145), (0.1745, 0.0125), (0.168, 0.006), (0.150, -0.0045), (0.070, -0.006), (0.0001, -0.006)]
    dish = outward(lathe('tray', METAL, top, 36, at))
    paint(dish, lambda co, n: mix(SILVER, SILVER_DEEP, 0.55 * bell(math.hypot(co.x - at.x, co.y - at.y) - 0.122, 0.003) + (0.5 if n.z < -0.3 else 0.05) + 0.12 * noise.noise(co * 20)))
    spot = at + Vector((0.055, -0.045, 0.0012))
    form = [(0.0001, 0.066), (0.012, 0.064), (0.021, 0.056), (0.025, 0.040), (0.029, 0.022), (0.036, 0.008), (0.0405, 0.0), (0.0385, 0.0), (0.030, 0.012), (0.0001, 0.020)]
    ringer = outward(lathe('bell', METAL, form, 20, spot))
    paint(ringer, lambda co, n: mix(BRASS, BRASS_LIGHT, 0.8 * bell(co.z - spot.z - 0.003, 0.003)))
    grip = outward(lathe('grip', CLOTH, [(0.0001, 0.062), (0.007, 0.064), (0.0055, 0.074), (0.0095, 0.092), (0.0095, 0.108), (0.0055, 0.120), (0.0001, 0.123)], 10, spot))
    dye(grip, srgb('#15100d'))
    out = [dish, ringer, grip]
    # the napkin: folded three times, its corner turned over
    base = at + Vector((-0.058, 0.030, 0.0015))
    turn = Matrix.Rotation(math.radians(24), 3, 'Z')
    for i, (w, d, z0, z1) in enumerate(((0.128, 0.092, 0.000, 0.0055), (0.125, 0.089, 0.0060, 0.0115), (0.122, 0.086, 0.0120, 0.0175))):
        o = box('napkin', CLOTH, (w, d, z1 - z0), (0, 0, (z0 + z1) / 2), bevel=0.0018, segments=1, smooth=True)
        move([o], Matrix.Translation(base) @ turn.to_4x4())
        out.append(dye(o, dim(LINEN, 0.98 - 0.05 * i), 0.05))
    flap = [[Vector((lerp(-0.061, 0.061, u), lerp(-0.043, lerp(-0.043, 0.043, 1 - abs(2 * u - 1)), v), 0.0178 + 0.0045 * (1 - v))) for v in (0, 0.5, 1)] for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
    o = skin('flap', CLOTH, [[base + turn @ p for p in row] for row in flap], [[dim(LINEN, 1.0 if j < 2 else 0.62) for j in range(3)] for _ in flap], False, tuple(base - Vector((0, 0, 1))))
    out.append(o)
    return out


arms, legs = {s: arm(s) for s in (-1, 1)}, {s: leg(s) for s in (-1, 1)}
service = tray()
everything = jacket + brass + tails[-1] + tails[1] + head + service + [o for v in arms.values() for p in v[3:] for o in p] + [o for v in legs.values() for p in v[3:] for o in p]
bake_ao(everything, 18, 0.16, 0.42, 1.0)
for o in seat:  # no shadow is painted on it: it has to have the colour of the legs
    paint(o, lambda co, n: 1.0)
for o in (void,):  # black stays black
    paint(o, lambda co, n: 1.0)

# ================================================================ nodes
node('root', (0, 0, 0), [])
node('pelvis', (0, 0, 1.235), seat, 'root')
node('spine', WAIST, [], 'pelvis')
node('body', WAIST, jacket + brass, 'spine')
node('head', NECK, head, 'spine')
NAMES = {-1: 'right', 1: 'left'}  # his own left and right
for s_, side_ in NAMES.items():
    sh_, el_, wr_, high_, low_ = arms[s_]
    node(f'{side_}Arm', sh_, high_, 'spine')
    node(f'{side_}Forearm', el_, low_, f'{side_}Arm')
    hip_, knee_, ankle_, thigh_, shin_, shoe_ = legs[s_]
    node(f'{side_}Leg', hip_, thigh_, 'pelvis')
    node(f'{side_}Shin', knee_, shin_, f'{side_}Leg')
    node(f'{side_}Foot', ankle_, shoe_, f'{side_}Shin')
    node(f'{side_}Tail', (s_ * 0.075, 0.100, 1.285), tails[s_], 'body')
node('tray', TRAY, service, 'leftForearm')
HANDS = {s: (arms[s][0], arms[s][1], arms[s][2]) for s in (-1, 1)}
LEGS = {s: (legs[s][0], legs[s][1], legs[s][2]) for s in (-1, 1)}
PELVIS = Vector((0, 0, 1.235))

# ================================================================ movement
REST = dict(hips=(0, 0, 0), sway=(0, 0, 0), lean=(0, 0, 0), horn=(0, 0, 0), size=(1,), out=(0, 0, 0),
            carry=(0, 0, 0), tilt=(0, 0, 0), hand=(-0.030, 0.158, 1.300), elbow=(-0.75, 0.65, -0.1), roll=(0,),
            left=(0.0, 0.0, 0), right=(0.0, 0.0, 0), wag=(0, 0))
BEHIND = dict(hand=(-0.045, 0.156, 1.315), elbow=(-0.80, 0.60, 0.0), roll=(-155,))
STAND = {**REST, **BEHIND}
FRONT = dict(hand=(-0.075, -0.215, 1.375), elbow=(-1.0, 0.25, -0.35), roll=(0,))      # laid across the waistcoat
SHOW = dict(hand=(-0.420, -0.330, 1.360), elbow=(-0.6, 0.6, -0.6), roll=(-70,))        # "This way, please."


def pose(q, angles):
    """One picture. Shoes: (forward/back of the flat sole, height, pitch), measured from where he stands."""
    q = {**STAND, **q}
    out = {}
    pelvis, turn_p = PELVIS + Vector(q['hips']), turned(q['sway'])
    out['pelvis'] = {'l': q['hips'], 'r': q['sway']}
    waist = pelvis + turn_p @ (WAIST - PELVIS)
    turn_s = turned(q['lean'])                     # in the room, not against the hips: he keeps his back straight
    out['spine'] = {'r': angles('spine', turn_p.transposed() @ turn_s)}
    neck = waist + turn_s @ (NECK - WAIST)
    out['head'] = {'l': tuple(turn_s.transposed() @ Vector(q['out'])), 'r': angles('head', turn_s.transposed() @ turned(q['horn'])), 's': (q['size'][0],) * 3}
    for s, side in NAMES.items():
        a, b, c = HANDS[s]
        start_ = waist + turn_s @ (a - WAIST)
        if s > 0:  # the tray keeps its place in front of him and its height
            target = waist + turned((0, 0, q['lean'][2])) @ (c - WAIST + Vector(q['carry'])) + (turn_s @ Vector((0, 0, 0.45)) - Vector((0, 0, 0.45))) * 0.55
            r1, r2 = reach(start_, a, b, c, target, (0.55, 0.75, -0.35), 'left hand')
        else:
            target = waist + turn_s @ (Vector(q['hand']) - WAIST)
            r1, r2 = reach(start_, a, b, c, target, turn_s @ Vector(q['elbow']), 'right hand')
            r2 = r2 @ Matrix.Rotation(math.radians(q['roll'][0]), 3, (c - b).normalized())
        out[f'{side}Arm'] = {'r': angles(f'{side}Arm', turn_s.transposed() @ r1)}
        out[f'{side}Forearm'] = {'r': angles(f'{side}Forearm', r1.transposed() @ r2)}
        if s > 0:
            out['tray'] = {'r': angles('tray', r2.transposed() @ turned((q['tilt'][0], q['tilt'][1], q['lean'][2] + q['tilt'][2])))}
        a, b, c = LEGS[s]
        y, z, pitch = q[side]
        r1, r2 = reach(pelvis + turn_p @ (a - PELVIS), a, b, c, Vector((c.x, y + c.y, z + c.z)), (0.02 * s, -1, 0), side + ' foot')
        out[f'{side}Leg'] = {'r': angles(f'{side}Leg', turn_p.transposed() @ r1)}
        out[f'{side}Shin'] = {'r': angles(f'{side}Shin', r1.transposed() @ r2)}
        out[f'{side}Foot'] = {'r': angles(f'{side}Foot', r2.transposed() @ turned((pitch, 0, 0)))}
        way = r1 @ Vector((0, 0, -1))
        back = math.degrees(math.atan2(way.y, -way.z))     # how far this leg is behind him
        low = r2 @ Vector((0, 0, -1))
        calf = math.degrees(math.atan2((r1 @ (b - a) * 1.0 + low * 0.10).y, -(r1 @ (b - a) + low * 0.10).z))
        hang = q['wag'][0 if s > 0 else 1] + 3.0 * math.log(1 + math.exp(clamp((max(back, calf) + 3) / 3.0, -20, 20)))
        out[f'{side}Tail'] = {'r': angles(f'{side}Tail', turn_s.transposed() @ turned((hang, 0, 0)))}
    return out


def spin(p, deg):
    a = math.radians(deg)
    return p.y * cos(a) - p.z * sin(a), p.y * sin(a) + p.z * cos(a)


ROLL = math.degrees(math.atan2(TIP.z - BALL.z, BALL.y - TIP.y))


def on_floor(y, pitch):
    """Where the ankle is, against its resting place, when the shoe stands at y and rolls back on its heel (pitch < 0) or
    forward over its toe."""
    e = HEEL if pitch < 0 else BALL
    q = spin(e, min(pitch, ROLL))
    y, z = y + e.y - q[0], e.z - q[1]
    if pitch > ROLL:
        a, b = spin(TIP, ROLL), spin(TIP, pitch)
        y, z = y + a[0] - b[0], z + a[1] - b[1]
    return y, z, pitch


def step(phase, stride, stand, first, strike=15, push=44, lift=0.030):
    """One shoe of the walk. While it stands, the carpet carries it back at exactly the speed of the game."""
    phase %= 1.0

    def standing(u):
        pitch = -strike * (1 - u / 0.15) if u < 0.15 else push * ((u - 0.50) / 0.50) ** 1.7 if u > 0.50 else 0.0
        return on_floor(first + stride * stand * u, pitch)
    if phase <= stand:
        return standing(phase / stand)
    k = (phase - stand) / (1 - stand)
    (py, pz, a), (qy, qz, b) = standing(1.0), standing(0.0)
    drift = stride * (1 - stand) * 0.55
    h = (2 * k ** 3 - 3 * k * k + 1, k ** 3 - 2 * k * k + k, 3 * k * k - 2 * k ** 3, k ** 3 - k * k)
    y = h[0] * py + h[1] * drift + h[2] * qy + h[3] * drift
    pitch = lerp(a, b, ease(k, 0.0, 0.86))
    z = lerp(pz, qz, ease(k)) + lift * sin(math.pi * k)
    lowest = min(ANKLE.z + z + spin(e, pitch)[1] for e in (HEEL, BALL, TIP))
    return y, z + max(0, 0.016 * sin(math.pi * k) ** 0.6 - lowest), pitch


def going(stride, stand, first, lean, deep, bob, push):
    """Two strides in one clip. Only the legs work: back, tray and horn are carried."""
    def at(p, angles):  # p from 0 to 1 over the clip
        f = 2 * p
        a = f * TAU
        l, r = step(f, stride, stand, first, push=push), step(f + 0.5, stride, stand, first, push=push)
        z = -deep - bob * cos(2 * (a - 0.16))  # lowest while both shoes are down, then he rises over the one that stands
        x = 0.016 * sin(a + 0.15)
        slow = p * TAU
        return pose({
            'hips': (x, 0, z), 'sway': (0.0, -1.6 * sin(a), 5.0 * cos(a)), 'lean': (lean + 0.5 * cos(2 * a - 0.8), 0, -0.9 * cos(a)),
            'horn': (0.4 * cos(2 * a - 1.4), 0, 2.6 * sin(slow)), 'carry': (-x * 0.7, 0, -0.92 * (z + deep)), 'hand': (BEHIND['hand'][0] + 0.006 * sin(a), BEHIND['hand'][1], BEHIND['hand'][2]),
            'left': l, 'right': r, 'wag': (2.0 * sin(a + 0.5), -2.0 * sin(a + 0.5)),
        }, angles)
    return at


PROWL, CHARGE = 4.6, 5.0  # metres of one whole clip: two strides


def butler(stage):
    walk, haste = going(PROWL / 2, 0.545, -0.570, 0.0, 0.066, 0.044, 54), going(CHARGE / 2, 0.508, -0.590, 3.5, 0.090, 0.046, 58)
    play(stage, 'prowl', 4 / 3, lambda t, g: walk(t / (4 / 3), g), True)
    play(stage, 'charge', 16 / 15, lambda t, g: haste(t / (16 / 15), g), True)

    def swing(t, begins, ends, a, b, lift, pitch=0.0):
        """A shoe that is put down somewhere else: up first, then across, then down."""
        k = clamp((t - begins) / (ends - begins))
        y = lerp(a, b, ease(k, 0.10, 0.94))
        return y, lift * sin(math.pi * k) ** 0.75, pitch * sin(math.pi * k)

    # ---- he stops, heels together. Nothing moves but the horn.
    hear = between([
        (0.00, {**STAND, 'hips': (-0.008, 0.10, -0.040)}),
        (0.20, {'hips': (0.012, 0.03, -0.014)}),
        (0.38, {'hips': (0, 0, 0), 'horn': (0, 0, 0)}),
        (0.50, {'horn': (0, 0, 0)}),
        (0.86, {'horn': (0, 0, -58)}),
        (1.20, {'horn': (1, 0, -60)}),
        (1.36, {'horn': (0, 0, 42), 'lean': (0, 0, 0)}),            # it has heard something: the horn comes round at once
        (1.44, {'horn': (0, 0, 46), 'lean': (0, 0, 0)}),
        (1.70, {'horn': (3, 14, 47), 'lean': (3, 0, 5)}),           # and inclines itself, politely
        (2.00, {'horn': (3, 15, 47), 'lean': (3, 0, 5), 'hips': (0, 0, 0)}),
        (2.22, {'horn': (0, 0, 5), 'lean': (0, 0, 0), 'hips': (-0.012, -0.03, -0.012)}),
        (2.40, {'horn': (0, 0, 0), 'hips': (-0.008, -0.11, -0.036)})])

    def listen(t, g):
        q = hear(t)
        q['right'] = swing(t, 0.02, 0.36, 0.33, 0.0, 0.055, 6)
        if t < 0.10:  # the last push of the step he was in
            a, b = on_floor(0.33, 30 * (1 - t / 0.10)), q['right']
            q['right'] = (max(a[0], b[0]) if t < 0.04 else b[0], max(a[1], b[1]), max(a[2], b[2]))
        q['left'] = swing(t, 2.06, 2.40, 0.0, -0.32, 0.045, -6)
        return pose(q, g)
    play(stage, 'listen', 2.4, listen)
    # ---- "This way, please." The camera stands 2 m before him, 2.45 m high.
    size = 2.42
    please = between([
        (0.00, {**STAND}),
        (0.10, {'lean': (6, 0, 0), 'horn': (0, 0, 0), **FRONT}),
        (0.26, {'lean': (34, 0, 0), 'horn': (30, 0, 0), 'hips': (0, 0.07, -0.02), 'hand': FRONT['hand'], 'size': (1.0,)}),
        (0.33, {'lean': (36, 0, 0), 'horn': (33, 0, 0), 'hips': (0, 0.07, -0.02), 'hand': FRONT['hand'], 'elbow': FRONT['elbow'], 'roll': FRONT['roll']}),
        (0.45, {'lean': (24, 0, 0), 'horn': (-8, 0, 0), 'hips': (0, -0.30, -0.02), **SHOW, 'size': (1.22,)}),
        (0.62, {'lean': (17, 0, 0), 'horn': (0, 0, 0), 'hips': (0, -0.58, -0.09), 'size': (1.78,), 'hand': SHOW['hand']}),
        (0.72, {'lean': (17, 0, 0), 'horn': (0, 0, 0), 'hips': (0, -0.60, -0.09), 'size': (2.08,), 'hand': SHOW['hand']}),
        (0.85, {'lean': (18, 0, 0), 'hips': (0, -0.62, -0.09), 'size': (size,)})])
    mouth = horn_at(1.0)[0] - NECK

    def grab(t, g):
        q = please(t)
        q['left'], q['right'] = swing(t, 0.33, 0.57, 0.0, -0.78, 0.07, -10), on_floor(0, 46 * ease(t, 0.36, 0.60))
        # where the horn has to be: its rim closes round the picture
        k = ease(t, 0.58, 0.82)  # until then it stays in its collar, and he brings it with his whole body
        if k:
            turn = turned(q['lean'])
            neck = PELVIS + Vector(q['hips']) + (WAIST - PELVIS) + turn @ (NECK - WAIST)
            want = Vector((0, lerp(-1.40, -1.715, ease(t, 0.36, 0.85)), 2.45)) - turned(q['horn']) @ (mouth * q['size'][0])
            q['out'] = tuple((want - neck) * k)
        return pose(q, g)
    play(stage, 'grab', 0.85, grab)

    # ---- the sign on the door: he understands. One step back, a bow, and he stands there until you have gone.
    sorry = between([
        (0.00, {**STAND}),
        (0.12, {'lean': (-3, 0, 0), 'horn': (-5, 0, 0), 'tilt': (0, 0, 0), 'hips': (0, 0.02, 0)}),
        (0.34, {'lean': (0, 0, 0), 'horn': (0, 0, 0), 'hips': (0.010, 0.12, -0.022)}),
        (0.54, {'hips': (0, 0.20, -0.034), 'lean': (2, 0, 0), **BEHIND}),
        (0.80, {'lean': (16, 0, 0), 'horn': (16, 0, 0), 'hand': FRONT['hand'], 'elbow': FRONT['elbow'], 'roll': FRONT['roll'], 'hips': (0, 0.22, -0.036)}),
        (1.10, {'lean': (38, 0, 0), 'horn': (40, 0, 0), 'hips': (0, 0.24, -0.040), 'hand': FRONT['hand']}),
        (1.46, {'lean': (39, 0, 0), 'horn': (41, 0, 0), 'hips': (0, 0.24, -0.040), 'hand': FRONT['hand'], 'elbow': FRONT['elbow'], 'roll': FRONT['roll']}),
        (1.86, {'lean': (3, 0, 0), 'horn': (2, 0, 0), 'hips': (0, 0.19, -0.032)}),
        (2.02, {'lean': (0, 0, 0), 'horn': (0, 0, 0), 'hips': (0.008, 0.08, -0.018), **BEHIND}),
        (2.20, {'hips': (0, 0, 0)}),
        (2.40, {**STAND})])

    def banish(t, g):
        q = sorry(t)
        q['right'] = swing(t, 0.14, 0.50, 0.0, 0.34, 0.055, 8) if t < 1.2 else swing(t, 1.88, 2.24, 0.34, 0.0, 0.055, 8)
        return pose(q, g)
    play(stage, 'banish', 2.4, banish)


if __name__ == '__main__':
    export('figure', butler, lambda clip, name: name.endswith(('Leg', 'Shin', 'Foot', 'pelvis')))
