"""Three small frights, original designs of this hotel:

    creeper   a wreath of pale leaves and white blossoms on the floor of the winter garden, until somebody steps into it
    occupied  a wardrobe that is taken already: two gloved hands, two tired eyes, and the doors pulled shut
    watcher   whoever stands outside the window when lightning strikes, in three poses

    blender --background --factory-startup --python blender/frights.py -- [names] [pictures] [assemble]

`names`: any of the three (default: all). `pictures` renders them, `assemble` puts the finished scenes into
scenes/frights.blend. The tools (limb, sheet, spikes, play, between ...) are those of small_ones.py.
"""
import json
import os
import struct
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from small_ones import *
import small_ones

PARTS = os.path.join(tempfile.gettempdir(), 'frights_parts')
FOLDER = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
FPS = moves.FPS


def smooth_path(joints, r, knuckle=1.10, bone=0.88, tip=0.62):
    """A finger: rounded bends, thicker at the joints. Returns points, radii and how deep in a crease each ring lies."""
    pts, size, crease = [joints[0]], [r * knuckle], [0.3]
    last = len(joints) - 1
    for k in range(last):
        a, b = joints[k], joints[k + 1]
        fall = 1 - 0.07 * k
        pts.append(a.lerp(b, 0.5))
        size.append(r * bone * fall)
        crease.append(0.0)
        if k < last - 1:
            c = joints[k + 2]
            pts += [b.lerp(a, 0.20), b + (b - a.lerp(c, 0.5)) * 0.06, b.lerp(c, 0.20)]
            size += [r * knuckle * 0.95 * fall, r * knuckle * fall, r * knuckle * 0.93 * fall]
            crease += [0.45, 0.9, 0.45]
    a, b = joints[-2], joints[-1]
    pts += [a.lerp(b, 0.86), b]
    size += [r * 0.80, r * tip * 0.62]
    crease += [0.0, 0.1]
    return pts, size, crease


# ================================================================ CREEPER
TENDRILS = 6
FLAT_Y, FLAT_Z = 0.58, 0.25  # a tendril is stored lying down; standing up it is stretched back to its full shape


