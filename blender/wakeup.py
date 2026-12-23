"""The Wake-Up Call (file: wakeup.glb): somebody asked to be woken at seven. An original resident of this hotel.

A dented brass alarm clock, 0.55 m high, that goes from door to door on two stubby feet. Two bells, a hammer between them,
a cream dial that has seen a lot of tea, and on its winding key the luggage label of the guest it is still looking for.
It has no face but the one every clock has. It always says seven.

    blender --background --factory-startup --threads 2 --python blender/wakeup.py -- make check pictures

Its root stands on the floor between its feet; it looks to -Y (+z in the game).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_kit import *

NAME = 'wakeup'
LENGTHS = {'hop': 0.7, 'ring': 1.0, 'settle': 0.8, 'burst': 0.9}
LOOPS = ('hop', 'ring')
NODES = ['root', 'body', 'hand_hour', 'hand_minute', 'hammer', 'bell_left', 'bell_right', 'key_wind', 'label', 'foot_left', 'foot_right', 'back', 'spring', 'wheel_1', 'wheel_2']
C = V((0, 0, 0.215))                       # the middle of the drum
BASE = V((0, 0, 0.048))                    # the body leans and squashes from here
ANKLE = {'foot_left': V((-0.080, 0, 0.052)), 'foot_right': V((0.080, 0, 0.052))}  # left and right as you see them from the front
LEAN = 32                                  # how far the bells stand apart
WHEELS = {'wheel_1': (V((-0.076, 0.050, 0.238)), 0.040), 'wheel_2': (V((0.074, 0.046, 0.196)), 0.043)}
SPRING, PRESSED = V((0, 0.014, 0.215)), 0.10
NUMBER = '41'
GOLD, OLD, BROWN = srgb('#ecc678'), srgb('#74522a'), srgb('#24170e')
VERDIGRIS, CREAM, TEA, INK, STEEL = srgb('#5c8068'), srgb('#f1e5c6'), srgb('#a8834a'), srgb('#17120f'), srgb('#23283a')


def brassy(co, n):
    c = mix(GOLD, OLD, 0.26 + 1.25 * noise.fractal(co * 11, 1, 2, 3))
    c = mix(c, BROWN, 0.80 * ease(noise.noise(co * 17 + V((4, 0, 0))), 0.10, 0.52))
    return mix(c, VERDIGRIS, 0.75 * ease(noise.noise(co * 14 + V((0, 9, 0))), 0.20, 0.50))


def dent(p):
    """What the stairs did to it."""
    d = p - C
    r, a = math.hypot(d.x, d.z), math.degrees(math.atan2(d.z, d.x))
    if r < 0.126:
        return p
    k = 0.0
    for at, deep, wide, y, wy in ((41, 0.015, 9, -0.078, 0.045), (152, 0.013, 10, 0.020, 0.045), (207, 0.010, 7, -0.088, 0.04), (-28, 0.014, 11, 0.035, 0.045), (62, 0.010, 9, 0.030, 0.04)):
        k += deep * math.exp(-(((a - at + 180) % 360 - 180) / wide) ** 2 - ((d.y - y) / wy) ** 2)
    k += 0.0012 * noise.noise(p * 24)
    return V((C.x + d.x * (1 - k / r), p.y, C.z + d.z * (1 - k / r)))


def build():
    begin(21)
    brass, paper = white('brass', 0.30, 0.38), white('paper', 0.88)

    # ---- the drum: one turned piece, from the bottom of the open back round the outside to the seat of the dial
    form = [(0.0, -0.010), (0.060, -0.010), (0.117, -0.012), (0.120, -0.040), (0.121, -0.074), (0.125, -0.083), (0.140, -0.086), (0.152, -0.081), (0.158, -0.070), (0.163, -0.054), (0.166, -0.030), (0.167, -0.002), (0.166, 0.026),
            (0.163, 0.049), (0.159, 0.058), (0.163, 0.064), (0.172, 0.069), (0.1765, 0.078), (0.175, 0.088), (0.167, 0.095), (0.157, 0.095), (0.149, 0.089), (0.144, 0.080), (0.1415, 0.066)]
    drum = lathe('drum', brass, form, 44, C, (90, 0, 0))
    for v in drum.data.vertices:
        v.co = dent(v.co)
    drum.data.update()

    def drum_tone(co, n):
        r = math.hypot(co.x, co.z - C.z)
        c = brassy(co, n)
        if co.y > 0.004 and r < 0.1225:
            return mix(BROWN, dim(OLD, 0.5), 0.5 * ease(co.y, 0.02, 0.08))
        if abs(co.y + 0.058) < 0.004 or abs(co.y - 0.070) < 0.003:
            c = mix(c, BROWN, 0.75)
        c = mix(c, BROWN, 0.55 * bell(r - 0.1445, 0.004) * (co.y < -0.06))
        return mix(c, mix(GOLD, CREAM, 0.3), 0.55 * bell(r - 0.1765, 0.005) * (co.y < -0.06))
    body = [paint(drum, drum_tone)]

    # ---- the dial
    yd = -0.0665
    rows = [[C + V((sin(a) * r, yd, cos(a) * r)) for a in (k / 40 * TAU for k in range(40))] for r in (0.003, 0.030, 0.058, 0.086, 0.112, 0.130, 0.1425)]

    def enamel(i, j, p):
        d = p - C
        r = math.hypot(d.x, d.z)
        c = mix(CREAM, TEA, 0.10 + 0.38 * ease(r, 0.105, 0.145) + 0.40 * max(0.0, noise.fractal(p * 17, 1, 2, 2)))
        ring = abs(math.hypot(d.x - 0.040, d.z + 0.030) - 0.055)
        return mix(c, TEA, 0.42 * bell(ring, 0.011))
    body.append(sheet('dial', brass, rows, enamel, (0, -1, 0), wrap=True))
    y = yd - 0.0012
    at = lambda r, a: (C.x + r * sin(math.radians(a)), C.z + r * cos(math.radians(a)))
    marks = []
    for k in range(60):
        w, r0 = (0.0017, 0.1265) if k % 5 == 0 else (0.0007, 0.1290)
        marks += spun([[(-w, r0), (w, r0), (w, 0.1345), (-w, 0.1345)]], k * 6, (C.x, C.z))
    for r in (0.1262, 0.1352):
        marks += [[at(r - 0.0006, a), at(r + 0.0006, a), at(r + 0.0006, a + 9), at(r - 0.0006, a + 9)] for a in range(0, 360, 9)]
    for k, text in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        marks += [[(x, z) for x, z in p] for p in spun(roman(text, 0.0330), k * 30, at(0.1055, k * 30))]
    small = V((0, 0, -0.050))                                    # the little dial for the alarm, set to seven as well
    marks += [[(C.x + r_ * sin(a), C.z + small.z + r_ * cos(a)) for r_, a in ((0.0225, a0), (0.0237, a0), (0.0237, a0 + TAU / 20), (0.0225, a0 + TAU / 20))] for a0 in (k / 20 * TAU for k in range(20))]
    for k in range(12):
        marks += spun([[(-0.0006, 0.0185), (0.0006, 0.0185), (0.0006, 0.0222), (-0.0006, 0.0222)]], k * 30, (C.x, C.z + small.z))
    marks += spun([[(-0.0014, -0.004), (0.0014, -0.004), (0.0004, 0.0175), (-0.0004, 0.0175)]], 210, (C.x, C.z + small.z))
    body.append(flat('marks', brass, marks, y, INK))
    cracks = []
    for line in ([(-0.128, 0.040), (-0.100, 0.028), (-0.086, 0.034), (-0.056, 0.014), (-0.030, 0.018)], [(-0.086, 0.034), (-0.070, 0.052), (-0.066, 0.078)], [(0.060, -0.126), (0.048, -0.098), (0.054, -0.080), (0.036, -0.058)]):
        for i, (a, b) in enumerate(zip(line, line[1:])):
            d = V((b[0] - a[0], b[1] - a[1])).normalized()
            w0, w1 = [0.0009 * (1 - q / len(line)) + 0.0002 for q in (i, i + 1)]
            cracks.append([(C.x + a[0] - d.y * w0, C.z + a[1] + d.x * w0), (C.x + a[0] + d.y * w0, C.z + a[1] - d.x * w0), (C.x + b[0] + d.y * w1, C.z + b[1] - d.x * w1), (C.x + b[0] - d.y * w1, C.z + b[1] + d.x * w1)])
    body.append(flat('cracks', brass, cracks, y + 0.0004, srgb('#6a5030')))

    # ---- what you can look at when its back is open: a plate, a big wheel, four pillars
    big = gear('works', brass, 0.088, 0.006, 16, 0.70, 0.10)
    body.append(paint(place(big, C + V((0.0, 0.018, 0.0)), (90, 0, 0)), lambda co, n: mix(dim(GOLD, 0.6), OLD, 0.5 + noise.noise(co * 30))))
    for a in (40, 140, 220, 320):
        body.append(paint(cone('pillar', brass, 0.006, 0.006, 0.060, C + V((cos(math.radians(a)) * 0.104, 0.042, sin(math.radians(a)) * 0.104)), (90, 0, 0), 6), lambda co, n: dim(GOLD, 0.7)))

    # ---- a bow to carry it by, behind the hammer
    stem = [(0.016, 0.372), (0.017, 0.380), (0.009, 0.388), (0.008, 0.430), (0.013, 0.438), (0.013, 0.446), (0.008, 0.454), (0.0, 0.458)]
    body.append(paint(lathe('stem', brass, stem, 9, (0, 0.052, 0)), brassy))
    ring = [V((cos(a) * 0.050, 0.052 + 0.004 * sin(2 * a), 0.4965 + sin(a) * 0.046)) for a in (k / 22 * TAU for k in range(22))]
    body.append(paint(tube('bow', brass, ring, 0.0072, 7, closed=True), brassy))
    body.append(dye(box('slot', brass, (0.052, 0.012, 0.004), (0, 0, C.z + 0.1655)), BROWN))

    # ---- bells
    cup = [(0.0, 0.047), (0.028, 0.045), (0.050, 0.034), (0.063, 0.014), (0.066, 0.002), (0.071, -0.003), (0.0765, 0.000), (0.0755, 0.006), (0.0725, 0.009), (0.0715, 0.018), (0.064, 0.035), (0.046, 0.051), (0.024, 0.060), (0.012, 0.0625), (0.0115, 0.070), (0.007, 0.075), (0.0, 0.076)]
    bells = {}
    for name, s in (('bell_left', -1), ('bell_right', 1)):
        shell = lathe('cup', brass, cup, 22, (0, 0, 0.031))
        for v in shell.data.vertices:                             # each fell on another side
            a = math.degrees(math.atan2(v.co.y, v.co.x))
            k = 0.010 * math.exp(-(((a - (-70 if s < 0 else -128) + 180) % 360 - 180) / 26) ** 2 - ((v.co.z - 0.050) / 0.022) ** 2)
            v.co.x, v.co.y = v.co.x * (1 - k / 0.07), v.co.y * (1 - k / 0.07)
        shell.data.update()
        paint(shell, lambda co, n: mix(dim(OLD, 0.35), brassy(co, n), 0.15 if n.z < -0.2 and co.z > 0.030 else 1.0) if abs(co.z - 0.0395) > 0.002 else mix(brassy(co, n), BROWN, 0.5))
        post = paint(lathe('post', brass, [(0.0, -0.004), (0.016, -0.004), (0.015, 0.004), (0.0075, 0.009), (0.0065, 0.078)], 8), brassy)
        at_ = C + V((s * sin(math.radians(LEAN)), 0, cos(math.radians(LEAN)))) * 0.166
        bells[name] = at_, move([shell, post], T(at_) @ R(s * LEAN, 'Y'))

    # ---- hammer, key, label
    hub = V((0, 0, 0.380))
    hammer = [paint(lathe('stem', brass, [(0.0055, -0.006), (0.0050, 0.010), (0.0036, 0.022), (0.0036, 0.052)], 7, hub), brassy),
              paint(lathe('head', brass, [(0.0, -0.0185), (0.0105, -0.0185), (0.0130, -0.0140), (0.0105, -0.0080), (0.0105, 0.0080), (0.0130, 0.0140), (0.0105, 0.0185), (0.0, 0.0185)], 10, hub + V((0, 0, 0.054)), (0, 90, 0)), lambda co, n: mix(srgb('#c9c4bc'), srgb('#5c5650'), 0.4 + noise.noise(co * 60)))]
    kp = V((0.160, 0.0, C.z))
    key = [paint(lathe('shaft', brass, [(0.015, 0.0), (0.017, 0.006), (0.013, 0.011), (0.0060, 0.013), (0.0055, 0.050), (0.0095, 0.052), (0.0095, 0.059), (0.0, 0.062)], 9, kp, (0, 90, 0)), brassy)]
    for s in (-1, 1):
        wing = [kp + V((0.066 + cos(a) * 0.0165, 0, s * (0.0195 + sin(a) * 0.0180))) for a in (k / 12 * TAU for k in range(12))]
        key.append(paint(tube('wing', brass, wing, 0.0052, 6, closed=True), brassy))
    hook = V((0.203, 0.0, C.z - 0.004))
    w, top, low = 0.031, -0.047, -0.149
    card = plate('card', paper, [(-w, low), (w, low), (w, top - 0.016), (w * 0.52, top), (-w * 0.52, top), (-w, top - 0.016)], -0.0011, 0.0011, 30)
    MANILA = srgb('#dcbd84')
    paint(card, lambda co, n: mix(MANILA, srgb('#8a6034'), 0.18 + 0.7 * max(0.0, noise.noise(co * 40)) + 0.25 * (co.z < low + 0.01)))
    label = [card, dye(tube('string', paper, curve([(0.0, -0.004, 0.006), (0.004, -0.006, -0.012), (0.002, -0.002, -0.034), (0.0, 0.0, top - 0.010)], 4), 0.0016, 4), srgb('#c8b48c')),
             dye(tube('string', paper, curve([(0.0, 0.004, 0.006), (-0.004, 0.006, -0.012), (-0.002, 0.002, -0.034), (0.0, 0.0, top - 0.010)], 4), 0.0016, 4), srgb('#c8b48c'))]
    for turn in (0, 180):
        face = [move([numeral(NUMBER, 0.036, paper, srgb('#7a1c16'), 0.17)], T(0, -0.0017, -0.106))[0], flat('eye', paper, [[(cos(a) * 0.0055, top - 0.012 + sin(a) * 0.0055) for a in (k / 10 * TAU for k in range(10))]], -0.0015, srgb('#7a1c16')),
                flat('eye', paper, [[(cos(a) * 0.0026, top - 0.012 + sin(a) * 0.0026) for a in (k / 7 * TAU for k in range(7))]], -0.0019, INK), flat('rule', paper, [[(-0.024, -0.080), (0.024, -0.080), (0.024, -0.0790), (-0.024, -0.0790)], [(-0.024, -0.133), (0.024, -0.133), (0.024, -0.132), (-0.024, -0.132)]], -0.0015, INK)]
        label += move(face, R(turn, 'Z'))
    move(label, T(hook) @ R(-9, 'Z') @ R(3, 'Y'))

    # ---- hands of blued steel; the hour hand points at seven
    hour = plate('hour', brass, [(-0.0032, -0.014), (0.0032, -0.014), (0.0026, 0.036), (0.0105, 0.045), (0.0085, 0.056), (0.0, 0.076), (-0.0085, 0.056), (-0.0105, 0.045), (-0.0026, 0.036)], -0.0012, 0.0012)
    minute = plate('minute', brass, [(-0.0030, -0.024), (0.0030, -0.024), (0.0022, 0.070), (0.0065, 0.079), (0.0050, 0.090), (0.0, 0.116), (-0.0050, 0.090), (-0.0065, 0.079), (-0.0022, 0.070)], -0.0011, 0.0011)
    boss = lathe('boss', brass, [(0.0082, 0.0), (0.0082, 0.0030), (0.0060, 0.0058), (0.0, 0.0066)], 10, (0, 0, 0), (90, 0, 0))
    for o in (hour, minute):
        dye(o, STEEL, 0.4, 60)
    paint(boss, brassy)
    ph, pm = C + V((0, yd - 0.0052, 0)), C + V((0, yd - 0.0092, 0))
    move([hour], T(ph) @ R(210, 'Y'))
    move([minute, boss], T(pm))

    # ---- feet
    bun = [(0.0, 0.0), (0.024, 0.0), (0.0295, 0.005), (0.0290, 0.013), (0.0210, 0.022), (0.0135, 0.029), (0.0125, 0.037), (0.0180, 0.045), (0.0200, 0.056), (0.0170, 0.080)]
    feet = {}
    for name, at_ in ANKLE.items():
        s = 1 if at_.x > 0 else -1
        foot = lathe('bun', brass, bun, 14)
        for v in foot.data.vertices:                              # longer in front, like a shoe
            k = 1 - ease(v.co.z, 0.014, 0.032)
            v.co.y = v.co.y * (1 + 0.45 * k) - 0.012 * k
            v.co.x += s * -0.010 * ease(v.co.z, 0.03, 0.08)
        foot.data.update()
        feet[name] = move([paint(foot, brassy)], T(at_.x, 0, 0) @ R(s * 9, 'Z'))

    # ---- the lid of its back, hinged on the side away from the key
    lid = lathe('lid', brass, [(0.0, -0.0935), (0.030, -0.0935), (0.036, -0.0890), (0.094, -0.0890), (0.100, -0.0915), (0.112, -0.0900), (0.1185, -0.0840), (0.1165, -0.0770), (0.0, -0.0770)], 30, C, (90, 0, 0))
    back = [paint(sharpen(lid, 50), lambda co, n: brassy(co, n) if n.y > -0.5 else mix(dim(OLD, 0.7), BROWN, 0.5))]
    slits = [[(C.x + x - 0.022, C.z + z - 0.0022), (C.x + x + 0.022, C.z + z - 0.0022), (C.x + x + 0.022, C.z + z + 0.0022), (C.x + x - 0.022, C.z + z + 0.0022)] for x in (-0.030, 0.030) for z in (0.046, 0.058, 0.070)]
    slit = flat('slits', brass, slits, 0.0, INK)
    move([slit], T(0, 0.0897, 0) @ R(180, 'Z'))
    back.append(slit)
    HANG = C + V((-0.119, 0.084, 0))
    back.append(paint(cone('hinge', brass, 0.0065, 0.0065, 0.058, HANG, sides=8), brassy))

    # ---- the spring, drawn as long as it gets, and two loose wheels
    turns, steps = 7.5, 90
    bm, tones = bmesh.new(), []
    for side in (1, -1):
        rows_ = []
        for i in range(steps + 1):
            t = i / steps
            a, r = t * turns * TAU, lerp(0.050, 0.030, t) - 0.0006 * (side < 0)
            rows_.append([bm.verts.new((cos(a) * r, t * 0.50 + d, sin(a) * r)) for d in (0.0, 0.0125)])
            tones += [mix(srgb('#aab4c6'), srgb('#4a5264'), 0.5 + 0.5 * sin(a * 3))] * 2
        for (a, b), (c, d) in zip(rows_, rows_[1:]):
            bm.faces.new((a, c, d, b) if side > 0 else (a, b, d, c))
    bm.normal_update()
    if sum(f.normal.x * f.calc_center_median().x + f.normal.z * f.calc_center_median().z for f in list(bm.faces)[:steps]) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    coil = colored('coil', bm, brass, tones)
    tip = lathe('tip', brass, [(0.0, -0.530), (0.026, -0.530), (0.034, -0.520), (0.034, -0.500), (0.0, -0.500)], 12, (0, 0, 0), (90, 0, 0))
    spring = move([coil, paint(sharpen(tip, 40), brassy)], T(SPRING))
    wheels = {}
    for name, (at_, r) in WHEELS.items():
        parts = [gear('wheel', brass, r, 0.0045, 11 if name == 'wheel_1' else 13, 0.62), lathe('hub', brass, [(0.0, -0.006), (0.008, -0.006), (0.008, 0.006), (0.0, 0.006)], 8)]
        parts += [box('spoke', brass, (r * 1.30, 0.0055, 0.0032), (0, 0, 0), (0, 0, a)) for a in (0, 60, 120)]
        for o in parts:
            paint(o, brassy)
        wheels[name] = move(parts, T(at_) @ R(90, 'X'))

    # ---- shade
    fixed = body + [o for _, parts in bells.values() for o in parts] + [o for f in feet.values() for o in f]
    crease(fixed, 6, 16, 0.075, 0.34, 1.0)
    for parts in ([hour, minute, boss], hammer, key, label, back, *wheels.values()):
        crease(parts, 6, 8, 0.02, 0.70)
    print('SIZE', {'body': count(body), 'bell': count(bells['bell_left'][1]), 'foot': count(feet['foot_left']), 'hands': count([hour, minute, boss]), 'hammer': count(hammer), 'key': count(key), 'label': count(label), 'back': count(back), 'spring': count(spring), 'wheel': count(wheels['wheel_1'])})
    node('body', BASE, body)
    node('hand_hour', ph, [hour], 'body')
    node('hand_minute', pm, [minute, boss], 'body')
    node('hammer', hub, hammer, 'body')
    for name, (at_, parts) in bells.items():
        node(name, at_, parts, 'body')
    node('key_wind', kp, key, 'body')
    node('label', hook, label, 'body')
    for name, parts in feet.items():
        node(name, ANKLE[name], parts)
    node('back', HANG, back, 'body')
    node('spring', SPRING, spring, 'body')
    for name, parts in wheels.items():
        node(name, WHEELS[name][0], parts, 'body')
    rests('spring', size=(1, PRESSED, 1))


def shoe(up, tip=0.0, turn=0.0, x=0.0, y=0.0):
    """A foot `up` above the floor, its toe `tip` degrees down (or up, below zero); the sole never goes through the floor."""
    a = math.radians(tip)
    need = 0.052 * cos(a) + (0.050 if tip > 0 else 0.034) * abs(sin(a)) - 0.052
    return {'l': (x, y, max(up, need)), 'r': (tip, 0, turn)}


def clips(stage):
    ANG = Angles()

    def pose(lift=(0, 0, 0), tilt=(0, 0, 0), size=(1, 1, 1), hour=0.0, minute=0.0, hammer=0.0, bells=((0, 0, 0), (0, 0, 0)), key=0.0, label=(0, 0, 0), left=None, right=None, **more):
        """bells: how far each leans outwards, forward, and is turned."""
        out = {'body': {'l': lift, 'r': tilt, 's': size}, 'hand_hour': {'r': (0, hour, 0)}, 'hand_minute': {'r': (0, minute, 0)}, 'hammer': {'r': (0, hammer, 0)}, 'key_wind': {'r': (key, 0, 0)}, 'label': {'r': (label[0], min(1.5, label[1]), label[2])},  # never into the drum
               'bell_left': {'r': (bells[0][1], -bells[0][0], bells[0][2])}, 'bell_right': {'r': (bells[1][1], bells[1][0], bells[1][2])}, 'foot_left': left or shoe(0), 'foot_right': right or shoe(0)}
        return {**out, **more}

    def play_(name, f):
        ANG.before.clear()
        baked(stage, name, LENGTHS[name], lambda i, t: pose(**f(t)))

    # ---- hop: down, up, 0.33 s in the air, down with a clang. The way itself belongs to the game
    UP, DOWN, HIGH, L = 0.17, 0.50, 0.165, 0.7
    leap = between([(0.0, dict(tilt=(-2, 0, 0), size=(1.0, 1.0, 1.0))), (0.11, dict(tilt=(-9, 0, 0), size=(1.055, 1.03, 0.875))), (UP, dict(tilt=(9, 0, 0), size=(0.965, 0.98, 1.065))), (0.33, dict(tilt=(3, 3.5, 3), size=(1.0, 1.0, 1.0))),
                    (DOWN, dict(tilt=(-8, 1.0, 1), size=(0.98, 0.99, 1.03))), (0.565, dict(tilt=(8, -2.5, -2), size=(1.065, 1.035, 0.86))), (0.64, dict(tilt=(-3.5, 1, 0), size=(0.99, 0.995, 1.02))), (L, dict(tilt=(-2, 0, 0), size=(1.0, 1.0, 1.0)))])

    def hop(t):
        q, u = leap(t), clamp((t - UP) / (DOWN - UP))
        h, since = HIGH * 4 * u * (1 - u), (t - DOWN) % L
        shake = lambda f, much, fade: much * math.exp(-since / fade) * sin(since * f * TAU)
        toe = 26 * bell(u - 0.10, 0.22) * (u > 0) - 15 * bell(u - 0.92, 0.22) * (u > 0) * (1 - ease(t, DOWN, DOWN + 0.03))
        heel = 12 * ease(t, 0.12, UP) * (t < UP + 1e-6)
        a = t / L * TAU
        return dict(lift=(0, 0, h), tilt=q['tilt'], size=q['size'], hour=shake(9, 6, 0.10), minute=360 * t / L + shake(12, 5, 0.08), hammer=shake(7.5, 24, 0.13), key=360 * t / L,
                    bells=((shake(11, 7, 0.09), shake(8, 3, 0.09), 0), (shake(13, -7, 0.08), shake(9, 3, 0.08), 0)), label=(34 * sin(a - 0.4) - 8 * sin(2 * a), 15 * sin(a + 1.1), 14 * sin(2 * a)),
                    left=shoe(h - 0.011 * sin(math.pi * u), toe + heel), right=shoe(h - 0.004 * sin(math.pi * u), toe * 0.8 + heel))
    play_('hop', hop)

    # ---- ring: ten strokes to and fro in a second; the whole clock shivers and patters on the spot
    def ringing(t, k, b):
        """Everything that rings, at time t with the beat's angle b; k is how strongly."""
        a = t * TAU
        s, s2 = sin(b), sin(2 * b + 0.6)
        hit_l, hit_r = max(0.0, -s) ** 3, max(0.0, s) ** 3
        return dict(lift=(0.0035 * k * sin(b + 0.5), 0.002 * k * s2, 0.004 * k * abs(cos(b))), tilt=(1.3 * k * s2 + 2.0 * k * sin(a), 2.1 * k * sin(b + 0.7), 1.6 * k * sin(b * 0.5 + 1) * 1.0), size=(1 + 0.010 * k * s2, 1, 1 - 0.014 * k * s2),
                    hour=5 * k * sin(b + 1), hammer=19.5 * k * s, bells=((7.0 * k * hit_l, 2.5 * k * s2, 3 * k * s), (7.0 * k * hit_r, -2.5 * k * s2, 3 * k * s)),
                    label=(16 * k * sin(b * 0.5) + 6 * k * sin(a), 11 * k * sin(a * 3), 20 * k * sin(b * 0.4)), left=shoe(0.007 * k * max(0.0, s), 5 * k * max(0.0, s), -3 * k * hit_r), right=shoe(0.007 * k * max(0.0, -s), 5 * k * max(0.0, -s), 3 * k * hit_l))

    def ring_(t):
        return {**ringing(t, 0.92 + 0.08 * cos(t * TAU), t * 10 * TAU), 'minute': 720 * t, 'key': 360 * t}
    play_('ring', ring_)

    # ---- settle: the strokes get slower and smaller, one last sigh; the hands run on to the hour and stop
    def settle(t):
        b = (10 * t - 5.6 * t * t) * TAU
        q = ringing(t, (1 - ease(t, 0.02, 0.62)) ** 1.3, b)
        sigh = 0.055 * bell(t - 0.50, 0.11) - 0.018 * bell(t - 0.68, 0.06)
        edge = ease(t, 0.0, 0.10) * (1 - ease(t, 0.72, 0.80))
        sigh *= edge
        q['size'] = (q['size'][0] + sigh * 0.5, 1 + sigh * 0.3, q['size'][2] - sigh)
        q['tilt'] = (q['tilt'][0] + 55 * sigh, q['tilt'][1] + 5 * edge * bell(t - 0.42, 0.10), q['tilt'][2])
        u = clamp(t / 0.62)
        q['minute'] = 360 * (1 - (1 - u) ** 2.1) + 7 * edge * math.exp(-max(0.0, t - 0.60) / 0.05) * sin(max(0.0, t - 0.60) * 60)
        q['key'] = 360 * (1 - (1 - u) ** 2.1)
        return q
    play_('settle', settle)

    # ---- burst: one swelling breath, then the lid flies open and everything it had wound up comes out behind it
    GO = 0.13
    kick = between([(0.0, dict(lift=(0, 0, 0), tilt=(0, 0, 0), size=(1, 1, 1))), (0.09, dict(lift=(0, 0, 0), tilt=(-6, 0, 0), size=(1.05, 1.07, 0.94))), (GO, dict(lift=(0, 0, 0.0), tilt=(-3, 0, 0), size=(1.04, 1.08, 1.0))),
                    (0.22, dict(lift=(0, -0.05, 0.075), tilt=(24, 5, 6), size=(0.98, 0.95, 1.04))), (0.36, dict(lift=(0, -0.085, 0.0), tilt=(11, -5, 9), size=(1, 1, 1))), (0.46, dict(lift=(0, -0.085, 0.022), tilt=(-4, 6, 9), size=(1, 1, 1))),
                    (0.56, dict(lift=(0, -0.085, 0.0), tilt=(7, 8, 10), size=(1, 1, 1))), (0.72, dict(lift=(0, -0.085, 0.0), tilt=(4, 6, 10), size=(1, 1, 1))), (0.90, dict(lift=(0, -0.085, 0.0), tilt=(5, 7, 10), size=(1, 1, 1)))])

    def burst(t):
        q, since = kick(t), max(0.0, t - GO)
        tremble = ease(t, 0, 0.05) * (1 - ease(t, GO, GO + 0.05))
        loose = lambda f, fade: math.exp(-since / fade) * sin(since * f * TAU)
        still = 1 - ease(t, 0.76, 0.90)
        tilt = tuple(x + tremble * 1.6 * sin(t * 90 + i) for i, x in enumerate(q['tilt']))
        frame_ = frame_of(BASE, q['lift'], tilt, q['size'])
        more = {}
        open_ = 148 * (1 - math.exp(-since / 0.045)) * (since > 0) - 26 * still * loose(5.5, 0.16) * (since > 0.06)
        more['back'] = {'r': (0, 0, max(0.0, open_))}
        long = lerp(PRESSED, 1.0, 1 - math.exp(-since / 0.035)) + 0.34 * still * math.exp(-since / 0.20) * sin(since * 6.5 * TAU) * ease(since, 0, 0.04)
        sag = -21.5 * ease(since, 0.10, 0.50) - tilt[0] * ease(since, 0, 0.1) + 15 * still * math.exp(-since / 0.22) * sin(since * 4.3 * TAU)
        reach_ = 0.53 * long
        low = -math.degrees(math.asin(clamp((C.z + q['lift'][2] - 0.040) / max(0.25, reach_), 0, 0.99))) - tilt[0]
        more['spring'] = {'r': (max(sag, low), 0, 9 * still * loose(3.6, 0.25)), 's': true_size('spring', (1, max(PRESSED, long), 1))}
        for name, v, spin, over in (('wheel_1', (-0.95, 1.35, 2.35), 900, -450), ('wheel_2', (0.85, 1.75, 2.75), -1100, 450)):
            at_, r = WHEELS[name]
            if since <= 0:
                more[name] = {}
                continue
            p, hits = fall(at_, v, since, 14.0, 0.0075, 0.32)
            k = clamp(since / 0.60)
            k = 1 - (1 - k) ** 1.6
            off = math.radians(over * (1 - k))                       # how far it is from lying flat
            p.z = max(p.z, r * abs(sin(off)) + 0.0075 * abs(cos(off)))
            flat_ = R(over * k, 'X').to_3x3() @ R(spin * k, 'Y').to_3x3()
            more[name] = inside(name, ANG, frame_, at_, p, flat_)
        h, m = 1 - math.exp(-since / 0.16), since
        swing = math.exp(-since / 0.20) * cos(since * 3.1 * TAU)
        out = 1 - math.exp(-since / 0.07)
        return dict(lift=q['lift'], tilt=tilt, size=q['size'], hour=-24 * h + 60 * still * math.exp(-since / 0.15) * sin(since * 3 * TAU), minute=720 * ease(t, 0, 0.42) + 174 * ease(t, 0.36, 0.62) + 30 * still * loose(3.3, 0.2) * ease(since, 0.3, 0.45),
                    hammer=20 * tremble * sin(t * 130) + 62 * ease(since, 0.02, 0.16) + 14 * still * loose(6, 0.12), key=-1080 * (1 - math.exp(-since / 0.18)), label=(-40 * loose(2.6, 0.22) * still, 24 * loose(3.4, 0.2) * still - tilt[1] * ease(since, 0, 0.3), 0),
                    bells=((8 * tremble + 27 * out + 9 * still * loose(7, 0.14), 9 * out, 0), (8 * tremble + 13 * out + 15 * still * loose(8, 0.14), -12 * out, 0)),
                    left=shoe(max(0.0, q['lift'][2] - 0.012), 14 * bell(t - 0.22, 0.07), -24 * out + 10, y=q['lift'][1], x=-0.008 * out), right=shoe(max(0.0, q['lift'][2] - 0.004), 18 * bell(t - 0.23, 0.07), 24 * out + 10 * out, y=q['lift'][1], x=0.008 * out), **more)
    play_('burst', burst)


