"""The Latchkey: the hotel's own bunch of keys, standing up on its edge. An original resident of this hotel.

A brass ring 2.2 m across, dented, once broken and mended with red sealing wax. Three bent iron spokes hold a dark lock
case in the middle; nothing is in the lock. Forty room keys hang on it in eight bunches, each with its number.

    blender --background --factory-startup --threads 3 --python blender/latchkey.py -- make check pictures

It has no body, so nothing here is posed by hand but the ring: every bunch is a weight on a stick that is worked out
from what the ring does (`hang`), with the floor under it. The script before this one: latchkey_before_ring.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade_kit import *

NAME = 'latchkey'
LENGTHS = {'gather': 3.2, 'roll': 1.0, 'rattle': 1.2, 'grab': 0.85, 'banish': 1.2}
LOOPS = ('roll', 'rattle')
NODES = ['root', 'ring', 'plate'] + [f'keys_{i}' for i in range(8)]
MID, TUBE = 1.065, 0.035                 # the circle in the middle of the brass, and half its thickness
HUB = V((0, 0, MID + TUBE))
REACH = 0.30                              # where the weight of a bunch sits
SPOTS = [4, 47, 93, 139, 181, 226, 268, 317]  # where the bunches hang: degrees from the top, forward
MEND = 292                                # and where the ring once broke


def on_ring(deg, r=MID):
    a = math.radians(deg)
    return V((0, -sin(a) * r, cos(a) * r))


# ================================================================ the model
def build():
    begin(60)
    brass, iron, wax = white('brass', 0.32, 0.45), white('iron', 0.50, 0.35), white('wax', 0.34)
    GOLD, OLD, PALE, GREEN = srgb('#ecb04c'), srgb('#5a3a18'), srgb('#ffe0a0'), srgb('#4f6a54')

    # ---- the ring, not quite round, its two ends not quite in line
    path, n = [], 92
    for i in range(n + 1):
        deg = MEND + 1.5 + 357 * i / n
        off = 0.010 * noise.noise(on_ring(deg, 2.2)) + 0.016 * ease(i, n - 7, n) - 0.006 * (1 - ease(i, 0, 6))
        path.append(HUB + on_ring(deg, MID + min(off, 0.006)) + V((0.012 * noise.noise(on_ring(deg, 1.4) + V((4, 0, 0))) + 0.014 * ease(i, n - 7, n), 0, 0)))
    dents = [(35, 5, 0.007), (118, 4, 0.009), (203, 6, 0.008), (247, 3, 0.006)]

    def thick(t):
        deg = (MEND + 1.5 + 357 * t) % 360
        r = TUBE - sum(d * bell(deg - a, w) for a, w, d in dents)
        for a in (20, 72, 160, 247, 340):  # collars, forged on
            r += 0.007 * bell(deg - a, 0.9) + 0.004 * bell(deg - a - 2.6, 0.7)
        return r
    hoop = tube('hoop', brass, path, thick, 10)

    def worn(co, n_):
        q = co - HUB
        c = mix(GOLD, OLD, 0.26 + 1.25 * noise.fractal(q * 5, 1, 2, 3))
        deg = math.degrees(math.atan2(-q.y, q.z)) % 360
        c = dim(c, 1 - 0.65 * max(bell(deg - a - 1.5, 0.6) for a in (20, 72, 160, 247, 340)))
        c = mix(c, GREEN, 0.45 * ease(noise.noise(q * 3.1 + V((7, 0, 0))), 0.18, 0.5) * (abs(n_.x) > 0.3))
        rim = math.hypot(q.y, q.z) - MID
        return mix(c, PALE, 0.55 * ease(rim, 0.022, 0.034))  # polished where it rolls
    paint(hoop, worn)
    # the mend: sealing wax, poured round the break and stamped
    blobs = [ball('wax', wax, HUB + on_ring(MEND + d, MID + dr) + V((dx, 0, 0)), s, 2) for d, dr, dx, s in
             ((-4.4, 0.0, 0, 0.052), (-1.6, -0.010, 0.006, 0.068), (1.6, -0.012, -0.004, 0.071), (4.6, -0.004, 0.0, 0.060), (7.0, 0, 0, 0.045), (-7.0, 0, 0.004, 0.043))]
    for d, long, r in ((-3.6, 0.14, 0.019), (0.6, 0.23, 0.023), (4.0, 0.11, 0.018)):  # it ran, while the ring stood
        p = HUB + on_ring(MEND + d, MID - 0.03) + V((0.012 * d, 0, 0))
        blobs.append(tube('run', wax, [p + V((0, 0, 0.05 - (long + 0.05) * q)) for q in (0, 0.25, 0.5, 0.75, 0.92, 1)], lambda t, r=r: r * table([(0, 1.5), (0.4, 0.8), (0.8, 1.15), (1, 0.4)], t), 7))
    wax_ = fuse(blobs, 'wax', 0.012, 3, 620)
    paint(wax_, lambda co, n_: mix(srgb('#a81f1c'), srgb('#4c0a0c'), 0.35 + 0.9 * noise.fractal(co * 16, 1, 2, 2)))
    seals = []
    for s in (-1, 1):
        at = HUB + on_ring(MEND + 0.3, MID - 0.002) + V((s * 0.066, 0, 0))
        seal = lathe('seal', wax, [(0.050, -0.010), (0.050, 0.005), (0.039, 0.010), (0.036, 0.002), (0, 0.002)], 12)
        aim(seal, at, (s, 0, 0))
        seals.append(paint(seal, lambda co, n_: mix(srgb('#c02a24'), srgb('#5c0e10'), 0.3 + 0.8 * noise.noise(co * 40))))

    # ---- the lock case in the middle: two plates back to back, and a keyhole with nothing in it
    keyhole = [(0.052 * sin(a), 0.045 + 0.052 * cos(a)) for a in (math.radians(d) for d in range(-150, 151, 20))] + [(0.050, -0.150), (-0.050, -0.150)]
    half = [(0, 0.250), (0.030, 0.205), (0.075, 0.190), (0.085, 0.150), (0.150, 0.140), (0.172, 0.095), (0.150, 0.045), (0.138, 0.0), (0.150, -0.060), (0.172, -0.110), (0.150, -0.155), (0.085, -0.165), (0.072, -0.205), (0.030, -0.220), (0, -0.265)]
    keyhole, half = [(x * 1.3, y * 1.3) for x, y in keyhole], [(x * 1.32, y * 1.32) for x, y in half]
    outline = half + [(-x, y) for x, y in reversed(half[1:-1])]

    def cast(line, angles):
        out = []
        for a in angles:
            d, best = V((cos(a), sin(a))), 0
            for p, q in zip(line, line[1:] + line[:1]):
                p, e = V(p), V(q) - V(p)
                den = d.x * e.y - d.y * e.x
                if abs(den) > 1e-9:
                    t, u = (p.x * e.y - p.y * e.x) / den, (p.x * d.y - p.y * d.x) / den
                    if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                        best = max(best, t)
            out.append(best)
        return out
    N = 44
    angles = [i / N * TAU + math.pi / 2 for i in range(N)]
    inner, outer = cast(keyhole, angles), cast(outline, angles)
    BLACK, STEEL, EDGE = srgb('#060404'), srgb('#4a4238'), srgb('#c08c40')
    case = []
    for s in (-1, 1):
        rings = [(0, 0.0, -0.045, BLACK), (0, 0.0, 0.008, EDGE), (0, 0.008, 0.015, EDGE), (0, 0.017, 0.006, OLD), (0, 0.022, 0.0, dim(STEEL, 0.5)), (1, -0.026, 0.0, STEEL), (1, -0.018, 0.010, EDGE), (1, -0.006, 0.010, EDGE), (1, 0.0, 0.0, OLD), (1, 0.0, -0.052, dim(STEEL, 0.6))]
        rows = [[V((s * (0.050 + h), -s * (max(o, i + 0.03) if kind else i) * cos(a) - s * off * cos(a), (max(o, i + 0.03) if kind else i) * sin(a) + off * sin(a))) + HUB for a, i, o in zip(angles, inner, outer)] for kind, off, h, _ in rings]
        case.append(sheet('case', iron, rows, lambda i, j, p, r=rings: mix(r[i][3], dim(r[i][3], 0.45), 0.4 + 0.9 * noise.fractal(p * 14, 1, 2, 2)), (s, 0, 0), wrap=True))
        hole = sheet('hole', iron, [[HUB + V((s * 0.008, -s * r * cos(a) * k, r * sin(a) * k)) for a, r in zip(angles, inner)] for k in (1.0, 0.03)], lambda i, j, p: BLACK, (s, 0, 0), wrap=True)
        case.append(hole)
        for y, z in ((0.150, 0.125), (-0.150, 0.125), (0.150, -0.143), (-0.150, -0.143), (0, 0.232), (0, -0.270)):
            case.append(paint(ball('screw', iron, HUB + V((s * 0.052, y, z)), (0.012, 0.018, 0.018), 1), lambda co, n_: EDGE))
    # ---- three spokes, bent, hooked over the brass
    spokes = []
    for deg, a, b in ((14, 0.10, -0.07), (128, -0.13, 0.05), (246, 0.07, 0.10)):
        out, side = on_ring(deg, 1), on_ring(deg + 90, 1)
        line = [HUB + out * 0.14, HUB + out * 0.30, HUB + out * 0.42 + side * a + V((0.012, 0, 0)), HUB + out * 0.66 + side * b * 0.8 + V((-0.018, 0, 0)), HUB + out * 0.86 + side * b, HUB + out * (MID - 0.075) + side * b * 0.35 + V((0.045, 0, 0))]
        c = HUB + out * MID + side * b * 0.2
        line += [c + V((cos(q) * 0.052, 0, 0)) + out * sin(q) * 0.052 for q in (math.radians(x) for x in (-25, 25, 75, 125, 175))]
        spokes.append(paint(tube('spoke', iron, curve(line, 3), lambda t: 0.029 * (1 - 0.40 * t) * (1 + 0.14 * sin(t * 40)), 6), lambda co, n_: mix(srgb('#5c4a3a'), srgb('#1c1512'), 0.35 + 0.95 * noise.fractal(co * 13, 1, 2, 3))))
        spokes.append(paint(torus('band', iron, 0.032, 0.010, HUB + out * 0.335, (0, 0, 0), 8, 4), lambda co, n_: EDGE))
        turn = V((0, 0, 1)).rotation_difference(out).to_matrix().to_4x4()
        spokes[-1].data.transform(Matrix.Translation(HUB + out * 0.335) @ turn @ Matrix.Translation(-(HUB + out * 0.335)))
    bake_ao([hoop, wax_, *seals, *case, *spokes], 14, 0.22, 0.35, 1.0)

    # ---- eight bunches of five
    bunches = []
    numbers = [str(q) for q in (7, 12, 23, 31, 46, 58, 64, 80, 9, 17, 26, 35, 42, 53, 69, 71, 3, 18, 29, 38, 47, 55, 66, 77, 5, 14, 20, 33, 49, 57, 61, 83, 2, 11, 28, 36, 44, 52, 60, 74)]
    for i in range(8):
        parts = []
        for k in range(5):
            m = i * 5 + k
            long = lerp(0.42, 0.62, ((m * 7) % 11) / 10) * (1.10 if k == 2 else 1.0)
            made = room_key((m * 5 + i) % 6, long, brass, numbers[m], (m * 3 + i) % 5, m * 0.7, True, 0.0165, (m * 2 + i) % 5, 1 if (m + i) % 2 else -1)
            fan = (-58, -29, 2, 30, 60)[k] + rnd.uniform(-6, 6)
            flip = Matrix.Rotation(math.pi, 4, 'Z') if (m + i) % 3 == 0 else Matrix()
            turn = Matrix.Translation((0, (k - 2) * 0.038, 0)) @ Matrix.Rotation(math.radians(fan), 4, 'Y') @ Matrix.Rotation(math.radians(rnd.uniform(-9, 9)), 4, 'X') @ Matrix.Rotation(math.radians(rnd.uniform(-22, 22)), 4, 'Z') @ flip
            parts += move(made, turn)
        bake_ao(parts, 10, 0.07, 0.45, 1.0)
        bunches.append(parts)
    print('SIZE', {'ring': count([hoop, wax_, *seals]), 'plate': count(case + spokes), 'keys': [count(b) for b in bunches]})
    return [hoop, wax_, *seals], case + spokes, bunches


# ================================================================ weights on sticks
HZ = 240


def frame_of(d, axis, before=None):
    """A bunch that points along d and spreads its keys across the ring."""
    d = d.normalized()
    x = axis - d * axis.dot(d)
    if before is not None:
        if x.length > 1e-6 and x.dot(before) < 0:  # a fan looks the same from both sides: never turn it over
            x = -x
        x = x + (before - d * before.dot(d)) * 0.35
    x.normalize()
    return Matrix((x, (-d).cross(x), -d)).transposed()


def hang(seconds, ring, frames, loop=False, speed=1.0, drag=2.2, air=0.0, floor=True, before=1.2, special=None, stiff=0.0, calm=None):
    """Runs the eight weights through a clip. ring(t) gives (place of the hub, turn). Gives [frame][bunch] = (place, turn, size).

    special(i, t, anchor) may return dict(at=, d=, w=, twist=, size=, free=) to lead a bunch by hand for a while."""
    step = 1 / HZ
    count_ = max(1, round(seconds * HZ))
    laps = 9 if loop else 1
    start_ = -round(before * HZ) if not loop else 0
    out = [[None] * 8 for _ in range(frames + 1)]
    shots = {round(k * count_ / frames): k for k in range(frames + 1)}
    for i, deg in enumerate(SPOTS):
        local = on_ring(deg)
        spot = lambda t: (lambda q: q[0] + q[1] @ local)(ring(t))
        if calm and i in calm:  # these lie on the boards and are only shaken
            w0 = lifted(i, spot(0), V(calm[i]).normalized(), V((1, 0, 0)), V((1, 0, 0)), frame_of(V(calm[i]), V((1, 0, 0))))
            LEVEL.pop(i, None)
            for k in range(frames + 1):
                a_ = k / frames * TAU
                shake = turned((2.2 * sin(2 * a_ + i), 1.6 * sin(3 * a_ + 2 * i), 3.0 * sin(2 * a_ + 1.7 * i)))
                out[k][i] = spot(k / frames * seconds), shake @ w0, 1.0
            continue
        a0 = spot(0)
        LEVEL.pop(i, None)
        m, v, x = a0 + V((0, 0, -REACH if a0.z > 0.4 else REACH * 0.2)) + V((0.04, 0.02, 0)), V((0, 0, 0)), None
        led = None
        for lap in range(laps):
            for j in range(start_ if lap == 0 else 1 if loop else 0, count_ + 1):
                t = clamp(j * step, 0, seconds)
                p, turn = ring(t)
                a = p + turn @ local
                lead = special(i, t, a) if special else None
                if lead and lead.get('free'):  # flying by itself
                    m, v = lead['at'] + lead['d'] * REACH, lead['v'] * 0.6
                    d = lead['d']
                    a = lead['at']
                else:
                    ds = step * speed
                    f = V((0, 0, -9.81)) - v * drag * 0.5 - v * air
                    if j > 0 or loop:
                        nxt = ring((t + step) % seconds if loop else clamp(t + step, 0, seconds))
                        va = ((nxt[0] + nxt[1] @ local) - a) / ds
                    else:
                        va = V((0, 0, 0))
                    f -= (v - va) * drag * 0.5
                    if stiff:  # keys that are thrown outwards
                        f += (a - p).normalized() * stiff
                    v += f * ds
                    if floor and m.z < 0.05:
                        v.x *= 0.9
                    m += v * ds
                    if floor and m.z < 0.035:
                        m.z = 0.035
                    d = (m - a).normalized()
                    new = a + d * REACH
                    v += (new - m) / ds * 0.98
                    m = new
                    if v.length > 14:
                        v *= 14 / v.length
                axis = turn @ V((1, 0, 0))
                face = d
                if lead and not lead.get('free'):
                    w = lead['w']
                    face = d.lerp(lead['d'], w).normalized()
                w_ = frame_of(face, axis, x)
                x = w_.col[0].copy()
                keep = j in shots and lap == laps - 1 or loop and lap == laps - 2 and j == count_
                if floor and (keep or j % 4 == 0 and (not loop or lap >= laps - 3)):
                    lying = lifted(i, a, face, axis, x, w_)
                    w_ = lying if keep else w_
                if keep:
                    size = lead.get('size', 1.0) if lead else 1.0
                    if lead and lead.get('twist'):
                        w_ = Matrix.Rotation(math.radians(lead['twist']), 3, face) @ w_
                    out[shots[j] if lap == laps - 1 else 0][i] = a, w_, size
    short = lambda p, q: math.degrees(2 * math.acos(clamp(abs(p.dot(q)), 0, 1)))
    q_ = [[out[k][i][1].to_quaternion() for k in range(frames + 1)] for i in range(8)]
    if loop:
        print('LOOP before blending: last to first picture', [round(short(q[0], q[-1]), 1) for q in q_], 'degrees')
    print('FASTEST turn of each bunch in one picture', [round(max(short(q[k], q[k - 1]) for k in range(1, frames + 1))) for q in q_])
    for i, q in enumerate(q_):  # no bunch turns over from one picture to the next
        jumps = [k for k in range(1, frames + 1) if short(q[k], q[k - 1]) > 50]
        for k in range(1, frames + 1):
            if q[k].dot(q[k - 1]) < 0:
                q[k] = -q[k]
        near = sorted({m_ for k in jumps for m_ in range(max(1, k - 3), min(frames, k + 3))})
        for _ in range(8):
            q = [q[m_ - 1].slerp(q[m_ + 1], 0.5) if m_ in near else q[m_] for m_ in range(frames + 1)]
        if jumps:
            for k in range(frames + 1):
                out[k][i] = out[k][i][0], q[k].to_matrix(), out[k][i][2]
    if floor:  # and what was smoothed out goes on top of the boards again
        for k in range(frames + 1):
            for i in range(8):
                a, w, s = out[k][i]
                for _ in range(40):
                    if float((CLOUDS[i] @ np.array(w).T)[:, 2].min()) + a.z >= -0.012:
                        break
                    d = -w.col[2]
                    w = d.rotation_difference((d + V((0, 0, 0.07))).normalized()).to_matrix() @ w
                out[k][i] = a, w, s
    if loop:  # the last pictures lead back to the first, to the hair
        for i in range(8):
            p0, w0, s0 = out[0][i]
            for k in range(6):
                a, w, s = out[frames - k][i]
                u = 1 - ease(k / 6)
                out[frames - k][i] = a.lerp(p0, u if k == 0 else 0), w.to_quaternion().slerp(w0.to_quaternion(), u).to_matrix(), s
    return out


CLOUDS, LEVEL = [], {}  # LEVEL: which way round a bunch lies while it touches the floor


def lifted(i, a, d, axis, x, w):
    """Lays a bunch on the floor instead of pushing it through."""
    held = LEVEL.pop(i, None)
    for step_ in range(48):
        low = float((CLOUDS[i] @ np.array(w).T)[:, 2].min()) + a.z
        if low >= -0.004:
            break
        side = V((d.x, d.y, 0))
        side = side.normalized() if side.length > 0.05 else V((0, -1, 0))
        if step_ > 20 or d.z < -0.12:
            d = (d + V((0, 0, 0.06)) + side * 0.012).normalized()
        level = d.cross(V((0, 0, 1)))  # the fan comes to lie level with the boards
        if level.length > 0.05:
            level.normalize()
            now = w.col[0] - d * w.col[0].dot(d)
            now.normalize()
            level = level if level.dot(held or now) >= 0 else -level
            LEVEL[i] = level.copy()
            now = now.lerp(level, 0.22).normalized()
            w = Matrix((now, (-d).cross(now), -d)).transposed()
        else:
            w = frame_of(d, axis, x)
    return w


# ================================================================ what the ring does
def rolled(theta, yaw=0.0, lean=0.0, x=0.0, y=0.0, up=0.0):
    """The ring on its edge: rolled forward by theta, turned and leaning, in degrees; it stays on the floor."""
    turn = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(lean), 3, 'Y') @ Matrix.Rotation(math.radians(theta), 3, 'X')
    return V((x, y, MID * cos(math.radians(lean)) + TUBE + up)), turn


def coin(tilt, phi, chi, x=0.0, y=0.0, up=0.0):
    """The ring as a coin: tilt 0 lies flat, 90 stands on its edge and looks to the side; phi is where it touches."""
    turn = Matrix.Rotation(math.radians(phi), 3, 'Z') @ Matrix.Rotation(math.radians(tilt), 3, 'Y') @ Matrix.Rotation(math.radians(chi), 3, 'Z') @ Matrix.Rotation(math.radians(-90), 3, 'Y')
    return V((x, y, MID * abs(sin(math.radians(tilt))) + TUBE + up)), turn


def rounds(tilt, phi, seconds, end=None, begin_=None):
    """Works out how far a coin turns in itself while it runs round, so that it does not slide."""
    n = 400
    line = [0.0]
    for i in range(n):
        t = (i + 0.5) / n * seconds
        line.append(line[-1] - cos(math.radians(tilt(t))) * (phi(t + seconds / n / 2) - phi(t - seconds / n / 2)))
    shift = (end - line[-1]) if end is not None else (begin_ - line[0])

    def at(t):
        u = clamp(t / seconds) * n
        i = min(n - 1, int(u))
        return lerp(line[i], line[i + 1], u - i) + shift
    return at


def clips(stage):
    ANG = Angles()

    def write(name, ring, swing, plate=lambda t: (0, 0, 0)):
        ANG.before.clear()
        REST = [w for _, w, _ in SWING0]

        def pose(i, t):
            p, turn = ring(t)
            back = turn.transposed()
            out = {'ring': {'l': tuple(p - HUB), 'r': ANG('ring', turn)}, 'plate': {'r': plate(t)}}
            for k in range(8):
                a, w, size = swing[i][k]
                out[f'keys_{k}'] = {'l': tuple(back @ (a - p) - on_ring(SPOTS[k])), 'r': ANG(f'keys_{k}', back @ w @ REST[k].transposed()), 's': (size,) * 3}
            return out
        baked(stage, name, LENGTHS[name], pose)
    frames = lambda name: round(LENGTHS[name] * FPS + 0.01)

    # ---- roll: one turn, a coin that never quite falls over
    def roll(t):
        a = t * TAU
        return rolled(360 * t, 19 * sin(a), 8 * sin(a), 0.10 * sin(a), 0, 0.022 * bell((t - 0.19 + 0.5) % 1 - 0.5, 0.05) + 0.010 * abs(sin(3 * a)))
    ROLL = hang(1.0, roll, 30, loop=True, speed=1.45, drag=2.4, air=2.6)
    SWING0[:] = ROLL[0]
    settle_rest()
    write('roll', roll, ROLL, lambda t: (4 * sin(TAU * t * 2 + 1), 0, 0))

    # ---- rattle: it stands before a shut door (1.45 m in front of its middle) and tries one key after the other
    def rattle(t):
        a = t / 1.2 * TAU
        hit = bell((t - 0.10 + 0.6) % 1.2 - 0.6, 0.045) + 0.8 * bell((t - 0.70 + 0.6) % 1.2 - 0.6, 0.045)
        theta = 4.5 * sin(2 * a) + 2.0 * sin(4 * a + 0.8) + 5.5 * hit
        return rolled(theta, 5 * sin(a + 0.5) + 2.0 * sin(5 * a), 3.2 * sin(2 * a + 1.0), 0, -math.radians(theta) * 1.1 - 0.02, 0.018 * hit)

    def tries(i, t, a):
        for who, t0, d in ((2, 0.10, V((0.04, -1, -0.10))), (1, 0.68, V((-0.05, -1, -0.42)))):
            if i == who:
                u = (t - t0) % 1.2
                w = ease(u, 0.0, 0.10) * (1 - ease(u, 0.44, 0.56))
                if w > 0:
                    poke = 0.05 * sin(u * 34) * w
                    return dict(d=(d + V((poke, 0, 0.6 * poke))).normalized(), w=w, twist=w * (78 * ease(u, 0.14, 0.22) - 130 * ease(u, 0.24, 0.32) + 95 * ease(u, 0.34, 0.41)))
        return None
    write('rattle', rattle, hang(1.2, rattle, 36, loop=True, drag=3.4, special=tries, calm={3: (0.35, -0.85, -0.55), 4: (-0.55, -0.75, -0.1), 5: (0.30, 0.90, -0.60)}), lambda t: (6 * sin(TAU * t / 1.2 * 4), 0, 0))

    # ---- gather: the bunches come flying, and every one that arrives lifts the ring a little further
    LAND = [0.70, 0.98, 1.22, 1.44, 1.64, 1.82, 1.98, 2.12]
    ORDER = [4, 1, 6, 3, 0, 5, 2, 7]
    FROM = [V(p) for p in ((-1.3, -8.0, 1.5), (1.5, -7.6, 2.1), (-0.5, -8.0, 2.5), (1.9, -7.0, 1.1), (-1.9, -7.4, 2.0), (0.7, -8.0, 1.2), (-1.0, -7.2, 0.9), (1.2, -7.8, 2.4))]
    tilt_ = between([(0.0, {'g': (0.0,)}), (0.68, {'g': (0.0,)}), (0.80, {'g': (5.0,)}), (0.96, {'g': (8.0,)}), (1.25, {'g': (24.0,)}), (1.62, {'g': (48.0,)}), (2.00, {'g': (73.0,)}), (2.30, {'g': (93.0,)}), (2.50, {'g': (87.5,)}), (2.70, {'g': (91.0,)}), (2.90, {'g': (90.0,)}), (3.2, {'g': (90.0,)})])
    tilt = lambda t: tilt_(clamp(t, 0, 3.2))['g'][0]
    phi = lambda t: -470 * (1 - ease(clamp(t), 0, 1)) if False else -430 * (1 - ease((clamp(t, 0.55, 2.62) - 0.55) / 2.07) ** 0.9)
    tip = lambda t: -17 * ease(t, 2.42, 2.86) + 17 * clamp((t - 2.86) / 0.34) ** 2
    turn_ = rounds(tilt, phi, 3.2, end=0.0)

    def gather(t):
        jolt = sum(0.030 * bell(t - q - 0.03, 0.03) for q in LAND if t < 2.3)
        return coin(tilt(t), phi(t), turn_(t) + tip(t), 0, -math.radians(tip(t)) * 1.1, jolt)

    def fly(i, t, a):
        k = ORDER.index(i)
        land, took = LAND[k], 0.70 + 0.10 * (k % 3 == 1) - 0.02 * k
        u = (t - (land - took)) / took
        if u >= 1:
            return None
        p, turn = gather(land)
        goal = p + turn @ on_ring(SPOTS[i])
        s = FROM[k]

        def way(u):
            u = clamp(u)
            e = 0.35 * u + 0.65 * u ** 2.4
            q = s.lerp(goal, e)
            swirl = sin(math.pi * u)
            return q + V((0.45 * sin(u * 4 + k * 1.9) * swirl, 0, (0.55 + 0.25 * sin(k * 2.2)) * swirl))
        at, soon = way(u), way(max(u, 0) + 0.02)
        dash = (soon - at) / (0.02 * took)
        d = -dash.normalized()
        roll_ = math.radians(620 * clamp(u) ** 1.5 + 70 * k)  # they tumble round the way they fly
        side = d.orthogonal().normalized()
        d = (d + (side * cos(roll_) + d.cross(side) * sin(roll_)) * (0.55 * (1 - clamp(u)) + 0.12)).normalized()
        return dict(free=True, at=at, d=d, v=dash if dash.length < 14 else dash.normalized() * 14, size=max(0.01, ease(u, -0.02, 0.16)))
    write('gather', gather, hang(3.2, gather, 96, special=fly, before=0.02, drag=1.7), lambda t: (5 * sin(t * 19) * ease(t, 0.7, 1.2) * (1 - ease(t, 2.6, 3.2)), 0, 0))

    # ---- grab: the camera stands at y -1.6, 1.7 m high. The ring turns its round to you and drops over you like a hoop
    hoop_ = between([
        (0.00, {'at': (0, 0, MID + TUBE), 'yaw': (0,), 'over': (0,), 'spin': (0,)}),
        (0.13, {'at': (0.05, 0.22, 1.02), 'yaw': (52,), 'over': (-9,), 'spin': (-14,)}),
        (0.27, {'at': (0.03, -0.05, 1.62), 'yaw': (88,), 'over': (12,), 'spin': (20,)}),
        (0.40, {'at': (0.0, -0.98, 2.46), 'yaw': (90,), 'over': (66,), 'spin': (52,)}),
        (0.47, {'at': (0.0, -1.16, 2.42), 'yaw': (90,), 'over': (82,), 'spin': (62,)}),
        (0.585, {'at': (0.0, -1.20, 1.50), 'yaw': (90,), 'over': (90,), 'spin': (74,)}),
        (0.645, {'at': (0.0, -1.20, 1.60), 'yaw': (90,), 'over': (83,), 'spin': (80,)}),
        (0.72, {'at': (0.0, -1.21, 1.50), 'yaw': (90,), 'over': (92,), 'spin': (86,)}),
        (0.85, {'at': (0.0, -1.22, 1.54), 'yaw': (90,), 'over': (89,), 'spin': (94,)})])

    def grab(t):
        q = hoop_(t)
        r = lambda a, ax: Matrix.Rotation(math.radians(a), 3, ax)
        return V(q['at']), r(q['over'][0], 'X') @ r(q['yaw'][0], 'Z') @ r(q['spin'][0], 'X')
    write('grab', grab, hang(0.85, grab, frames('grab'), drag=1.6, before=0.6), lambda t: (7 * sin(t * 44) * ease(t, 0.5, 0.6), 0, 0))

    # ---- banish: a coin that runs down
    fall = between([(0.0, {'g': (90.0,)}), (0.10, {'g': (93.0,)}), (0.26, {'g': (70.0,)}), (0.50, {'g': (41.0,)}), (0.74, {'g': (21.0,)}), (0.94, {'g': (8.0,)}), (1.08, {'g': (1.5,)}), (1.2, {'g': (0.0,)})])
    down = lambda t: fall(clamp(t, 0, 1.2))['g'][0]
    around = lambda t: 760 * (clamp(t, 0, 1.12) / 1.12) ** 1.75
    self_ = rounds(down, around, 1.2, begin_=0.0)
    banish = lambda t: coin(down(t), around(t), self_(t), 0.0, 0.0, 0.0)
    write('banish', banish, hang(1.2, banish, 36, drag=2.0, before=0.6), lambda t: (5 * sin(t * 40) * (1 - ease(t, 0.8, 1.1)), 0, 0))


SWING0 = []


def settle_rest():
    """The resting picture is the first one of `roll`: the bunches are built that way round."""
    p, turn = V(HUB), Matrix.Identity(3)
    for k in range(8):
        a, w, _ = SWING0[k]
        SWING0[k] = a, w, 1.0
        mesh = next(o for o in bpy.data.objects if o.name == f'keys_{k}_mesh')
        mesh.data.transform(w.to_4x4())
        mesh.data.update()


def make():
    ring, plate, bunches = build()
    CLOUDS[:] = [np.array([v.co for o in b for v in o.data.vertices if v.co.length > 0.24]) for b in bunches]  # the ends come to lie on the boards; bows may sink in a little
    node('ring', HUB, ring)
    node('plate', HUB, plate, 'ring')
    for i, parts in enumerate(bunches):
        at = HUB + on_ring(SPOTS[i])
        move(parts, Matrix.Translation(at))
        node(f'keys_{i}', at, parts, 'ring')
    send(NAME, clips, LENGTHS, exact=('ring',))


def pictures(which):
    st = Studio(NAME)
    if 'views' in which:
        st.corridor(1.5)
        st.show('roll', 0.0)
        a = st.shot((3.2, -2.6, 1.55), (0, 0, 1.12), 34, 620, 620, 16)
        st.show('roll', 0.22)
        b = st.shot((0.5, -4.3, 1.6), (0, 0, 1.12), 36, 620, 620, 16)
        st.show('rattle', 0.45)
        c = st.shot((1.5, -1.5, 1.8), (0, -0.55, 1.35), 32, 620, 620, 16)
        st.dark(0.05)
        st.lamp((0.3, -4.2, 2.6), '#ffb45a', 90, 0.1)
        st.show('roll', 0.30)
        d = st.shot((0.4, -6.5, 1.65), (0, 0, 1.2), 36, 620, 620, 16)
        st.save([[a, b, c, d]], f'{NAME}-views')
        st = Studio(NAME)
    if 'moves' in which:
        st.corridor(1.5, 1.2)
        rows = [st.strip('roll', 1.0, (0.4, -4.4, 1.6), (0, 0, 1.1), 34, loop=True), st.strip('roll', 1.0, (4.6, -0.6, 1.4), (0, 0, 1.05), 36, loop=True),
                st.strip('gather', 3.2, (2.6, -5.2, 1.9), (0, -1.0, 1.0), 27, when=[0.35, 0.72, 1.05, 1.35, 1.7, 2.05, 2.5, 3.2]), st.strip('rattle', 1.2, (3.0, -3.0, 1.6), (0, -0.4, 1.1), 34, loop=True),
                st.strip('grab', 0.85, (0, -1.6, 1.7), (0, 1.0, 1.7), 17, when=[0, 0.13, 0.22, 0.30, 0.38, 0.47, 0.585, 0.80]), st.strip('grab', 0.85, (4.2, -3.6, 2.2), (0, -0.8, 1.4), 30, when=[0, 0.13, 0.22, 0.30, 0.38, 0.47, 0.585, 0.80]),
                st.strip('banish', 1.2, (2.2, -3.8, 1.9), (0, 0, 0.7), 32)]
        st.save(rows, f'{NAME}-moves')
    if 'ends' in which:  # only where bunches lie on the floor
        st.corridor(1.5, 1.2)
        st.save([st.strip('rattle', 1.2, (3.0, -3.0, 1.6), (0, -0.4, 1.1), 34, n=4, loop=True) + st.strip('banish', 1.2, (2.2, -3.8, 1.9), (0, 0, 0.7), 32, n=4, when=[0.3, 0.6, 0.9, 1.2])], f'{NAME}-ends')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        make()
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 700)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves', 'ends')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
