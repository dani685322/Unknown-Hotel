"""The Drizzle (file: drizzle.glb): seven wet umbrellas that nobody came back for. An original resident of this hotel.

Somebody hung them up to dry, each by its crook in a loop of cord, with a clothes peg, like washing. That was years ago and
they are still wet. Now and then they all open, one after another, and it rains in the corridor.

    blender --background --factory-startup --threads 2 --python blender/drizzle.py -- make check pictures

Its root is at the ceiling, in the middle of the flock; everything hangs below it. A canopy is shaped open, and folded by
its size: round the shaft it gets narrow and long the way ribs of one length do. As they hang head down, open they are
bowls: the rain runs over their rims.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_kit import *

NAME = 'drizzle'
LENGTHS = {'hang': 4.0, 'open': 0.8, 'rain': 2.0, 'close': 0.9, 'scatter': 1.0}
LOOPS = ('hang', 'rain')
RIBS, CROOK, TOP = 8, 0.046, -0.050        # ribs; radius of a crook; how far below the ceiling its highest point is
COTTON, BRASS, STEEL, PEG = srgb('#c9b592'), srgb('#d6a24a'), srgb('#8e949e'), srgb('#c89a62')
# where it hangs, how far down it reaches, how wide it opens, length of its ribs, how it is turned, cloth, second cloth, hem, handle, which panels take the second cloth
FLOCK = [
    dict(x=-1.15, y=-0.31, down=0.94, r=0.365, rib=0.47, yaw=24, cloth='#27604a', second='#27604a', hem='#c9a24e', wood='#a8743c', style='bamboo', panels=()),
    dict(x=-0.77, y=0.33, down=1.03, r=0.375, rib=0.50, yaw=-62, cloth='#7e1f30', second='#7e1f30', hem='#4a101c', wood='#2a1c18', style='plain', panels=()),
    dict(x=-0.37, y=-0.34, down=0.86, r=0.350, rib=0.45, yaw=140, cloth='#c08c2c', second='#c08c2c', hem='#6e4416', wood='#7a4a28', style='knob', panels=(), bent=5),
    dict(x=0.02, y=0.30, down=0.98, r=0.370, rib=0.49, yaw=205, cloth='#2a4070', second='#d8cba8', hem='#1c2a4c', wood='#8c3a24', style='plain', panels=(1, 3, 5, 7)),
    dict(x=0.37, y=-0.30, down=0.76, r=0.310, rib=0.39, yaw=-28, cloth='#bf7078', second='#ead9bc', hem='#ead9bc', wood='#efe2c4', style='horn', panels=(0, 2, 4, 6)),
    dict(x=0.78, y=0.32, down=1.06, r=0.380, rib=0.52, yaw=88, cloth='#34323c', second='#34323c', hem='#565260', wood='#8a5a30', style='bamboo', panels=()),
    dict(x=1.14, y=-0.33, down=0.90, r=0.360, rib=0.46, yaw=-118, cloth='#4d8a8a', second='#a8643c', hem='#2c5458', wood='#4a2c1a', style='knob', panels=(3,))]
NODES = ['root'] + [n for i in range(1, 8) for n in (f'umbrella_{i}', f'shaft_{i}', f'canopy_{i}')]
SHUT = 0.060                               # half as thick as one that is closed


def open_angle(u):
    return math.asin(u['r'] / u['rib'])


def folded(u, angle):
    """The size of a canopy whose ribs stand `angle` away from the shaft: their length never changes."""
    return sin(angle) / sin(open_angle(u)), sin(angle) / sin(open_angle(u)), max(0.12, cos(angle) / cos(open_angle(u)))


def shut_angle(u):
    return math.asin(SHUT / u['rib'])


def hung(u):
    """How it hangs when nothing moves: its weight under the cord."""
    return (0, math.degrees(math.atan(CROOK / (u['down'] * 0.62))), u['yaw'])


def build():
    begin(44)
    silk, cane = white('silk', 0.36, 0.05), white('cane', 0.30, 0.15)
    sizes = {}
    for i, u in enumerate(FLOCK, 1):
        apex = -(u['down'] - 0.065)
        wood = srgb(u['wood'])
        luck = random.Random(i)
        # ---- the shaft with its crook, the loop of cord and the peg. The crook's middle is under the cord, the shaft beside it
        zc = TOP - CROOK
        thick = {'bamboo': 0.0115, 'plain': 0.0110, 'knob': 0.0125, 'horn': 0.0095}[u['style']]
        arc_ = [V((cos(a) * CROOK, 0, zc + sin(a) * CROOK)) for a in (math.radians(d) for d in range(0, 181, 18))]
        way = [V((CROOK, 0, -0.245)), V((CROOK, 0, -0.190)), V((CROOK, 0, -0.140))] + arc_ + [V((-CROOK - 0.002, 0, zc - 0.024)), V((-CROOK - 0.008, 0, zc - 0.046))]
        lens = [0.0]
        for a, b in zip(way, way[1:]):
            lens.append(lens[-1] + (b - a).length)
        rings_ = u['style'] == 'bamboo'
        size = lambda t: thick * (1 + (0.16 if rings_ and round(t * (len(way) - 1)) % 3 == 0 else 0.0) + (0.55 if u['style'] == 'knob' and t > 0.93 else 0.0) - 0.15 * bell(t, 0.05))

        def grain(co, n):
            c = mix(wood, dim(wood, 0.35), 0.30 + 0.9 * noise.noise(V((co.x * 40, co.y * 40, co.z * 12)) + V((i, 0, 0))))
            if u['style'] == 'horn':
                c = mix(c, srgb('#6a4a34'), 0.65 * ease(noise.noise(co * 26 + V((i, 3, 0))), 0.05, 0.35))
            return c
        parts = [paint(tube('crook', cane, way, size, 8), grain)]
        steel = lathe('steel', cane, [(0.0145, -0.225), (0.0150, -0.232), (0.0150, -0.252), (0.0120, -0.258), (0.0058, -0.262), (0.0058, apex + 0.02), (0.0150, apex + 0.012), (0.0165, apex - 0.004), (0.0100, apex - 0.012), (0.0066, apex - 0.018), (0.0056, apex - 0.052), (0.0030, apex - 0.063), (0.0, apex - 0.065)][::-1], 8, (CROOK, 0, 0))
        parts.append(paint(steel, lambda co, n: mix(BRASS, dim(BRASS, 0.3), 0.3 + 0.7 * noise.noise(co * 50)) if co.z > -0.259 or co.z < apex + 0.018 else mix(STEEL, dim(STEEL, 0.4), 0.3 + 0.6 * noise.noise(co * 20))))
        drop = [(0.0, -0.013), (0.0042, -0.0105), (0.0052, -0.0065), (0.0034, -0.0015), (0.0, 0.004)]
        parts.append(dye(lathe('drop', cane, drop, 6, (CROOK, 0, apex - 0.065)), srgb('#cfe2ea')))
        loop = [V((0, 0.003, -0.0005)), V((0.001, 0.007, -0.020)), V((0, 0.0155, TOP - 0.002)), V((0, 0.009, TOP - 0.0155)), V((0, -0.009, TOP - 0.0155)), V((0, -0.0155, TOP - 0.002)), V((-0.001, -0.007, -0.020)), V((0, -0.003, -0.0005))]
        parts.append(paint(tube('cord', cane, loop, 0.0026, 4), lambda co, n: mix(COTTON, dim(COTTON, 0.4), 0.4 + 0.5 * sin(co.z * 900 + co.y * 700))))
        turn = R(luck.uniform(-25, 25), 'Z') @ R(luck.uniform(-14, 14), 'Y')
        for s in (-1, 1):                                        # two halves of a wooden peg on the cord
            parts += move([paint(plate('peg', cane, [(-0.0055, -0.036), (0.0055, -0.036), (0.0055, 0.018), (0.0030, 0.030), (-0.0030, 0.030), (-0.0055, 0.018)], -0.0028, 0.0028), lambda co, n: mix(PEG, dim(PEG, 0.45), 0.35 + 0.8 * noise.noise(co * 70)))], T(0.006, s * 0.0068, -0.036) @ turn @ R(s * 6, 'X') @ R(90, 'Z'))
        crease(parts, 4, 8, 0.03, 0.55)

        # ---- the canopy, open: a pointed bowl, its cloth sagging between the ribs. Made round its tip, the rim upwards
        r1, deep = u['r'], math.sqrt(u['rib'] ** 2 - u['r'] ** 2)
        cloth, second, hem = srgb(u['cloth']), srgb(u['second']), srgb(u['hem'])
        ROWS, ACROSS = [0.03, 0.14, 0.32, 0.52, 0.72, 0.89, 0.945, 1.0], 4
        beta = math.radians(58)

        def spot(k, p, q, inner=0.0):
            """k: the panel, p: 0 to 1 across it, q: 0 at the tip to 1 at the rim."""
            a = (k + p) / RIBS * TAU
            sag = sin(math.pi * p) * (0.07 + 0.19 * q)
            r = r1 * sin(q * beta) / sin(beta) * (1 - sag)
            z = deep * (0.36 * q + 0.64 * (1 - cos(q * beta)) / (1 - cos(beta))) - 0.17 * deep * sin(math.pi * p) * q ** 5
            if u.get('bent') is not None:                        # one rib gave way in some storm
                near = max(0.0, 1 - abs((k + p - u['bent'] + RIBS / 2) % RIBS - RIBS / 2)) * ease(q, 0.55, 1.0)
                r, z = r * (1 + 0.10 * near), z - 0.42 * deep * near
            r += 0.004 * noise.noise(V((a * 2, q * 5, i)))
            return V((cos(a) * (r - inner), sin(a) * (r - inner), z + inner))
        bm, tones = bmesh.new(), []
        for face in (0, 1):
            for k in range(RIBS):
                rows = []
                own = second if k in u['panels'] else cloth
                for q in ROWS:
                    row = []
                    for j in range(ACROSS + 1):
                        p = j / ACROSS
                        co = spot(k, p, q, 0.0022 * face)
                        row.append(bm.verts.new(co))
                        c = mix(own, dim(own, 0.42), 0.18 + 0.62 * sin(math.pi * p) * ease(q, 0.05, 0.4) + 0.55 * noise.fractal(co * 9 + V((i * 3, 0, 0)), 1, 2, 2))
                        c = mix(c, mix(own, (0.75, 0.72, 0.66), 0.45), 0.55 * (j in (0, ACROSS)) * ease(q, 0.0, 0.2))      # rubbed pale over the ribs
                        c = mix(c, dim(own, 0.28), 0.65 * ease(noise.noise(co * 5 + V((0, i * 7, 0))) + 0.35 * (1 - q), 0.18, 0.42))    # wet through
                        if q > 0.93:
                            c = mix(hem, dim(hem, 0.5), 0.2 + 0.5 * sin(math.pi * p))
                        tones.append(mix(c, dim(c, 0.45), 0.8) if face else c)
                    rows.append(row)
                for a, b in zip(rows, rows[1:]):
                    for j in range(ACROSS):
                        q4 = (a[j], b[j], b[j + 1], a[j + 1]) if not face else (a[j], a[j + 1], b[j + 1], b[j])
                        bm.faces.new(q4)
        bm.normal_update()
        first = list(bm.faces)[ACROSS * 3]
        if first.normal.dot(V((first.calc_center_median().x, first.calc_center_median().y, -0.2))) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        skin = colored('skin', bm, silk, tones)
        bones = []
        hub = V((0, 0, deep * 0.80))
        for k in range(RIBS):
            tip, mid = spot(k, 0, 1.0), spot(k, 0, 0.52, 0.004)
            out = V((tip.x, tip.y, 0)).normalized()
            bones.append(dye(tube('stay', silk, [hub + out * 0.010, mid], 0.0030, 3, cap=False), STEEL, 0.4))
            bones.append(dye(lathe('tip', silk, [(0.0, -0.008), (0.0055, -0.003), (0.0055, 0.003), (0.0, 0.008)], 5, tip + out * 0.003), BRASS))
        bones.append(dye(lathe('runner', silk, [(0.0070, -0.016), (0.0135, -0.012), (0.0135, 0.010), (0.0070, 0.014)], 7, hub), BRASS))
        crease([skin] + bones, 1, 10, 0.12, 0.62, 0.9)
        move([skin] + bones, T(CROOK, 0, apex))
        at = V((u['x'], u['y'], 0))
        move(parts + [skin] + bones, T(at))
        sizes[i] = count(parts), count([skin] + bones)
        node(f'umbrella_{i}', at, [])
        node(f'shaft_{i}', at, parts, f'umbrella_{i}')
        node(f'canopy_{i}', at + V((CROOK, 0, apex)), [skin] + bones, f'umbrella_{i}')
        rests(f'canopy_{i}', size=folded(u, shut_angle(u)))
        rests(f'umbrella_{i}', turn=hung(u))
    print('SIZE', sizes)


def clips(stage):
    ANG = Angles()
    HOME = [turned(hung(u)) for u in FLOCK]
    SHUT_, OPEN_ = [math.degrees(shut_angle(u)) for u in FLOCK], [math.degrees(open_angle(u)) for u in FLOCK]

    def pose(states):
        """states: for each umbrella (swing round x, round y, twist round itself, how far the ribs stand off, where it went, how far its tip is thrown, in which direction)."""
        out = {}
        for i, (u, s) in enumerate(zip(FLOCK, states)):
            rx, ry, twist, ribs, went, throw, way = s
            world = turned((rx, ry, 0)) @ HOME[i] @ R(twist, 'Z').to_3x3()
            if throw:
                world = Matrix.Rotation(math.radians(throw), 3, V((0, 0, -1)).cross(V(way)).normalized()) @ world
            out[f'umbrella_{i + 1}'] = {'l': tuple(went), 'r': ANG(i, HOME[i].transposed() @ world)}
            out[f'canopy_{i + 1}'] = {'s': true_size(f'canopy_{i + 1}', folded(u, math.radians(ribs)))}
        return out
    STILL = (0, 0, 0), 0, (0, -1, 0)

    def hang(t, i):
        """They sway on their cords, and a draught goes through them from the left to the right."""
        a = t / 4 * TAU
        since = (t - 0.25 - 0.42 * i + 2) % 4 - 2
        gust = bell(since - 0.45, 0.62) * sin(since * 0.95 * TAU)
        return 2.0 * sin(2 * a - i * 0.9) + 7.5 * gust, 2.2 * sin(2 * a - i * 0.7 + 1) + 5.5 * gust * (1 if i % 2 else -0.6), 9 * sin(a - i * 1.1) + 14 * gust, SHUT_[i] + 0.5 * sin(2 * a - i) + 1.3 * gust

    def rain(t, i):
        a = t / 2 * TAU
        return (3.6 * sin(a - i * 0.9) + 0.8 * sin(15 * a + i * 2) + 0.5 * sin(23 * a + i), 3.6 * cos(a - i * 1.1) + 0.8 * sin(17 * a + i * 3) + 0.5 * sin(26 * a + i * 2), 5 * sin(a - i) + 1.6 * sin(14 * a + i),
                OPEN_[i] + 1.5 * sin(16 * a + i * 1.9) + 0.9 * sin(27 * a + i * 2.7) + 1.2 * sin(2 * a - i))
    blend = lambda p, q, w: tuple(lerp(x, y, w) for x, y in zip(p, q))
    baked(stage, 'hang', 4.0, lambda n, t: pose([hang(t, i) + STILL for i in range(7)]))
    ANG.before.clear()

    def open_(t):
        out = []
        for i in range(7):
            since = t - 0.05 - 0.068 * i                         # from the left to the right
            u = clamp(since / 0.17)
            w = ease(since, 0.0, 0.20)
            snap = 1 + 3.0 * (u - 1) ** 3 + 2.0 * (u - 1) ** 2
            q = list(blend(hang(t, i), rain((t - 0.8) % 2, i), w))
            q[3] = lerp(hang(t, i)[3], rain((t - 0.8) % 2, i)[3], snap)
            q[3] -= 2.2 * bell(since + 0.035, 0.022)             # a breath before
            jolt = math.exp(-max(0, since) / 0.09) * sin(max(0, since) * 7 * TAU) * (1 - ease(t, 0.70, 0.80))
            q[0], q[1], q[2] = q[0] + 9 * jolt, q[1] + (7 if i % 2 else -7) * jolt, q[2] + 22 * jolt
            out.append(tuple(q) + STILL)
        return pose(out)
    baked(stage, 'open', 0.8, lambda n, t: open_(t))
    ANG.before.clear()
    baked(stage, 'rain', 2.0, lambda n, t: pose([rain(t, i) + STILL for i in range(7)]))
    ANG.before.clear()

    def close(t):
        out = []
        for i in range(7):
            since = t - 0.03 - 0.070 * (6 - i)                   # and from the right to the left again
            w = ease(since, 0.0, 0.22)
            q = list(blend(rain(t, i), hang((t - 0.9) % 4, i), w))
            left = 1 - ease(t, 0.78, 0.90)
            q[3] += (3.5 * bell(since + 0.01, 0.03) + 5.0 * math.exp(-max(0, since - 0.19) / 0.07) * sin(max(0, since - 0.19) * 9 * TAU)) * left
            shake = bell(since - 0.27, 0.09) * left              # it shakes itself
            q[2] += 26 * shake * sin(since * 11 * TAU)
            q[0] += 3 * shake * sin(since * 9 * TAU)
            q[3] = max(q[3], 0.6 * SHUT_[i])
            out.append(tuple(q) + STILL)
        return pose(out)
    baked(stage, 'close', 0.9, lambda n, t: close(t))
    ANG.before.clear()

    def scatter(t):
        """The pegs let go. They flap off head first, half to the front and half to the back, low under the ceiling."""
        out = []
        for i, u in enumerate(FLOCK):
            since = max(0.0, t - 0.02 - 0.018 * ((i * 3) % 7))
            k = 1 - math.exp(-since / 0.10)
            side = -1 if u['y'] < 0 else 1
            way = V((u['x'] * 0.42 + 0.16 * sin(i * 2.3), side, -0.10 + 0.05 * sin(i * 1.7))).normalized()
            fast = 3.1 + 0.45 * sin(i * 1.9)
            far = fast * max(0.0, since - 0.07 * (1 - math.exp(-since / 0.07)))
            dip = -0.62 * ease(since, 0.0, 0.26) - 0.16 * ease(since, 0.3, 1.0) * (1 + sin(i))
            beat = sin(since * 3.6 * TAU - 0.6 + i * 0.4)
            q = blend(hang(t, i), (4 * beat, 5 * sin(since * 14 + i), 0, 0), k)
            ribs = lerp(SHUT_[i], 33 + 24 * beat, ease(since, 0.0, 0.12))
            out.append((q[0], q[1], q[2] + (150 if i % 2 else -150) * since * k, ribs, (way.x * far, way.y * far, dip + 0.045 * beat * k), (74 + 5 * sin(i * 3)) * ease(since, 0.0, 0.30), way))
        return pose(out)
    baked(stage, 'scatter', 1.0, lambda n, t: scatter(t))


def pictures(which):
    st = Studio(NAME)
    st.lamp((1.9, -3.0, -1.7), '#ffbf85', 260, 0.10)
    st.lamp((-2.4, -2.0, -0.9), '#ffb878', 150, 0.10)
    st.lamp((-1.2, 2.8, -1.2), '#8fa4ff', 170, 0.25)
    st.solid((0, 0, 0.021), (12, 12, 0.04), '#5a4c3a')
    st.solid((0, 4.5, -1.3), (12, 0.1, 2.7), '#4a2f26')
    eye, look = (0.5, -3.3, -1.15), (0, 0, -0.58)
    if 'views' in which:
        st.show('hang', 0.0)
        a = st.shot(eye, look, 36, 620, 620, 16)
        b = st.shot((-0.9, -1.35, -0.75), (-0.45, 0.1, -0.50), 34, 620, 620, 16)
        st.show('rain', 0.4)
        c = st.shot(eye, look, 34, 620, 620, 16)
        d = st.shot((0.7, -1.5, -1.65), (0.1, 0.1, -0.6), 30, 620, 620, 16)
        st.save([[a, b, c, d]], 'drizzle-views')
    if 'moves' in which:
        rows = [st.strip('hang', 4.0, eye, look, 34, loop=True), st.strip('open', 0.8, eye, look, 34), st.strip('rain', 2.0, eye, look, 34, loop=True), st.strip('close', 0.9, eye, look, 34), st.strip('scatter', 1.0, (0.9, -5.2, -1.2), (0, 0, -0.7), 30)]
        st.save(rows, 'drizzle-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.0010, turn_limit=0.0012, exact=[f'canopy_{i}' for i in range(1, 8)])
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 600)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
