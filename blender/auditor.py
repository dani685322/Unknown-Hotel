"""The Night Auditor (file: auditor.glb): it goes over the books while the house sleeps. An original resident of this hotel.

An adding machine the size of a trunk, black enamel and brass, 0.8 m high with its lamp. It walks on eight type bars that it
took out of a typewriter, so that every step prints something. Seven columns of keys, a crank on the right, a paper roll
with a long strip that it drags behind, a cash drawer, and over the keys a green lamp cut like a clerk's eyeshade.

    blender --background --factory-startup --threads 2 --python blender/auditor.py -- make check pictures

Its root stands on the floor under its middle; it looks to -Y (+z in the game). The type bars slide in their slots, so every
foot stays where it was set down. Left and right are as you see it from the front, where the keys are.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_kit import *

NAME = 'auditor'
LENGTHS = {'walk': 1.0, 'count': 1.6, 'charge': 0.8, 'bow': 1.0, 'banish': 1.0}
LOOPS = ('walk', 'count')
LEGS = [f'leg_{i}' for i in range(1, 9)]
NODES = ['root', 'body', 'lamp', 'keys', 'keys_2', 'crank', 'drawer', 'paper'] + LEGS
LAMP = V((0, -0.020, 0.70))                # the green eyeshade: the game knows it at (0, 0.70, 0.02), and lights it
SHINE = 0.25                               # strength of its glow
STRIDE, STEPS, DOWN = 0.40, 3, 0.56        # floor under one step of a leg; steps in one walk loop; part of a step on the floor
MID = V((0, 0, 0.20))                      # the body leans from here
SLOPE = 26.0
BED = V((0, -0.135, 0.3985))               # middle of the keyboard, on its plate
AXLE = V((0.292, 0.140, 0.480))
FRONT = V((0, -0.352, 0.225))
EXIT = V((0, 0.300, 0.0))                  # the strip of paper: on the floor under the place where it leaves the roll
TOP = 0.712                                # and how high that place is
HIPS = [V((s * 0.272, y, 0.205)) for s in (-1, 1) for y in (-0.235, -0.080, 0.080, 0.235)]
FEET = [V((s * (0.475 + 0.02 * (abs(y) < 0.2)), y, 0.0)) for s in (-1, 1) for y in (-0.405, -0.137, 0.137, 0.405)]
BLACK, GREY, GOLD, OLD, BROWN = srgb('#17171d'), srgb('#4c4a50'), srgb('#e9be68'), srgb('#74501f'), srgb('#1e140c')
CREAM, INK, GREEN, PALE, STEEL, RED, PAPER = srgb('#efe3c6'), srgb('#14100e'), srgb('#1f8a50'), srgb('#cfe8c4'), srgb('#aab0b8'), srgb('#a3262a'), srgb('#efe6cf')
KEYBED = T(BED) @ R(SLOPE, 'X')            # x across, y up the slope, z out of the plate


def brassy(co, n=None):
    c = mix(GOLD, OLD, 0.25 + 1.1 * noise.fractal(co * 12, 1, 2, 3))
    return mix(c, BROWN, 0.7 * ease(noise.noise(co * 19 + V((4, 0, 0))), 0.12, 0.55))


def black(co, n=None):
    c = mix(BLACK, dim(BLACK, 0.45), 0.4 + 0.8 * noise.fractal(co * 6, 1, 2, 2))
    return mix(c, GREY, 0.55 * ease(noise.noise(co * 15 + V((0, 5, 0))), 0.34, 0.60))


def side_on(objs, s, x):
    """Things painted on the xz plane (seen from -Y) onto the left (-1) or right (1) flank at x; what was x runs along y."""
    return move(objs, T(x, 0, 0) @ R(90 * s, 'Z'))


def build():
    begin(55)
    luck = random.Random(8)
    enamel, steel, paper = white('enamel', 0.27, 0.30), white('steel', 0.30, 0.50), white('paper', 0.90)
    # ---- the housing: one outline, seen from the side, drawn across with rounded corners
    line = [(-0.336, 0.170), (-0.343, 0.178), (-0.345, 0.225), (-0.345, 0.272), (-0.341, 0.286), (-0.331, 0.296)] + [(lerp(-0.324, 0.060, k / 7), lerp(0.302, 0.4895, k / 7)) for k in range(8)] + \
           [(0.071, 0.500), (0.076, 0.516), (0.080, 0.550), (0.084, 0.584), (0.094, 0.605), (0.114, 0.617), (0.160, 0.621), (0.215, 0.621), (0.262, 0.614), (0.292, 0.594), (0.306, 0.562), (0.310, 0.500), (0.312, 0.400), (0.313, 0.300), (0.314, 0.190), (0.308, 0.172), (0.270, 0.170), (0.0, 0.170), (-0.270, 0.170)]
    heart = V((0.02, 0.33))
    inset = lambda p, d: V(p) - (V(p) - heart).normalized() * d
    across = [(-0.290, 0.016), (-0.287, 0.006), (-0.279, 0.0)] + [(lerp(-0.279, 0.279, k / 6), 0.0) for k in range(1, 6)] + [(0.279, 0.0), (0.287, 0.006), (0.290, 0.016)]
    rows = [[V((x, *inset(p, d))) for p in line] for x, d in across]
    hull = sheet('hull', enamel, rows, lambda i, j, p: mix(black(p), GREY, 0.35 * (i in (1, len(across) - 2)) * max(0.0, 0.4 + noise.noise(p * 13))), (0, 0, 1), wrap=True)
    if sum(f.normal.dot(f.center - V((0, *heart))) * f.area for f in hull.data.polygons) < 0:
        hull.data.flip_normals()
    body = [sharpen(hull, 50)]
    for s in (-1, 1):
        bm = bmesh.new()                                          # the flanks, as a fan so that the light can play on them
        rim = [bm.verts.new(V((s * 0.290, *inset(p, 0.016)))) for p in line]
        mid = [bm.verts.new(V((s * 0.2915, *(heart + (inset(p, 0.016) - heart) * 0.5)))) for p in line]
        for i in range(len(line)):
            j = (i + 1) % len(line)
            bm.faces.new((rim[i], rim[j], mid[j], mid[i]))
        bm.faces.new(mid)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.x * s < 0:
                f.normal_flip()
        body.append(paint(add('flank', bm, enamel), black))
        bead = [V((s * 0.2885, *inset(p, 0.007))) for p in line]
        body.append(paint(tube('bead', enamel, bead, 0.0042, 4, closed=True), brassy))
        # ornament in gold leaf: a frame, a fan in the corner of it, the slots of the type bars
        gold = []
        w = 0.0016
        a, b, c, d = -0.300, 0.272, 0.268, 0.300
        path = [(a, c), (a, 0.281), (0.052, 0.455), (0.066, 0.560), (0.100, 0.590), (0.235, 0.594), (b, 0.560), (b, c)]
        for p, q in zip(path, path[1:] + path[:1]):
            v = V((q[0] - p[0], q[1] - p[1])).normalized()
            gold.append([(p[0] - v.y * w - v.x * w, p[1] + v.x * w - v.y * w), (p[0] + v.y * w - v.x * w, p[1] - v.x * w - v.y * w), (q[0] + v.y * w + v.x * w, q[1] - v.x * w + v.y * w), (q[0] - v.y * w + v.x * w, q[1] + v.x * w + v.y * w)])
        for k in range(7):
            t = math.radians(-6 + 32 * k)
            gold.append([(-0.090 + cos(t - 0.05) * 0.018, 0.300 + sin(t - 0.05) * 0.014), (-0.090 + cos(t) * (0.074 + 0.004 * (k % 2)), 0.300 + sin(t) * 0.055), (-0.090 + cos(t + 0.05) * 0.018, 0.300 + sin(t + 0.05) * 0.014)])
        leaf = flat('leaf', enamel, [[(x * s, z) for x, z in p] for p in gold], 0, GOLD, 0.7)
        slots = flat('slots', enamel, [[((h.y + cos(t) * 0.0125) * s, h.z + 0.020 + sin(t) * 0.036) for t in (k / 10 * TAU for k in range(10))] for h in HIPS[:4]], -0.0012, INK)
        rims = [paint(tube('rim', enamel, [V(((h.y + cos(t) * 0.0155) * s, -0.001, h.z + 0.020 + sin(t) * 0.039)) for t in (k / 12 * TAU for k in range(12))], 0.0030, 4, closed=True), brassy) for h in HIPS[:4]]
        body += side_on([leaf], s, s * 0.2923) + side_on([slots] + rims, s, s * 0.2912)
    louvre = flat('louvre', enamel, [[(s * 0.185 - 0.050, z), (s * 0.185 + 0.050, z), (s * 0.185 + 0.050, z + 0.009), (s * 0.185 - 0.050, z + 0.009)] for s in (-1, 1) for z in (0.36, 0.39, 0.42, 0.45, 0.48)], -0.3150, INK)
    ledge = flat('ledge', enamel, [[(s * 0.185 - 0.050, z + 0.009), (s * 0.185 + 0.050, z + 0.009), (s * 0.185 + 0.050, z + 0.0115), (s * 0.185 - 0.050, z + 0.0115)] for s in (-1, 1) for z in (0.36, 0.39, 0.42, 0.45, 0.48)], -0.3154, GOLD, 0.6)
    body += move([louvre, ledge], R(180, 'Z'))                    # it needs air at the back
    body.append(paint(torus('boss', enamel, 0.042, 0.007, AXLE + V((0.001, 0, 0)), (0, 90, 0), 18, 5), brassy))

    # ---- the plate under the keys, with its frame
    bed = [[V((x, y, 0.0025)) for x in (-0.262, -0.12, 0.02, 0.16, 0.262)] for y in (-0.196, -0.06, 0.07, 0.196)]
    parts = [sheet('bed', enamel, bed, lambda i, j, p: mix(srgb('#1f4636'), srgb('#0c1c16'), 0.35 + 0.8 * noise.noise(p * 9)), (0, 0, 1))]
    parts.append(paint(tube('frame', enamel, [V((x, y, 0.002)) for x, y in ((-0.265, -0.199), (0.0, -0.199), (0.265, -0.199), (0.265, 0.0), (0.265, 0.199), (0.0, 0.199), (-0.265, 0.199), (-0.265, 0.0))], 0.0048, 5, closed=True), brassy))
    parts.append(paint(box('rail', enamel, (0.005, 0.392, 0.006), (0.176, 0, 0.003)), brassy))
    body += move(parts, KEYBED)

    # ---- the window over them: what it has added up so far
    zw, tilt = 0.5505, 6
    glass = [dye(box('dark', enamel, (0.350, 0.006, 0.048), (0, 0, 0)), INK)]
    for k, ch in enumerate('000641239'):
        x = -0.152 + k * 0.038
        glass.append(dye(sheet('wheel', enamel, [[V((x + dx, -0.0035 - 0.0055 * math.sqrt(max(0, 1 - (z / 0.024) ** 2)), z)) for dx in (-0.0165, 0.0165)] for z in (-0.0215, -0.012, 0.0, 0.012, 0.0215)], lambda i, j, p: dim(CREAM, 0.25 + 0.75 * (1 - abs(i - 2) / 2)), (0, -1, 0)), (1, 1, 1)))
        glass += move([numeral(ch, 0.026, enamel, INK if k < 8 else RED, 0.17)], T(x, -0.0098, 0))
    glass.append(paint(tube('sash', enamel, [V((x, -0.005, z)) for x, z in ((-0.178, -0.0255), (0.178, -0.0255), (0.178, 0.0255), (-0.178, 0.0255))], 0.0050, 4, closed=True), brassy))
    for s in (-1, 1):
        glass.append(paint(lathe('stud', enamel, [(0.013, 0.0), (0.012, 0.004), (0.007, 0.007), (0, 0.008)], 9, (s * 0.222, 0.004, 0), (90, 0, 0)), brassy))
    body += move(glass, T(0, 0.0775, zw) @ R(-tilt, 'X'))

    # ---- the carriage: a rubber roller with knobs, two arms, the paper roll
    body.append(paint(lathe('platen', enamel, [(0.0, -0.268), (0.0075, -0.268), (0.0075, -0.235), (0.0245, -0.233), (0.0255, -0.225), (0.0255, 0.225), (0.0245, 0.233), (0.0075, 0.235), (0.0075, 0.268), (0.0, 0.268)], 14, (0, 0.142, 0.640), (0, 90, 0)), lambda co, n: mix(srgb('#26262a'), INK, 0.4) if abs(co.x) < 0.232 else brassy(co)))
    for s in (-1, 1):
        body.append(paint(lathe('knob', enamel, [(0.0, -0.013), (0.019, -0.013), (0.022, -0.009), (0.022, 0.009), (0.019, 0.013), (0.0, 0.013)], 12, (s * 0.276, 0.142, 0.640), (0, 90, 0)), lambda co, n: mix(BLACK, GREY, 0.5 + noise.noise(co * 40))))
        body.append(paint(box('cheek', enamel, (0.008, 0.062, 0.056), (s * 0.212, 0.150, 0.640), bevel=0.003, segments=1), brassy))
        body.append(paint(plate('arm', enamel, [(0.190, 0.612), (0.232, 0.612), (0.222, 0.660), (0.219, 0.676), (0.211, 0.683), (0.202, 0.676), (0.200, 0.660)], -0.003, 0.003), brassy))
        move(body[-1:], T(s * 0.103, 0, 0) @ R(90, 'Z'))
    body.append(paint(lathe('spool', enamel, [(0.0, -0.110), (0.009, -0.110), (0.009, -0.092), (0.044, -0.092), (0.046, -0.086), (0.046, 0.086), (0.044, 0.092), (0.009, 0.092), (0.009, 0.110), (0.0, 0.110)], 18, (0, 0.212, 0.667), (0, 90, 0)), lambda co, n: dim(PAPER, 0.75 + 0.25 * sin(math.hypot(co.y - 0.212, co.z - 0.667) * 1500)) if abs(co.x) < 0.0935 and math.hypot(co.y - 0.212, co.z - 0.667) > 0.012 else brassy(co)))

    # ---- the lamp: a goose neck from the back, the shade cut like the green eyeshade of a clerk
    neck = even([(-0.215, 0.262, 0.606), (-0.222, 0.268, 0.680), (-0.205, 0.235, 0.752), (-0.130, 0.135, 0.790), (-0.050, 0.050, 0.782), (0.0, 0.004, 0.768)], 15)
    body.append(paint(tube('neck', enamel, neck, 0.0066, 6), brassy))
    body.append(paint(lathe('foot', enamel, [(0.028, 0.0), (0.027, 0.006), (0.014, 0.010), (0.010, 0.022), (0.0, 0.024)], 11, (-0.215, 0.262, 0.612)), brassy))
    WIDE, HIGH_ = 0.178, 0.062

    def shade_at(u, v, d=0.0):
        """u: -1 to 1 along it, v: 0 at the back edge to 1 at the tip of the visor."""
        a = math.radians(lerp(-12, 205, v))
        long = 1 - 0.36 * abs(u) ** 3.2                            # the corners of a visor are round
        r = (HIGH_ - d) * (1 + 0.95 * ease(v, 0.62, 1.0) * long)
        y, z = cos(a) * r * lerp(1.0, long, 0.5), sin(a) * (HIGH_ - d) * (1 - 0.30 * abs(u) ** 4) + 0.012 * ease(v, 0.8, 1.0)
        return V((u * WIDE * (1 - 0.07 * ease(v, 0.7, 1.0)), y, z))
    us, vs = [lerp(-1, 1, k / 12) for k in range(13)], [k / 11 for k in range(12)]
    # the green glass and the bulb shine by themselves (the game sets how brightly); unlit they are dark bottle glass
    shine = material('glow-auditor', '#0f2a14', 0.25, 0.0, emit='#6dff8e')
    # at full strength the game's tone mapping turns it cream white (the loader shines glow 2.4 times): a quarter stays green
    shine.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = SHINE
    glass = lambda i, j, p: mix((1.0, 1.0, 1.0), (0.55, 0.62, 0.55), 0.35 + 0.9 * noise.noise(p * 11))
    shade = [sheet('shade', shine, [[shade_at(u, v) for u in us] for v in vs], glass, (0, 0, 1)),
             sheet('inner', shine, [[shade_at(u, v, 0.004) for u in us] for v in vs], glass, (0, 0, -1))]
    for s in (-1, 1):                                             # its ends are closed
        fan = [[shade_at(s, v) for v in vs], [V((s * WIDE * 0.985, lerp(0.050, -0.070, k / 11), -0.006)) for k in range(12)]]
        shade.append(sheet('end', shine, fan, glass, (s, 0, 0)))
        shade.append(sheet('end', shine, [[p - V((s * 0.003, 0, 0)) for p in row] for row in fan], glass, (-s, 0, 0)))
    shade.append(dye(lathe('tube', shine, [(0.0, -0.105), (0.013, -0.100), (0.013, 0.100), (0.0, 0.105)], 9, (0, 0, 0.018), (0, 90, 0)), (1.0, 1.0, 1.0)))
    edge = [shade_at(u, 1.0) for u in us] + [shade_at(u, 0.0) for u in us[::-1]]
    metal = [paint(tube('hem', enamel, edge, 0.0046, 4, closed=True), brassy)]
    for u in (-0.985, -0.5, 0.0, 0.5, 0.985):                     # brass ribs hold the panes, so that the shade keeps its shape when lit
        rib = [shade_at(u, v, -0.0022) for v in [k / 14 for k in range(15)]]
        metal.append(paint(tube('rib', enamel, rib, 0.0034 if abs(u) > 0.9 else 0.0026, 4), brassy))
    metal.append(paint(lathe('cap', enamel, [(0.020, 0.054), (0.020, 0.064), (0.011, 0.069), (0.009, 0.082), (0.0, 0.084)], 10), brassy))
    metal.append(paint(tube('chain', enamel, [V((0.110, 0.030, 0.0)), V((0.110, 0.030, -0.052))], 0.0018, 4), brassy))
    metal.append(paint(ball('bob', enamel, (0.110, 0.030, -0.058), (0.0075, 0.0075, 0.009), 1), brassy))
    seat = T(0, -0.020, 0.704) @ R(9, 'X')
    lamp = move(shade, seat)                                      # its own node: the glass that lights up
    body += move(metal, seat)

    # ---- keys: seven columns of nine, and four that nobody dares to press
    cap = [(0.0, 0.0140), (0.0172, 0.0155), (0.0160, 0.0225), (0.0, 0.0205)]
    odd, even_ = [], []
    for col in range(7):
        for row in range(9):
            x, y = -0.221 + col * 0.0605, -0.170 + row * 0.0425
            c = {2: srgb('#8e2226'), 5: srgb('#8e2226')}.get(col, CREAM if col in (0, 1, 6) else srgb('#1c1c22'))
            one = [sharpen(lathe('key', enamel, cap, 7), 50), dye(tube('stem', enamel, [V((0, 0, -0.026)), V((0, 0, 0.0145))], 0.0055, 3, cap=False), dim(STEEL, 0.7))]
            paint(one[0], lambda co, n, c=c: mix(c, dim(c, 0.5), 0.10 + 0.5 * noise.noise(co * 60 + V((x * 50, y * 50, 0)))) if co.z > 0.0155 and math.hypot(co.x, co.y) < 0.0165 else OLD)
            n_ = move([numeral(str(row + 1), 0.0200, enamel, INK if c == CREAM else CREAM, 0.17)], T(0, 0, 0.0222) @ R(-90, 'X'))
            (even_ if col % 2 == 0 else odd).extend(move(one + n_, T(x, y, 0) @ R(luck.uniform(-3, 3), 'X') @ R(luck.uniform(-3, 3), 'Y')))
    for y, c, wide in ((-0.150, RED, 1.35), (-0.062, CREAM, 1.35), (0.026, srgb('#1f5c44'), 1.35), (0.128, GOLD, 1.6)):
        big = sharpen(lathe('key', enamel, [(0.006, -0.026), (0.006, 0.013), (0.0172 * wide, 0.0150), (0.0162 * wide, 0.0245), (0.0, 0.0215)], 10), 50)
        odd += move([paint(big, lambda co, n, c=c: mix(c, dim(c, 0.5), 0.2 + 0.5 * noise.noise(co * 50)) if co.z > 0.0155 else OLD)], T(0.219, y, 0))

    # ---- the crank
    crank = [paint(lathe('hub', steel, [(0.0, -0.004), (0.026, -0.004), (0.028, 0.002), (0.024, 0.010), (0.013, 0.013), (0.012, 0.040), (0.016, 0.043), (0.012, 0.050), (0.0, 0.051)], 12, (0, 0, 0), (0, 90, 0)), brassy)]
    arm = limb('arm', steel, [(0.034, 0, -0.026), (0.034, 0, 0.0), (0.035, 0.004, 0.050), (0.038, 0.010, 0.100), (0.040, 0.006, 0.146)], lambda t, a: (0.0050, lerp(0.014, 0.0085, t)), lambda t, a, p: mix(STEEL, dim(STEEL, 0.35), 0.35 + 0.8 * noise.noise(p * 30)), 6, caps=(True, True))
    crank += [arm, paint(lathe('grip', steel, [(0.0, 0.0), (0.0070, 0.0), (0.0070, 0.012), (0.0120, 0.016), (0.0165, 0.040), (0.0150, 0.066), (0.0090, 0.078), (0.0, 0.080)], 10, (0.040, 0.006, 0.142), (0, 90, 0)), lambda co, n: mix(srgb('#7a3a20'), srgb('#2a120a'), 0.3 + 0.8 * noise.noise(V((co.x * 20, co.y * 60, co.z * 60)))) if co.x > 0.054 else GOLD)]
    move(crank, T(AXLE))

    # ---- the drawer, and what is in it
    W, D, Z0, Z1 = 0.232, 0.330, -0.043, 0.036
    front = paint(box('front', enamel, (2 * W + 0.016, 0.018, 0.088), (0, -0.003, -0.001), bevel=0.004, segments=1), black)
    drawer = [front, paint(tube('trim', enamel, [V((x, -0.0125, z)) for x, z in ((-W + 0.008, -0.034), (W - 0.008, -0.034), (W - 0.008, 0.032), (-W + 0.008, 0.032))], 0.0028, 4, closed=True), brassy)]
    pull = [[V((sin(a) * 0.052 * k, -0.013 - 0.024 * sin(math.radians(90 * j / 3)) * cos(a * 0.92), 0.014 - 0.024 * (1 - cos(math.radians(90 * j / 3))))) for a in (math.radians(lerp(-90, 90, i / 10)) for i in range(11))] for j, k in enumerate((0.72, 0.9, 1.0, 1.0))]
    drawer += [sheet('pull', enamel, pull, lambda i, j, p: brassy(p), (0, -0.4, 1)), sheet('pull', enamel, [[p + V((0, 0.0025, -0.0025)) for p in row] for row in pull], lambda i, j, p: BROWN, (0, 0.4, -1))]
    drawer.append(paint(lathe('lock', enamel, [(0.013, 0.0), (0.012, 0.003), (0.0, 0.003)], 12, (0.155, -0.012, -0.002), (90, 0, 0)), brassy))
    drawer.append(flat('keyhole', enamel, [[(0.155 + cos(a) * 0.0038, 0.0005 + sin(a) * 0.0038) for a in (k / 8 * TAU for k in range(8))], [(0.1535, 0.0), (0.1565, 0.0), (0.1580, -0.0100), (0.1520, -0.0100)]], -0.0156, INK))
    WOOD = lambda i, j, p: mix(srgb('#7a4e2c'), srgb('#2c170c'), 0.3 + 0.9 * noise.noise(V((p.x * 8, p.y * 8, p.z * 40))))
    for x0, y0, x1, y1, inner in ((-W, D, -W, 0.004, 1), (W, D, W, 0.004, 1), (-W, D, W, D, 1)):
        a, b, t = V((x0, y0, 0)), V((x1, y1, 0)), 0.008
        out = V((-1, 0, 0)) if x0 == x1 == -W else V((1, 0, 0)) if x0 == x1 else V((0, 1, 0))
        strip = [a + V((0, 0, Z0)), a + V((0, 0, Z1)), a - out * t + V((0, 0, Z1)), a - out * t + V((0, 0, Z0 + 0.006))]
        drawer.append(whole_side(strip, b - a, enamel, WOOD, out))
    drawer.append(sheet('floor', enamel, [[V((x, y, Z0 + 0.006)) for x in (-W, -0.08, 0.08, W)] for y in (0.004, D / 2, D)], lambda i, j, p: srgb('#1d4030'), (0, 0, 1)))
    drawer.append(sheet('under', enamel, [[V((x, y, Z0)) for x in (-W, W)] for y in (0.004, D)], lambda i, j, p: BROWN, (0, 0, -1)))
    for x in (-0.078, 0.078):
        drawer.append(paint(box('divide', enamel, (0.006, D - 0.012, 0.056), (x, D / 2, Z0 + 0.034)), lambda co, n: WOOD(0, 0, co)))
    for k in range(10):                                           # small change, and two keys that were never handed in
        x, y = luck.uniform(-0.205, -0.100), luck.uniform(0.04, 0.29)
        coin = lathe('coin', enamel, [(0.0135, 0.0), (0.0135, 0.0032), (0.0, 0.0036)], 8)
        drawer += move([dye(coin, mix(GOLD, STEEL, 0.8 * (k % 3 == 0)), 0.5, 60)], T(x, y, Z0 + 0.007 + 0.004 * (k % 3)) @ R(luck.uniform(-14, 14), 'X') @ R(luck.uniform(-14, 14), 'Y'))
    for k, (x, y, turn) in enumerate(((0.130, 0.085, 20), (0.150, 0.205, -40))):
        drawer += move(room_key(k, 0.24, enamel, '', k, k, False), T(x, y, Z0 + 0.012 + 0.003 * k) @ R(turn, 'Z') @ R(-90, 'X') @ Matrix.Scale(0.42, 4))
    for k in range(4):                                            # bills that nobody paid
        slip = [[V((x, y, 0)) for x in (-0.055, 0.055)] for y in (-0.040, 0.040)]
        drawer += move([dye(sheet('bill', enamel, slip, lambda i, j, p: PAPER, (0, 0, 1)), dim(PAPER, 1 - 0.1 * k))], T(0.005, 0.10 + 0.045 * k, Z0 + 0.012 + 0.004 * k) @ R(luck.uniform(-12, 12), 'Z'))
    move(drawer, T(FRONT))

    # ---- type bars: an arched steel lever, the type at its end printed side down. Built where it stands
    legs = []
    for i, (h, f) in enumerate(zip(HIPS, FEET)):
        out = V((f.x - h.x, f.y - h.y, 0))
        far, out = out.length, out.normalized()
        spot = lambda r, z: V((h.x, h.y, 0)) + out * r + V((0, 0, z))
        way = [spot(-0.045, 0.194), h, spot(far * 0.22, 0.236), spot(far * 0.48, 0.258), spot(far * 0.74, 0.232), spot(far * 0.92, 0.150), spot(far * 0.99, 0.070), spot(far, 0.026)]
        side = out.cross(V((0, 0, 1)))
        bar = limb('bar', steel, even(way, 12), lambda t, a: (0.0034 + 0.0016 * (t < 0.3), lerp(0.0105, 0.0065, t) + 0.0045 * bell(t - 0.27, 0.05)), lambda t, a, p: mix(STEEL, dim(STEEL, 0.30), 0.30 + 0.9 * noise.noise(p * 16 + V((i, 0, 0))) + 0.3 * bell(t, 0.2)), 6, ref=side, caps=(True, True))
        frame_ = Matrix((side, out, V((0, 0, 1)))).transposed().to_4x4()
        slug = box('slug', steel, (0.024, 0.015, 0.027), (0, 0, 0.0195), bevel=0.002, segments=1)
        sole = box('type', steel, (0.013, 0.0075, 0.0085), (0, 0, 0.00425))
        ink = lambda co, n: mix(srgb('#c8ccd2'), srgb('#4a4e56'), 0.35 + 0.8 * noise.noise(co * 40)) if co.z > 0.010 else INK
        parts = [paint(slug, ink), paint(sole, lambda co, n: INK)]
        move(parts, T(f) @ frame_)
        ring = paint(torus('eye', steel, 0.0125, 0.0036, (0, 0, 0), (0, 0, 0), 9, 4), brassy)
        move([ring], T(spot(far * 0.10, 0.222)) @ Matrix((side, out, V((0, 0, 1)))).transposed().to_4x4() @ R(90, 'Y'))
        legs.append([bar, ring] + parts)

    # ---- the strip: over the back, down to the floor, and a long way behind
    course = [(0.0, 0.208, TOP - 0.0005), (0.0, 0.262, 0.704), (0.003, 0.330, 0.655), (0.008, 0.378, 0.540), (0.010, 0.392, 0.400), (0.008, 0.402, 0.250), (0.004, 0.436, 0.105), (0.0, 0.520, 0.022), (-0.010, 0.640, 0.010), (-0.022, 0.760, 0.050), (-0.022, 0.880, 0.012), (-0.004, 1.020, 0.007), (0.026, 1.150, 0.062), (0.040, 1.270, 0.012),
              (0.036, 1.430, 0.008), (0.010, 1.580, 0.036), (-0.012, 1.700, 0.010), (-0.020, 1.820, 0.022), (-0.022, 1.880, 0.075), (-0.020, 1.862, 0.122), (-0.018, 1.822, 0.118)]
    spine_ = even(course, 74, 8)
    half = 0.074
    cross = []
    for i, p in enumerate(spine_):
        along = (spine_[min(i + 1, len(spine_) - 1)] - spine_[max(i - 1, 0)]).normalized()
        lean = 0.10 * sin(i * 0.216) * ease(i, 26, 39)
        x = V((1, -along.x * 0.7, lean)).normalized()
        cross.append((p, x, along))
    strip = []
    up = lambda k: cross[k][1].cross(cross[k][2]).normalized()
    low = lambda p: V((p.x, p.y, max(p.z, 0.0025)))
    tone = lambda i, j, p: mix(mix(PAPER, srgb('#b49a6c'), 0.12 + 0.55 * max(0.0, noise.noise(p * 7))), srgb('#6a5a44'), 0.55 * ease(i, 26, 74) * (0.4 + 0.6 * (j != 1)))
    strip.append(sheet('upper', paper, [[low(p + x * (w * half) + up(k) * 0.0008) for w in (-1, 0, 1)] for k, (p, x, _) in enumerate(cross)], tone, (0, 0.6, 1)))
    strip.append(sheet('lower', paper, [[low(p + x * (w * half) - up(k) * 0.0008) for w in (-1, 0, 1)] for k, (p, x, _) in enumerate(cross)], lambda i, j, p: dim(tone(i, j, p), 0.7), (0, -0.6, -1)))
    lines = bmesh.new()
    tints = []
    for k in range(8, 68):
        (p, x, _), (q, x2, _) = cross[k], cross[k + 1]
        total = k % 11 == 0
        for a, b in (((-0.80, 0.82),) if total else ((-0.62 + 0.10 * (k * 7 % 4), -0.30), (0.02 + 0.12 * (k * 5 % 5), 0.80))):
            u, v = (0.42, 0.56) if total else (0.20, 0.62)
            quad = [low(p.lerp(q, t) + x * (w * half)) + up(k) * 0.0024 for t, w in ((u, a), (u, b), (v, b), (v, a))]
            f = lines.faces.new([lines.verts.new(c) for c in quad])
            f.normal_update()
            if f.normal.dot(up(k)) < 0:
                f.normal_flip()
            tints += [RED if total else srgb('#3a3634')] * 4
    strip.append(colored('print', lines, paper, tints, False))

    # ---- shade, sizes, nodes
    keys, keys2 = move(even_, KEYBED), move(odd, KEYBED)
    crease(body + lamp + keys + keys2, 3, 14, 0.09, 0.42, 1.0)     # the glass takes no shade, but it casts it as before
    crease(drawer, 3, 10, 0.05, 0.45)
    for parts in [crank, strip, *legs]:
        crease(parts, 3, 8, 0.03, 0.70)
    move(keys + keys2, T(BED) @ KEYBED.inverted())
    print('SIZE', {'body': count(body), 'lamp': count(lamp), 'keys': (count(keys), count(keys2)), 'crank': count(crank), 'drawer': count(drawer), 'leg': count(legs[0]), 'paper': count(strip)})
    node('body', MID, body)
    node('lamp', LAMP, lamp, 'body')
    node('keys', BED, keys, 'body')
    node('keys_2', BED, keys2, 'body')
    rests('keys', turn=(SLOPE, 0, 0))
    rests('keys_2', turn=(SLOPE, 0, 0))
    node('crank', AXLE, crank, 'body')
    node('drawer', FRONT, drawer, 'body')
    node('paper', EXIT, strip)
    for name, h, parts in zip(LEGS, HIPS, legs):
        node(name, h, parts)


def whole_side(strip, along, mat, tone, out):
    """A board of the drawer: a little outline drawn along."""
    o = sheet('board', mat, [strip, [p + along for p in strip]], tone, out, wrap=True)
    c = sum(strip, V((0, 0, 0))) / 4 + along / 2
    if sum(f.normal.dot(f.center - c) * f.area for f in o.data.polygons) < 0:
        o.data.flip_normals()
    return sharpen(o, 40)


def clips(stage):
    ANG = Angles()
    TILTED = turned((SLOPE, 0, 0))
    OUT = TILTED @ V((0, 0, 1))

    def leg(i, frame_, foot, own=0.0):
        """Foot on `foot`, the bar through its slot, wherever the body has taken that; it slides to keep both."""
        hip, rest = frame_ @ HIPS[i], FEET[i] - HIPS[i]
        d = V(foot) - hip
        yaw = math.atan2(d.y, d.x) - math.atan2(rest.y, rest.x)
        rise = math.atan2(d.z, math.hypot(d.x, d.y)) - math.atan2(rest.z, math.hypot(rest.x, rest.y))
        flat_ = V((rest.x, rest.y, 0)).normalized()
        turn = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(rise, 3, flat_.cross(V((0, 0, 1))))
        at = V(foot) + V((0, 0, 0.010 * abs(sin(rise)))) - turn @ rest
        return {'l': tuple(at - HIPS[i]), 'r': ANG(LEGS[i], turn)}

    def pose(lift=(0, 0, 0), tilt=(0, 0, 0), size=(1, 1, 1), feet=None, crank=0.0, drawer=0.0, dip=(0, 0, 0), dip2=(0, 0, 0), paper=(0.0, 0.0, 0.0), **more):
        """dip: (lean over the rows, lean over the columns, press) of the keys; paper: (sideways swing, stretched upwards, turned)."""
        frame_ = frame_of(MID, lift, tilt, size)
        out = {'body': {'l': lift, 'r': tilt, 's': size}, 'crank': {'r': (crank, 0, 0)}, 'drawer': {'l': (0, -drawer, 0)}}
        for name, d in (('keys', dip), ('keys_2', dip2)):
            out[name] = {'r': (d[0], d[1], 0), 'l': tuple(OUT * d[2])}
        exit_ = frame_ @ V((0, 0.208, TOP))                       # the paper leaves the roll here, its other end lies on the floor
        out['paper'] = {'l': (exit_.x, exit_.y - 0.208, 0), 'r': (0, 0, paper[0]), 's': (1, 1, exit_.z / TOP * (1 + paper[1]))}
        for i in range(8):
            out[LEGS[i]] = leg(i, frame_, (feet or {}).get(i, FEET[i]))
        return {**out, **more}

    def play_(name, f):
        ANG.before.clear()
        baked(stage, name, LENGTHS[name], lambda i, t: pose(**f(t)))

    # ---- walk: three steps in a second, four bars down and four in the air, each a little after its neighbour
    A = STRIDE * DOWN / 2

    def walk(t):
        a = t * STEPS * TAU
        feet = {}
        for i in range(8):
            row, right = i % 4, i // 4
            p = (t * STEPS + (0.5 if (row + right) % 2 else 0.0) + 0.045 * row + 0.02 * right) % 1
            if p < DOWN:
                y, z, x = lerp(-A, A, p / DOWN), 0.0, 0.0
            else:
                u = (p - DOWN) / (1 - DOWN)
                y, z, x = lerp(A, -A, ease(u)), 0.062 * sin(math.pi * u) ** 0.85, 0.018 * sin(math.pi * u)
            feet[i] = FEET[i] + V((x * (1 if right else -1), y, z))
        return dict(lift=(0.006 * sin(a), 0, 0.006 + 0.007 * sin(2 * a + 0.5)), tilt=(2.0 + 1.3 * sin(2 * a), 2.0 * sin(a + 0.4), 1.8 * sin(a)), feet=feet, crank=7 * sin(2 * a - 0.8) + 5 * sin(a), drawer=0.006 * max(0.0, sin(2 * a + 1)),
                    dip=(0.9 * sin(2 * a), 0.7 * sin(a), -0.001 + 0.001 * sin(2 * a)), dip2=(-0.9 * sin(2 * a + 0.6), 0.7 * sin(a + 1), -0.001), paper=(2.6 * sin(t * TAU) + 0.9 * sin(a - 1), 0.012 * sin(2 * a - 1), 0))
    play_('walk', walk)

    # ---- count: the crank goes round twice, the keys go down in waves, the paper jumps; one foot taps
    def count_(t):
        half, a = (t % 0.8) / 0.8, t / 1.6 * TAU
        turn = 360 * ease(half, 0.10, 0.62)
        clank = bell(half - 0.64, 0.035) + bell(half - 1.64, 0.035)
        pull = bell(half - 0.36, 0.13)
        fed = ease(half, 0.30, 0.64) * (1 - ease(half, 0.66, 0.98))
        w = 6 * a
        tap = [0.0] * 8
        for k in range(4):
            tap[0] = max(tap[0], bell(half - 0.10 - 0.24 * k, 0.055), bell(half - 1.10 - 0.24 * k, 0.055) if k == 0 else 0)
        feet = {0: FEET[0] + V((0, -0.012, 0.034)) * tap[0]}
        return dict(lift=(0, 0, -0.008 * clank + 0.004 * sin(2 * a)), tilt=(3.0 + 1.6 * pull - 1.8 * clank, 1.2 * sin(a) + 1.6 * pull, 1.6 * sin(a + 1)), feet=feet, crank=turn, drawer=0.018 * clank,
                    dip=(2.3 * cos(w), 2.0 * sin(w), -0.0035 + 0.002 * sin(2 * w)), dip2=(2.3 * cos(-w + 2.0), 2.0 * sin(-w + 2.0), -0.0035 + 0.002 * sin(2 * w + 2)), paper=(1.6 * sin(2 * a), 0.075 * fed + 0.02 * clank, 0))
    play_('count', count_)

    # ---- charge: it rears up, comes down, and the drawer shoots out at whoever stands before it
    rear = between([(0.0, dict(lift=(0, 0, 0), tilt=(0, 0, 0), up=(0,), out=(0,), feet=(0,))), (0.17, dict(lift=(0, 0.060, 0.050), tilt=(-17, 0, 2), up=(1,), out=(0.0,), feet=(1,))), (0.22, dict(lift=(0, 0.045, 0.050), tilt=(-15, 0, 2), up=(1,), out=(0.0,), feet=(1,))),
                    (0.30, dict(lift=(0, -0.085, -0.020), tilt=(9, 0, 0), up=(0,), out=(0.300,), feet=(0,))), (0.36, dict(lift=(0, -0.060, 0.000), tilt=(2, 0, -1), up=(0,), out=(0.270,), feet=(0,))), (0.48, dict(lift=(0, -0.055, -0.004), tilt=(4, 0, 0), up=(0,), out=(0.285,), feet=(0,))),
                    (0.60, dict(lift=(0, -0.030, 0.0), tilt=(1, 0, 0), up=(0,), out=(0.0,), feet=(0,))), (0.66, dict(lift=(0, 0.012, 0.004), tilt=(-4, 0, 0), up=(0,), out=(0.012,), feet=(0,))), (0.80, dict(lift=(0, 0, 0), tilt=(0, 0, 0), up=(0,), out=(0,), feet=(0,)))])

    def charge(t):
        q = rear(t)
        up = q['up'][0]
        feet = {}
        for i in (0, 4):
            s = 1 if i else -1
            feet[i] = FEET[i] + V((s * 0.02 * up, -0.100 * up + 0.012 * up * sin(t * 80 + i), 0.200 * up))
        for i in (1, 5):
            feet[i] = FEET[i] + V((0, -0.060 * up, 0.085 * up))
        jar = bell(t - 0.31, 0.035) + 0.7 * bell(t - 0.61, 0.03)
        ring = math.exp(-max(0, t - 0.30) / 0.10) * sin(max(0, t - 0.30) * 60) * (1 - ease(t, 0.6, 0.8))
        return dict(lift=q['lift'], tilt=q['tilt'], feet=feet, crank=-55 * up + 26 * ring, drawer=q['out'][0], dip=(4 * ring, 0, 0.004 * jar), dip2=(-4 * ring, 0, 0.007 * jar), paper=(4 * up - 5 * ring, -0.02 * jar, 0))
    play_('charge', charge)

    # ---- bow: it was right again. The front goes down, the drawer slides a little, up again
    def bow(t):
        k = ease(t, 0.04, 0.36) * (1 - ease(t, 0.62, 0.96))
        soft = bell(t - 0.42, 0.06)
        return dict(lift=(0, -0.030 * k, -0.020 * k), tilt=(19.0 * k + 1.5 * soft, 0, 0), feet={0: FEET[0] + V((0, -0.05 * k, 0.0)), 4: FEET[4] + V((0, -0.05 * k, 0.0)), 1: FEET[1] + V((0, -0.015 * k, 0)), 5: FEET[5] + V((0, -0.015 * k, 0))},
                    crank=-60 * ease(t, 0.10, 0.40) * (1 - ease(t, 0.60, 0.92)), drawer=0.055 * ease(t, 0.26, 0.40) * (1 - ease(t, 0.70, 0.80)), dip=(0, 0, -0.002 * k), dip2=(0, 0, -0.002 * k), paper=(0, 0.01 * k, 0))
    play_('bow', bow)

    # ---- banish: the sum does not come out. Keys and paper leave it, and the case comes down on its bottom
    LIE = -0.158
    down = between([(0.0, dict(lift=(0, 0, 0), tilt=(0, 0, 0), wide=(0,))), (0.10, dict(lift=(0, 0, 0.018), tilt=(-3, 0, 0), wide=(0,))), (0.18, dict(lift=(0, 0.02, 0.040), tilt=(-9, 3, 0), wide=(0.15,))), (0.34, dict(lift=(0, 0.03, LIE), tilt=(1.0, -1, 3), wide=(1.0,))),
                    (0.42, dict(lift=(0, 0.03, LIE + 0.030), tilt=(-3, 2.5, 3), wide=(0.9,))), (0.52, dict(lift=(0, 0.03, LIE), tilt=(0.8, 1.0, 3), wide=(1.0,))), (0.60, dict(lift=(0, 0.03, LIE + 0.006), tilt=(-0.5, 0.6, 3), wide=(1.0,))), (0.70, dict(lift=(0, 0.03, LIE), tilt=(0.6, 0.8, 3), wide=(1.0,))), (1.0, dict(lift=(0, 0.03, LIE), tilt=(0.6, 0.8, 3), wide=(1.0,)))])

    def banish(t):
        q = down(t)
        shiver = ease(t, 0, 0.04) * (1 - ease(t, 0.12, 0.18))
        tilt = tuple(x + shiver * 1.2 * sin(t * 100 + k * 2) for k, x in enumerate(q['tilt']))
        frame_ = frame_of(MID, q['lift'], tilt)
        w = q['wide'][0]
        feet = {i: f + V(((0.105 if f.x > 0 else -0.105) * w, f.y * 0.16 * w, 0.10 * bell(t - 0.26, 0.07) * (1 + 0.3 * sin(i * 2.2)))) for i, f in enumerate(FEET)}
        since = max(0.0, t - 0.13)
        more = {}
        for name, end, spin, high in (('keys', V((-0.46, -0.86, 0.0275)), 28, 3.05), ('keys_2', V((0.50, -0.80, 0.0275)), -34, 3.35)):
            k = clamp(since / 0.62)
            flight = 4 * k * (1 - k) * 0.55 * high / 3 + 0.10 * bell(t - 0.82, 0.05) * (t > 0.75) * ease(t, 0.75, 0.80) * (1 - ease(t, 0.86, 0.90))
            home = frame_ @ BED
            p = home.lerp(end, 1 - (1 - k) ** 1.35)
            p.z = lerp(home.z, end.z, ease(k, 0.0, 1.0)) + flight
            world = R(spin * k, 'Z').to_3x3() @ R(lerp(SLOPE + tilt[0], 360, 1 - (1 - k) ** 1.2), 'X').to_3x3()
            local = frame_.inverted() @ T(p) @ world.to_4x4()
            size = 1 + 0.75 * ease(k, 0.0, 0.7)
            more[name] = {'l': tuple(local.translation - BED), 'r': ANG(name, TILTED.transposed() @ local.to_3x3().normalized()), 's': (size, size, 1.0)}
        out = pose(lift=q['lift'], tilt=tilt, feet=feet, crank=-900 * (1 - math.exp(-since / 0.25)) - 40 * shiver * sin(t * 90), drawer=0.24 * ease(t, 0.14, 0.24) - 0.02 * bell(t - 0.35, 0.03), **more)
        fly = clamp(since / 0.80)                                  # the paper goes up like a snake and comes down behind
        k = 1 - (1 - fly) ** 1.6
        base = V(out['paper']['l'])
        out['paper'] = {'l': (base.x * (1 - k) + 0.16 * k, base.y * (1 - k) + 0.62 * k, 0.62 * sin(math.pi * fly) ** 1.2), 'r': (0, 14 * sin(math.pi * fly) * sin(fly * 9), 62 * k), 's': (1 - 0.0 * k, 1, lerp(out['paper']['s'][2], 0.10, ease(fly, 0.05, 0.9)))}
        return out

    ANG.before.clear()
    baked(stage, 'banish', 1.0, lambda i, t: banish(t))


def pictures(which):
    st = Studio(NAME)
    corridor(st, 0.95, 1.1, '#43302a')
    mid = V((0, 0.02, 0.40))
    if 'views' in which:
        st.show('walk', 0.0)
        a = st.shot((0.45, -2.25, 1.25), mid, 50, 620, 620, 16)
        b = st.shot((1.55, -1.25, 0.75), mid + V((0, 0.05, -0.02)), 42, 620, 620, 16)
        c = st.shot((0.12, -0.95, 0.98), (0, -0.05, 0.50), 40, 620, 620, 16)
        d = st.shot((-1.75, 1.75, 0.95), (0, 0.45, 0.28), 38, 620, 620, 16)
        st.save([[a, b, c, d]], 'auditor-views')
    if 'moves' in which:
        eye = (1.35, -1.75, 0.95)
        rows = [st.strip('walk', 1.0, eye, mid + V((0, 0.05, -0.04)), 40, when=[k / 24 for k in range(8)]), st.strip('count', 1.6, eye, mid, 42, loop=True), st.strip('charge', 0.8, (1.9, -1.35, 0.80), mid + V((0, -0.12, -0.03)), 38),
                st.strip('bow', 1.0, eye, mid, 40), st.strip('banish', 1.0, (1.7, -2.3, 1.35), (0, -0.05, 0.30), 32)]
        st.save(rows, 'auditor-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.0006, turn_limit=0.0012)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 600)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
