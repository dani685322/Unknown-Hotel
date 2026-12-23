"""The Vigil Chandelier, an original design for this hotel: tarnished brass grown together with flesh.
Its great eye has a keyhole for a pupil. Centred on that eye."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *

start(11)
R = random.Random(5)
brass = material('brass', '#c79a4e', 0.34, 0.45)
flesh = material('flesh', '#b8a2c0', 0.36)
wet = material('wet', '#ffffff', 0.06)
verdigris = material('glow-verdigris', '#1c7a62', 0.12, emit='#12d69a')
amber = material('glow-amber', '#a85a10', 0.12, emit='#ff6a08')

rad, V = math.radians, Vector


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def direction(theta, phi):
    """theta: degrees away from the gaze (-Y). phi: radians around it, 0 = +X, pi/2 = up."""
    t = rad(theta)
    return V((math.sin(t) * math.cos(phi), -math.cos(t), math.sin(t) * math.sin(phi)))


def colour(obj, cols):
    layer = obj.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for entry, c in zip(layer.data, cols):
        entry.color = (*c, 1)
    obj.data.color_attributes.active_color = layer
    return obj


# ---------------------------------------------------------------- eyeballs
WHITE, PINK, RAW = srgb('#eef6ff'), srgb('#dca0a0'), srgb('#7c1c20')
VEIN, VEIN_END, BLACK = srgb('#a01512'), srgb('#d8705c'), srgb('#030203')


def eyeball(name, radius, glow, iris, pupil, segs, veins, keyhole=False, seed=0):
    """One smooth ball, pupil and iris on a bulging cornea. The iris is dark with a ragged burning ring at the pupil."""
    rng = random.Random(seed)
    phis = [i / segs * math.tau - math.pi for i in range(segs)]
    length, w0, w1 = pupil * 2.35, pupil * 0.42, pupil * 1.05
    if keyhole:  # put vertices exactly on the corners of the keyhole
        side = math.atan2(w1, length)
        neck = math.acos(min(1, w0 * 1.45 / pupil))
        for want in (-math.pi / 2 - side, -math.pi / 2 + side, -neck, -math.pi + neck):
            k = min(range(segs), key=lambda i: abs(phis[i] - want))
            phis[k] = want

    def hole(phi):
        if not keyhole or math.sin(phi) >= -0.05:
            return pupil
        u, v = abs(math.cos(phi)), -math.sin(phi)
        lean = u - (w1 - w0) * v / length
        t = min(length / v, w0 / lean if lean > 1e-4 else 1e9)
        return max(pupil, t)
    dark, mid, pale = ((srgb('#04201b'), srgb('#1c6b58'), srgb('#7cc9a8')) if glow is verdigris else (srgb('#241003'), srgb('#7a3a08'), srgb('#d08a2c')))
    burn = [rng.uniform(0.16, 0.66) if i % 2 else rng.uniform(0.07, 0.17) for i in range(segs)]
    strand = [rng.random() for _ in range(segs)]

    rings, cols = [], []

    def ring(theta_of, col_of):
        rings.append([theta_of(i, p) for i, p in enumerate(phis)])
        cols.append([col_of(i, p) for i, p in enumerate(phis)])
    ring(lambda i, p: hole(p) * 0.96, lambda i, p: BLACK)
    ring(lambda i, p: hole(p), lambda i, p: BLACK)
    ring(lambda i, p: hole(p) + (iris - hole(p)) * burn[i], lambda i, p: mix(mid, pale, strand[i]))
    if keyhole:
        ring(lambda i, p: hole(p) + (iris - hole(p)) * 0.80, lambda i, p: mix(dark, mid, 0.3 + 0.7 * strand[i]))
    if keyhole:
        ring(lambda i, p: iris * 0.95, lambda i, p: mix(BLACK, dark, 0.6))
    ring(lambda i, p: iris * 1.0, lambda i, p: mix(BLACK, dark, 0.8))
    ring(lambda i, p: iris * 1.045, lambda i, p: mix(WHITE, PINK, 0.35))
    for theta, t in ((iris * 1.25, 0.0), (56, 0.15), (72, 0.5), (90, 0.7), (112, 1.0), (145, 1.0)) if keyhole else ((iris * 1.3, 0.0), (64, 0.3), (88, 0.7), (122, 1.0)):
        ring(lambda i, p: theta, lambda i, p: mix(mix(WHITE, PINK, t * 1.6), RAW, t * 0.55))

    def surface(theta, lift=0.0):
        k = max(0.0, 1 - (theta / (iris * 1.12)) ** 2)
        return radius * (1 + 0.085 * k ** 0.8 + lift)
    bm = bmesh.new()
    tint = [BLACK]
    front = bm.verts.new(direction(0, 0) * surface(0))
    grid = []
    for thetas, cs in zip(rings, cols):
        grid.append([bm.verts.new(direction(t, p) * surface(t)) for t, p in zip(thetas, phis)])
        tint += cs
    back = bm.verts.new((0, radius, 0))
    tint.append(RAW)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((front, grid[0][i], grid[0][j]))
        bm.faces.new((back, grid[-1][j], grid[-1][i]))
        for k, (a, b) in enumerate(zip(grid, grid[1:])):
            bm.faces.new((a[i], b[i], b[j], a[j])).material_index = 1 if k == 1 else 0

    def vein(theta, phi, width, goal, depth, heading=0.0):
        """A flat, crooked red thread that lies on the white and thins out towards the iris."""
        trail = []
        while theta > goal:
            trail.append((theta, phi))
            theta -= 6.5 if keyhole else 9
            heading = heading * 0.6 + rng.uniform(-6, 6)
            phi += rad(heading) / max(0.5, math.sin(rad(theta)))
        if len(trail) < 3:
            return
        previous = None
        for n, (t, p) in enumerate(trail):
            f = n / (len(trail) - 1)
            here = direction(t, p)
            ahead = direction(*trail[min(n + 1, len(trail) - 1)]) - direction(*trail[max(n - 1, 0)])
            across = here.cross(ahead).normalized() * width * (1.05 - f) * radius
            at = here * surface(t, 0.007 if keyhole else 0.012)
            pair = [bm.verts.new(at - across), bm.verts.new(at + across)]
            tint.extend([mix(VEIN, VEIN_END, f * 0.9)] * 2)
            if previous:
                bm.faces.new((previous[0], previous[1], pair[1], pair[0]))
            previous = pair
            if depth and 1 < n < len(trail) - 2 and rng.random() < (0.4 if keyhole else 0.25):
                vein(t, p, width * (1 - f) * 0.75, goal + rng.uniform(-2, 8), depth - 1, rng.choice((-1, 1)) * 14)
    for n in range(veins):
        vein(108, (n + rng.uniform(-0.35, 0.35)) / veins * math.tau, rng.uniform(0.020, 0.042), iris + rng.uniform(3, 15), 1)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median()) < 0:
            f.normal_flip()
    obj = add(name, bm, wet)
    obj.data.materials.append(glow)
    return colour(obj, tint)


# ---------------------------------------------------------------- flesh
def lids(name, centre, radius, side, up, down, segs, seat=None, reach=1.4, tilt=0, pulls=(), full=False, seed=0, tents=()):
    """
    A fleshy pod around an eye with an almond opening. Its inside never comes nearer than the bulge of the cornea, so
    the eye turns freely. `seat` is the direction in which the pod stretches into its cup.
    """
    lean = rad(tilt)

    def opening(phi):
        p = phi - lean
        u, v = abs(math.cos(p)), abs(math.sin(p))
        tall = up if math.sin(p) > 0 else down
        low, high = 0.0, 90.0
        for _ in range(24):
            t = (low + high) / 2
            low, high = (t, high) if t * v < tall * (1 - min(1, t * u / side) ** 1.9) else (low, t)
        for at, amount in pulls:
            gap = (phi - at + math.pi) % math.tau - math.pi
            low += amount * math.exp(-(gap / 0.17) ** 2)
        return low
    steps = [(16, 1.11), (1, 1.11), (0, 1.14), (3, 1.215), (10, 1.235), (15, 1.17), (23, 1.27)] if full else \
            [(12, 1.13), (0, 1.135), (3, 1.22), (11, 1.24), (17, 1.165), (27, 1.25)]
    bm = bmesh.new()
    tint, grid = [], []
    skin = [srgb('#6a1018'), srgb('#e0584e'), srgb('#ffc2b4'), srgb('#ffe0d2'), srgb('#d8a49c'), srgb('#6a3040'), srgb('#c0949a')]
    if not full:
        skin = [*skin[:2], *skin[3:]]
    def point(theta, phi, r, calm):
        d = direction(theta, phi)
        lump = noise.noise(d * 2.6 + V((seed * 7.1, 0, 0))) * (0.11 if full else 0.07) + noise.noise(d * 6 + V((0, seed * 3.3, 0))) * 0.05
        if r > 1.18:  # lips and folds of uneven thickness
            r += 0.045 * noise.noise(V((math.cos(phi) * 2.2, math.sin(phi) * 2.2, seed * 5.7 + r * 3)))
        if calm:
            r += 0.10 * max(0, math.sin(phi)) * math.exp(-((theta - opening(phi) - 13) / 12) ** 2)  # the heavy brow
        r += lump * calm
        for at, height, width in tents:  # skin stretched out to the brass like canvas
            gap = math.acos(max(-1, min(1, d.dot(at))))
            r += height * (0.65 * math.exp(-(gap / width) ** 2) + 0.35 * math.exp(-gap / width * 1.6)) * calm
        if seat:
            r += (reach - 1.2) * max(0.0, d.dot(seat)) ** 5 * min(1, calm + 0.2)
        return V(centre) + d * r * radius
    phis = [i / segs * math.tau for i in range(segs)]
    for k, (step, r) in enumerate(steps):
        calm = 0 if k < 3 else (0.5 if k < 5 else 1)
        grid.append([bm.verts.new(point(opening(p) + step, p, r, calm)) for p in phis])
        tint += [skin[k]] * segs
    for t, r in (((0.16, 1.27), (0.36, 1.25), (0.70, 1.18)) if full else ((0.40, 1.23), (0.76, 1.17))):
        grid.append([bm.verts.new(point((opening(p) + steps[-1][0]) * (1 - t) + 180 * t, p, r, 1)) for p in phis])
        tint += [mix(srgb('#a8707c'), srgb('#5c3244'), t)] * segs
    back = bm.verts.new(point(180, 0, 1.15, 1))
    tint.append(srgb('#5a2024'))
    for i in range(segs):
        j = (i + 1) % segs
        for a, b in zip(grid, grid[1:]):
            bm.faces.new((a[j], a[i], b[i], b[j]))
        bm.faces.new((back, grid[-1][j], grid[-1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    probe = grid[4][0]
    bm.normal_update()
    if probe.normal.dot(probe.co - V(centre)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    obj = colour(add(name, bm, flesh), tint)

    def bruise(co, n):
        q = co - V(centre)
        a = noise.fractal(q / radius * 2.2 + V((seed, 0, 0)), 1.0, 2.0, 3)
        b = noise.noise(q / radius * 5 + V((0, 4, seed)))
        return mix(mix((1, 1, 1), srgb('#94709c'), a * 1.6), srgb('#ff8f86'), b * 0.9)
    return paint(obj, bruise), opening


def sinew(points, thick, thin, sides=5, steps=5):
    """A tendon: broad where it grows out of the flesh, stretched thin at its end."""
    obj = tube('sinew', flesh, curve(points, steps), lambda t: thin + (thick - thin) * (1 - t) ** 1.8 + 0.12 * thick * math.sin(t * 17), sides)
    return paint(obj, lambda co, n: mix(srgb('#7c3c4a'), srgb('#e0aaa4'), 0.5 + 0.9 * noise.noise(co * 14)))


# ---------------------------------------------------------------- brass
def twist(points, radius, turns=3.0, lobes=3, depth=0.24):
    """A wrought bar twisted like barley sugar."""
    size = radius if callable(radius) else (lambda t: radius)
    pts = [V(p) for p in points]
    bm, rings, side, sides = bmesh.new(), [], None, lobes * 2
    for i, p in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = side or along.orthogonal().normalized()
        side = (side - along * side.dot(along)).normalized()
        up, t = along.cross(side), i / (len(pts) - 1)
        rings.append([bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * size(t) * (1 + (depth if k % 2 else -depth)))
                      for k, a in ((k, k / sides * math.tau + t * turns * math.tau) for k in range(sides))])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add('twist', bm, brass)


def aim(obj, loc, axis):
    """Turns an object made along +Z so that +Z points along `axis`, then moves it."""
    obj.data.transform(Matrix.Translation(loc) @ V(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return obj


def cup(centre, r, seat, seed):
    """A candle cup of brass leaves that clutch the pod: tall at the back and sides, low in front of the eye. Below it a drip pan."""
    rng = random.Random(seed)
    front = (V((0, -1, 0)) - seat * seat.dot(V((0, -1, 0)))).normalized()
    side = seat.cross(front)
    sides, bm, rows = 18, bmesh.new(), []
    tips = [rng.uniform(-6, 7) for _ in range(6)]

    def row(t, lift):
        out = []
        for k in range(sides):
            a = k / sides * math.tau
            low = (1 + math.cos(a)) / 2
            tall = (92 - 44 * low ** 1.4 + tips[k // 3]) if k % 3 == 1 else (52 - 16 * low)
            polar = rad(12 + (tall - 12) * t)
            d = seat * math.cos(polar) + (front * math.cos(a) + side * math.sin(a)) * math.sin(polar)
            out.append(bm.verts.new(centre + d * r * (1.33 + 0.24 * max(0, math.cos(polar)) ** 5 + lift + 0.10 * t ** 4)))
        return out
    rows = [row(0, 0), row(0.4, 0.03), row(0.72, 0.03), row(1, 0.02), row(0.72, -0.04)]
    for a, b in zip(rows, rows[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bm.normal_update()
    if rows[1][0].normal.dot(rows[1][0].co - centre) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    pan = lathe('pan', brass, [(r * 0.30, -1.50 * r), (r * 1.02, -1.60 * r), (r * 1.06, -1.66 * r), (r * 0.30, -1.74 * r), (r * 0.36, -1.90 * r)][::-1], 11)
    return [add('cup', bm, brass), aim(pan, centre, -seat)]


def scroll(start_at, heading, bend, size, thick, turns=1.35, steps=13):
    """A curl that winds into itself. `heading` and `bend` span the plane it lies in."""
    h, b = V(heading).normalized(), V(bend).normalized()
    centre, pts = V(start_at) + b * size, []
    for i in range(steps + 1):
        t = i / steps
        a, r = t * turns * math.tau, size * (1 - t) ** 0.8 + size * 0.10
        pts.append(centre + (-b * math.cos(a) + h * math.sin(a)) * r)
    return tube('scroll', brass, pts, lambda t: thick * (1 - 0.5 * t), 4)


def chain(points, link=0.074, thick=0.0095, sides=6, tube_sides=3):
    """Real links along a path."""
    path = [V(p) for p in points]
    walked, out, flip = 0.0, [], False
    for a, b in zip(path, path[1:]):
        gap = (b - a).length
        while walked <= gap and gap > 0:
            d = (b - a).normalized()
            at = a + d * walked
            ring = [(math.cos(k / sides * math.tau) * link * 0.40, 0, math.sin(k / sides * math.tau) * link * 0.68) for k in range(sides)]
            obj = tube('link', brass, ring, thick, tube_sides, closed=True)
            place(obj, rot=(0, 0, 90 * flip + R.uniform(-14, 14)))
            out.append(aim(obj, at, d))
            flip = not flip
            walked += link * 1.02
        walked -= gap
    return out


def swag(a, b, sag, steps=14):
    a, b = V(a), V(b)
    return [a.lerp(b, t) - V((0, 0, sag * 4 * t * (1 - t))) for t in (i / steps for i in range(steps + 1))]


ICE = (srgb('#e4f1ff'), srgb('#6d8fc0'))


def crystal(at, size, wide=0.20):
    """A cut drop on a small brass bead, hanging from `at`."""
    drop = lathe('crystal', wet, [(0.0001, -size), (size * wide, -size * 0.62), (size * wide * 0.5, -size * 0.14), (0.0001, 0)], 6, at, (R.uniform(-5, 5), R.uniform(-5, 5), R.uniform(0, 60)))
    sharpen(drop, 8)
    drop.data.polygons.foreach_set('use_smooth', [False] * len(drop.data.polygons))
    paint(drop, lambda co, n: mix(ICE[0], ICE[1], 0.5 + 0.9 * n.x + 0.3 * n.z))
    return [drop, lathe('bead', brass, [(0.0001, -0.012), (0.013, 0), (0.0001, 0.014)], 4, at)]


# ---------------------------------------------------------------- the build
frame, balls = [], []
BIG = 0.30
HOOKS = [rad(a) for a in (58, 127, 8, -57, -128)]
PULL = (5, 13, 4, 10, 3)
TENTS = [(90, 0.52, 0.24), (-88, 0.55, 0.26), (36, 0.46, 0.17), (148, 0.48, 0.20), (-24, 0.44, 0.17), (-152, 0.48, 0.19)]
pod, big_open = lids('lids0', (0, 0, 0), BIG, 74, 47, 41, 42, None, 1.2, -9, list(zip(HOOKS, PULL)), True, 3, [(V((math.cos(rad(a)), 0.12, math.sin(rad(a)))).normalized(), h, w) for a, h, w in TENTS])
frame.append(pod)
balls.append(((0, 0, 0), eyeball('ball0', BIG, amber, 38, 9.4, 60, 16, True, 4)))

# The hoop that holds the big eye, and the stem.
HOOP = 0.485


def hoop(a, lift=0.0):
    r = HOOP * (1 + 0.035 * math.sin(2 * a + 0.6) + 0.02 * math.sin(3 * a)) + lift
    return V((math.cos(a) * r, 0.05 + 0.03 * math.sin(a * 2), math.sin(a) * r * 1.04))


ring_points = [hoop(i / 34 * math.tau + math.pi / 2) for i in range(35)]
frame.append(twist(ring_points, 0.031, 7))
TOP, LOW = V((0.0, 0.06, 0.50)), V((0.0, 0.06, -0.50))
frame.append(lathe('stem', brass, [(0.001, 0.0), (0.055, 0.0), (0.085, 0.045), (0.05, 0.085), (0.028, 0.12), (0.03, 0.2), (0.062, 0.245), (0.062, 0.265), (0.024, 0.30), (0.02, 0.36), (0.035, 0.38), (0.001, 0.395)], 12, TOP - V((0, 0, 0.02))))
frame.append(lathe('finial', brass, [(0.001, -0.30), (0.02, -0.29), (0.034, -0.26), (0.018, -0.225), (0.045, -0.19), (0.095, -0.12), (0.10, -0.075), (0.06, -0.03), (0.075, 0.0), (0.05, 0.03), (0.001, 0.035)], 12, LOW))
frame += crystal(LOW + V((0, 0, -0.29)), 0.21, 0.24)
frame += chain([(0, 0.06, 0.865), (0.012, 0.06, 1.0)], 0.088, 0.012, 10, 5)

# Ribs behind the big eye carry the weight from stem to finial.
for x, y in ((-0.30, 0.34), (0.26, 0.38)):
    frame.append(twist(curve([TOP + V((0, 0.0, 0.03)), (x * 0.8, y * 0.8, 0.40), (x * 1.15, y * 1.15, 0.0), (x * 0.8, y * 0.85, -0.38), LOW], 4), 0.020, 3, 2, 0.12))

# Hooks that hold the lids of the big eye open.
for n, a in enumerate(HOOKS):
    edge = big_open(a)
    lid = [direction(edge + 26, a) * BIG * 1.42, direction(edge + 9, a) * BIG * 1.36, direction(edge - 2, a) * BIG * 1.25, direction(edge + 3, a) * BIG * 1.15]
    frame.append(tube('hook', brass, curve([hoop(a), *lid], 3), lambda t: 0.020 - 0.011 * t, 4))

# (centre, radius, colour, iris, pupil, opening, cup lean, kind)
EYES = [
    ((-0.810, -0.06, -0.110), 0.168, verdigris, 38, 12, (74, 50, 42), (-9, 4), 'low'),
    ((0.835, -0.10, -0.235), 0.138, amber, 38, 8, (72, 36, 44), (13, 3), 'low'),
    ((-0.430, -0.27, -0.600), 0.125, amber, 40, 15, (74, 54, 48), (-6, 8), 'low'),
    ((0.440, -0.25, -0.640), 0.158, verdigris, 37, 10, (72, 38, 46), (7, 6), 'low'),
    ((-0.600, 0.08, 0.400), 0.132, amber, 38, 7, (72, 44, 48), (-15, -4), 'high'),
    ((0.705, 0.04, 0.365), 0.160, amber, 39, 13, (73, 52, 42), (10, -3), 'high'),
    ((-0.015, -0.27, -0.870), 0.120, amber, 40, 9, (74, 54, 50), (4, 0), 'hang'),
    ((-0.225, -0.14, 0.700), 0.122, verdigris, 40, 14, (73, 42, 50), (-18, 10), 'top'),
]
SLANT = (14, -16, 6, -9, 21, -5, 0, -20)
ends = []
for n, (c, r, glow, iris, pupil, (side, up, down), (lean_x, lean_y), kind) in enumerate(EYES, 1):
    c = V(c)
    balls.append((tuple(c), eyeball(f'ball{n}', r, glow, iris, pupil, 28, 7, False, n)))
    if kind == 'hang':  # torn loose, dangling from its own nerve
        seat = V((0.1, 0.25, 1)).normalized()
        frame.append(lids(f'lids{n}', c, r, side, up, down, 18, seat, 1.75, 18, (), False, n)[0])
        root = LOW + V((0.05, 0.02, -0.08))
        frame.append(sinew([c + seat * r * 1.4, c + V((0.05, 0.08, 0.26)), root + V((0.03, 0, 0.03)), root + V((-0.09, 0.03, 0.05))], 0.05, 0.016, 6))
        continue
    seat = V((math.sin(rad(-lean_x)), math.sin(rad(-lean_y)), -1)).normalized()
    frame.append(lids(f'lids{n}', c, r, side, up, down, 18, seat, 1.46, SLANT[n - 1], (), False, n)[0])
    frame += cup(c, r, seat, n)
    base = c + seat * r * 1.9
    out = V((c.x, c.y, 0)).normalized()
    if kind == 'low':
        path = [LOW + V((0, 0, -0.04)), LOW.lerp(base, 0.30) + V((0, 0, -0.13 + 0.09 * (n > 2))), LOW.lerp(base, 0.72) + V((0, 0, -0.10 + 0.03 * (n > 2))), base - out * 0.035 + seat * 0.062, base - seat * 0.02]
    elif kind == 'high':
        path = [TOP + V((0, 0, 0.05)), TOP.lerp(base, 0.35) + V((0, 0, 0.09)), TOP.lerp(base, 0.80) + seat * 0.05, base + out * 0.03 + seat * 0.08, base - seat * 0.02]
    else:
        path = [TOP + V((0, 0, -0.02)), TOP.lerp(base, 0.5) + V((0, -0.02, -0.05)), base + seat * 0.04, base - seat * 0.02]
    line = curve(path, 4)
    frame.append(twist(line, lambda t: 0.040 - 0.017 * t, 3))
    ends.append((c, r, base, seat, line, kind))
    # Flesh creeps down over the cup and along the arm.
    if kind != 'top':
        # like wax down a candle
        front = (V((0, -1, 0)) - seat * seat.dot(V((0, -1, 0)))).normalized()
        across = seat.cross(front)
        for a in (R.uniform(48, 66), R.uniform(-125, -60))[n in (3, 5):]:
            a, fall = rad(a), R.uniform(0.15, 1.05)
            o = front * math.cos(a) + across * math.sin(a)
            lip = c + (seat * 0.57 + o * 1.17) * r
            run = [c + (seat * 0.10 + o * 1.215) * r, lip, c + (seat * 0.92 + o * 1.27) * r + V((0, 0, -0.1 * r)), c + (seat * 1.0 + o * 1.28) * r + V((0, 0, -fall * r))]
            drip = tube('drip', flesh, curve(run, 2), lambda t: r * (0.012 + 0.13 * math.sin(t / 0.55 * 2.8) if t < 0.55 else 0.055 + 0.08 * math.sin((t - 0.55) / 0.45 * 2.7)), 5)
            frame.append(paint(drip, lambda co, n: mix(srgb('#f0c0b8'), srgb('#c07c80'), 0.5 + noise.noise(co * 12))))
        curl = line[len(line) // 2]
        heading = (line[len(line) // 2 + 1] - line[len(line) // 2 - 1]).normalized()
        if n in (1, 2, 4):
            frame.append(scroll(curl, heading, V((0, 0, -1 if kind == 'high' else 1)), 0.055 + 0.02 * R.random(), 0.013))
        for a in (R.uniform(200, 240), R.uniform(300, 340)):
            spot = c + seat * r * 1.66 + V((math.cos(rad(a)), math.sin(rad(a)), 0)) * r * 0.90
            frame += crystal(spot, R.uniform(0.10, 0.22))

# Where the stretched skin meets the hoop it winds around the brass.
for angle, _, _ in TENTS[2:]:
    a, coil = rad(angle), []
    d = V((math.cos(a), 0, math.sin(a)))
    for k in range(9):
        w = a + (k - 4) * 0.045
        o = V((math.cos(w), 0, math.sin(w)))
        coil.append(hoop(w) + (o * math.cos(k * 1.7 + math.pi) + V((0, -1, 0)) * math.sin(k * 1.7 + math.pi)) * 0.036)
    frame.append(tube('coil', flesh, coil, lambda t: 0.009 + 0.018 * math.sin(math.pi * t), 5))
    paint(frame[-1], srgb('#b8828a') and (lambda co, n: srgb('#b8828a')))
# Swags of chain, one of them torn.
crown = TOP + V((0, 0, 0.225))
for i, sag in ((4, 0.10), (5, 0.12)):
    c, r, base, seat, line, kind = ends[i]
    frame += chain(swag(crown, c + V((0, 0.03, r * 1.40)), sag))
frame += chain([ends[5][2] + V((0, 0, 0)), ends[5][2] + V((0.01, 0, -0.30))])

# ---------------------------------------------------------------- colour
GREEN, SOOT = srgb('#6f9a86'), srgb('#4a3a2c')


def tarnish(co, n):
    patch = noise.fractal(co * 5.5, 1.0, 2.0, 3)
    base = mix((1.0, 0.95, 0.85), SOOT, 0.35 + patch * 0.9)
    return mix(base, GREEN, (noise.noise(co * 8 + V((9, 0, 0))) - 0.18) * 2.2 + max(0, -n.z) * 0.15)


for obj in frame:
    if obj.data.materials[0] == brass:
        paint(obj, tarnish)
bake_ao(frame + [place(b, c) for c, b in balls], 18, 0.35, 0.16, 1.2)

tally = {}
for o in frame:
    key = o.name.split('.')[0].rstrip('0123456789')
    tally[key] = tally.get(key, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TALLY MODEL', tally, 'balls', sum(len(p.vertices) - 2 for _, o in balls for p in o.data.polygons))
def shell(obj):
    return BVHTree.FromPolygons([v.co for v in obj.data.vertices], [tuple(p.vertices) for p in obj.data.polygons])


for n, (_, b) in enumerate(balls):
    touching = [o.name for o in frame if shell(b).overlap(shell(o))]
    if touching:
        print('TOUCH MODEL', n, touching)
pivot('frame', (0, 0, 0), frame)
for n, (c, b) in enumerate(balls):
    pivot(f'eye_{n}', c, [b])
for o in bpy.data.objects:
    if o.type == 'MESH':
        pass
# Every eye must be able to turn 50 degrees without touching its lids, cup or hooks.
bpy.context.view_layer.update()


def tree(obj, turn=Matrix()):
    move = obj.matrix_world @ turn
    return BVHTree.FromPolygons([move @ v.co for v in obj.data.vertices], [tuple(p.vertices) for p in obj.data.polygons])


still = tree(bpy.data.objects['frame_mesh'])
for n in range(len(balls)):
    ball_mesh = bpy.data.objects[f'eye_{n}_mesh']
    hits = {(x, z): len(tree(ball_mesh, Matrix.Rotation(rad(z), 4, 'Z') @ Matrix.Rotation(rad(x), 4, 'X')).overlap(still)) for x, z in ((0, 0), (0, 50), (0, -50), (50, 0), (-50, 0), (35, 35), (-35, 35), (35, -35), (-35, -35))}
    print('CLEARANCE MODEL', n, 'touching:', {k: v for k, v in hits.items() if v} or 'nothing')
if os.environ.get('TURN'):
    for n in range(len(balls)):
        bpy.data.objects[f'eye_{n}'].rotation_euler = (0, 0, rad(float(os.environ['TURN'])))
if os.environ.get('LOOK'):  # one large picture for checking details
    turn, tilt = map(int, os.environ['LOOK'].split(','))
    finish('eyes', (('look', turn, tilt),), 1500)
else:
    finish('eyes', size=760)
