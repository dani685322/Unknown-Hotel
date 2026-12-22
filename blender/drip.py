"""Drip: what hangs over the wet halls of the Cellars and looks like a stalactite on a stain of damp.

Pale limestone, folded round itself like a shut umbrella, the ribs of which are fingers. Water gathers at its tip and
falls: that is the warning. When it lets go the folds fly open, and in the middle is a small face that is far too smooth.
An original character of this hotel. Its origin is on the ceiling: it is modelled hanging from z = 0 into -z.

    blender --background --factory-startup --python blender/drip.py -- [views] [moves]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clatter import *
from clatter import Set, reaches, weight, store

NAME = 'drip'
FOLDS = 7
TURN = [math.radians(-90 + (k + 0.5) * 360 / FOLDS) for k in range(FOLDS)]  # the gap between the first and the last looks at you
TOP, KNEE, TIP = -0.150, -0.560, -1.100
NECK = Vector((0, 0, -0.355))
FACE = Vector((0, 0, -0.505))
LONG = (1.00, 0.93, 1.03, 0.90, 1.04, 0.95, 0.98)


def radius(z):
    """Half the width of the shut umbrella at height z."""
    return table([(-1.10, 0.012), (-1.00, 0.034), (-0.88, 0.066), (-0.74, 0.106), (-0.60, 0.144), (-0.46, 0.168), (-0.34, 0.172), (-0.24, 0.158), (-0.15, 0.142), (0.0, 0.14)], z)


def build():
    begin(19)
    wax = white('wax', 0.30)
    wax.use_backface_culling = False  # the folds are single sheets, seen from both sides
    glow = material('glow-eyes', '#eef6ec', 0.3, emit='#c4dccb')
    water = material('glow-drop', '#d6ecf0', 0.05, emit='#38545c')
    PALE, MILK, SHADE, OCHRE = srgb('#f0ede4'), srgb('#fffdf8'), srgb('#95a09c'), srgb('#c09a70')
    DAMP, SKIN, BRUISE, INK = srgb('#6d7e7b'), srgb('#efe8e2'), srgb('#a493a0'), srgb('#0a0b0c')

    def stone(p, damp=0.0):
        """Wet limestone: milky, with rust that the water carried down in streaks."""
        a = math.atan2(p.y, p.x)
        streak = noise.noise(Vector((cos(a) * 4.5, sin(a) * 4.5, p.z * 1.1)))
        c = mix(PALE, MILK, 0.5 + noise.noise(p * 9))
        c = mix(c, OCHRE, 0.55 * ease(streak, 0.16, 0.48) * ease(noise.noise(p * 3 + Vector((3, 0, 0))), -0.35, 0.25))
        c = mix(c, SHADE, 0.55 * ease(-streak, 0.10, 0.45))
        return mix(c, DAMP, damp)

    # ---- folds: a sheet with a rolled edge that lies over its neighbour, all wound the same way
    def spot(k, u, z, inner=0.0):
        """Where the cloth of fold k is: u from -1 to 1 across it, wound a little further the lower it gets."""
        down = clamp((TOP - z) / (TOP - TIP))
        a = TURN[k] + u * (math.pi / FOLDS) * lerp(1.60, 1.30, down) + 0.55 * down ** 1.2 - 0.20
        r = radius(z)
        ridge = 0.20 * max(0.0, cos((u - 0.25) * 1.9)) ** 2 - 0.05
        flute = 0.045 * cos(u * 9 + z * 5 + k)
        r = r * (1 + ridge + flute) + 0.005 * (u + 0.2) - 0.004 * bell(u - 1.0, 0.18) - inner
        return Vector((cos(a) * r, sin(a) * r, z))

    COLS = 11

    def panel(k, z0, z1, rows, ragged=0.0, tuck=0.0):
        out = []
        for i in range(rows):
            t = i / (rows - 1)
            row = []
            for j in range(COLS):
                u = j / (COLS - 1) * 2 - 1
                if tuck:  # drawn up over each finger, never twice the same
                    end = z1 + ragged * (0.5 + 0.5 * cos(u * 3.05 * math.pi)) * (0.75 + 0.5 * sin(k * 2.9 + u * 4)) + 0.05 * u
                else:  # one slow lobe of flowstone
                    end = z1 + ragged * (0.5 + 0.5 * cos(u * 2.2 + sin(k * 2.4))) + 0.012 * noise.noise(Vector((u * 2.2, k * 3.1, 0)))
                row.append(spot(k, u, lerp(z0, end, t), tuck * max(0.0, 1 - t * 3.5)))
            out.append(row)

        def shade(i, j, p):
            u, t = j / (COLS - 1) * 2 - 1, i / (rows - 1)
            c = stone(p, 0.30 * ease(-p.z, 0.6, 1.0))
            c = mix(c, SHADE, 0.45 * bell(u + 0.95, 0.35))
            c = mix(c, MILK, 0.7 * bell(u - 0.92, 0.18))
            return mix(c, BRUISE, 0.40 * ease(t, 0.7, 1.0)) if tuck else mix(c, MILK, 0.6 * ease(t, 0.86, 1.0))
        a = TURN[k]
        return sheet('fold', wax, out, shade, (cos(a), sin(a), 0))

    def finger(k, u, long, thick):
        """One rib of the umbrella: three thin joints and a nail like a splinter of lime."""
        end = lerp(KNEE, TIP, long)
        zs = [KNEE + 0.055, lerp(KNEE, end, 0.36), lerp(KNEE, end, 0.68), end]
        joints = []
        for i, z in enumerate(zs):
            joints.append(spot(k, u * (1.0, 0.95, 0.72, 0.42)[i], z, (0.046, 0.026, 0.012, 0.0)[i]))
        pts, size, crease = smooth_path(joints, thick, 1.22, 0.74, 0.20)
        last = len(pts) - 1
        table_ = [(i / last, s) for i, s in enumerate(size)]
        folds_ = [(i / last, s) for i, s in enumerate(crease)]
        return limb('finger', wax, pts, lambda t, a: table(table_, t), lambda t, a, p: mix(mix(SKIN, BRUISE, 0.85 * table(folds_, t) + 0.35 * ease(t, 0.55, 0.95)), MILK, ease(t, 0.93, 1.0)), 6, caps=(False, True))
    uppers, lowers = [], []
    for k in range(FOLDS):
        uppers.append([panel(k, TOP + 0.03, KNEE + 0.004, 10, -0.050)])
        lower = [panel(k, KNEE + 0.040, lerp(KNEE, TIP, 0.60 * LONG[k]), 8, 0.085, 0.016)]
        for j, u in enumerate((-0.66, 0.02, 0.68)):
            lower.append(finger(k, u, LONG[k] * (0.90, 1.0, 0.86)[j] * rnd.uniform(0.95, 1.02), 0.0088))
        lowers.append(lower)

    # ---- the root on the ceiling: flowstone, small stalactites, and toes that hold on to the damp
    rows, SIDES = [], 36
    for r, z in ((0.330, -0.002), (0.262, -0.016), (0.214, -0.044), (0.184, -0.088), (0.168, -0.140), (0.150, -0.200), (0.100, -0.260), (0.055, -0.315), (0.045, -0.400)):
        ring = []
        for j in range(SIDES):
            a = j / SIDES * TAU
            wave = 1 + (0.075 * sin(5 * a + 1) + 0.045 * sin(9 * a + z * 20) + 0.05 * noise.noise(Vector((cos(a) * 2, sin(a) * 2, z * 6)))) * ease(z, -0.30, -0.02)
            ring.append(Vector((cos(a) * r * wave, sin(a) * r * wave, z - 0.012 * (0.5 + 0.5 * sin(11 * a)) * (z < -0.01))))
        rows.append(ring)
    crown = [sheet('crown', wax, rows, lambda i, j, p: stone(p, 0.45 * ease(math.hypot(p.x, p.y), 0.20, 0.34)), (0, 0, -1), True)]
    for k in range(11):
        a, r = k * 2.39996 + 0.4, rnd.uniform(0.18, 0.31)
        long = rnd.uniform(0.08, 0.20) * (1.25 - r * 2)
        foot = Vector((cos(a) * r, sin(a) * r, -0.004 - 0.05 * ease(0.30 - r, 0, 0.12)))
        crown.append(limb('spike', wax, [foot, foot + Vector((0, 0, -long * 0.4)), foot + Vector((0.004, 0, -long * 1.1))], lambda t, q, w=rnd.uniform(0.014, 0.024): w * (1.25 - t) ** 1.4 + 0.001, lambda t, q, p: mix(stone(p), MILK, 0.4 * t), 6, caps=(False, True)))
    for k in range(6):
        a = k / 6 * TAU + 0.35 + rnd.uniform(-0.15, 0.15)
        way, side = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
        bend = rnd.uniform(-0.05, 0.05)
        joints = [way * 0.17 + Vector((0, 0, -0.070)), way * 0.245 + side * bend * 0.5 + Vector((0, 0, -0.052)), way * 0.318 + side * bend + Vector((0, 0, -0.030)), way * 0.385 + side * bend * 1.3 + Vector((0, 0, -0.006))]
        pts, size, crease = smooth_path(joints, 0.0100, 1.2, 0.76, 0.22)
        last = len(pts) - 1
        crown.append(limb('toe', wax, pts, lambda t, q, size=size, last=last: table([(i / last, s) for i, s in enumerate(size)], t), lambda t, q, p: mix(SKIN, BRUISE, 0.2 + 0.4 * t), 5, caps=(False, True)))
    edge = [0.36 + 0.040 * noise.noise(Vector((cos(a) * 1.7, sin(a) * 1.7, 4))) + 0.022 * sin(5 * a) for a in (j / 30 * TAU for j in range(30))]
    stain = [sheet('stain', wax, [[Vector((cos(j / 30 * TAU) * edge[j] * q, sin(j / 30 * TAU) * edge[j] * q, -0.0015 - 0.004 * (1 - q))) for j in range(30)] for q in (1.0, 0.86, 0.6)], lambda i, j, p: (srgb('#2c3330'), srgb('#4f5a52'), srgb('#7d8478'))[i], (0, 0, -1), True)]

    # ---- the face: an egg that somebody has smoothed with a wet thumb until almost nothing was left
    EYE = ((-0.0330, 0.0200, 0.0225), (0.0335, 0.0165, 0.0205))
    MOUTH = (0.002, -0.0600)

    def mould(v):
        x, y, z = v
        wide = 0.0800 * (1 - 0.30 * ease(-z, 0.05, 1.0) ** 1.2 + 0.03 * bell(z - 0.35, 0.4))
        p = Vector((x * wide, y * 0.084, z * (0.112 if z > 0 else 0.122)))
        if y < 0:
            push = 0.0
            for ex, ez, r in EYE:
                push -= 0.0185 * bell(math.hypot(p.x - ex, (p.z - ez) * 1.15), r * 0.86)
            push += 0.0065 * bell(p.x, 0.010) * bell(p.z + 0.012, 0.024)
            push += 0.0050 * bell(math.hypot(abs(p.x) - 0.040, p.z + 0.028), 0.022)
            push -= 0.0190 * bell(math.hypot((p.x - MOUTH[0]) * 0.85, p.z - MOUTH[1]), 0.0120)
            push += 0.0048 * bell(math.hypot((p.x - MOUTH[0]) * 0.85, p.z - MOUTH[1]) - 0.0175, 0.0055)
            p.y -= push * ease(-y, 0.0, 0.4)
        return p
    skull = ball('face', wax, detail=5)
    for v in skull.data.vertices:
        v.co = mould(v.co)
    skull.data.update()
    reduce(skull, 1520)

    def porcelain(co, n):
        c = mix(MILK, PALE, 0.4 + 0.5 * noise.noise(co * 18))
        if co.y < 0:
            for ex, ez, r in EYE:
                d = math.hypot(co.x - ex, (co.z - ez) * 1.15)
                c = mix(c, BRUISE, 0.60 * bell(d, r * 1.45))
                c = mix(c, INK, 0.97 * (1 - ease(d, r * 0.55, r * 0.95)))
            d = math.hypot((co.x - MOUTH[0]) * 0.85, co.z - MOUTH[1])
            c = mix(mix(c, BRUISE, 0.55 * bell(d, 0.024)), INK, 0.97 * (1 - ease(d, 0.0075, 0.0130)))
        return mix(c, SHADE, 0.8 * ease(co.y, 0.0, 0.06))
    paint(skull, porcelain)
    tree = BVHTree.FromPolygons([v.co.copy() for v in skull.data.vertices], [list(q.vertices) for q in skull.data.polygons])

    def skin(x, z):
        return tree.ray_cast(Vector((x, -0.4, z)), Vector((0, 1, 0)))[0] or Vector((x, -0.06, z))
    head = [skull]
    eyes = []
    for (ex, ez, r), size, look in zip(EYE, (0.0112, 0.0088), ((0.10, -1, -0.05), (-0.16, -1, -0.02))):
        at = skin(ex, ez) + Vector((0, 0.0030, 0))
        eye = lathe('eye', glow, [(size * cos(q), size * 0.9 * sin(q)) for q in (0, 0.45, 0.95)] + [(0, size * 0.9)], 12)
        eyes.append(aim(eye, at, look))
        pin = lathe('pin', wax, [(size * 0.24, size * 0.86), (0, size * 1.00)], 7)
        head.append(paint(aim(pin, at, look), lambda co, n: INK))
    for x, r, lean in ((-0.0068, 0.0011, 0.001), (0.0012, 0.0016, -0.0012), (0.0088, 0.0010, 0.0008)):  # lime has nearly closed its mouth
        a, b = skin(x, MOUTH[1] + 0.0155), skin(x + lean, MOUTH[1] - 0.0155)
        head.append(limb('thread', wax, [a, a.lerp(b, 0.5) + Vector((0, 0.0010, 0)), b], lambda t, q, r=r: r * (0.8 + 1.4 * abs(t - 0.5)), lambda t, q, p: PALE, 4))
    for x, z0, z1, r in ((-0.034, 0.004, -0.078, 0.0030), (0.046, 0.074, 0.040, 0.0026), (0.034, -0.002, -0.036, 0.0022)):  # water that runs down and leaves stone behind
        path = [skin(x + 0.0015 * sin(k * 2.0), lerp(z0, z1, k / 6)) + Vector((0, -0.0006, 0)) for k in range(7)]
        head.append(limb('run', wax, path, lambda t, q, r=r: r * (0.45 + 0.75 * t ** 2) * (1 if t < 0.99 else 0.5), lambda t, q, p: mix(MILK, SHADE, 0.35), 5))
    move(head + eyes, Matrix.Translation(FACE))
    for k in range(5):  # what holds it: strings of wax between the root and the skull
        a = k / 5 * TAU + 0.5
        path = even([Vector((cos(a) * 0.050, sin(a) * 0.050, -0.330)), Vector((cos(a + 0.4) * 0.030, sin(a + 0.4) * 0.030, -0.375)), Vector((cos(a + 0.7) * 0.046, sin(a + 0.7) * 0.046, -0.425))], 5)
        head.append(limb('string', wax, path, lambda t, q: 0.0012 + 0.0155 * t ** 1.4, lambda t, q, p: mix(PALE, SHADE, 0.25 + 0.4 * t), 5))

    # ---- the drop
    bead = lathe('drop', water, [(0, 0.030), (0.0035, 0.020), (0.0090, 0.006), (0.0135, -0.008), (0.0125, -0.019), (0.0070, -0.0265), (0, -0.0285)], 10, (0, 0, TIP - 0.010))

    # ---- shadows as it hangs, then the joints. A fold is stored as if it pointed to +x; the clips turn it to its place.
    every = sum(uppers, []) + sum(lowers, []) + crown + head
    bake_ao(every, 18, 0.10, 0.36, 1.0)
    bake_ao(stain + eyes + [bead], 4, 0.05, 1.0)
    for what, group in (('folds', sum(uppers, [])), ('fingers', sum(lowers, [])), ('crown', crown), ('head', head + eyes), ('stain', stain)):
        print('COUNT', what, count(group))
    node('stain', (0, 0, 0), stain)
    node('body', (0, 0, -0.02), crown)
    node('head', NECK, head + eyes, 'body')
    for k in range(FOLDS):
        a = TURN[k]
        at = Vector((cos(a) * 0.118, sin(a) * 0.118, TOP))
        back = Matrix.Translation(at) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation(-at)
        b = a + 0.55 * ((TOP - KNEE) / (TOP - TIP)) ** 1.2 - 0.10
        knee = back @ Vector((cos(b) * radius(KNEE) * 1.05, sin(b) * radius(KNEE) * 1.05, KNEE + 0.02))
        node(f'fold_{k + 1}', at, move(uppers[k], back), 'body')
        node(f'fold_{k + 1}_tip', knee, move(lowers[k], back), f'fold_{k + 1}')
    node('drop', (0, 0, TIP + 0.020), [bead], 'body')
    return clips


# ================================================================ movement
FRONT = {0: 1, FOLDS - 1: -1}  # the two folds either side of the gap


def cloak(at):
    """at(k) gives (open, curl, lean, twist) in degrees for fold k: open lifts it outward, curl bends the fingers inward."""
    pose = {}
    for k in range(FOLDS):
        o, c, lean, twist = at(k)
        pose[f'fold_{k + 1}'] = {'r': (lean, -o, twist)}
        pose[f'fold_{k + 1}_tip'] = {'r': (0, c, 0)}
    return pose


GONE = {'s': (0.001, 0.001, 0.001)}


def clips(stage):
    for k in range(FOLDS):
        bpy.data.objects[f'fold_{k + 1}'].delta_rotation_euler = (0, 0, TURN[k])

    # ---- hanging: one breath, one drop
    def bead(t):
        """The water gathers for 3.3 s, lets go, and is gone before the next begins."""
        if t < 3.3:
            q = (t / 3.3) ** 1.6
            return {'l': (0, 0, -0.026 * q), 's': (0.02 + 0.98 * q ** 0.8, 0.02 + 0.98 * q ** 0.8, 0.02 + 1.15 * q)}
        f = t - 3.3
        if f <= 0.44:
            return {'l': (0, 0, -0.026 - 4.9 * f * f), 's': (0.96, 0.96, 1.17 - 0.3 * min(1, f / 0.1))}
        return {'l': (0, 0, 0), 's': (0.02, 0.02, 0.02)}

    def hang(u, t, angles):
        breath = (0.5 - 0.5 * cos(TAU * u)) ** 1.5
        let_go = math.exp(-max(0.0, t - 3.3) * 9) * sin(max(0.0, t - 3.3) * 34) * (1 - ease(t, 3.75, 4.0))  # it shivers when the drop falls
        return {'body': {'s': (1 + 0.035 * breath, 1 + 0.035 * breath, 1 - 0.008 * breath), 'r': (0.4 * sin(TAU * u), 0.5 * sin(TAU * u + 1) - 0.5 * sin(1), 0)},
                'root': {}, 'stain': {}, 'head': {'r': (1.5 * breath, 0, 0)},
                **cloak(lambda k: (3.4 * breath * (0.7 + 0.3 * sin(k * 2.1)) + 0.5 * let_go, 4.6 * breath * (0.7 + 0.3 * sin(k * 2.1)), 0.8 * let_go, 0)), 'drop': bead(t)}
    play(stage, 'hang', 120, hang)

    # ---- the pictures the short clips move between: every setting for every fold
    def key(open_, curl, lean=0.0, twist=0.0, front=None, vary=0.0, **more):
        spec = {}
        for k in range(FOLDS):
            o, c, l, w = open_, curl, lean, twist
            if front and k in FRONT:
                o, c, l, w = front[0], front[1], front[2] * FRONT[k], front[3] * FRONT[k]
            wave = vary * sin(k * 2.7 + 0.6)
            spec[f'f{k}'] = (o + wave, c - 0.6 * wave, l + 0.4 * wave, w)
        base = dict(bl=(0, 0, 0), bs=(1, 1, 1), br=(0, 0, 0), hr=(0, 0, 0), hl=(0, 0, 0), hs=(1, 1, 1), rl=(0, 0, 0), rr=(0, 0, 0), rs=(1, 1, 1), st=(1,))
        base.update({a: b if isinstance(b, tuple) else (b,) for a, b in more.items()})
        return {**spec, **base}

    def pose(q, drop=GONE):
        s = max(0.001, q['st'][0])
        return {'root': {'l': q['rl'], 'r': q['rr'], 's': q['rs']}, 'body': {'l': q['bl'], 's': q['bs'], 'r': q['br']}, 'head': {'r': q['hr'], 'l': q['hl'], 's': q['hs']},
                'stain': {'s': (s, s, s)}, 'drop': drop, **cloak(lambda k: q[f'f{k}'])}

    REST = key(0, 0)
    # It has noticed you: a jerk, dead still, then the gap widens and there is somebody in it.
    PEEP = key(-1.0, 1.5, 0, 0, (17, 8, 9, 20), hr=(27, 0, 5), hl=(0, -0.030, -0.010), bs=(1.02, 1.02, 1.03), bl=(0, 0, -0.012))
    twitching = between([
        (0.00, REST), (0.07, key(-2.2, -1, 0, 5, (5, 4, 3, 7), br=(4, -3, 0), bs=(0.95, 0.95, 1.05), hr=(6, 0, -14))),
        (0.13, key(2.5, 4, 0, -3, (6, 6, 3, 9), br=(-3, 2, 0), bs=(1.03, 1.03, 0.98), hr=(12, 0, 9))), (0.20, key(-0.5, 1, 0, 0, (5, 4, 3, 7), hr=(12, 0, 8))),
        (0.35, key(-0.5, 1, 0, 0, (5, 4, 3, 7), hr=(13, 0, 8))), (0.47, key(-1.5, 2, 0, 1, (20, 10, 11, 23), hr=(30, 0, 3), hl=(0, -0.034, -0.012), bs=(1.03, 1.03, 1.04), bl=(0, 0, -0.016))),
        (0.60, PEEP)])
    play(stage, 'twitch', 18, lambda u, t, angles: pose(twitching(t), {'s': (0.02 + 0.6 * bell(t - 0.12, 0.05),) * 3}))

    # Down it comes. It draws itself in, lets go of the ceiling, and is all hands.
    DOWN = dict(hr=(90, 0, 0), hl=(0, -0.140, -0.200), st=0)
    falling = between([
        (0.00, PEEP), (0.08, key(-3, -3, 0, 8, bs=(0.84, 0.84, 1.10), bl=(0, 0, 0.0), hr=(40, 0, 0), hl=(0, -0.02, 0), st=0.55)),
        (0.17, key(9, 10, 0, 22, vary=4, bs=(0.88, 0.88, 1.20), hr=(66, 0, 0), hl=(0, -0.09, -0.10), st=0)),
        (0.28, key(74, -20, 0, 2, vary=9, bs=(1.02, 1.02, 1.02), **DOWN)),
        (0.36, key(98, 22, 0, -5, vary=11, bs=(1.06, 1.06, 0.92), **{**DOWN, 'hs': (1.1, 1.1, 1.1)})),
        (0.45, key(86, 52, 0, 0, vary=9, bs=(1.02, 1.02, 0.98), **{**DOWN, 'hs': (1.08, 1.08, 1.08)}))])
    play(stage, 'drop', 14, lambda u, t, angles: pose(falling(0.45 * u)))  # 14 pictures, set to 0.45 s in the file

    # On your face. The axis of the umbrella now points at the camera, 0.55 m away; the face is at the origin.
    BACK = dict(rr=(-90, 0, 0), rl=(0, 0.640, 0.0), **DOWN)

    def grip(a):
        q = key(0, 0, bs=(1 + 0.012 * sin(a), 1 + 0.012 * sin(a), 1), **BACK)
        for k in range(FOLDS):
            squeeze = max(0.0, sin(a - k * TAU * 3 / FOLDS)) ** 2
            q[f'f{k}'] = (37 + 3 * sin(k * 2.3) - 2.5 * squeeze, 54 + 5 * sin(k * 1.7 + 1) + 10 * squeeze, 3 * sin(a + k * 2), 5 * sin(k * 1.9) + 2 * sin(a + k))
        near = 0.5 + 0.5 * sin(a - 0.6)
        q['hr'], q['hl'] = (90 + 2.5 * sin(a), 4 * sin(a + 0.8), 6 + 3.5 * sin(a)), (0.004 * sin(a), -0.140 + 0.003 * sin(2 * a), -0.325 - 0.035 * near)
        q['hs'] = (1.18, 1.18, 1.18)
        return q
    play(stage, 'cling', 24, lambda u, t, angles: pose(grip(TAU * u)))

    # It has had enough: the hands go up, it shuts, and runs off downwards like water.
    leaving = between([
        (0.00, grip(0.0)),
        (0.10, key(34, 72, vary=3, rr=(-90, 0, 0), rl=(0, 0.630, 0), hr=(91, 0, 8), hl=(0, -0.14, -0.350), hs=(1.18, 1.18, 1.18), st=0)),
        (0.26, key(70, 6, vary=8, rr=(-84, 0, 0), rl=(0, 0.66, 0.06), hr=(84, 10, 0), hl=(0, -0.13, -0.16), hs=(1.08, 1.08, 1.08), st=0)),
        (0.44, key(16, 12, twist=16, vary=3, rr=(-38, 0, 0), rl=(0, 0.50, 0.42), hr=(40, 4, 0), hl=(0, -0.05, -0.04), bs=(0.94, 0.94, 1.06), st=0)),
        (0.58, key(-2, 0, twist=24, rr=(-8, 0, 0), rl=(0, 0.42, 0.30), hr=(8, 0, 0), bs=(0.80, 0.80, 1.20), st=0)),
        (0.74, key(-5, -2, twist=30, rr=(0, 0, 0), rl=(0, 0.40, -0.42), hr=(0, 0, 0), bs=(0.52, 0.52, 1.50), st=0)),
        (0.90, key(-6, -3, twist=34, rr=(0, 0, 0), rl=(0, 0.40, -2.30), hr=(0, 0, 0), bs=(0.16, 0.16, 1.75), st=0))])
    play(stage, 'leave', 27, lambda u, t, angles: pose(leaving(t)))


# ================================================================ pictures
def pictures(wanted):
    show_colours()
    Set.label = NAME
    st = Set((0.012, 0.016, 0.015))
    mark = {m.name: m.frame for m in st.scene.timeline_markers}
    tile, joint, slab = st.paint('tile', '#1f2f2a', 0.35), st.paint('joint', '#0c1311', 0.9), st.paint('slab', '#27302e', 0.6)
    hall = [box('ceiling', slab, (9, 9, 0.1), (0, 0, 0.052)), box('wall', joint, (9, 0.1, 5), (0, 2.6, -2.4))]
    for i in range(-9, 10):
        for j in range(17):
            hall.append(box('tile', tile, (0.29, 0.03, 0.135), (i * 0.30 + 0.15 * (j % 2), 2.54, -0.09 - j * 0.145)))
    warm = st.lamp((1.3, -1.7, -0.75), '#fff0da', 75, 0.08)
    pale = st.lamp((-1.6, -0.6, -0.5), '#cfe8c0', 32, 0.10)
    cold = st.lamp((0.6, 1.6, -0.9), '#7fa8c8', 26, 0.10)
    if 'views' in wanted:
        st.scene.frame_set(mark['hang'] + 84)
        a = st.shot((0.5, -2.35, -1.25), (0, 0, -0.55), 46, 640, 760, 8)
        b = st.shot((0.55, -0.85, -1.55), (0, 0, -0.50), 40, 640, 760, 8)  # looking up
        st.scene.frame_set(mark['twitch'] + 18)
        c = st.shot((0.12, -1.25, -1.05), (0, 0, -0.50), 50, 640, 760, 8)
        st.scene.frame_set(mark['drop'] + 14)
        d = st.shot((0.25, -0.75, -2.0), (0, 0, -0.35), 30, 640, 760, 8)
        lights = [warm, pale, cold]
        st.scene.frame_set(mark['twitch'] + 18)
        for o in lights[:2]:
            o.hide_render = True
        cold.data.energy = 5
        e = st.shot((0.3, -2.6, -1.3), (0, 0, -0.55), 46, 640, 760, 8)
        for o in lights:
            o.hide_render = False
        cold.data.energy = 26
        st.save([[a, b, c], [d, e, face(st, mark, hall, lights)]], 'views')
    if 'moves' in wanted:
        view = ((0.45, -1.9, -1.2), (0, 0, -0.55), 42)
        st.strip('hang', 120, 'hang', view, (300, 400), True)
        st.strip('twitch', 18, 'twitch', ((0.15, -1.35, -1.1), (0, 0, -0.52), 48), (300, 400))
        st.strip('drop', 14, 'drop', ((0.5, -1.9, -1.7), (0, 0, -0.45), 32), (400, 400))
        inside(st, hall, [warm, pale, cold])
        st.strip('cling', 24, 'cling', CAMERA, (480, 300), True)
        st.strip('leave', 27, 'leave', CAMERA, (480, 300))


CAMERA = ((0, -0.55, 0), (0, 1, 0), 24)  # the player's own eye


def inside(st, hall, lights):
    """The world of the last two clips is the camera: something dark behind, one lamp like the game's."""
    lights_off(hall + lights)
    st.lamp((0.28, -0.62, 0.42), '#ffe2c0', 9, 0.05)
    st.lamp((-0.5, 0.1, 0.5), '#9fc4d8', 6, 0.05)


def face(st, mark, hall, lights):
    lights_off(hall + lights)
    a, b = st.lamp((0.28, -0.62, 0.42), '#ffe2c0', 9, 0.05), st.lamp((-0.5, 0.1, 0.5), '#9fc4d8', 6, 0.05)
    st.scene.frame_set(mark['cling'] + 6)
    out = st.shot(*CAMERA, 640, 760, 8)
    lights_off([a, b])
    lights_off(hall + lights, False)
    return out


if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    export(NAME, build())
    retime(NAME, 'drop', 0.45)
    check(NAME, ('hang', 'cling'), (('hang', 'twitch'), ('twitch', 'drop'), ('cling', 'leave')))
    bounds(NAME)
    weight(NAME)
    if set(asked) & {'views', 'moves'}:
        pictures(asked)
    store(NAME)