def creeper():
    begin(23)
    wax = white('wax', 0.38)
    wax.use_backface_culling = False  # leaves are single sheets
    glow = material('glow-blossom', '#d8d6a0', 0.5, emit='#4a4e26')
    PALE, MILK, SAGE, DEEP = srgb('#d6e6cf'), srgb('#f4f6e6'), srgb('#9dbb9c'), srgb('#4c6650')
    PLUM, BLOOD, BONE = srgb('#54203c'), srgb('#8e2a3c'), srgb('#f3e8cc')
    PETAL, SHADE = srgb('#fdfbf6'), srgb('#d4d0e2')
    OUT, TOP = 0.470, 0.108

    def leaf(at, way, long, wide, arch, fold=0.22, twist=0.0, tone=0.0, off=0.0):
        """A waxy leaf: pale skin, milk-white rib, a thin plum edge. `way` is its heading on the floor in radians."""
        at = Vector(at)
        rows = []
        ahead, side = Vector((cos(way), sin(way), 0)), Vector((-sin(way), cos(way), 0))
        for i in range(7):
            t = i / 6
            w = wide * 0.5 * sin(math.pi * min(1.0, 0.06 + t * 0.94) ** 0.72) ** 0.85 * (1 if i < 6 else 0.05)
            c = at + ahead * long * t + side * (twist * long * t * t) + Vector((0, 0, arch * sin(math.pi * (0.12 + 0.80 * t))))
            row = []
            for u in (-1, 0, 1):
                p = c + side * (u * w) + Vector((0, 0, abs(u) * w * fold + 0.004 * sin(i * 2.3 + u)))
                p.z = clamp(p.z, 0.006, TOP - (0.026 if off else 0.004))
                far = math.hypot(p.x + off, p.y)  # off: how far from the middle of the wreath this leaf's own zero is
                if far > OUT:
                    p.x, p.y = (p.x + off) * OUT / far - off, p.y * OUT / far
                row.append(p)
            rows.append(row)

        def shade(i, j, p):
            c = mix(PALE, SAGE, 0.35 + tone + 0.5 * noise.noise(p * 16))
            c = mix(c, MILK, 0.85 if j == 1 else 0.0)
            c = mix(c, DEEP, 0.55 * (i == 0))
            return mix(c, PLUM, (0.42 if j != 1 else 0.1) * ease(i / 6, 0.55, 1.0))
        return sheet('leaf', wax, rows, shade, (0, 0, 1))

    def blossom(at, size, lean=(0, 0), turn=0.0):
        """Five petals, just too long and a little hooked, round a dim heart."""
        petals = []
        for k in range(5):
            a = turn + k / 5 * TAU
            ahead, side = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
            rows = []
            for t, w, z in ((0.10, 0.10, 0.10), (0.45, 0.33, 0.24), (0.78, 0.27, 0.20), (1.08, 0.03, 0.02)):
                rows.append([ahead * size * t + side * (u * w * size) + Vector((0, 0, size * (z + 0.10 * abs(u) + 0.03 * sin(k * 2.1)))) for u in (-1, 0, 1)])
            petals.append(sheet('petal', wax, rows, lambda i, j, p: mix(mix(PETAL, SHADE, 0.10 + 0.25 * (j == 1)), (BLOOD, SAGE, PETAL, SHADE)[i], (0.55, 0.06, 0.0, 0.45)[i]), (0, 0, 1)))
        petals.append(spikes('stamen', wax, [((0, 0, size * 0.12), Vector((cos(a) * 0.30, sin(a) * 0.30, 0.55)) * size, size * 0.035) for a in (turn + 0.5 + k / 4 * TAU for k in range(4))], BLOOD, BONE))
        heart = lathe('heart', glow, [(size * 0.19, size * 0.10), (size * 0.13, size * 0.24), (0, size * 0.29)], 6)
        turn_ = Matrix.Translation(at) @ Matrix.Rotation(lean[0], 4, 'X') @ Matrix.Rotation(lean[1], 4, 'Y')
        return move(petals, turn_), move([heart], turn_)

    # ---- the wreath: roots that came up through the joints round one tile, leaves all swept the same way
    ring, hearts = [], []
    for k in range(4):
        a, b = (Vector((cos(q) * 0.44, sin(q) * 0.44, 0)) for q in (k * TAU / 4, (k + 1) * TAU / 4))
        pts = [a.lerp(b, t) + Vector((0.007 * sin(t * 17 + k), 0.007 * cos(t * 13 + k * 2), 0.007)) for t in (j / 9 for j in range(10))]
        ring.append(limb('root', wax, pts, lambda t, a: 0.0062 + 0.0016 * sin(t * 23), lambda t, a, p: mix(DEEP, PLUM, 0.5 + noise.noise(p * 20)), 4))
    stem = [Vector((cos(a) * (0.392 + 0.020 * sin(5 * a)), sin(a) * (0.392 + 0.020 * sin(5 * a)), 0.020 + 0.010 * sin(7 * a))) for a in (k / 40 * TAU for k in range(40))]
    ring.append(dye(tube('stem', wax, stem, 0.0075, 4, closed=True), mix(SAGE, PLUM, 0.35), 0.4))
    for k in range(34):
        a = k / 34 * TAU + rnd.uniform(-0.05, 0.05)
        inner = k % 2
        r = 0.392 + (-0.012 if inner else 0.012)
        way = a + math.pi / 2 + (rnd.uniform(0.35, 0.80) if inner else -rnd.uniform(0.25, 0.62))
        long = rnd.uniform(0.115, 0.155) * (0.88 if inner else 1.0)
        ring.append(leaf((cos(a) * r, sin(a) * r, 0.014 + 0.010 * (k % 3)), way, long, long * rnd.uniform(0.44, 0.52), rnd.uniform(0.018, 0.052), rnd.uniform(0.15, 0.35), 0.10 if inner else 0.16, rnd.uniform(-0.25, 0.2)))
    for k in range(9):
        a = k / 9 * TAU + 0.2 + rnd.uniform(-0.12, 0.12)
        r = 0.388 + rnd.uniform(-0.030, 0.034)
        size = rnd.uniform(0.041, 0.052)
        petals, heart = blossom(Vector((cos(a) * r, sin(a) * r, rnd.uniform(0.054, 0.067))), size, (0.35 * sin(a), -0.35 * cos(a)), rnd.uniform(0, 1))
        ring += petals
        hearts += heart
    for k in range(3):  # two or three petals have dropped inside, where nobody would mind them
        a = k * 2.3 + 0.7
        p = Vector((cos(a) * 0.17, sin(a) * 0.17, 0.006))
        ring.append(sheet('fallen', wax, [[p + Matrix.Rotation(a * 2, 3, 'Z') @ Vector((u * w, t, 0.004 * abs(u))) for u in (-1, 1)] for t, w in ((-0.020, 0.004), (0.0, 0.011), (0.018, 0.007))], lambda i, j, p: SHADE, (0, 0, 1)))
    bake_ao(ring + hearts, 14, 0.10, 0.34, 1.1)

    # ---- tendrils. Built standing (x to the middle is negative, y is height, z sideways round the leg), stored lying.
    PATH = [(0, 0, 0), (0.020, 0.09, 0.000), (0.018, 0.22, 0.006), (-0.020, 0.38, 0.030), (-0.095, 0.520, 0.085), (-0.190, 0.605, 0.155), (-0.290, 0.625, 0.215), (-0.365, 0.565, 0.240), (-0.350, 0.480, 0.225)]
    ROOTS = []
    for k in range(TENDRILS):
        a = k / TENDRILS * TAU + 0.26
        long = (1.0, 0.92, 1.05, 0.95, 1.02, 0.90)[k]
        centre = Vector((0, 0, 0.45))
        path = even([Vector((x, y * long, z)) + Vector((rnd.uniform(-0.012, 0.012), 0, rnd.uniform(-0.008, 0.008))) * (0.05 < y) for x, y, z in PATH], 21, 6)
        parts = [limb('tendril', wax, path, lambda t, a: table([(0, 0.0185), (0.3, 0.0145), (0.7, 0.0105), (0.92, 0.0060), (1, 0.0015)], t) * (1 + 0.10 * sin(t * 47)),
                      lambda t, a, p: mix(mix(SAGE, DEEP, 0.45 + 0.8 * noise.noise(p * 12)), PLUM, max(0.92 * ease(t, 0.18, 0.62), 0.6 * bell(sin(t * 23.5), 0.25))), 6)]
        thorns = []
        for j in range(17):
            t = lerp(0.10, 0.955, j / 16)
            i = min(19, int(t * 20))
            along = (path[i + 1] - path[i]).normalized()
            inward = Vector((-along.y, along.x, 0)).normalized()  # the side that closes on the leg
            if j % 4 == 3:
                inward = -inward
            way = (inward + Vector((0, 0, (-1, 0.9, 0.1, -0.6)[j % 4])) - along * 0.45).normalized()
            thorns.append((path[i].lerp(path[i + 1], t * 20 - i) + way * 0.004, way * rnd.uniform(0.042, 0.062) * lerp(1, 0.66, t), lerp(0.0110, 0.0062, t)))
        parts.append(spikes('thorn', wax, thorns, BLOOD, BONE))
        parts.append(limb('root', wax, [(0.02, -0.012, -0.010), (0.008, -0.004, 0.0), (0, 0.012, 0.0)], lambda t, a: 0.012 + 0.010 * t, lambda t, a, p: DEEP, 5))
        bake_ao(parts, 12, 0.05, 0.45, 1.0)
        lying = Matrix.Diagonal((1, FLAT_Y, FLAT_Z, 1))
        move(parts, lying)
        for j in range(6):
            i = 2 + j * 3
            p = lying @ path[i]
            ahead = lying @ path[i + 1] - p
            way = math.atan2(ahead.y, ahead.x) + (0.75 if j % 2 else -0.70)
            size = rnd.uniform(0.070, 0.100) * lerp(1, 0.75, j / 5)
            parts.append(paint(leaf(p + Vector((0, 0, 0.004)), way, size, size * 0.46, rnd.uniform(0.010, 0.018), 0.20, 0.1, rnd.uniform(-0.2, 0.2), off=0.392), lambda co, n: 0.88))
        at = Vector((cos(a) * 0.392, sin(a) * 0.392, 0.024))
        ROOTS.append((at, a))
        move(parts, Matrix.Translation(at))
        node(f'tendril_{k + 1}', at, parts)
    node('ring', (0, 0, 0), ring + hearts)

    # ---- movement
    def lie(a):
        """Breathing so slightly that you notice only when you look for it."""
        pose = {'ring': {'s': (1 + 0.007 * sin(a), 1 + 0.007 * sin(a), 1 + 0.055 * sin(a)), 'r': (0, 0, 0.5 * sin(a))}}
        for k in range(TENDRILS):
            b = a + k * TAU / TENDRILS
            pose[f'tendril_{k + 1}'] = {'r': (0.5 + 0.5 * sin(b), 0, 0.7 * sin(b + 1)), 's': (1 + 0.008 * sin(b), 1 + 0.010 * sin(b), 1 + 0.10 * sin(b))}
        return pose
    TALL = [2.10, 2.32, 1.96, 2.24, 2.02, 2.36]
    LEAN = [-31, -36, -27, -34, -29, -37]
    YAW = [-33, -37, -30, -35, -31, -38]

    def grip(a, squeeze=1.0):
        """Holding: they tighten one after the other, like fingers on a neck."""
        pose = {'ring': {'s': (0.97 - 0.008 * sin(a), 0.97 - 0.008 * sin(a), 1.10 + 0.05 * sin(a)), 'r': (0, 0, 5 + 0.8 * sin(a))}}
        for k in range(TENDRILS):
            q = squeeze * (0.5 + 0.5 * sin(a - k * TAU / TENDRILS)) ** 1.6
            pose[f'tendril_{k + 1}'] = {'r': (88 + 1.5 * q, LEAN[k] - 5.0 * q, YAW[k] + 5.0 * q), 's': (1, TALL[k] * (1 - 0.030 * q), 1 / FLAT_Z)}
        return pose

    def clips(stage):
        for k, (at, a) in enumerate(ROOTS):
            bpy.data.objects[f'tendril_{k + 1}'].delta_rotation_euler = (0, 0, a)
        play(stage, 'open', 90, lambda u, t, angles: lie(u * TAU))
        first, last = lie(0.0), grip(0.0)
        rise = {}
        for k in range(TENDRILS):
            n = f'tendril_{k + 1}'
            z, y = 1 / FLAT_Z, TALL[k]
            rise[n] = between([
                (0.0, first[n]),
                (0.10, {'r': (10, 4, -4), 's': (1.02, 1.05, 2.2)}),
                (0.36, {'r': (66, 24, -6), 's': (1.05, y * 0.86, z)}),      # whipped up and thrown wide open
                (0.55, {'r': (90, 4, -16), 's': (0.98, y * 0.94, z)}),
                (0.76, {'r': (95, LEAN[k] - 13, YAW[k] + 12), 's': (1.05, y * 0.92, z)}),  # shut, too far
                (0.89, {'r': (87, LEAN[k] + 5, YAW[k] - 3), 's': (1, y * 1.02, z)}),
                (1.0, last[n])])
        shake = between([(0.0, first['ring']), (0.2, {'s': (1.0, 1.0, 1.9), 'r': (0, 0, -5)}), (0.5, {'s': (0.99, 0.99, 1.25), 'r': (0, 0, 9)}), (0.76, {'s': (0.95, 0.95, 1.05), 'r': (0, 0, 7)}), (1.0, last['ring'])])

        def snap(u, t, angles):
            pose = {'ring': shake(u)}
            for k in range(TENDRILS):
                late = (0.0, 0.07, 0.02, 0.10, 0.04, 0.08)[k]
                pose[f'tendril_{k + 1}'] = rise[f'tendril_{k + 1}'](clamp((u - late) / (0.90 - 0.0)) if u < 1 else 1.0)
            return pose
        play(stage, 'snap', 10, snap)
        play(stage, 'hold', 24, lambda u, t, angles: grip(u * TAU))
        fall = {}
        for k in range(TENDRILS):
            n = f'tendril_{k + 1}'
            z, y = 1 / FLAT_Z, TALL[k]
            fall[n] = between([
                (0.0, last[n]),
                (0.16, {'r': (88, LEAN[k] - 7, YAW[k] + 6), 's': (1, y * 0.96, z)}),       # one last squeeze
                (0.42, {'r': (80, -6, YAW[k] * 0.5), 's': (1, y * 0.90, z)}),
                (0.66, {'r': (44, 8, -4), 's': (1.0, lerp(1, y, 0.5), z * 0.75)}),
                (0.82, {'r': (3, 2, 0), 's': (1.0, 1.10, 1.7)}),
                (0.90, {'r': (6, 1, 0), 's': (1.0, 1.04, 1.4)}),
                (1.0, first[n])])
        settle = between([(0.0, last['ring']), (0.5, {'s': (0.985, 0.985, 1.12), 'r': (0, 0, 3)}), (0.84, {'s': (1.0, 1.0, 0.86), 'r': (0, 0, -0.6)}), (1.0, first['ring'])])

        def release(u, t, angles):
            pose = {'ring': settle(u)}
            for k in range(TENDRILS):
                late = (0.02, 0.13, 0.06, 0.16, 0.0, 0.10)[k]
                pose[f'tendril_{k + 1}'] = fall[f'tendril_{k + 1}'](clamp((u - late) / 0.84) if u < 1 else 1.0)
            return pose
        play(stage, 'release', 27, release)
    return clips


# ================================================================ OCCUPIED
EDGE, HIGH = 0.26, 1.35  # where the door edges are in the first picture of `peek`
EYES = Vector((0, 0.36, 1.635))


