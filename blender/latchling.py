"""The Latchling: a porcelain page who holds on to other people's keys. An original resident of this hotel.

A figurine 34 cm high, once broken and mended with gold, as good china is: cream coat, gilt buttons, eyes painted shut.
He hangs with both hands on a ring with seven keys. The origin is that ring, where it hangs from your belt.

    blender --background --factory-startup --threads 3 --python blender/latchling.py -- make check pictures

His hands are places: the arms bend to reach them (`reach` from small_ones.py), so they never leave the ring by accident.
The script before this one: latchling_before_porcelain.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade_kit import *

NAME = 'latchling'
LENGTHS = {'swing': 1.6, 'tighten': 0.5, 'flee': 0.55, 'bite': 0.6}
LOOPS = ('swing',)
NODES = ['root', 'head', 'keys', 'body', 'legs', 'arm_left', 'fore_left', 'arm_right', 'fore_right']
SHOULDER = {s: V((s * 0.037, 0.002, -0.176)) for s in (-1, 1)}
ELBOW = {s: V((s * 0.073, -0.012, -0.112)) for s in (-1, 1)}
HAND = {s: V((s * 0.021, -0.012, -0.036)) for s in (-1, 1)}
NECK, HIP, HEAD = V((0, 0.002, -0.166)), V((0, 0.002, -0.272)), V((0, -0.004, -0.116))
SIDE = {-1: 'left', 1: 'right'}


def build():
    begin(34)
    china, brass = white('porcelain', 0.16), white('brass', 0.30, 0.45)
    CREAM, SHADE, MILK, ROSE = srgb('#fbf3de'), srgb('#c2aa7c'), srgb('#f7f1e6'), srgb('#e79a8c')
    GILT, OLD, HAIR, HAIR2 = srgb('#e2ad4a'), srgb('#8a5c20'), srgb('#7a4a28'), srgb('#3c2012')
    TEAL, TEAL2, SHOE, INK = srgb('#3f6f68'), srgb('#1c3a38'), srgb('#241a18'), srgb('#4a2c20')

    def crackle(co, scale=150):
        """Fine lines in the glaze."""
        return 1 - 0.16 * bell(noise.noise(co * scale), 0.035) - 0.08 * bell(noise.noise(co * scale * 2.1 + V((3, 1, 2))), 0.05)

    def glaze(a, b):
        return lambda co, n: tuple(x * crackle(co) for x in mix(a, b, 0.22 + 0.8 * noise.fractal(co * 28, 1, 2, 2) - 0.25 * n.z))

    # ---- head: one smooth form
    skull = ball('head', china, (0, 0, 0), 1, 4)
    for v in skull.data.vertices:
        n = v.co.normalized()
        front = max(0.0, -n.y)
        r = V((n.x * 0.0435, n.y * 0.0440, n.z * 0.0495))
        r.x *= 1 - 0.20 * ease(-n.z, 0.25, 1.0)            # a narrower chin
        r.y -= 0.0030 * ease(-n.z, 0.3, 0.9) * front
        out = 0.0036 * math.exp(-((n.x / 0.42 - math.copysign(1, n.x)) / 0.55) ** 2 - ((n.z + 0.30) / 0.26) ** 2)   # cheeks
        out += 0.0070 * math.exp(-(n.x / 0.105) ** 2) * (bell(n.z + 0.155, 0.10) + 0.42 * bell(n.z - 0.05, 0.17))    # nose
        out += 0.0024 * math.exp(-((abs(n.x) - 0.36) / 0.17) ** 2 - ((n.z - 0.055) / 0.105) ** 2)                      # lids, over eyes that are shut
        out -= 0.0016 * math.exp(-((abs(n.x) - 0.17) / 0.09) ** 2 - ((n.z - 0.09) / 0.15) ** 2)
        out += 0.0018 * math.exp(-(n.x / 0.17) ** 2 - ((n.z + 0.445) / 0.085) ** 2) - 0.0016 * math.exp(-(n.x / 0.20) ** 2 - ((n.z + 0.585) / 0.06) ** 2) + 0.0016 * math.exp(-(n.x / 0.22) ** 2 - ((n.z + 0.80) / 0.13) ** 2)
        v.co = r + n * out * (front > 0.12)
    skull.data.update()
    reduce(skull, 1500)

    def face(co, n):
        c = mix(MILK, srgb('#ead9c2'), 0.15 + 0.5 * noise.noise(co * 40))
        for s in (-1, 1):
            c = mix(c, ROSE, 0.60 * math.exp(-((co.x - s * 0.0215) / 0.0100) ** 2 - ((co.z + 0.0150) / 0.0085) ** 2) * (n.y < 0))
            c = mix(c, srgb('#d8b49c'), 0.35 * math.exp(-((co.x - s * 0.0155) / 0.0085) ** 2 - ((co.z - 0.0065) / 0.0035) ** 2) * (n.y < 0))
        return tuple(x * crackle(co) for x in c)
    paint(skull, face)
    tree = BVHTree.FromPolygons([v.co.copy() for v in skull.data.vertices], [list(p.vertices) for p in skull.data.polygons])

    def on_face(x, z, out=0.0004):
        hit, n, *_ = tree.ray_cast(V((x, -0.2, z)), V((0, 1, 0)))
        return (hit + n * out) if hit else V((x, 0, z))

    def stroke(pts, wide, color, taper=True):
        """A line of a very thin brush on the glaze: (x, z) in millimetres."""
        path = curve([V((x, 0, z)) * 0.001 for x, z in pts], 4)
        rows = []
        for i, p in enumerate(path):
            t = i / (len(path) - 1)
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            w = wide * 0.001 * (0.25 + 0.75 * sin(math.pi * clamp(t, 0.04, 0.96)) ** 0.7 if taper else 1)
            up = V((-d.z, 0, d.x)) * w
            rows.append([on_face((p + up).x, (p + up).z), on_face((p - up).x, (p - up).z)])
        return sheet('stroke', china, rows, lambda i, j, p: color, (0, -1, 0))
    paintwork = []
    for s in (-1, 1):
        paintwork.append(stroke([(s * 8.6, 2.6), (s * 11.5, 0.2), (s * 15.6, -0.9), (s * 19.6, 0.1), (s * 23.0, 2.9)], 0.62, INK))   # the closed lid
        for x, z, dx in ((12.0, 0.0, 0.2), (14.6, -0.8, 0.7), (17.3, -0.7, 1.2), (19.9, 0.3, 1.9), (22.3, 2.2, 2.6)):               # lashes
            paintwork.append(stroke([(s * x, z), (s * (x + dx * 0.5), z - 1.5), (s * (x + dx), z - 2.6)], 0.28, INK))
        paintwork.append(stroke([(s * 9.4, 12.6), (s * 14.5, 15.4), (s * 20.5, 15.0), (s * 24.5, 12.2)], 0.62, HAIR))               # brows, untroubled
        paintwork.append(stroke([(s * 9.8, 6.6), (s * 14.8, 8.9), (s * 20.2, 8.4), (s * 23.6, 5.8)], 0.22, srgb('#c69a80')))
    paintwork.append(stroke([(-5.6, -20.6), (-3.0, -19.4), (0, -20.2), (3.0, -19.4), (5.6, -20.6)], 1.15, srgb('#b8483e')))
    paintwork.append(stroke([(-4.0, -22.2), (0, -23.0), (4.0, -22.2)], 1.10, srgb('#cf6a5c')))
    paintwork.append(stroke([(-6.2, -20.8), (-3.0, -20.9), (0, -21.4), (3.0, -20.9), (6.2, -20.8)], 0.30, srgb('#6e221e')))
    # where he broke once: filled with gold
    for line, w in (([(27.0, 24.0), (23.5, 17.5), (26.0, 10.0), (28.5, 2.0), (26.5, -6.0), (29.0, -13.0)], 0.75), ([(26.0, 10.0), (32.0, 9.0), (37.0, 12.0)], 0.6), ([(28.5, 2.0), (33.5, -2.5), (37.0, -3.0)], 0.5), ([(23.5, 17.5), (18.0, 20.5), (13.0, 27.0)], 0.5)):
        paintwork.append(stroke(line, w, GILT))
    # ---- hair: modelled in one piece with him, waved, a curl before each ear
    hair = ball('hair', china, (0, 0, 0), 1, 3)
    for v in hair.data.vertices:
        n = v.co.normalized()
        wave = 0.0017 * sin(n.x * 17 + 3.5 * sin(n.z * 4 + 1) + n.y * 4)
        v.co = V((n.x * 0.0482, n.y * 0.0496 + 0.0022, n.z * 0.0535 + 0.0010)) + n * wave
    bm = bmesh.new()
    bm.from_mesh(hair.data)
    gone = []
    for f in bm.faces:
        n = f.calc_center_median().normalized()
        edge = 0.36 - 0.55 * ease(abs(n.x), 0.55, 0.88)
        if (n.y < 0.10 and n.z < edge and abs(n.x) < 0.93) or n.z < -0.52:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    rim = [e for e in bm.edges if len(e.link_faces) == 1]
    lip = bmesh.ops.extrude_edge_only(bm, edges=rim)['geom']
    for v in [g for g in lip if isinstance(g, bmesh.types.BMVert)]:
        v.co *= 0.90
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(hair.data)
    bm.free()
    hair.data.polygons.foreach_set('use_smooth', [True] * len(hair.data.polygons))
    brown = lambda co, n: tuple(x * crackle(co, 90) for x in mix(HAIR, HAIR2, 0.35 + 0.9 * sin(co.x * 380 + 3.5 * sin(co.z * 85 + 1) + co.y * 90) * 0.5 + 0.2 * noise.noise(co * 60)))
    paint(hair, brown)
    curls = []
    for s in (-1, 1):
        for k, (x, y, z, r) in enumerate(((0.0420, -0.0115, 0.0010, 0.0082), (0.0425, -0.0080, -0.0120, 0.0072), (0.0410, -0.0040, -0.0230, 0.0060))):
            curls.append(paint(ball('curl', china, (s * x, y, z), (r * 0.72, r, r), 2), brown))
        curls.append(paint(ball('ear', china, (s * 0.0435, 0.0070, -0.0060), (0.0045, 0.0075, 0.0105), 2), face))
    # ---- the cap of a page, cream and gold
    cap = lathe('cap', china, [(0.0275, -0.004), (0.0300, 0.0), (0.0300, 0.0035), (0.0288, 0.0045), (0.0296, 0.0140), (0.0308, 0.0175), (0.0290, 0.0205), (0.0150, 0.0220), (0, 0.0222)], 22)

    def capped(co, n):
        return GILT if co.z < 0.004 or 0.0145 < co.z < 0.0195 else glaze(CREAM, SHADE)(co, n)
    hat = [paint(cap, capped), dye(ball('knob', china, (0, 0, 0.0235), 0.0042, 1), GILT, 0.3)]
    for k in range(9):  # painted loops round the band
        a = lerp(-1.25, 1.25, k / 8)
        hat.append(dye(torus('loop', china, 0.0032, 0.0006, (sin(a) * 0.0296, -cos(a) * 0.0296, 0.0092), (90, 0, math.degrees(a)), 7, 3), GILT, 0.3))
    move(hat, Matrix.Translation((0.004, 0.004, 0.0435)) @ Matrix.Rotation(math.radians(9), 4, 'Y') @ Matrix.Rotation(math.radians(-5), 4, 'X'))
    neck = limb('neck', china, [(0, 0.004, -0.058), (0, 0.004, -0.046), (0, 0.002, -0.034)], lambda t, a: 0.0165 - 0.002 * sin(t * math.pi), lambda t, a, p: MILK, 10)
    head = [skull, *paintwork, hair, *curls, *hat, neck]
    move(head, Matrix.Translation(HEAD))

    # ---- the coat, buttoned up to the chin
    levels = [(-0.1610, 0.0190, 0.0165), (-0.1650, 0.0250, 0.0190), (-0.1720, 0.0380, 0.0220), (-0.1800, 0.0425, 0.0245), (-0.1950, 0.0405, 0.0270), (-0.2150, 0.0345, 0.0255), (-0.2330, 0.0315, 0.0240), (-0.2430, 0.0335, 0.0255), (-0.2600, 0.0415, 0.0320), (-0.2780, 0.0485, 0.0380), (-0.2930, 0.0535, 0.0425), (-0.2950, 0.0525, 0.0415), (-0.2900, 0.0440, 0.0340), (-0.2700, 0.0300, 0.0240)]
    rows = []
    for z, w, d in levels:
        hang = ease(-z, 0.240, 0.295)
        row = []
        for k in range(30):
            a = k / 30 * TAU
            r = 1 + 0.075 * hang * sin(a * 7 + 0.8)
            row.append((sin(a) * w * r, -cos(a) * d * r + 0.002, z - 0.006 * hang * (cos(a) < -0.2)))
        rows.append(row)
    trim = {10, 11}
    coat = [sheet('coat', china, rows, lambda i, j, p: GILT if i in trim else tuple(x * crackle(p) * (0.55 if i > 11 else 1) for x in mix(CREAM, SHADE, 0.12 + 0.55 * max(0, sin(j / 30 * TAU * 7 + 3.9)) * ease(-p.z, 0.243, 0.29) + 0.5 * noise.noise(p * 45))), (0, 0, 1), wrap=True)]
    if sum(f.normal.dot(V((f.center.x, f.center.y, 0))) * f.area for f in coat[0].data.polygons[:270]) < 0:
        coat[0].data.flip_normals()

    def on_coat(a, z, out=0.0):
        for (z0, w0, d0), (z1, w1, d1) in zip(levels, levels[1:]):
            if z1 <= z <= z0:
                t = (z - z0) / (z1 - z0)
                w, d = lerp(w0, w1, t) + out, lerp(d0, d1, t) + out
                r = 1 + 0.075 * ease(-z, 0.240, 0.295) * sin(a * 7 + 0.8)
                return V((sin(a) * w * r, -cos(a) * d * r + 0.002, z))
        return V((0, 0, z))
    line = lambda pts, r, c=GILT, sides=4: dye(tube('trim', china, pts, r, sides), c, 0.25, 200)
    coat.append(line([on_coat(0.30 - 0.22 * ease(-z, 0.17, 0.22), z, 0.0004) for z in [lerp(-0.166, -0.293, i / 13) for i in range(14)]], 0.0009))
    collar = [[V((sin(a) * r, -cos(a) * r * 0.92 + 0.003, z)) for a in (lerp(0.22, TAU - 0.22, k / 18) for k in range(19))] for r, z in ((0.0205, -0.1640), (0.0212, -0.1560), (0.0222, -0.1520), (0.0200, -0.1520), (0.0185, -0.1600))]
    coat.append(sheet('collar', china, collar, lambda i, j, p: GILT if i in (2, 3) else CREAM, (0, 0, 1)))
    coat.append(dye(torus('neckline', china, 0.0205, 0.0026, (0, 0.003, -0.1590), (0, 0, 0), 22, 5, (1, 0.92, 1)), GILT, 0.3, 200))
    belt = [on_coat(k / 24 * TAU, -0.2355, 0.0010) for k in range(24)]
    coat.append(dye(tube('belt', china, belt, 0.0024, 4, closed=True), srgb('#5a2a20'), 0.4, 120))
    metal = [paint(box('buckle', brass, (0.0110, 0.0022, 0.0080), on_coat(0, -0.2355, 0.0032), bevel=0.0008, segments=1), lambda co, n: GILT)]
    for a in (-0.42, 0.42):  # two rows
        for z in (-0.180, -0.194, -0.208, -0.222):
            q, n = on_coat(a * (1.05 - 0.25 * ease(-z, 0.18, 0.222)), z, 0.0006), V((sin(a), -cos(a), 0))
            metal.append(paint(aim(lathe('button', brass, [(0.0031, 0), (0.0026, 0.0012), (0.0010, 0.0021), (0, 0.0021)], 8), q, n), lambda co, n_: mix(GILT, OLD, 0.2 + 0.6 * noise.noise(co * 300))))
    for s in (-1, 1):  # epaulettes
        coat.append(dye(ball('epaulette', china, (s * 0.0375, 0.002, -0.1685), (0.0115, 0.0125, 0.0042), 2), GILT, 0.5, 300))

    # ---- legs that dangle, one shoe over the other
    legs = []
    for s, knee, foot in ((-1, V((-0.0165, -0.0150, -0.3250)), V((-0.0075, 0.0010, -0.3780))), (1, V((0.0180, -0.0080, -0.3270)), V((0.0120, 0.0090, -0.3820)))):
        hip = V((s * 0.0150, 0.002, -0.2700))
        path = even([hip, hip.lerp(knee, 0.5) + V((s * 0.001, -0.002, 0)), knee, knee.lerp(foot, 0.5), foot], 15)
        size = [(0, 0.0165), (0.30, 0.0160), (0.44, 0.0150), (0.47, 0.0128), (0.50, 0.0098), (0.62, 0.0112), (0.85, 0.0072), (1, 0.0068)]

        def dressed(t, a, p):
            return tuple(x * crackle(p) for x in (mix(TEAL, TEAL2, 0.3 + 0.8 * noise.noise(p * 60)) if t < 0.43 else GILT if t < 0.48 else mix(MILK, SHADE, 0.10 + 0.25 * (sin(a * 6) > 0.6))))
        legs.append(limb('leg', china, path, lambda t, a: table(size, t), dressed, 10, caps=(True, True)))
        tip = V((s * 0.10, -0.75, -0.62)).normalized()
        shoe = even([foot + V((0, 0.0085, -0.0015)), foot + V((0, 0.001, -0.0035)), foot + tip * 0.0150, foot + tip * 0.0275], 8)
        legs.append(limb('shoe', china, shoe, lambda t, a: (table([(0, 0.0060), (0.3, 0.0090), (0.75, 0.0092), (1, 0.0035)], t), table([(0, 0.0062), (0.3, 0.0086), (0.75, 0.0060), (1, 0.0030)], t)), lambda t, a, p: mix(SHOE, srgb('#6a5a50'), 0.35 * (sin(a) > 0.6)), 9, caps=(True, True)))
        legs.append(dye(torus('buckle', china, 0.0036, 0.0008, foot + tip * 0.0100 + V((0, -0.0045, 0.0068)), (52, 0, 0), 8, 3), GILT))

    # ---- arms: the sleeve has slipped down, a white wrist, small hands
    arms, fores = {}, {}
    for s in (-1, 1):
        a, b, c = SHOULDER[s], ELBOW[s], HAND[s]
        cloth = lambda t, q, p: tuple(x * crackle(p) for x in mix(CREAM, SHADE, 0.15 + 0.35 * max(0, sin(t * 26 + sin(q) * 1.5)) + 0.4 * noise.noise(p * 50)))
        arms[s] = [limb('upper', china, even([a.lerp(b, -0.14), a.lerp(b, 0.5) + V((s * 0.002, 0, 0)), b.lerp(a, -0.04)], 8), lambda t, q: table([(0, 0.0120), (0.3, 0.0138), (0.8, 0.0112), (1, 0.0112)], t) * (1 + 0.05 * sin(t * 26 + sin(q) * 1.5)), cloth, 10, caps=(True, True))]
        way = (c - b).normalized()
        cuff = b.lerp(c, 0.46)
        fore = [dye(ball('elbow', china, b, 0.0122, 2), CREAM), limb('fore', china, [b - way * 0.004, b + way * 0.008, b.lerp(c, 0.28), cuff - way * 0.004], lambda t, q: table([(0, 0.0110), (0.5, 0.0116), (1, 0.0118)], t) * (1 + 0.05 * sin(t * 20 + sin(q) * 1.5)), cloth, 10, caps=(True, False)),
                limb('cuff', china, [cuff - way * 0.006, cuff - way * 0.0055, cuff + way * 0.004, cuff + way * 0.0042, cuff - way * 0.004], lambda t, q: (0.0110, 0.0142, 0.0146, 0.0118, 0.0070)[round(t * 4)], lambda t, q, p: (GILT, GILT, TEAL, GILT, TEAL2)[round(t * 4)], 12, caps=(False, True)),
                limb('wrist', china, [cuff - way * 0.004, b.lerp(c, 0.66), b.lerp(c, 0.88), c - way * 0.002], lambda t, q: table([(0, 0.0072), (0.6, 0.0058), (1, 0.0066)], t), lambda t, q, p: tuple(x * crackle(p) for x in MILK), 9)]
        palm = ball('palm', china, c + V((s * 0.0015, 0.001, -0.0010)), (0.0072, 0.0068, 0.0085), 2)
        fore.append(paint(palm, lambda co, n: MILK))
        for k in range(4):  # fingers over the brass from behind, the thumb from the front
            x = c.x + s * (0.0052 - 0.0036 * k)
            pts = even([(x, c.y + 0.0040, c.z + 0.0010), (x, c.y + 0.0010, c.z + 0.0090), (x, c.y - 0.0055, c.z + 0.0085), (x, c.y - 0.0078, c.z + 0.0020)], 6)
            fore.append(limb('finger', china, pts, lambda t, q: 0.0021 * (1 - 0.25 * t), lambda t, q, p: mix(MILK, ROSE, 0.25 * t), 5, caps=(False, True)))
        fore.append(limb('thumb', china, even([(c.x - s * 0.0040, c.y - 0.0045, c.z - 0.0060), (c.x - s * 0.0072, c.y - 0.0085, c.z - 0.0010), (c.x - s * 0.0050, c.y - 0.0092, c.z + 0.0040)], 5), lambda t, q: 0.0024 * (1 - 0.3 * t), lambda t, q, p: mix(MILK, ROSE, 0.2 * t), 5, caps=(False, True)))
        fores[s] = fore

    # ---- the ring and its seven keys: they part to the left and right of him
    R = 0.036
    ring = tube('ring', brass, [(sin(a) * R, 0, cos(a) * R) for a in (k / 30 * TAU for k in range(30))], 0.0030, 6, closed=True)
    keys = [paint(ring, lambda co, n: mix(GILT, OLD, 0.25 + 0.9 * noise.noise(co * 60)))]
    for k, (where, out, back, long, no) in enumerate(((-128, 46, -4, 0.44, '7'), (-108, 60, 8, 0.52, ''), (-88, 32, 24, 0.48, '31'), (92, 30, 22, 0.54, ''), (110, 58, 4, 0.46, '58'), (130, 44, -6, 0.50, ''), (180, 8, 34, 0.56, '12'))):
        made = room_key((k * 5 + 1) % 6, long, brass, no, k % 5, k * 1.3, False, 0.0145, k % 5, 1 if where > 0 else -1)
        a = math.radians(where)
        side = 1 if where > 0 else -1
        move(made, Matrix.Translation((sin(a) * R, 0, cos(a) * R)) @ Matrix.Rotation(math.radians(-side * out), 4, 'Y') @ Matrix.Rotation(math.radians(back), 4, 'X') @ Matrix.Rotation(math.radians(8 * sin(k * 2.0)), 4, 'Z') @ Matrix.Scale(0.185, 4))
        keys += made

    whole = head + coat + metal + legs + keys + [o for s in (-1, 1) for o in arms[s] + fores[s]]
    big = Matrix.Scale(10, 4)  # the shadows are made for things of half a metre
    move(whole, big)
    bake_ao(head + coat + metal + legs + [o for s in (-1, 1) for o in arms[s] + fores[s]], 14, 0.16, 0.45, 1.0)
    bake_ao(keys, 10, 0.10, 0.45, 1.0)
    move(whole, big.inverted())
    print('SIZE', {'head': count(head), 'coat': count(coat + metal), 'legs': count(legs), 'arms': count([o for s in (-1, 1) for o in arms[s] + fores[s]]), 'keys': count(keys)})
    node('keys', (0, 0, 0), keys)
    node('body', (0, 0, 0), coat + metal)
    node('head', NECK, head, 'body')
    node('legs', HIP, legs, 'body')
    for s in (-1, 1):
        node(f'arm_{SIDE[s]}', SHOULDER[s], arms[s], 'body')
        node(f'fore_{SIDE[s]}', ELBOW[s], fores[s], f'arm_{SIDE[s]}')


def clips(stage):
    ANG = Angles()

    def pose(body, at, keys, head, legs, hands=None, palm=None, keys_at=(0, 0, 0)):
        """hands: where they are, as places beside the ring; None holds the ring, wherever it swings."""
        turn, kturn = turned(body), turned(keys)
        out = {'keys': {'r': keys, 'l': keys_at}, 'body': {'r': body, 'l': at}, 'head': {'r': head}, 'legs': {'r': legs}}
        for s in (-1, 1):
            top = turn @ SHOULDER[s] + V(at)
            goal = V(keys_at) + kturn @ HAND[s]
            if hands and hands[s] is not None:
                where, w = hands[s]
                goal = goal.lerp(V(where), w)
            pole = turn @ V((s * 1.0, -0.12 + 0.10 * (goal.y < -0.05), -0.25))
            r1, r2 = reach(top, SHOULDER[s], ELBOW[s], HAND[s], goal, pole)
            if palm and palm[s]:
                r2 = r2 @ turned(palm[s])
            out[f'arm_{SIDE[s]}'] = {'r': ANG(f'arm_{SIDE[s]}', turn.transposed() @ r1)}
            out[f'fore_{SIDE[s]}'] = {'r': ANG(f'fore_{SIDE[s]}', r1.transposed() @ r2)}
        return out

    def swing(a):
        """He swings under the ring, the keys a little before him, his legs a little after."""
        s1, late, later = sin(a), sin(a - 0.55), sin(a - 1.25)
        return dict(keys=(3 * sin(2 * a + 0.4), 5.0 * sin(a + 0.35), 4 * s1), body=(4 + 2.2 * sin(2 * a - 0.2), 9.5 * late, 7 * sin(a - 0.8)), at=(0, 0, 0.0025 * sin(2 * a - 0.5)),
                    head=(5 + 2 * sin(2 * a - 1.0), -6.5 * sin(a - 0.85), 5 * sin(a - 1.4)), legs=(7 * sin(2 * a - 1.4) - 3, 13 * later - 4 * late, 5 * later))

    def play_(name, f):
        ANG.before.clear()
        baked(stage, name, LENGTHS[name], lambda i, t: pose(**f(t)))
    play_('swing', lambda t: swing(t / 1.6 * TAU))
    first = swing(0.0)
    # ---- tighten: he pulls himself up to the ring, holds, and lets himself down again
    pull = between([(0.0, {**first}), (0.07, {**first, 'at': (0, 0, -0.006), 'head': (-4, 2, 0), 'legs': (6, 2, 0)}),
                    (0.19, dict(keys=(-9, 0, -5), body=(-7, 2, 3), at=(0, 0.004, 0.026), head=(17, 0, -4), legs=(-46, 0, 0))), (0.26, dict(keys=(6, -3, 4), body=(-5, -3, -4), at=(0, 0.004, 0.022), head=(15, 3, 4), legs=(-40, 4, 0))),
                    (0.33, dict(keys=(-3, 2, 0), body=(-5, 2, 2), at=(0, 0.004, 0.024), head=(17, -2, -2), legs=(-43, -3, 0))), (0.5, {**first})])
    play_('tighten', pull)

    # ---- flee: one hand slips, then the other; he falls as he hung, with his eyes shut
    drop = between([
        (0.0, {**first, 'l': (0.0,), 'r': (0.0,), 'fall': (0.0,)}),
        (0.09, dict(keys=(4, -6, 0), body=(2, -12, 8), at=(0.004, 0, -0.004), head=(12, 10, 0), legs=(-6, -10, 0), l=(1.0,), r=(0.0,), fall=(0.0,))),
        (0.19, dict(keys=(-4, 7, 6), body=(4, 16, 22), at=(0.016, 0, -0.022), head=(4, -14, -10), legs=(-12, 20, 0), l=(1.0,), r=(0.0,), fall=(0.0,))),
        (0.25, dict(keys=(8, -9, -8), body=(2, 12, 30), at=(0.018, 0, -0.030), head=(8, -10, -14), legs=(-4, 8, 0), l=(1.0,), r=(1.0,), fall=(0.02,))),
        (0.55, dict(keys=(-5, 4, 3), body=(26, 30, 74), at=(0.03, 0.02, -0.03), head=(16, -4, -10), legs=(-34, 6, 0), l=(1.0,), r=(1.0,), fall=(1.0,)))])

    def flee(t):
        q = drop(t)
        k = clamp((t - 0.22) / 0.33)
        at = V(q['at']) + V((0, 0, -0.95 * k ** 2))
        turn = turned(q['body'])
        up = lambda s: at + turn @ V((s * (0.062 + 0.012 * sin(t * 30 + s)), -0.030, -0.075 - 0.02 * (1 - k)))
        return dict(body=q['body'], at=tuple(at), keys=q['keys'], head=q['head'], legs=q['legs'], hands={-1: (up(-1), clamp(q['l'][0])), 1: (up(1), clamp(q['r'][0]))}, keys_at=(0, 0, 0.012 * bell(t - 0.29, 0.03) - 0.55 * ease(t, 0.36, 0.55) ** 1.5))
    play_('flee', flee)

    # ---- bite: only a pinch. Both hands let go, nip, and are back on the ring before he falls
    nip = between([
        (0.0, {**first, 'out': (0.0,), 'gap': (0.045,)}),
        (0.09, dict(keys=(5, 0, 0), body=(9, 0, 0), at=(0, 0.010, -0.010), head=(-6, 0, 0), legs=(16, 0, 0), out=(0.0,), gap=(0.050,))),
        (0.19, dict(keys=(-12, 0, 0), body=(-15, 0, 2), at=(0, -0.012, 0.012), head=(10, 0, -4), legs=(-34, 0, 0), out=(1.0,), gap=(0.052,))),
        (0.235, dict(keys=(6, 3, 0), body=(-17, 0, 2), at=(0, -0.016, 0.010), head=(14, 0, -4), legs=(-26, 0, 0), out=(1.0,), gap=(0.009,))),
        (0.29, dict(keys=(-5, -3, 0), body=(-15, 0, 0), at=(0, -0.012, 0.004), head=(8, 0, 4), legs=(-10, 0, 0), out=(1.0,), gap=(0.040,))),
        (0.335, dict(keys=(3, 2, 0), body=(-14, 0, -2), at=(0, -0.012, -0.004), head=(13, 0, 4), legs=(4, 0, 0), out=(1.0,), gap=(0.009,))),
        (0.42, dict(keys=(-3, 0, 2), body=(-2, 0, 0), at=(0, 0, -0.012), head=(6, 0, 0), legs=(20, 0, 0), out=(0.0,), gap=(0.040,))),
        (0.50, dict(keys=(6, 0, -2), body=(7, 0, 0), at=(0, 0.002, -0.004), head=(-2, 0, 0), legs=(-12, 0, 0), out=(0.0,), gap=(0.045,))),
        (0.6, {**first, 'out': (0.0,), 'gap': (0.045,)})])

    def bite(t):
        q = nip(t)
        w = clamp(q['out'][0])
        at = {s: (V((s * q['gap'][0], -0.155 - 0.02 * bell(q['gap'][0], 0.02), -0.150)) + V(q['at']), w) for s in (-1, 1)}
        return dict(body=q['body'], at=q['at'], keys=q['keys'], head=q['head'], legs=q['legs'], hands=at, palm={s: (-30 * w, 0, s * 25 * w) for s in (-1, 1)})
    play_('bite', bite)


def pictures(which):
    st = Studio(NAME)
    st.corridor(0.24, 1.3, None)
    st.lamp((0.05, -0.55, -0.10), '#ffd0a0', 1.1, 0.04)
    mid = V((0, 0, -0.17))
    if 'views' in which:
        st.show('swing', 0.0)
        a = st.shot((0.10, -1.05, -0.13), mid, 60, 620, 620, 16)
        st.show('swing', 0.5)
        b = st.shot((0.62, -0.75, -0.02), mid, 58, 620, 620, 16)
        c = st.shot((0.03, -0.42, -0.10), (0, 0, -0.115), 62, 620, 620, 16)
        d = st.shot((-0.34, 0.62, 0.02), mid, 45, 620, 620, 16)
        st.save([[a, b, c, d]], f'{NAME}-views')
    if 'moves' in which:
        eye = (0.18, -0.95, -0.12)
        rows = [st.strip('swing', 1.6, eye, mid, 48, loop=True), st.strip('tighten', 0.5, eye, mid, 48), st.strip('flee', 0.55, eye, (0, 0, -0.26), 38), st.strip('bite', 0.6, (0.42, -0.85, -0.06), mid, 48, when=[0, 0.09, 0.19, 0.235, 0.29, 0.335, 0.42, 0.55])]
        # as the game hangs him: at the lower right of the view
        st.show('swing', 0.3)
        for o in st.parts:
            pass
        rows.append([st.shot((-0.34, -0.62, h), (-0.34, 0.4, h), 24, 320, 260, 8) if k < 4 else st.shot((-0.34, -0.62, h), (-0.34, 0.4, h), 24, 320, 260, 8) for k, h in enumerate((0.30, 0.24, 0.18, 0.12, 0.30, 0.24, 0.18, 0.12))])
        st.save(rows, f'{NAME}-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.0004)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 300)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
