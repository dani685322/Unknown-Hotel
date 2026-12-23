"""The Lodger (file: hide.glb): he has lived in this wardrobe since before you came. An original resident of this hotel.

Coats on a rail, and two sleeves among them that are not empty: clean white cotton gloves, of quite ordinary length, with
a shirt cuff and a gold link. Nobody looks out from between the coats. He knocks, he holds out a hand for the rent, and
if he does not get it he holds the door for you.

    blender --background --factory-startup --threads 3 --python blender/lodger.py -- make check pictures

The model hangs on the camera: your eye is the origin and you look along +Y (away from the model's front). The coats
hang left and right, the middle stays open. He knocks on the wooden post between the two doors of the wardrobe.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade_kit import *

NAME = 'hide'
LENGTHS = {'knock': 1.2, 'ask': 1.6, 'hold': 1.0}
LOOPS = ('ask',)
SIDE = {-1: 'left', 1: 'right'}
NODES = ['root', 'coats_left', 'coats_right', 'post'] + [f'{k}_{s}' for s in ('left', 'right') for k in ('arm', 'fore', 'hand', 'fingers', 'tips')]
SHOULDER = {s: V((s * 0.470, 0.800, 0.060)) for s in (-1, 1)}
ELBOW = {s: V((s * 0.455, 0.740, -0.225)) for s in (-1, 1)}
WRIST = {s: V((s * 0.430, 0.600, -0.440)) for s in (-1, 1)}
KNUCKLE, JOINT = 0.098, 0.047              # from the wrist to the knuckles, from there to the middle joints
POST = V((-0.075, 0.700, 0.0))
KNOCKS = (0.46, 0.66, 0.86)
BLACK = srgb('#060506')


def hand_frame(f, p, s):
    """How a hand lies: f where the fingers point, p where the palm looks. At rest it hangs down, palm to you."""
    f = V(f).normalized()
    p = V(p)
    p = (p - f * p.dot(f)).normalized()
    m = lambda f, p: Matrix((p.cross(f) * s, f, p)).transposed()
    return m(f, p) @ m(V((0, 0, -1)), V((0, -1, 0))).transposed()


def build():
    begin(8)
    cloth, trim = white('cloth', 0.92), white('trim', 0.38, 0.30)
    WOOD, WOOD2, GOLD, OLD = srgb('#8a5a34'), srgb('#3a2214'), srgb('#e2ab4c'), srgb('#74501f')
    LINEN, FOLD, STITCH = srgb('#fbf8f0'), srgb('#b9b3a6'), srgb('#8f897c')

    def woven(color, p, light=0.0):
        k = noise.fractal(p * 9, 1, 2, 2) * 0.55 + noise.noise(V((p.x * 60, p.y * 60, p.z * 7))) * 0.30
        return mix(color, dim(color, 0.32), 0.42 + k - light)

    # ---- one coat on its hanger, built round the origin (the middle of its shoulders), its front looking to -Y
    def coat(color, wide=0.215, long=1.05, seed=0.0, collar=None, buttons=0, check_=None, sleeves=(-1, 1), fine=True):
        n, m = (26, 15) if fine else (16, 9)
        rows = []
        for i in range(m):
            t = i / (m - 1)
            z = -long * t ** 1.15
            if i == 0:
                w, d = 0.070, 0.045
            else:
                w = wide * table([(0, 0.55), (0.03, 0.86), (0.08, 1.0), (0.45, 0.86), (1, 1.10)], t)
                d = table([(0, 0.055), (0.05, 0.085), (0.45, 0.080), (1, 0.120)], t)
            row = []
            for k in range(n):
                a = k / n * TAU
                fold = (0.016 + 0.018 * t) * ease(t, 0.10, 0.5) * sin(a * 6 + seed + 1.4 * sin(t * 4 + seed))
                gap = 0.030 * bell((a + math.pi) % TAU - math.pi, 0.16) * ease(t, 0.12, 0.25)
                x, y = sin(a) * (w + fold), -cos(a) * (d + fold) + gap
                row.append(V((x, y, z - 0.055 * (abs(sin(a)) * w / wide) ** 1.6 * (1 - ease(t, 0.2, 0.6)) + 0.02 * noise.noise(V((a, seed, 0))) * t)))
            rows.append(row)

        def tone(i, j, p):
            a = j / n * TAU
            t = i / (m - 1)
            valley = 0.5 + 0.5 * sin(a * 6 + seed + 1.4 * sin(t * 4 + seed))
            c = woven(color, p + V((seed, 0, 0)), 0.30 * valley * ease(t, 0.1, 0.4) + 0.05)
            if check_ and (math.floor((p.x + 5) * 26) + math.floor((p.z + 5) * 20)) % 2:
                c = mix(c, check_, 0.35)
            return mix(c, BLACK, 0.55 * bell((a + math.pi) % TAU - math.pi, 0.10) * ease(t, 0.15, 0.25))
        out = [sheet('coat', cloth, rows, tone, (0, 0, 1), wrap=True)]
        if sum(f.normal.dot(V((f.center.x, f.center.y, 0))) * f.area for f in out[0].data.polygons) < 0:
            out[0].data.flip_normals()
        for s in (-1, 1):  # lapels, and the collar round an empty neck
            lap = [[V((s * lerp(0.012, inner + 0.075 * w, u), -0.088 - 0.016 * sin(u * math.pi) - 0.004, z + 0.03 * u)) for u in (0, 0.35, 0.7, 1)] for z, inner, w in ((-0.060, 0.030, 0.75), (-0.130, 0.024, 1.15), (-0.170, 0.020, 0.80), (-0.250, 0.014, 0.65), (-0.340, 0.010, 0.10))]
            out.append(sheet('lapel', cloth, lap, lambda i, j, p: mix(woven(collar or color, p, 0.35), BLACK, 0.45 * (j == 3)), (0, -1, 0)))
        ring = [V((sin(a) * 0.072, -cos(a) * 0.060 + 0.004, -0.012 - 0.030 * (cos(a) > 0) * cos(a))) for a in (lerp(0.35, TAU - 0.35, k / 12) for k in range(13))]
        out.append(limb('collar', cloth, ring, lambda t, a: (0.030, 0.012), lambda t, a, p: woven(collar or color, p * 1.4, 0.25), 7, ref=(0, 0, 1), caps=(True, True)))
        for s in sleeves:
            path = even([(s * wide * 0.80, 0.0, -0.055), (s * wide * 1.10, -0.004, -0.17), (s * wide * 1.13, -0.018, -0.36), (s * wide * 1.06, -0.050, -0.585)], 10 if fine else 6)
            out.append(limb('sleeve', cloth, path, lambda t, a: tuple(q * (1 + 0.10 * sin(t * 24 + sin(a) * 1.6 + seed)) for q in (lerp(0.058, 0.043, t), lerp(0.050, 0.036, t))), lambda t, a, p: mix(woven(color, p + V((seed, 1, 0)), 0.25 * sin(t * 24 + sin(a) * 1.6 + seed) + 0.1), BLACK, 0.9 * (t > 0.97)), 9 if fine else 7, caps=(True, True)))
        for k in range(buttons):
            for s in (-1, 1):
                out.append(dye(lathe('button', cloth, [(0.012, 0), (0.010, 0.005), (0.004, 0.003), (0, 0.003)], 7, (s * 0.050, -0.094 + 0.004 * k, -0.36 - 0.085 * k), (90, 0, 0)), srgb('#c79a50') if k % 2 == 0 or True else BLACK, 0.4, 90))
        # hanger: a wooden bow and a hook that ends on the rail
        out.append(paint(limb('hanger', trim, even([(-wide * 0.86, 0.01, -0.052), (-0.06, 0.01, 0.004), (0.06, 0.01, 0.004), (wide * 0.86, 0.01, -0.052)], 9), lambda t, a: (0.013, 0.008), lambda t, a, p: (1, 1, 1), 6, ref=(0, 0, 1), caps=(True, True)), lambda co, n_: mix(WOOD, WOOD2, 0.4 + noise.noise(co * 30))))
        out.append(dye(tube('hook', trim, [(0, 0.01, 0.0), (0, 0.01, 0.055), (0.018, 0.01, 0.075), (0.024, 0.01, 0.100), (0.012, 0.01, 0.122), (-0.008, 0.01, 0.122), (-0.020, 0.01, 0.106)], 0.0035, 4), GOLD, 0.5, 60))
        return out
    RAIL = 0.545
    TOP = RAIL - 0.122 + 0.010

    def hung(parts, x, y, yaw, down=0.0):
        return move(parts, Matrix.Translation((x, y, TOP - down)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'))
    NAVY, OLIVE, CAMEL, WINE, GREY, BOTTLE, PLUM = (srgb(c) for c in ('#435878', '#7c8054', '#c09a6a', '#8c3a48', '#8c8c92', '#3c6152', '#6c4a62'))
    groups = {-1: [], 1: []}
    # they hang sideways on the rail, as coats do; those at the edge of the gap have been pushed a little open
    for s, row in ((-1, ((-0.475, 0.800, 52, NAVY, dict(seed=0.4, buttons=4, sleeves=(1,)), 0.0), (-0.645, 0.700, 66, CAMEL, dict(seed=2.0, collar=srgb('#4a2f22'), buttons=3), 0.02), (-0.840, 0.640, 74, WINE, dict(seed=3.3), 0.03), (-0.620, 1.080, 40, GREY, dict(seed=4.1, fine=False), 0.0), (-0.350, 1.130, 24, BOTTLE, dict(seed=5.5, fine=False), 0.0))),
                   (1, ((0.475, 0.800, -52, BOTTLE, dict(seed=1.2, buttons=4, collar=srgb('#2a1c16'), sleeves=(-1,)), 0.0), (0.640, 0.710, -68, GREY, dict(seed=2.7, check_=srgb('#b0a890')), 0.02), (0.835, 0.640, -76, OLIVE, dict(seed=3.9, buttons=3), 0.03), (0.610, 1.080, -42, PLUM, dict(seed=4.8, fine=False), 0.0), (0.360, 1.140, -22, CAMEL, dict(seed=6.1, fine=False), 0.0)))):
        for x, y, yaw, color, how, down in row:
            groups[s] += hung(coat(color, **how), x, y, yaw, down)
        rail = cone('rail', trim, 0.013, 0.013, 0.95, (s * 0.72, 0.80, RAIL), (0, 90, 0), 9)
        groups[s].append(paint(rail, lambda co, n_: mix(GOLD, OLD, 0.4 + noise.noise(co * 12))))
        groups[s].append(dye(ball('knob', trim, (s * 0.240, 0.80, RAIL), 0.021, 2), GOLD, 0.4, 40))
    # ---- the post between the two doors of the wardrobe
    xs, zs = (-0.027, -0.020, -0.010, 0.010, 0.020, 0.027), [lerp(-0.95, 0.75, i / 16) for i in range(17)]
    depth = {-0.027: 0.004, -0.020: -0.010, -0.010: -0.016, 0.010: -0.016, 0.020: -0.010, 0.027: 0.004}
    grain = lambda i, j, p: mix(WOOD, WOOD2, 0.35 + 0.8 * noise.noise(V((p.x * 120, 0, p.z * 3))) + 0.35 * (j in (0, 5)))
    post = [sheet('post', trim, [[POST + V((x, depth[x], z)) for x in xs] for z in zs], grain, (0, -1, 0)), paint(box('back', trim, (0.054, 0.030, 1.70), POST + V((0, 0.019, -0.10))), lambda co, n_: WOOD2)]
    for z in (-0.28, 0.30):
        post.append(paint(box('plate', trim, (0.020, 0.003, 0.09), POST + V((0, -0.0175, z)), bevel=0.001, segments=1), lambda co, n_: mix(GOLD, OLD, 0.3)))

    # ---- arms: dark sleeves, a white cuff with a gold link, a white glove
    parts = {}
    for s in (-1, 1):
        color = NAVY if s < 0 else BOTTLE
        a, b, c = SHOULDER[s], ELBOW[s], WRIST[s]
        creased = lambda q, seed: (lambda t, r: tuple(k * (1 + 0.09 * sin(t * q + sin(r) * 1.7 + seed)) for k in (1, 0.88)))
        c1, c2 = creased(20, 1.0), creased(24, 2.0)
        dark = lambda q, seed: (lambda t, r, p: woven(color, p + V((seed, 0, 0)), 0.28 * sin(t * q + sin(r) * 1.7 + seed) + 0.12))
        d1, d2 = dark(20, 1.0), dark(24, 2.0)
        upper = [limb('upper', cloth, even([a.lerp(b, -0.10), a.lerp(b, 0.5) + V((s * 0.006, 0, 0)), b.lerp(a, -0.06)], 12), lambda t, r: tuple(k * table([(0, 0.060), (0.3, 0.066), (1, 0.053)], t) for k in c1(t, r)), d1, 12, caps=(True, True)), paint(ball('elbow', cloth, b, 0.0535, 2), lambda co, n_: woven(color, co, 0.1))]
        way = (c - b).normalized()
        fore = [limb('fore', cloth, even([b.lerp(c, -0.05), b.lerp(c, 0.45), b.lerp(c, 0.80)], 12), lambda t, r: tuple(k * lerp(0.053, 0.043, t) for k in c2(t, r)), d2, 12, caps=(True, False)),
                limb('hem', cloth, [b.lerp(c, q) for q in (0.76, 0.765, 0.835, 0.837, 0.78)], lambda t, r: (0.043, 0.0475, 0.0480, 0.0425, 0.036)[round(t * 4)], lambda t, r, p: mix(woven(color, p, 0.35), BLACK, 0.8 * (t > 0.9)), 14, caps=(False, True)),
                limb('cuff', cloth, [b.lerp(c, q) for q in (0.80, 0.905, 0.915, 0.915, 0.86)], lambda t, r: (0.0375, 0.0385, 0.0370, 0.0335, 0.030)[round(t * 4)], lambda t, r, p: LINEN if t < 0.8 else FOLD, 14, caps=(False, True)),
                limb('wrist', cloth, [b.lerp(c, 0.86), b.lerp(c, 0.97), c + way * 0.012], lambda t, r: (0.0275, 0.022), lambda t, r, p: mix(LINEN, FOLD, 0.35), 12, caps=(False, True))]
        link = b.lerp(c, 0.868) + V((s * 0.0385, -0.004, 0))
        fore.append(dye(ball('link', trim, link, 0.0065, 1), GOLD))
        for k in range(3):
            fore.append(dye(aim(lathe('button', cloth, [(0.0070, 0), (0.0055, 0.004), (0, 0.004)], 7), b.lerp(c, 0.70 - 0.055 * k) + V((s * 0.044, -0.010, 0)), (s, -0.2, 0)), srgb('#c79a50'), 0.4, 90))
        # the glove: hanging down, palm to you (-Y), thumb outwards. Clay, then three stitched points on its back
        K = lambda x, y, z: c + V((s * x, y, z))
        clay = [ball('g', cloth, K(0.002, 0.003, -0.060), (0.0400, 0.0165, 0.0480), 3), ball('g', cloth, K(-0.004, 0.002, -0.086), (0.0415, 0.0140, 0.0190), 3), ball('g', cloth, K(0.022, -0.007, -0.040), (0.0205, 0.0170, 0.0300), 3),
                limb('g', cloth, [K(0, 0, 0.012), K(0.001, 0.001, -0.020), K(0.002, 0.002, -0.050)], lambda t, r: (0.0285 + 0.006 * t, 0.0205), lambda t, r, p: LINEN, 12, caps=(True, True)),
                limb('g', cloth, even([K(0.020, -0.006, -0.030), K(0.043, -0.012, -0.056), K(0.055, -0.017, -0.082), K(0.057, -0.022, -0.108)], 9), lambda t, r: table([(0, 0.0150), (0.5, 0.0118), (0.9, 0.0104), (1, 0.0070)], t), lambda t, r, p: LINEN, 9, caps=(True, True))]
        palm = fuse(clay, 'glove', 0.0036, 3, 1100)
        if 'Col' in palm.data.color_attributes:
            palm.data.color_attributes.remove(palm.data.color_attributes['Col'])

        def cotton(co, n_):
            q = co - c
            k = 0.20 + 0.55 * noise.fractal(co * 55, 1, 2, 2) + 0.30 * bell(q.z + 0.012, 0.006) * (0.5 + 0.5 * sin(q.x * 900))
            col = mix(LINEN, FOLD, k)
            if n_.y > 0.3:  # the three points
                for x in (-0.020, 0.0, 0.020):
                    col = mix(col, STITCH, 0.85 * bell(q.x * s - x, 0.0016) * ease(-q.z, 0.022, 0.030) * (1 - ease(-q.z, 0.078, 0.086)))
            return col
        paint(palm, cotton)
        first, second = [], []
        for k, (x, long, thick) in enumerate(((0.0275, 0.070, 0.0098), (0.0085, 0.079, 0.0102), (-0.0110, 0.073, 0.0098), (-0.0295, 0.058, 0.0086))):
            fan = -0.05 * (x - 0.0) / 0.03
            r0, r1, r2 = K(x, 0.002, -KNUCKLE + 0.012 + (0.004 if k == 3 else 0)), K(x * 1.05, 0.000, -KNUCKLE - JOINT * (1 if k < 3 else 0.86)), K(x * 1.09 - fan * 0.02 * 0, -0.007, -KNUCKLE - JOINT - long * 0.62)
            soft = lambda t, r, p: mix(LINEN, FOLD, 0.18 + 0.5 * noise.fractal(p * 60, 1, 2, 2))
            first.append(limb('finger', cloth, even([r0, r0.lerp(r1, 0.5) + V((0, 0.001, 0)), r1, r1 + (r1 - r0).normalized() * 0.004], 7), lambda t, r, q=thick: q * table([(0, 1.10), (0.4, 0.98), (0.88, 1.0), (1, 0.92)], t), soft, 9, caps=(True, True)))
            second.append(limb('tip', cloth, even([r1 - (r2 - r1).normalized() * 0.003, r1.lerp(r2, 0.45) + V((0, 0.0012, 0)), r2.lerp(r1, 0.12), r2], 9), lambda t, r, q=thick: q * table([(0, 1.0), (0.3, 0.95), (0.45, 0.97), (0.8, 0.84), (0.92, 0.66), (1, 0.28)], t), soft, 9, caps=(True, True)))
        parts[s] = upper, fore, [palm], first, second
    bake_ao(groups[-1] + groups[1], 12, 0.16, 0.24, 1.15)
    bake_ao(post, 8, 0.05, 0.6, 1.0)
    for s in (-1, 1):
        upper, fore, palm, first, second = parts[s]
        bake_ao(upper + fore + palm, 14, 0.05, 0.50, 1.0)
        for k in range(4):  # each finger by itself, or its joint would be a dark ring
            bake_ao([first[k]], 8, 0.02, 0.8, 1.0)
            bake_ao([second[k]], 8, 0.02, 0.8, 1.0)
            for o in (first[k], second[k]):  # darker towards the neighbours, not at the joint
                paint(o, lambda co, n_: 1 - 0.30 * abs(n_.x) ** 2)
    print('SIZE', {'coats': [count(groups[s]) for s in (-1, 1)], 'arm': [count(p) for p in parts[1]]})
    for s in (-1, 1):
        n = SIDE[s]
        node(f'coats_{n}', (s * 0.72, 0.80, RAIL), groups[s])
        upper, fore, palm, first, second = parts[s]
        node(f'arm_{n}', SHOULDER[s], upper)
        node(f'fore_{n}', ELBOW[s], fore, f'arm_{n}')
        node(f'hand_{n}', WRIST[s], palm, f'fore_{n}')
        node(f'fingers_{n}', WRIST[s] + V((0, 0.002, -KNUCKLE)), first, f'hand_{n}')
        node(f'tips_{n}', WRIST[s] + V((0, 0.000, -KNUCKLE - JOINT)), second, f'fingers_{n}')
    node('post', POST, post)


def clips(stage):
    ANG = Angles()
    HANGS = dict(f=(0, -0.05, -1), p=(0, -1, 0))

    def arm(out, s, at, f, p, curl=(12, 16), slide=(0, 0, 0), pole=None):
        """at: the wrist; f, p: how the hand lies; curl: knuckles and middle joints in degrees."""
        n = SIDE[s]
        top = SHOULDER[s] + V(slide)
        r1, r2 = reach(top, SHOULDER[s], ELBOW[s], WRIST[s], V(at), pole or V((s * 0.55, 0.25, -1.0)))
        h = hand_frame(f, p, s)
        out[f'arm_{n}'] = {'l': tuple(slide), 'r': ANG(f'arm_{n}', r1)}
        out[f'fore_{n}'] = {'r': ANG(f'fore_{n}', r1.transposed() @ r2)}
        out[f'hand_{n}'] = {'r': ANG(f'hand_{n}', r2.transposed() @ h)}
        out[f'fingers_{n}'] = {'r': (-curl[0], 0, 0)}
        out[f'tips_{n}'] = {'r': (-curl[1], 0, 0)}

    def coats(out, t, come=0.0, sway=1.0, part=0.0):
        """come: 1 = still out of sight at both sides; part: pushed further apart."""
        for s in (-1, 1):
            out[f'coats_{SIDE[s]}'] = {'l': (s * (0.95 * come + 0.10 * part), 0, 0), 'r': (0.8 * sway * sin(t * 2 + s), s * (7 * come * (1 - come) * 4 + 1.5 * part) + 0.7 * sway * sin(t + s * 0.8), 0)}

    def play_(name, f):
        ANG.before.clear()
        baked(stage, name, LENGTHS[name], lambda i, t: f(t))
    away = lambda s: V((s * 0.430, 0.640, -0.430))
    # ---- knock. The coats slide in, a glove comes out from between them and raps on the wood, three times
    raise_ = V((-0.225, 0.545, 0.010))
    rap = between([(0.0, {'at': tuple(away(-1)), 'w': (0.0,)}), (0.16, {'at': tuple(away(-1)), 'w': (0.0,)}), (0.36, {'at': tuple(raise_), 'w': (1.0,)}), (0.94, {'at': tuple(raise_), 'w': (1.0,)}), (1.2, {'at': (-0.355, 0.60, -0.36), 'w': (0.15,)})])
    open_ = between([(0.0, {'at': tuple(away(1)), 'w': (0.0,)}), (0.88, {'at': tuple(away(1)), 'w': (0.0,)}), (1.2, {'at': (0.165, 0.470, -0.215), 'w': (0.85,)})])
    ASK = dict(f=(-0.22, -0.92, 0.10), p=(-0.12, 0.10, 1.0))

    def turned_to(w, a, b):
        return V(a).lerp(V(b), w)

    def knock(t):
        out = {}
        come = 1 - ease(t, 0.0, 0.24)
        coats(out, t * TAU / 1.6, come)
        out['post'] = {'l': (-1.05 * (1 - ease(t, 0.0, 0.22)), 0, 0), 'r': (0, 0, 0)}
        q = rap(t)
        hit = max(bell(t - k, 0.030) for k in KNOCKS)
        back = max(bell(t - k + 0.075, 0.045) for k in KNOCKS) * (1 - hit)
        w = q['w'][0]
        out['post']['l'] = (out['post']['l'][0] + 0.0025 * hit, 0.004 * hit, 0)
        # the wrist does the work: back, and against the wood with the knuckles
        at = V(q['at']) + V((0.042 * hit - 0.030 * back, 0.012 * hit, 0.004 * back)) * w
        f = turned_to(w, HANGS['f'], (0.90, 0.36 - 0.20 * back, 0.12 + 0.50 * back - 0.16 * hit))
        p = turned_to(w, HANGS['p'], (0.10, -0.55, -0.80))
        arm(out, -1, at, f, p, (12 + 66 * w, 16 + 74 * w), (-0.55 * come, 0, 0))
        o = open_(t)
        k = ease(t, 0.90, 1.2)
        arm(out, 1, o['at'], turned_to(k, HANGS['f'], ASK['f']), turned_to(k, (0, -1, 0), ASK['p']), (12 - 4 * k, 16 - 4 * k), (0.55 * come, 0, 0))
        return out
    play_('knock', knock)

    # ---- ask: an open hand. Now and then the fingers close a little, as they do when one has been waiting
    def ask(t):
        a = t / 1.6 * TAU
        out = {'post': {}}
        coats(out, 0)
        for s in (-1, 1):
            out[f'coats_{SIDE[s]}'] = {'r': (0.8 * sin(a + s), 0.7 * sin(a + s * 0.8), 0)}
        please = bell(t - 0.52, 0.09) + 0.8 * bell(t - 0.80, 0.09)
        arm(out, 1, V((0.125, 0.440, -0.185)) + V((0.004 * sin(a), -0.012 * sin(a - 0.5) - 0.012 * please, 0.007 * sin(a) + 0.010 * please)), V(ASK['f']) + V((0.03 * sin(a), 0, 0.05 * sin(a - 0.8) + 0.05 * please)), V(ASK['p']) + V((0.05 * sin(a + 0.6), 0, 0)), (7 + 3 * sin(a) + 17 * please, 10 + 3 * sin(a) + 20 * please))
        arm(out, -1, V((-0.375, 0.610, -0.395)) + V((0, 0.004 * sin(a), 0.003 * sin(a))), HANGS['f'], (0.25, -1, 0), (16 + 2 * sin(a), 20))
        return out
    play_('ask', ask)

    # ---- hold: one glove lays itself flat on the door and pushes it open, the other shows you the way out
    push = between([(0.0, {'at': (-0.375, 0.610, -0.395), 'w': (0.0,), 'go': (0.0,)}), (0.30, {'at': (-0.120, 0.555, -0.115), 'w': (1.0,), 'go': (0.0,)}), (0.40, {'at': (-0.120, 0.570, -0.115), 'w': (1.0,), 'go': (0.03,)}), (0.86, {'at': (-0.330, 0.905, -0.105), 'w': (1.0,), 'go': (1.0,)}), (1.0, {'at': (-0.335, 0.905, -0.105), 'w': (1.0,), 'go': (1.0,)})])
    show = between([(0.0, {'at': (0.125, 0.440, -0.185), 'k': (0.0,)}), (0.34, {'at': (0.215, 0.470, -0.250), 'k': (0.1,)}), (0.80, {'at': (0.235, 0.660, -0.165), 'k': (1.0,)}), (1.0, {'at': (0.240, 0.675, -0.170), 'k': (1.0,)})])

    def hold(t):
        out = {}
        q, o = push(t), show(t)
        w, go, k = q['w'][0], q['go'][0], o['k'][0]
        coats(out, 0, 0, 0, go * 0.6)
        for s in (-1, 1):
            out[f'coats_{SIDE[s]}']['r'] = (0.8 * sin(s) + 1.5 * go * sin(t * 9), out[f'coats_{SIDE[s]}']['r'][1] + 0.7 * sin(s * 0.8), 0)
        out['post'] = {'l': (-0.215 * go, 0.330 * go, 0), 'r': (0, 0, 58 * go)}
        arm(out, -1, q['at'], turned_to(w, HANGS['f'], (0.24 - 0.30 * go, 0.10, 1.0)), turned_to(w, (0.25, -1, 0), (-0.28 * go, 1.0, 0.06)), (16 - 8 * w - 6 * bell(t - 0.36, 0.05), 20 - 12 * w), (0, 0.12 * go, 0), V((-1.0, 0.0, -0.55)))
        arm(out, 1, o['at'], turned_to(k, ASK['f'], (-0.42, 0.88, 0.06)), turned_to(k, ASK['p'], (-0.30, -0.10, 1.0)), (8 + 6 * k, 12), (0, 0, 0))
        return out
    play_('hold', hold)


def pictures(which):
    st = Studio(NAME)
    st.lamp((0.10, -0.25, 0.30), '#ffc890', 7, 0.04)
    st.lamp((-0.45, -0.15, -0.10), '#ffb878', 3.5, 0.04)
    st.lamp((0.2, 2.0, 0.7), '#7f98ff', 10, 0.10)
    if 'views' in which:
        st.show('ask', 0.2)
        a = st.shot((0, 0, 0), (0, 1, 0), 24, 620, 620, 16)
        b = st.shot((-0.10, 0.10, 0.10), (0.18, 0.42, -0.19), 40, 620, 620, 16)
        st.show('knock', 0.46)
        c = st.shot((0.10, 0.12, 0.04), (-0.13, 0.62, 0.0), 40, 620, 620, 16)
        st.show('hold', 0.9)
        d = st.shot((0, 0, 0), (0, 1, 0), 24, 620, 620, 16)
        st.save([[a, b, c, d]], 'lodger-views')
    if 'moves' in which:
        eye, look = (0, 0, 0), (0, 1, 0)
        rows = [st.strip('knock', 1.2, eye, look, 20, when=[0.06, 0.2, 0.385, 0.46, 0.585, 0.66, 0.86, 1.2]), st.strip('ask', 1.6, eye, look, 20, loop=True), st.strip('hold', 1.0, eye, look, 20)]
        st.save(rows, 'lodger-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.001)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 500)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