def occupied():
    begin(31)
    cloth = white('cloth', 0.70)
    wet = white('eye', 0.10)
    glow = material('glow-eyes', '#cfc4b0', 0.25, emit='#322d24')
    KID, KID2, CREASE, GRUBBY = srgb('#f2ede2'), srgb('#d3cabb'), srgb('#857b70'), srgb('#9a8c78')
    PEARL, THREAD, GOLD, OLD = srgb('#fbf6ea'), srgb('#e8e2d4'), srgb('#d9a648'), srgb('#6e4a20')
    LINEN, BLACK, TAIL, SATIN = srgb('#dfe2e4'), srgb('#020203'), srgb('#17151d'), srgb('#3b3844')
    SKIN, BRUISE, RAW = srgb('#b9a094'), srgb('#6b4a5c'), srgb('#a85a52')

    def kid(p, crease=0.0, dirt=0.0):
        c = mix(KID, KID2, 0.25 + 0.7 * noise.fractal(p * 22, 1, 2, 2))
        return mix(mix(c, CREASE, crease), GRUBBY, dirt)
    HANDS = {}
    for s, side in ((-1, 'left'), (1, 'right')):
        def at(x, y, z):
            return Vector((s * (EDGE + x), y + 0.026, HIGH + z))
        many = 5 if s < 0 else 4  # the left hand has a finger too many, the right one a joint too many
        fingers, roots = {}, []
        for i in range(many):
            q = i / (many - 1)
            dz = lerp(0.056, -0.054, q) if many == 5 else lerp(0.050, -0.050, q)
            long = ((0.90, 1.03, 1.10, 0.99, 0.78) if many == 5 else (0.93, 1.07, 1.02, 0.80))[i]
            line = [(-0.015, -0.046), (0.030, -0.080), (0.090, -0.069), (0.130, -0.037)] if many == 5 else [(-0.015, -0.046), (0.024, -0.081), (0.066, -0.052), (0.108, -0.082), (0.148, -0.037)]
            fan = lerp(0.020, -0.026, q)
            joints = [at(-0.015 + (x + 0.015) * long, y, dz + fan * k / 3 - 0.004 * k + 0.003 * sin(i * 2.3 + k * 1.9) * (k > 0)) for k, (x, y) in enumerate(line)]
            pts, size, crease = smooth_path(joints, 0.0122 if many == 4 else 0.0113)
            m = len(pts) - 1
            fingers[i + 1] = joints[0], [limb('finger', cloth, pts, lambda t, a: size[round(t * m)], lambda t, a, p: kid(p, crease[round(t * m)] * 0.42 * (0.35 + 0.65 * (sin(a * 1.0) > 0.2)), 0.45 * ease(t, 0.84, 1.0)), 6, ref=(0, 0, 1), caps=(False, True))]
            roots.append(joints[0])
        wrist, elbow = at(-0.098, 0.092, -0.066), at(0.030, 0.545, -0.330)
        arm = (elbow - wrist).normalized()
        heel = [wrist + Vector((0, -0.004, lerp(0.019, -0.019, i / (many - 1)))) for i in range(many)]
        flesh = [limb('bone', cloth, [heel[i], heel[i].lerp(roots[i], 0.55) + Vector((-0.004 * s, -0.004, 0)), roots[i]], lambda t, a: (0.0150, 0.0142, 0.0136)[round(t * 2)], lambda t, a, p: KID, 7, ref=(0, 0, 1), caps=(True, True)) for i in range(many)]
        for i in range(many - 1):
            flesh.append(limb('web', cloth, [heel[i].lerp(heel[i + 1], 0.5), roots[i].lerp(roots[i + 1], 0.5).lerp(wrist, 0.10)], lambda t, a: 0.0125, lambda t, a, p: KID, 7, ref=(0, 0, 1), caps=(True, True)))
        thumb = [at(-0.080, 0.062, -0.050), at(-0.066, 0.046, 0.018), at(-0.042, 0.040, 0.072), at(-0.014, 0.027, 0.112)]
        flesh += [limb('ball', cloth, [wrist, thumb[0].lerp(thumb[1], 0.5), thumb[1]], lambda t, a: (0.017, 0.0195, 0.0130)[round(t * 2)], lambda t, a, p: KID, 7, caps=(True, True)), limb('wrist', cloth, [wrist + arm * 0.030, wrist, wrist.lerp(roots[1], 0.22)], lambda t, a: (0.0265, 0.020), lambda t, a, p: KID, 9, ref=(0, 0, 1), caps=(True, True))]
        palm = fuse(flesh, 'palm', 0.0056, 3, 460)
        if 'Col' in palm.data.color_attributes:
            palm.data.color_attributes.remove(palm.data.color_attributes['Col'])
        palm.data.update()
        paint(palm, lambda co, n: kid(co, 0.35 * ease(noise.noise(co * 46), 0.15, 0.55)))
        pts, size, crease = smooth_path(thumb, 0.0128)
        m = len(pts) - 1
        hand = [palm, limb('thumb', cloth, pts, lambda t, a: size[round(t * m)], lambda t, a, p: kid(p, crease[round(t * m)] * 0.35, 0.4 * ease(t, 0.86, 1)), 6, caps=(False, True))]
        # three stitched points on the back of the hand
        tree = BVHTree.FromPolygons([v.co.copy() for v in palm.data.vertices], [list(p.vertices) for p in palm.data.polygons])
        along = (sum(roots, Vector()) / many - wrist).normalized()
        back = Vector((0, 0, 1)).cross(along).normalized()
        back = back if back.y < 0 else -back
        for i in range(3):
            a, b = heel[0].lerp(heel[-1], 0.25 + 0.25 * i), roots[0].lerp(roots[-1], 0.18 + 0.32 * i)
            seam = []
            for k in range(6):
                p = a.lerp(b, lerp(0.30, 0.88, k / 5))
                hit = tree.ray_cast(p + back * 0.08, -back)[0]
                seam.append((hit or p + back * 0.014) + back * 0.0006)
            hand.append(dye(tube('point', cloth, seam, 0.0021, 3), mix(KID2, CREASE, 0.35)))
        # the wrist of the glove: ruched, open by one slit, three pearl buttons
        ruche = [wrist + arm * d for d in (-0.012, 0.0, 0.010, 0.019, 0.029, 0.038, 0.048, 0.060, 0.066)]
        hand.append(limb('ruche', cloth, ruche, lambda t, a: tuple(q * (0.93, 1.07, 0.97, 1.10, 0.99, 1.13, 1.05, 1.27, 1.22)[round(t * 8)] * (1 + 0.03 * sin(3 * a + t * 20)) for q in (0.0285, 0.0230)), lambda t, a, p: kid(p, (0.3, 0, 0.55, 0, 0.55, 0, 0.5, 0, 0.2)[round(t * 8)] * 0.8), 10, ref=(0, 0, 1)))
        out = Vector((-0.42 * s, -0.80, 0.10))  # the buttons look at whoever opened the door
        out = (out - arm * out.dot(arm)).normalized()
        slit = [wrist + arm * d + out * r for d, r in ((0.000, 0.0275), (0.020, 0.0290), (0.040, 0.0305), (0.062, 0.0335))]
        hand.append(dye(tube('slit', cloth, slit, 0.0026, 3), dim(CREASE, 0.35)))
        loose = None
        for k, d in enumerate((0.008, 0.029, 0.050)):
            spot = wrist + arm * d + out * (0.0315 + 0.0035 * (k == 2))
            if s < 0 and k == 1:  # this one hangs by its thread
                thread = even([spot, spot + Vector((0.004, -0.006, -0.012)), spot + Vector((0.001, -0.008, -0.030)), spot + Vector((0.002, -0.008, -0.046))], 7)
                pearl = ball('pearl', cloth, thread[-1] + Vector((0, 0, -0.006)), (0.0082, 0.0082, 0.0075), 1)
                loose = spot, [dye(tube('thread', cloth, thread, 0.0010, 3), THREAD), dye(pearl, PEARL)]
            else:
                hand.append(dye(ball('pearl', cloth, spot, (0.0078, 0.0078, 0.0078), 1), PEARL))
        # shirt cuff with its link, and the beginning of a tail coat that nobody ever sees the rest of
        hand.append(limb('cuff', cloth, [wrist + arm * d for d in (0.075, 0.046, 0.049, 0.110)], lambda t, a: (0.031, 0.040, 0.042, 0.043)[round(t * 3)], lambda t, a, p: mix(LINEN, CREASE, (0.9, 0.12, 0.0, 0.5)[round(t * 3)]), 12, ref=(0, 0, 1)))
        link = lathe('link', cloth, [(0.0090, 0), (0.0090, 0.0035), (0.0055, 0.0060), (0, 0.0062)], 8)
        hand.append(aim(paint(link, lambda co, n: mix(GOLD, OLD, 0.2 + noise.noise(co * 160))), wrist + arm * 0.066 + (out * 0.55 + Vector((-0.7 * s, -0.35, -0.35))).normalized() * 0.0415, (out * 0.55 + Vector((-0.7 * s, -0.35, -0.35))).normalized()))
        sleeve = [wrist + arm * d for d in (0.100, 0.078, 0.081, 0.092, 0.120, 0.165, 0.215, 0.280, 0.360, 0.460)]
        hand.append(limb('sleeve', cloth, sleeve, lambda t, a: (0.040, 0.0490, 0.0530, 0.0520, 0.0535, 0.0590, 0.0585, 0.0660, 0.0690, 0.0740)[round(t * 9)] * (1 + 0.055 * sin(3 * a + t * 15) * ease(t, 0.3, 0.6)), lambda t, a, p: mix(mix(TAIL, SATIN, (0, 0.6, 0.85, 0.35, 0.1, 0, 0.12, 0, 0, 0)[round(t * 9)] + 0.25 * noise.noise(p * 30)), BLACK, max(1.0 * (t == 0), ease(t, 0.42, 0.95))), 12, ref=(0, 0, 1)))
        HANDS[s] = wrist, hand, fingers, loose

    # ---- the eyes. Lids like old curtains, two folds of luggage under each.
    R, WIDE = 0.0350, 0.080
    lids, sockets, whites, irises = [], [], [], {}
    for s in (-1, 1):
        c = EYES + Vector((WIDE * s, 0, 0))

        def on(theta, phi, k):
            return c + Vector((sin(theta), -cos(theta) * cos(phi), cos(theta) * sin(phi))) * R * k
        rows = []
        for i, (k, d) in enumerate(((1.015, 0), (1.065, 1), (1.085, 9), (1.075, 24), (1.095, 36), (1.09, 60), (1.06, 100))):
            rows.append([on(th, math.radians((11 if s > 0 else 15) + d - 11 * sin(th) * s * (1 - d / 100)), k) for th in (math.radians(q) for q in (-74, -52, -33, -16, 0, 16, 33, 52, 74))])
        lids.append(sheet('lid', cloth, rows, lambda i, j, p: mix(mix(SKIN, BRUISE, (0.7, 0.55, 0.15, 0.75, 0.15, 0.5, 0.9)[i] + 0.3 * noise.noise(p * 60)), BLACK, (0.85, 0.35, 0, 0.1, 0.1, 0.5, 0.9)[i]), (0, -1, 0.3)))
        lids.append(spikes('lash', cloth, [(on(math.radians(q), math.radians((11 if s > 0 else 15) - 11 * sin(math.radians(q)) * s), 1.05), Vector((0.10 * sin(math.radians(q)), -0.35, -0.22)) * R * 0.75, 0.0009) for q in (-58, -40, -22, -5, 12, 30, 48, 62)], BLACK, BLACK))
        # the skin round it, gone to nothing before it could become a face
        rows = []
        for i, (q, y) in enumerate(((1.0, 0), (1.10, 0), (1.27, 0.71), (1.46, 0.80), (1.60, 0.62), (1.80, 0.64), (1.98, 0.42), (2.20, 0.10))):
            row = []
            for k in range(24):
                a = k / 24 * TAU
                up = sin(a) > 0
                px, pz = cos(a) * 0.97 * R, sin(a) * (0.90 if up else 0.50 + 0.06 * cos(a) * s) * R
                if i < 2:
                    y_ = -math.sqrt(max(0.02, (1.05 + 0.05 * i) ** 2 * R * R - px * px - pz * pz))
                else:
                    y_ = -y * R * (0.45 + 0.55 * abs(sin(a))) if not up else -(0.95 - 0.33 * i / 2) * R * (0.45 + 0.55 * abs(sin(a)))
                row.append(c + Vector((px * (q if i < 2 else lerp(1, q, 0.72)), y_, pz * q - (0.05 * R * q * (px / R) * s if i > 1 else 0))))
            rows.append(row)

        def shade(i, j, p, c=c):
            low = p.z < c.z - 0.004
            tone = (RAW, mix(SKIN, RAW, 0.4), mix(SKIN, BRUISE, 0.25), SKIN, mix(BRUISE, BLACK, 0.35), mix(SKIN, BRUISE, 0.45), mix(BRUISE, BLACK, 0.5), BLACK)[i] if low else (BRUISE, BRUISE, mix(BRUISE, BLACK, 0.3), mix(SKIN, BRUISE, 0.5), mix(SKIN, BLACK, 0.55), mix(BRUISE, BLACK, 0.7), BLACK, srgb('#0a0706'))[i]
            return mix(tone, BLACK, 0.25 * noise.noise(p * 70) + 0.35 * ease(abs(p.x - c.x), 0.9 * R, 1.7 * R))
        sockets.append(sheet('socket', cloth, rows, shade, (0, -1, 0), wrap=True))

        def cap(a0, a1, n, k0=1.0, k1=1.0, steps=2):
            return [(R * lerp(k0, k1, i / steps) * sin(math.radians(lerp(a0, a1, i / steps))), R * lerp(k0, k1, i / steps) * cos(math.radians(lerp(a0, a1, i / steps)))) for i in range(steps + 1)]
        ball_ = lathe('white', glow, cap(100, 0, 12, steps=5), 14, rot=(90, 0, 0))
        whites.append(move([paint(ball_, lambda co, n: mix((1, 1, 1), (0.75, 0.30, 0.26), 0.75 * ease(math.hypot(co.x, co.z) / R, 0.55, 0.98)))], Matrix.Translation(c))[0])
        ring = paint(lathe('iris', wet, cap(29, 27, 12, 1.004, 1.018, 1) + cap(20, 12, 12, 1.022, 1.012, 1), 14), lambda co, n: mix(srgb('#23282a'), srgb('#b4c8c0'), ease(29 - math.degrees(math.atan2(math.hypot(co.x, co.y), co.z)), 1, 9)))
        hole = dye(lathe('pupil', wet, [(R * 0.175, R * 1.000), (0, R * 1.008)], 12), BLACK)
        shine = dye(aim(lathe('shine', wet, [(R * 0.050, 0), (0, R * 0.012)], 6), Vector((-0.17, 0.20, 1.02)) * R, (-0.17, 0.2, 1)), (1, 1, 1))
        irises[s] = c, move([ring, hole, shine], Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, 'X'))

    for s in (-1, 1):
        bake_ao(HANDS[s][1] + [o for f in HANDS[s][2].values() for o in f[1]] + (HANDS[s][3][1] if HANDS[s][3] else []), 16, 0.06, 0.40, 1.0)
    print('SIZE', {k: count(v) for k, v in (('hands', HANDS[-1][1] + HANDS[1][1]), ('fingers', [o for s in (-1, 1) for f in HANDS[s][2].values() for o in f[1]]), ('eyes', sockets + whites + lids + irises[-1][1] + irises[1][1]))})
    node('eyes', EYES, sockets + whites)
    node('lids', EYES, lids, 'eyes')
    for s, side in ((-1, 'Left'), (1, 'Right')):
        node(f'iris{side}', irises[s][0], irises[s][1], 'eyes')
        # `grip` never moves in a clip: the game may slide it to keep the hand on the edge of its own door
        node(f'grip{side}', (0, 0, 0), [])
        node(f'hand{side}', (EDGE * s, 0, HIGH), [], f'grip{side}')  # the place on the door's edge ...
        node(f'palm{side}', (EDGE * s, 0, HIGH), HANDS[s][1], f'hand{side}')  # ... and what holds it: slips back inside when the doors are shut
        for i, (at_, meshes) in HANDS[s][2].items():
            node(f'finger{side}{i}', at_, meshes, f'palm{side}')
        if HANDS[s][3]:
            node('button', HANDS[s][3][0], HANDS[s][3][1], f'palm{side}')

    # ---- movement
    CLOSED = 45
    LATE = dict(x=(0,), y=(0,), z=(0,), yaw=(-20,), pitch=(0,), press=(0,), look=(0, 0), lid=(0,), head=(0, 0, 0), tilt=(0, 0))

    def solve(v, t, drum=None, shiver=0.0, slip=0.0):
        lid = clamp(v['lid'][0], -0.4, 1.0)
        pose = {'eyes': {'l': v['head'], 'r': (v['tilt'][0], v['tilt'][1], 0)}, 'lids': {'r': (lid * CLOSED - 0.45 * v['look'][1] * (1 - max(0, lid)), 0, 0)}}
        for s, side in ((-1, 'Left'), (1, 'Right')):
            pose[f'iris{side}'] = {'r': (-v['look'][1], 0, v['look'][0] - 1.6 * s)}
            pose[f'hand{side}'] = {'l': (s * (v['x'][0] + shiver * 0.002 * sin(t * 90 + s)), v['y'][0], v['z'][0] * -s), 'r': (v['pitch'][0] + 1.5 * s * v['z'][0] * 10, 0, -s * v['yaw'][0])}
            pose[f'palm{side}'] = {'l': (0, 0.062 * ease(slip, 0.40, 0.92), 0)}
            many = 5 if s < 0 else 4
            for i in range(1, many + 1):
                lift = drum(s, i, t) if drum else 0.0
                k = 1 - ease(slip, 0.10 * (i - 1) + (0.08 if s > 0 else 0), 0.10 * (i - 1) + 0.52)  # caught outside for a moment, then drawn in one by one
                pose[f'finger{side}{i}'] = {'r': (0, 0, -s * (lift - v['press'][0] * (1 + 0.15 * sin(i * 2.0)))), 's': (lerp(0.05, 1, k), lerp(0.30, 1, k), lerp(0.30, 1, k)), 'l': (0, 0.045 * (1 - k), 0)}
        pose['button'] = {'r': (v['yaw'][0] * 0.3 + 9 * sin(t * 9.0) * (0.4 + v['press'][0] * 0.1), 7 * sin(t * 7.3 + 1), 0)}
        return pose
    REST = {**LATE, 'look': (0, -13), 'lid': (0.24,), 'press': (0,)}
    SEEN = {**LATE, 'look': (0, 9), 'lid': (-0.16,), 'press': (4,), 'head': (0, -0.006, 0.006)}
    SORRY = {**LATE, 'look': (17, -10), 'lid': (0.22,), 'press': (-3,), 'head': (0.006, 0.010, -0.012), 'tilt': (4, 5), 'x': (-0.006,)}
    READY = {**LATE, 'look': (0, 7), 'lid': (0.10,), 'press': (5,), 'head': (0, 0.004, -0.004), 'tilt': (2, 2)}

    def drum(s, i, t):
        """Little finger first, twice, while it thinks of something to say."""
        many = 5 if s < 0 else 4
        order = (many - i) * 0.045 + (0.03 if s > 0 else 0)
        return 12 * bell(t - 0.80 - order, 0.034) + 8 * bell(t - 1.08 - order, 0.034) * (s < 0) + 7 * bell(t - 0.22, 0.05)

    def clips(stage):
        look = between([(0.0, REST), (0.12, {**REST, 'look': (0, -12)}), (0.26, SEEN), (0.44, SEEN), (0.52, {**SEEN, 'lid': (1.0,), 'press': (2,)}), (0.57, {**SEEN, 'lid': (1.0,), 'press': (2,)}), (0.68, {**SEEN, 'lid': (0.02,), 'press': (0,)}),
                        (0.76, {**SEEN, 'lid': (0.02,), 'press': (0,)}), (0.90, SORRY), (1.10, {**SORRY, 'look': (15, -12)}), (1.17, {**SORRY, 'lid': (0.95,), 'look': (8, -4)}), (1.28, READY), (1.5, READY)])
        play(stage, 'peek', 45, lambda u, t, angles: solve(look(t), t, drum))
        tug = between([(0.0, READY), (0.10, {**READY, 'x': (0.020,), 'y': (-0.012,), 'press': (8,), 'lid': (-0.30,), 'look': (0, 11), 'yaw': (-24,)}),
                       (0.17, {**READY, 'x': (-0.020,), 'y': (0.030,), 'press': (13,), 'yaw': (-10,), 'pitch': (-5,), 'lid': (-0.1,), 'z': (0.006,)}),
                       (0.30, {**READY, 'x': (-0.250,), 'y': (0.105,), 'press': (15,), 'yaw': (24,), 'pitch': (6,), 'z': (0.030,), 'lid': (1.0,), 'head': (0, 0.050, -0.020), 'tilt': (8, 0), 'look': (0, 0)}),
                       (0.37, {**READY, 'x': (-0.222,), 'y': (0.090,), 'press': (12,), 'yaw': (18,), 'pitch': (2,), 'z': (0.030,), 'lid': (1.0,), 'head': (0, 0.070, -0.015), 'tilt': (4, 0), 'look': (0, 0)}),
                       (0.5, {**READY, 'x': (-0.250,), 'y': (0.080,), 'press': (13,), 'yaw': (26,), 'pitch': (3,), 'z': (0.030,), 'lid': (1.0,), 'head': (0, 0.080, -0.020), 'tilt': (4, 0), 'look': (0, 0)})])
        play(stage, 'pull', 15, lambda u, t, angles: solve(tug(t), 1.5 + t, drum if t < 0.01 else None, ease(t, 0.3, 0.33) * (1 - ease(t, 0.40, 0.5)), clamp((t - 0.335) / 0.165)))
    return clips