def pictures(which):
    st = Studio(NAME)
    corridor(st, 0.60, 1.0)
    mid = V((0.01, 0, 0.27))
    if 'views' in which:
        st.show('ring', 0.0)
        a = st.shot((0.0, -1.55, 0.42), mid, 62, 620, 620, 16)
        b = st.shot((0.62, -0.72, 0.62), mid + V((0, 0, 0.01)), 46, 620, 620, 16)
        st.show('settle', 0.8)
        c = st.shot((0.10, -0.62, 0.30), C + V((0.03, 0, 0.0)), 52, 620, 620, 16)
        st.show('burst', 0.9)
        d = st.shot((-0.85, 1.15, 0.62), (0, 0.25, 0.17), 38, 620, 620, 16)
        st.save([[a, b, c, d]], 'wakeup-views')
    if 'moves' in which:
        eye = (0.62, -1.15, 0.48)
        rows = [st.strip('hop', 0.7, eye, mid + V((0, 0, 0.03)), 44, loop=True), st.strip('ring', 1.0, (0.0, -1.1, 0.42), mid, 50, when=[k / 60 for k in (0, 1, 2, 3, 4, 5, 31, 46)]), st.strip('settle', 0.8, (0.0, -1.1, 0.42), mid, 50),
                st.strip('burst', 0.9, (1.05, 0.95, 0.62), (0, 0.20, 0.20), 34, when=[0.0, 0.10, 0.15, 0.20, 0.30, 0.45, 0.65, 0.9])]
        st.save(rows, 'wakeup-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.0004, turn_limit=0.002)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 600)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