# ================================================================ WATCHER
GLASS = -0.172


def watcher():
    begin(47)
    wet = white('wet', 0.34)
    COAT, LINING, RIM = srgb('#0c0e13'), srgb('#050608'), srgb('#63768e')
    FLESH, HOLLOW, PAD = srgb('#59666f'), srgb('#07090b'), srgb('#7f8d96')
    WHITE = lambda *q: (1, 1, 1)

    def soaked(obj, base, rim=0.55, vary=0.5):
        """Nearly black where it faces you; along the outline the wet cloth takes the light of the sky."""
        def shade(co, n):
            edge = clamp(1 - abs(n.y)) ** 3.6
            streak = ease(noise.noise(Vector((co.x * 40, co.y * 40, co.z * 3))), 0.12, 0.45)
            return mix(mix(base, LINING, vary * (0.5 + noise.noise(co * 9))), RIM, rim * edge + 0.10 * streak)
        return paint(obj, shade)

    def coat(path, sway=0.0):
        pts = even(path, 15)
        width = [(0, 0.205), (0.12, 0.182), (0.35, 0.140), (0.54, 0.108), (0.68, 0.126), (0.82, 0.160), (0.90, 0.160), (0.955, 0.110), (1, 0.058)]
        depth = [(0, 0.108), (0.35, 0.086), (0.54, 0.070), (0.75, 0.090), (0.90, 0.084), (1, 0.054)]

        def fold(t, a):
            return 1 + 0.120 * (1 - t) ** 0.8 * sin(5 * a + 0.8 + 1.2 * t) + 0.045 * sin(9 * a + 2 - 2 * t)
        solid = [limb('coat', wet, pts, lambda t, a: (table(width, t) * fold(t, a), table(depth, t) * fold(t, a)), WHITE, 36, caps=(True, True))]
        cape = [pts[i] for i in range(8, 15)]
        solid.append(limb('cape', wet, cape, lambda t, a: (table([(0, 0.196), (0.35, 0.186), (0.65, 0.176), (0.85, 0.118), (1, 0.066)], t) * (1 + 0.09 * (1 - t) * sin(7 * a + 1)), table([(0, 0.118), (0.5, 0.106), (0.85, 0.080), (1, 0.060)], t) * (1 + 0.09 * (1 - t) * sin(7 * a + 1))), WHITE, 36, caps=(True, True)))
        parts, drops = [], []
        for cloth_, line, many in ((solid[1], cape, 12), (solid[0], pts, 12)):
            for k in range(many):  # hems worn to rags, dripping
                foot = cloth_.data.vertices[(k * 3 + rnd.choice((0, 1))) % 36].co
                drops.append((foot.lerp(line[0], 0.07) + (line[1] - line[0]).normalized() * 0.014, Vector((rnd.uniform(-0.01, 0.01), 0, -rnd.uniform(0.03, 0.095))), rnd.uniform(0.010, 0.020)))
        parts.append(soaked(spikes('rag', wet, drops, (1, 1, 1), (1, 1, 1)), COAT))
        collar = [pts[-2] + Vector((cos(a) * 0.082, sin(a) * 0.064 + 0.004, 0.012 + 0.050 * (0.5 + 0.5 * sin(a)) + 0.024 * abs(cos(a)))) for a in (k / 14 * TAU for k in range(14))]
        parts.append(soaked(sheet('collar', wet, [[pts[-2] + (p - pts[-2]) * 1.12 - Vector((0, 0, 0.055)) for p in collar], collar, [pts[-2] + Vector(((p - pts[-2]).x * 0.80, (p - pts[-2]).y * 0.80, (p - pts[-2]).z - 0.012)) for p in collar]], WHITE, (0, -1, 0), wrap=True), COAT, 0.8))
        base = pts[0]
        for s in (-1, 1):  # legs too thin for the coat, long shoes
            foot = Vector((base.x * 0.7 + 0.062 * s + sway * s * 0.4, 0.025, 0.055))
            parts.append(soaked(limb('leg', wet, [base + Vector((0.060 * s, 0, 0.10)), base.lerp(foot, 0.55) + Vector((0.070 * s * 0.4, -0.006, 0)), foot], lambda t, a: (0.040, 0.030, 0.026)[round(t * 2)], WHITE, 6), COAT, 0.4))
            shoe = limb('shoe', wet, [foot + Vector((0.0, 0.050, -0.018)), foot + Vector((0.002 * s, 0.020, -0.016)), foot + Vector((0.008 * s, -0.060, -0.030)), foot + Vector((0.014 * s, -0.125, -0.038)), foot + Vector((0.018 * s, -0.165, -0.042))], lambda t, a: ((0.022, 0.030), (0.036, 0.038), (0.036, 0.025), (0.032, 0.017), (0.014, 0.008))[round(t * 4)], WHITE, 7, caps=(True, True))
            for v in shoe.data.vertices:
                v.co.z = max(0.0, v.co.z)
            parts.append(soaked(shoe, COAT, 0.8))
        return solid, parts

    def arm(shoulder, elbow, wrist, slack=0.03):
        shoulder, elbow, wrist = Vector(shoulder), Vector(elbow), Vector(wrist)
        inside = shoulder + Vector((-shoulder.x * 0.45, 0, 0.012))
        pts = even([inside, shoulder, shoulder.lerp(elbow, 0.55) + Vector((0, 0, -slack * 0.3)), elbow, elbow.lerp(wrist, 0.5) + Vector((0, 0, -slack)), wrist], 25)
        return limb('sleeve', wet, pts, lambda t, a: tuple(table([(0, 0.060), (0.15, 0.060), (0.32, 0.047), (0.55, 0.041), (0.82, 0.034), (0.93, 0.044), (1, 0.050)], t) * (1 + 0.09 * sin(2 * a + t * 26)) * q for q in (1, 0.90)), WHITE, 12, caps=(True, True))

    def drape(solid, rest):
        """Coat, cape and sleeves melted into one soaked piece of cloth, hanging in long folds. It takes what triangles are left."""
        body = fuse(solid, 'body', 0.0115, 3, 10 ** 9)
        if 'Col' in body.data.color_attributes:
            body.data.color_attributes.remove(body.data.color_attributes['Col'])
        for v, n in zip(body.data.vertices, [v.normal.copy() for v in body.data.vertices]):
            v.co += n * 0.011 * noise.fractal(Vector((v.co.x * 24, v.co.y * 24, v.co.z * 3.4)), 1, 2, 2)
        body.data.update()
        reduce(body, 2960 - count(rest))
        return [soaked(body, COAT, 0.75)] + rest

    def skin(obj, pads=0.0):
        def shade(co, n):
            c = mix(FLESH, HOLLOW, 0.34 + 0.6 * noise.fractal(co * 18, 1, 2, 2))
            c = mix(c, PAD, pads * ease(-n.y, 0.55, 0.95))
            return mix(c, RIM, 0.45 * clamp(1 - abs(n.y)) ** 2.2)
        return paint(obj, shade)

    def hand(wrist, angle, spread, long=0.165, flat=True, thumb=1, bend=0.0):
        """`angle` is the way it points, from straight up, in degrees; flat = pressed on the glass; thumb = which side."""
        wrist = Vector(wrist)

        def way(q):
            return Vector((sin(math.radians(angle + q)), 0, cos(math.radians(angle + q))))
        u, v = way(0), way(90)
        y = GLASS + 0.0125 if flat else wrist.y
        knuckles = wrist + u * 0.092
        knuckles.y = y
        parts = [limb('palm', wet, [wrist - u * 0.030, wrist, wrist.lerp(knuckles, 0.45) + Vector((0, (y - wrist.y) * 0.45, 0)), knuckles, knuckles + u * 0.012], lambda t, a: ((0.021, 0.017), (0.023, 0.017), (0.037, 0.014), (0.043, 0.0115), (0.036, 0.008))[round(t * 4)], WHITE, 8, ref=v, caps=(True, True))]
        for i, (off, size) in enumerate(((-0.033, 0.90), (-0.011, 1.05), (0.012, 1.0), (0.033, 0.80))):
            off, q = off * thumb, spread * (-1.35, -0.42, 0.38, 1.25)[i] * thumb
            d, a = way(q), knuckles + v * off
            n = long * size
            pts = [a - d * 0.012, a + d * n * 0.20, a + d * n * 0.44, a + d * n * 0.72, a + d * n * 0.93, a + d * n * 1.02]
            for k, p in enumerate(pts):
                p.y = y + (0.002, -0.001, 0.0, -0.001, -0.002, 0.0)[k] - bend * (k / 5) ** 1.5 * (0 if flat else 1)
            parts.append(limb('finger', wet, pts, lambda t, a: tuple(r * (0.0112, 0.0090, 0.0114, 0.0084, 0.0096, 0.0035)[round(t * 5)] / 0.0110 for r in (0.0112, 0.0092)), WHITE, 5, ref=v))
        d, a = way(-58 * thumb), wrist + u * 0.022 - v * 0.024 * thumb
        a.y = lerp(wrist.y, y, 0.5)
        e = way(-30 * thumb)
        pts = [a, a + d * 0.045, a + d * 0.070 + e * 0.012, a + d * 0.080 + e * 0.060, a + d * 0.082 + e * 0.074]
        for p, k in zip(pts, (0.5, 0.85, 1, 1, 1)):
            p.y = lerp(wrist.y, y + 0.001, k)
        parts.append(limb('thumb', wet, pts, lambda t, a: tuple(r * (1.35, 1.12, 1.15, 0.95, 0.30)[round(t * 4)] for r in (0.0112, 0.0092)), WHITE, 5, ref=v))
        return [skin(p, 0.85 if flat else 0.1) for p in parts]

    def head(at, tilt, nod=0.0, turn=0.0, bald=False):
        """A long face with next to nothing in it: hollows, a ridge of nose, two drops of light."""
        rows = []
        for i in range(14):
            z = lerp(-0.142, 0.140, i / 13)
            w = table([(-0.142, 0.018), (-0.128, 0.034), (-0.095, 0.050), (-0.045, 0.066), (0.02, 0.077), (0.07, 0.075), (0.105, 0.060), (0.128, 0.036), (0.140, 0.006)], z)
            d = table([(-0.142, 0.020), (-0.128, 0.040), (-0.095, 0.058), (-0.045, 0.076), (0.02, 0.088), (0.07, 0.090), (0.105, 0.072), (0.128, 0.044), (0.140, 0.007)], z)
            row = []
            for k in range(18):
                a = -math.pi / 2 + (k / 18 - 0.5) * TAU
                a += 0.42 * sin(a + math.pi / 2)  # more of them on the face than at the back
                x, y = cos(a) * w, sin(a) * d
                f = ease(-sin(a), 0.1, 0.7)
                y += f * (0.030 * (math.exp(-((x - 0.031) / 0.017) ** 2 - ((z - 0.018) / 0.019) ** 2) + math.exp(-((x + 0.031) / 0.017) ** 2 - ((z - 0.018) / 0.019) ** 2)) - 0.030 * bell(x, 0.012) * ease(z, -0.050, -0.030) * (1 - ease(z, -0.020, 0.040)) - 0.010 * bell(z - 0.047, 0.012) - 0.008 * bell(abs(x) - 0.046, 0.014) * bell(z + 0.012, 0.016) + 0.013 * math.exp(-(x / 0.034) ** 2 - ((z + 0.080) / 0.012) ** 2) + 0.016 * bell(abs(x) - 0.046, 0.014) * bell(z + 0.055, 0.032))
                row.append((x, y, z))
            rows.append(row)
        skull = skin(sheet('head', wet, rows, WHITE, (0, 0, 0.001), wrap=True))
        bmesh_fix(skull)

        def hollow(co, n):
            if co.y > 0:
                return 0.35
            k = max(math.exp(-(((abs(co.x) - 0.031) / 0.024) ** 2 + ((co.z - 0.014) / 0.026) ** 2) ** 1.5), math.exp(-(co.x / 0.040) ** 4 - ((co.z + 0.080) / 0.013) ** 2), 0.6 * math.exp(-((abs(co.x) - 0.050) / 0.014) ** 2 - ((co.z + 0.052) / 0.030) ** 2))
            return 1 - 0.97 * k
        paint(skull, hollow)
        parts = [skull]
        for s, r in ((-1, 0.0042), (1, 0.0034)):
            parts.append(paint(ball('drop', wet, (0.031 * s, -0.0600, 0.017 + 0.002 * s), (r, r, r), 1), lambda co, n: srgb('#dfe9f2')))
        strands = []
        for k in range(9 if bald else 6):  # wet hair
            a = lerp(-1.25, 1.25, k / (8 if bald else 5)) + rnd.uniform(-0.1, 0.1)
            top, low = Vector((sin(a) * 0.045, 0.02, 0.122)), Vector((sin(a) * 0.082, -cos(a) * 0.050 + 0.02, rnd.uniform(-0.12, -0.03)))
            strands.append(soaked(limb('hair', wet, [top, Vector((sin(a) * 0.080, -cos(a) * 0.060 + 0.01, 0.070)), Vector((sin(a) * 0.086, -cos(a) * 0.062 + 0.012, 0.0)), low], lambda t, a: (0.0085, 0.0065, 0.0050, 0.0012)[round(t * 3)], WHITE, 4), LINING, 0.7))
        parts += strands
        place_ = Matrix.Translation(at) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Rotation(math.radians(nod), 4, 'X') @ Matrix.Rotation(math.radians(turn), 4, 'Z')
        return move(parts, place_), place_

    def bmesh_fix(obj):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

    def hat(place_):
        """Wider than any door is kind to. Squeezed front to back, because it only ever has to be seen from the room."""
        brim = lathe('brim', wet, [(0, 0.030), (0.078, 0.026), (0.084, -0.006), (0.200, -0.010), (0.312, -0.022), (0.325, -0.014), (0.200, 0.004), (0.080, 0.012)], 22)
        for v in brim.data.vertices:
            x, y, r = v.co.x, v.co.y, math.hypot(v.co.x, v.co.y)
            v.co.y *= 0.50
            v.co.z += -0.030 * (x / 0.32) ** 2 * (1 if x < 0 else 0.55) + 0.010 * sin(3 * math.atan2(y, x) + 1) * (r / 0.32) ** 2
        brim.data.update()
        crown = lathe('crown', wet, [(0.090, -0.004), (0.091, 0.030), (0.086, 0.036), (0.080, 0.095), (0.075, 0.122), (0.050, 0.132), (0.0, 0.118)], 14)
        drops = []
        for k in range(13):
            a = k / 13 * TAU + 0.2
            x = cos(a) * 0.316
            drops.append(((x, sin(a) * 0.316 * 0.5, -0.018 - 0.030 * (x / 0.32) ** 2 * (1 if x < 0 else 0.55)), Vector((0, 0, -rnd.uniform(0.014, 0.040))), 0.0042))
        parts = [soaked(brim, COAT, 0.75), soaked(crown, COAT, 0.7), paint(spikes('drip', wet, drops, (1, 1, 1), (1, 1, 1)), lambda co, n: mix(COAT, RIM, 0.55))]
        return move(parts, place_)

    def neck(a, b):
        a, b = Vector(a), Vector(b)
        return [skin(limb('neck', wet, even([a, a.lerp(b, 0.5) + Vector((0, 0.004, 0.012)), b], 5), lambda t, a: (0.030, 0.034), WHITE, 8))]

    def on_top(place_, lift=0.092, lean=0.0):
        return place_ @ Matrix.Translation((0, 0.004, lift)) @ Matrix.Rotation(math.radians(lean), 4, 'Y')

    # ---- 1: upright, one hand beside its face, the head resting on nothing
    solid, one = coat([(0.03, 0.03, 0.40), (0.02, 0.03, 0.80), (0.0, 0.03, 1.20), (0.0, 0.025, 1.62), (0.0, 0.015, 1.75)])
    skull, place_ = head((0.088, -0.020, 1.895), 34, -4)
    one += neck((0, 0.012, 1.72), (0.040, -0.004, 1.82)) + skull + hat(on_top(place_, 0.088, -3))
    solid += [arm((0.135, 0.015, 1.655), (0.375, 0.020, 1.330), (0.420, -0.100, 1.620)), arm((-0.135, 0.015, 1.655), (-0.215, 0.030, 1.270), (-0.206, 0.000, 0.870))]
    one += hand((0.424, -0.116, 1.640), 6, 13, thumb=1) + hand((-0.206, -0.004, 0.855), 183, 4, 0.185, flat=False, thumb=1, bend=0.03)
    one = drape(solid, one)

    # ---- 2: bent down to see better, its hand slid high up the pane, the head gone over to the other side
    solid, two = coat([(0.13, 0.04, 0.40), (0.12, 0.04, 0.80), (0.07, 0.035, 1.15), (-0.02, 0.010, 1.47), (-0.06, -0.010, 1.575)])
    skull, place_ = head((-0.175, -0.008, 1.665), -57, -3)
    two += neck((-0.055, -0.006, 1.55), (-0.120, -0.008, 1.625)) + skull + hat(on_top(place_, 0.088, 4))
    solid += [arm((0.085, 0.005, 1.500), (0.330, 0.005, 1.650), (0.275, -0.100, 1.945)), arm((-0.165, 0.005, 1.450), (-0.330, 0.010, 1.110), (-0.285, -0.050, 0.770))]
    two += hand((0.272, -0.116, 1.968), -7, 15, 0.175, thumb=-1) + hand((-0.283, -0.054, 0.755), 172, 5, 0.185, flat=False, thumb=-1, bend=0.04)
    two = drape(solid, two)

    # ---- 3: it has recognised you, and lifts its hat
    solid, three = coat([(-0.02, 0.03, 0.40), (-0.02, 0.03, 0.80), (0.0, 0.03, 1.20), (0.01, 0.025, 1.60), (0.012, 0.010, 1.73)])
    skull, place_ = head((0.170, -0.030, 1.815), 84, -4, bald=True)
    three += neck((0.012, 0.008, 1.70), (0.075, -0.012, 1.830)) + skull
    solid += [arm((-0.125, 0.015, 1.635), (-0.430, 0.010, 1.520), (-0.425, -0.010, 1.850), 0.01), arm((0.140, 0.015, 1.635), (0.415, 0.020, 1.270), (0.440, -0.100, 1.480))]
    three += hand((-0.422, -0.024, 1.872), 16, 5, 0.135, flat=False, thumb=1)
    three += hat(Matrix.Translation((-0.205, 0.004, 2.050)) @ Matrix.Rotation(math.radians(-24), 4, 'Y'))
    three += hand((0.440, -0.116, 1.502), -3, 17, 0.165, thumb=1)
    three = drape(solid, three)
    for i, parts in enumerate((one, two, three), 1):
        bake_ao(parts, 14, 0.16, 0.30, 1.1)
        node(f'watcher_{i}', (0, 0, 0), parts)
    return None


# ================================================================ out of the door
def export_still(name):
    """Like small_ones.export, for something that does not move."""
    for obj in bpy.data.objects:
        if 'hinge' in obj:
            del obj['hinge']
    path = os.path.join(MODELS, f'{name}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)


def read_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20 + size]), bytearray(data[28 + size:]), size


def values(doc, blob, index):
    a = doc['accessors'][index]
    view = doc['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    start_ = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(blob, np.float32, a['count'] * n, start_).reshape(-1, n), start_


def retime(name, clip, seconds):
    """0.35 s is ten and a half pictures: the clip is made of ten and stretched to the exact length in the file."""
    path = os.path.join(MODELS, f'{name}.glb')
    doc, blob, size = read_glb(path)
    mine = {s['input'] for a in doc['animations'] if a['name'] == clip for s in a['samplers']}
    others = {s['input'] for a in doc['animations'] if a['name'] != clip for s in a['samplers']}
    assert not mine & others, 'shared time line'
    longest = max(doc['accessors'][i]['max'][0] for i in mine)
    for i in mine:
        times, start_ = values(doc, blob, i)
        times = (times * (seconds / longest)).astype(np.float32)
        blob[start_:start_ + times.nbytes] = times.tobytes()
        doc['accessors'][i]['min'], doc['accessors'][i]['max'] = [float(times.min())], [float(times.max())]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def check(name, loops=(), joins=()):
    """Reads the finished file back: names, lengths, triangles, draw calls, seams of loops, clips that must meet."""
    path = os.path.join(MODELS, f'{name}.glb')
    doc, blob, _ = read_glb(path)
    tris, calls, per = 0, 0, {}
    for n in doc['nodes']:
        if 'mesh' in n:
            prims = doc['meshes'][n['mesh']]['primitives']
            k = sum(doc['accessors'][p['indices']]['count'] // 3 for p in prims)
            tris, calls = tris + k, calls + len(prims)
            per[n['name']] = k, len(prims)
    print(f'CHECK {name}: {tris} triangles, {calls} draw calls, {os.path.getsize(path) / 1024:.0f} KB, materials {[m["name"] for m in doc["materials"]]}')
    print('  parts', per)
    print('  nodes', [n['name'] for n in doc['nodes'] if 'mesh' not in n])
    ends = {}
    for a in doc.get('animations', []):
        first, last, seconds = {}, {}, 0
        for c in a['channels']:
            s = a['samplers'][c['sampler']]
            v, _ = values(doc, blob, s['output'])
            t, _ = values(doc, blob, s['input'])
            key = doc['nodes'][c['target']['node']]['name'], c['target']['path']
            first[key], last[key], seconds = v[0], v[-1], max(seconds, float(t.max()))
        ends[a['name']] = first, last
        print(f'  clip {a["name"]}: {seconds:.3f} s, {len(a["channels"])} channels')

    def gap(a, b):
        out = 0.0
        for key in a.keys() | b.keys():
            if key not in a or key not in b:
                print('    only in one:', key)
                continue
            d = min(np.abs(a[key] - b[key]).max(), np.abs(a[key] + b[key]).max() if key[1] == 'rotation' else 9)
            out = max(out, float(d))
        return out
    for l in loops:
        print(f'  loop {l}: largest seam {gap(ends[l][1], ends[l][0]):.6f}')
    for a, b in joins:
        print(f'  end of {a} to start of {b}: {gap(ends[a][1], ends[b][0]):.6f}')


def bounds(name):
    """What each clip really covers, picture by picture, in game axes."""
    scene = bpy.context.scene
    marks = sorted((m.frame, m.name) for m in scene.timeline_markers)
    for (frame, clip), after in zip(marks, [f - 10 for f, _ in marks[1:]] + [scene.frame_end]):
        low, high, far, line = np.full(3, 9.0), np.full(3, -9.0), 0, []
        for f in range(frame, after + 1):
            scene.frame_set(f)
            pts = []
            for o in bpy.data.objects:
                if o.type == 'MESH':
                    co = np.empty(len(o.data.vertices) * 3, np.float32)
                    o.data.vertices.foreach_get('co', co)
                    m = np.array(o.matrix_world)
                    pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            pts = np.concatenate(pts)
            low, high, far = np.minimum(low, pts.min(0)), np.maximum(high, pts.max(0)), max(far, float(np.hypot(pts[:, 0], pts[:, 1]).max()))
            line.append(round(float(pts[:, 2].max()), 2))
        print(f'  covers {clip}: x {low[0]:.3f}..{high[0]:.3f}  y {low[2]:.3f}..{high[2]:.3f}  z {-high[1]:.3f}..{-low[1]:.3f}  radius {far:.3f}  heights {line[::max(1, len(line) // 10)]}')
    scene.frame_set(1)


# ================================================================ pictures
def show_colours():
    """Vertex colours into the materials, which the exporter does by itself."""
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        blend, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        blend.data_type, blend.blend_type = 'RGBA', 'MULTIPLY'
        blend.inputs['Factor'].default_value = 1
        blend.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], blend.inputs[7])
        links.new(blend.outputs[2], shader.inputs['Base Color'])
        if mat.name.startswith('glow'):
            shader.inputs['Emission Strength'].default_value = 2.4  # as in the game


class Studio:
    def __init__(self, sky, strength=1.0):
        self.scene = scene = bpy.context.scene
        world = bpy.data.worlds.new('world')
        world.use_nodes = True
        self.sky = world.node_tree.nodes['Background']
        self.sky.inputs[0].default_value, self.sky.inputs[1].default_value = (*sky, 1), strength
        scene.world = world
        self.world = world
        self.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        self.camera.data.clip_start = 0.02
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        scene.render.engine = 'BLENDER_EEVEE'
        scene.view_settings.view_transform = 'AgX'

    def lamp(self, loc, color, energy, radius=0.05):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = loc
        self.scene.collection.objects.link(obj)
        return obj

    def paint(self, name, color, rough=0.7):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = (*srgb(color), 1), rough
        return mat

    def shot(self, eye, target, lens, wide, high, samples=12):
        scene = self.scene
        self.camera.location, self.camera.data.lens = eye, lens
        self.camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.eevee.taa_render_samples = samples
        path = os.path.join(FOLDER, '_frights.png')
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        pixels = np.empty(wide * high * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(path)
        return pixels.reshape(high, wide, 4)

    def save(self, rows, label):
        image = np.concatenate([np.concatenate(row, axis=1) for row in rows[::-1]], axis=0)
        out = bpy.data.images.new(label, image.shape[1], image.shape[0])
        out.pixels.foreach_set(image.ravel())
        out.filepath_raw = os.path.join(FOLDER, f'frights-{label}.png')
        out.file_format = 'PNG'
        out.save()
        print('PICTURE', out.filepath_raw)
        bpy.data.images.remove(out)

    def strip(self, clip, frames, label, view, size=(400, 400), loop=False, before=None):
        mark = next(m.frame for m in self.scene.timeline_markers if m.name == clip)
        tiles = []
        for f in frames if isinstance(frames, tuple) else [round(frames * i / (8 if loop else 7)) for i in range(8)]:
            self.scene.frame_set(mark + f)
            if before:
                before()
            tiles.append(self.shot(*view, *size, 6))
        self.save([tiles[:4], tiles[4:]], label)


def picture_creeper():
    st = Studio((0.010, 0.014, 0.024))
    cream, terra, slate, mortar = st.paint('cream', '#b9ab90', 0.35), st.paint('terra', '#7a4438', 0.35), st.paint('slate', '#2c3338', 0.4), st.paint('mortar', '#2a2624', 0.9)
    floor = [box('floor', mortar, (12, 12, 0.02), (0, 0, -0.016))]
    h = 0.44
    for i in range(-11, 12):
        for j in range(-11, 12):
            if (i + j) % 2 == 0:
                floor.append(box('tile', cream if i % 2 else terra, ((h - 0.012) * math.sqrt(2),) * 2 + (0.01,), (i * h, j * h, -0.006), (0, 0, 45)))
            elif i % 2 and (i + j) % 4 == 1:
                floor.append(box('dot', slate, (0.2, 0.2, 0.01), (i * h, j * h, -0.0045)))
    st.lamp((1.6, -2.4, 2.3), '#ffd8ac', 190, 0.10)
    st.lamp((-2.5, 2.6, 3.4), '#9db8ff', 380, 0.4)
    st.lamp((0.2, -3.1, 1.7), '#ffd0a0', 80, 0.05)
    mark = {m.name: m.frame for m in st.scene.timeline_markers}
    st.scene.frame_set(mark['open'])
    far = st.shot((0, -3.0, 1.62), (0, -0.2, 0.25), 32, 800, 620, 16)
    near = st.shot((0.35, -0.95, 0.95), (0.0, 0.0, 0.03), 40, 800, 620, 16)
    legs = [cone('leg', slate, 0.052, 0.062, 0.80, (0.105 * s, 0.03 * s, 0.46), sides=16) for s in (-1, 1)] + [ball('shoe', slate, (0.105 * s, -0.03 + 0.03 * s, 0.045), (0.05, 0.14, 0.05), 2) for s in (-1, 1)]
    st.scene.frame_set(mark['hold'] + 6)
    held = st.shot((0.55, -1.25, 1.05), (0, 0, 0.30), 36, 800, 620, 16)
    down = st.shot((0, 0.10, 1.62), (0, -0.16, 0), 26, 800, 620, 16)  # your own view, looking down
    st.save([[far, near], [held, down]], 'creeper-views')
    view = ((0.6, -1.75, 1.05), (0, 0, 0.26), 38)
    st.strip('snap', 10, 'creeper-snap', view)
    st.strip('hold', 24, 'creeper-hold', view, (320, 320), True)
    st.strip('release', 27, 'creeper-release', view)
    for o in legs:
        o.hide_render = True
    st.strip('open', 90, 'creeper-open', ((0.4, -1.3, 0.95), (0, 0, 0.0), 38), (320, 320), True)


def picture_occupied():
    st = Studio((0.006, 0.005, 0.005))
    st.lamp((0.35, -1.9, 1.9), '#ffd0a0', 95, 0.06)
    st.lamp((-1.6, -1.3, 2.4), '#ffb878', 60, 0.10)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'furniture-live.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    print('FURNITURE', [o.name for o in new if o.parent is None])
    top = next(o for o in new if o.name.split('.')[0] == 'wardrobe')

    def inside(o):
        while o:
            if o == top:
                return True
            o = o.parent
        return False
    for o in new:
        o.hide_render = not inside(o)
    top.location = (0, 0.65, 0)  # the model stands in the middle of the wardrobe's front
    top.rotation_mode = 'XYZ'
    doors = {s: next(o for o in new if inside(o) and o.name.split('.')[0] == f'door{side}') for s, side in ((-1, 'Left'), (1, 'Right'))}
    grips = {s: bpy.data.objects[f'grip{side}'] for s, side in ((-1, 'Left'), (1, 'Right'))}
    hands = {s: bpy.data.objects[f'hand{side}'] for s, side in ((-1, 'Left'), (1, 'Right'))}
    floor = box('floor', st.paint('floor', '#4a3226'), (8, 8, 0.02), (0, 0, -0.011))

    def follow(on=True):
        """The recipe for the game: the door turns so far that its edge is where the hand is, and the grip slides out to it."""
        bpy.context.view_layer.update()
        for s, d in doors.items():
            x = abs(hands[s].location.x + hands[s].delta_location.x)
            b = math.acos(clamp((0.780 - x) / 0.7707, -1, 1))
            d.rotation_mode = 'XYZ'
            d.rotation_euler = (0, 0, s * (b + 0.0415))
            grips[s].location.y = 0.072 - 0.7707 * sin(b) - hands[s].location.y if on else 0
        bpy.context.view_layer.update()
    mark = {m.name: m.frame for m in st.scene.timeline_markers}
    tiles = []
    for f, eye, target, lens in ((mark['peek'] + 12, (0, -1.75, 1.66), (0, 0, 1.48), 34), (mark['peek'] + 30, (0.25, -1.45, 1.70), (0, 0, 1.45), 40)):
        st.scene.frame_set(f)
        follow()
        tiles.append(st.shot(eye, target, lens, 700, 700, 16))
    for o in new:
        o.hide_render = True
    for s in grips:
        grips[s].location.y = 0
    st.scene.frame_set(mark['peek'] + 12)
    tiles.append(st.shot((0, -1.15, 1.55), (0, 0.1, 1.47), 40, 700, 700, 16))
    tiles.append(st.shot((-0.62, -0.42, 1.62), (-0.23, 0.05, 1.335), 50, 700, 700, 16))
    st.save([tiles[:2], tiles[2:]], 'occupied-views')
    for o in new:
        o.hide_render = not inside(o)
    view = ((0, -1.75, 1.66), (0, 0, 1.47), 40)
    st.strip('peek', (0, 8, 13, 16, 25, 30, 35, 45), 'occupied-peek', ((0, -1.45, 1.66), (0, 0, 1.49), 46), before=follow)
    st.strip('pull', (0, 3, 5, 7, 9, 11, 13, 15), 'occupied-pull', view, before=follow)


def picture_watcher():
    st = Studio((0.62, 0.74, 1.0), 1.5)
    nodes, links = st.world.node_tree.nodes, st.world.node_tree.links
    path, power = nodes.new('ShaderNodeLightPath'), nodes.new('ShaderNodeMath')
    power.operation, power.inputs[1].default_value, power.inputs[2].default_value = 'MULTIPLY_ADD', 1.45, 0.05
    links.new(path.outputs['Is Camera Ray'], power.inputs[0])
    links.new(power.outputs[0], st.sky.inputs[1])
    frame, wall = st.paint('frame', '#5a4636', 0.6), st.paint('wall', '#3a2a26', 0.9)
    y = GLASS - 0.05
    room = [box('wall', wall, (3, 0.12, 4), (sx * 2.15, y - 0.04, 2), ) for sx in (-1, 1)] + [box('wall', wall, (1.4, 0.12, 1), (0, y - 0.04, 3.05)), box('wall', wall, (1.4, 0.12, 0.42), (0, y - 0.04, 0.21)), box('back', wall, (8, 0.1, 5), (0, -5, 2)), box('ceiling', wall, (8, 5, 0.1), (0, -2.6, 3.4)), box('floor', wall, (8, 5, 0.1), (0, -2.6, -0.06))] + [box('side', wall, (0.1, 5, 5), (sx * 3.5, -2.6, 2)) for sx in (-1, 1)]
    room += [box('bar', frame, (0.030, 0.045, 2.2), (0, y, 1.48)), box('bar', frame, (1.3, 0.045, 0.030), (0, y, 1.16)), box('bar', frame, (1.3, 0.045, 0.030), (0, y, 1.86))]
    st.lamp((0.9, -2.2, 1.9), '#ffc48a', 24, 0.05)
    flash = bpy.data.lights.new('flash', 'SUN')
    flash.energy, flash.color = 5, srgb('#c8d8ff')
    sun = bpy.data.objects.new('flash', flash)
    sun.rotation_euler = (math.radians(-62), 0, math.radians(18))
    st.scene.collection.objects.link(sun)
    rows = [[], []]
    for i in (1, 2, 3):
        for k in (1, 2, 3):
            for o in bpy.data.objects[f'watcher_{k}'].children:
                o.hide_render = k != i
        for o in room:
            o.hide_render = False
        rows[0].append(st.shot((0.25, -2.7, 1.62), (0, 0, 1.52), 40, 520, 720, 16))
        for o in room:
            o.hide_render = True
        rows[1].append(st.shot((0, -4.4, 1.3), (0, 0, 1.12), 55, 520, 720, 16))
    st.save(rows, 'watcher')
    st.sky.inputs[0].default_value = (0.05, 0.06, 0.08, 1)  # and in plain light, to see what is there
    st.lamp((-1.2, -2.2, 2.4), '#ffffff', 190, 0.2)
    row = []
    for i, eye, target in ((1, (0.1, -1.5, 1.75), (0.09, 0, 1.78)), (2, (-0.1, -1.5, 1.75), (0.0, 0, 1.78)), (3, (0.0, -1.5, 1.7), (-0.02, 0, 1.78))):
        for k in (1, 2, 3):
            for o in bpy.data.objects[f'watcher_{k}'].children:
                o.hide_render = k != i
        row.append(st.shot(eye, target, 50, 520, 520, 12))
    st.save([row], 'watcher-close')


def assemble():
    """One file, three scenes: pick one at the top right of Blender and press Space."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    empty = bpy.context.scene
    for name in MAKERS:
        with bpy.data.libraries.load(os.path.join(PARTS, f'{name}.blend')) as (source, target):
            target.scenes = source.scenes
        for scene in target.scenes:
            scene.name = name
    bpy.data.scenes.remove(empty)
    bpy.context.preferences.filepaths.save_version = 0
    out = os.path.join(HERE, 'scenes', 'frights.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SCENES', [s.name for s in bpy.data.scenes], os.path.getsize(out) // 1024, 'KB')


MAKERS = {'creeper': creeper, 'occupied': occupied, 'watcher': watcher}
if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = [n for n in MAKERS if n in asked] or ([] if asked == ['assemble'] else list(MAKERS))
    os.makedirs(PARTS, exist_ok=True)
    for creature in names:
        moving = MAKERS[creature]()
        if moving:
            export(creature, moving)
        else:
            export_still(creature)
        if creature == 'creeper':
            retime('creeper', 'snap', 0.35)
            check('creeper', ('open', 'hold'), (('snap', 'hold'), ('hold', 'release'), ('release', 'open'), ('open', 'snap')))
        elif creature == 'occupied':
            check('occupied', (), (('peek', 'pull'),))
        else:
            check('watcher')
        if creature == 'creeper':
            scene = bpy.context.scene
            scene.frame_set(next(m.frame for m in scene.timeline_markers if m.name == 'hold') + 6)
            near = {}
            for obj in bpy.data.objects:
                if obj.type == 'MESH' and obj.name.startswith('tendril'):
                    for v in obj.data.vertices:
                        p = obj.matrix_world @ v.co
                        near.setdefault(round(p.z, 1), []).append((round(math.hypot(p.x, p.y), 3), obj.name[8]))
            print('  covers the middle while holding, height: nearest', {k: min(v)[0] for k, v in sorted(near.items())})
        if moving:
            bounds(creature)
        else:
            for obj in bpy.data.objects:
                if obj.type == 'MESH':
                    co = np.array([v.co[:] for v in obj.data.vertices])
                    print(f'  covers {obj.name}: x {co[:, 0].min():.3f}..{co[:, 0].max():.3f}  y {co[:, 2].min():.3f}..{co[:, 2].max():.3f}  z {-co[:, 1].max():.3f}..{-co[:, 1].min():.3f}')
        show_colours()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.context.scene.name = creature
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PARTS, f'{creature}.blend'), compress=True)
        if 'pictures' in asked:
            globals()[f'picture_{creature}']()
    if 'assemble' in asked:
        assemble()
