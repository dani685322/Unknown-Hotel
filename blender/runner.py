"""The Runner (file: runner.glb): the hall carpet, on its way to be put away. An original resident of this hotel.

Red and gold, 1.9 m wide, and it rolls itself up. Whoever is standing on it at the time is put away with it. The roll lies
across the hall; before it goes a tongue of flat carpet, 1.6 m long, that feels its way along the floor. Golden tassels
at both ends of the roll, a fringe at the tip, and the brass rod that once held it to the stairs still in its middle.

    blender --background --factory-startup --threads 2 --python blender/runner.py -- make check pictures

Its root lies on the floor under the middle of the roll; it goes to -Y (+z in the game). Rolling without slipping, one turn
of the roll is 1.728 m of floor.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_kit import *

NAME = 'runner'
LENGTHS = {'creep': 1.6, 'chase': 0.6, 'tuck': 0.7, 'unroll': 1.2}
LOOPS = ('creep', 'chase')
R0, HX = 0.275, 0.95                       # radius of the roll, half the width of the carpet
THICK, FIRST, SEG, N = 0.016, 0.09, 0.16, 10   # carpet; where the tongue leaves the roll; its pieces
FAR = 2.60                                 # so far back it unrolls
NODES = ['root', 'roll', 'tassels_left', 'tassels_right', 'tongue'] + [f'tongue_{i}' for i in range(2, N + 1)] + ['tail']
TONGUE = NODES[4:4 + N]
RED, WINE, GOLD, OLDGOLD, CREAM, INK = srgb('#b3202a'), srgb('#5a0d18'), srgb('#e3a93a'), srgb('#8a5a1c'), srgb('#f0dcae'), srgb('#22080c')
JUTE, DUST = srgb('#94805e'), srgb('#7c6a5a')


def bands(q, tooth):
    """The pattern from the middle to the edge: [(x where it ends, colour)]. q: 1 in the middle of a lozenge, 0 between two."""
    loz = lambda o: max(0.0, 0.44 * (q - o))
    side = lambda o: 0.62 - max(0.0, 0.34 * (1 - q - o))
    return [(loz(0.74), CREAM), (loz(0.56), WINE), (loz(0.36), GOLD), (loz(0.28), INK), (loz(0.10), RED), (max(loz(0.10), loz(0.06)), GOLD), (side(0.42), RED), (side(0.56), GOLD), (0.62, WINE), (0.638, GOLD),
            (0.71 - 0.052 * tooth, INK), (0.71 + 0.052 * tooth, GOLD), (0.782, INK), (0.800, GOLD), (0.900, RED), (HX, OLDGOLD)]


def worn(c, x, s, seed):
    """Where a hundred years of guests have walked, and what they spilled."""
    p = V((x * 1.0, s, seed))
    c = mix(c, dim(c, 0.55), 0.28 + 0.75 * noise.fractal(p * 5.5, 1, 2, 2))
    c = mix(c, DUST, 0.34 * bell(x, 0.34) * (0.6 + 0.8 * noise.noise(p * 3)))
    return mix(c, INK, 0.55 * ease(noise.noise(p * 1.9 + V((5, 2, 0))), 0.38, 0.60))


def weave(name, mat, lines, period, spot, out, seed, step):
    """Carpet through the lines s; spot(x, s) puts it in space, out(s) is where its face looks."""
    bm, tones, made = bmesh.new(), [], {}
    rows = []
    for s in lines:
        q = 1 - abs((s / period) % 1 - 0.5) * 2
        rows.append(bands(q, round(s / step) % 2))

    def vert(side, b, i, end):
        key = side, b, i, end
        if key not in made:
            x = side * (rows[i][b][0] if end else (rows[i][b - 1][0] if b else 0.0))
            made[key] = bm.verts.new(spot(x, lines[i]))
            tones.append(worn(rows[i][b][1], x, lines[i], seed))
        return made[key]
    for i in range(len(lines) - 1):
        for b in range(len(rows[0])):
            w = [rows[k][b][0] - (rows[k][b - 1][0] if b else 0.0) for k in (i, i + 1)]
            if max(w) < 1e-5:
                continue
            for side in (-1, 1):
                corners = [vert(side, b, i, 0), vert(side, b, i, 1), vert(side, b, i + 1, 1), vert(side, b, i + 1, 0)]
                if w[0] < 1e-5:
                    corners = corners[1:]
                elif w[1] < 1e-5:
                    corners = corners[:3]
                f = bm.faces.new(corners)
                f.normal_update()
                if f.normal.dot(out((lines[i] + lines[i + 1]) / 2)) < 0:
                    f.normal_flip()
    return colored(name, bm, mat, tones)


def tassel(mat, long, r, sides=6, seed=0.0):
    """Along +z, its cord at zero."""
    form = [(r * 0.16, 0.0), (r * 0.16, long * 0.16), (r * 0.52, long * 0.20), (r * 0.56, long * 0.28), (r * 0.34, long * 0.33), (r * 0.66, long * 0.42), (r, long), (0.0, long * 0.80)]
    o = lathe('tassel', mat, form, sides)
    for v in o.data.vertices:                                     # threads: every other one shorter and further in
        k = round(math.atan2(v.co.y, v.co.x) / TAU * sides) % 2
        if v.co.z > long * 0.38 and math.hypot(v.co.x, v.co.y) > r * 0.3:
            v.co = V((v.co.x * (1 - 0.34 * k), v.co.y * (1 - 0.34 * k), v.co.z - 0.13 * long * k * (v.co.z > long * 0.9)))
    o.data.update()

    def tone(co, n):
        a = math.atan2(co.y, co.x)
        c = mix(GOLD, OLDGOLD, 0.35 - 0.50 * cos(a * sides / 2) + 0.35 * noise.noise(co * 40 + V((seed, 0, 0))))
        c = mix(c, INK, 0.55 * (cos(a * sides / 2) < 0) * (co.z > long * 0.38))
        return WINE if 0.30 * long < co.z < 0.36 * long else mix(c, INK, 0.7) if math.hypot(co.x, co.y) < r * 0.1 else c
    return paint(o, tone)


def small_tassels(mat, places, luck):
    """Little ones that lie on the floor along the edge of flat carpet: [(side, y)]."""
    out = []
    for side, y in places:
        o = lathe('small', mat, [(0.0022, 0.0), (0.0052, 0.013), (0.0028, 0.020), (0.0076, 0.064), (0.0, 0.050)], 4)
        for v in o.data.vertices:
            if v.co.z > 0.055:
                v.co.x *= 1.9                                      # spread flat on the floor
        o.data.update()
        paint(o, lambda co, n: mix(GOLD, OLDGOLD, 0.1 + 0.8 * (abs(co.x) < 0.004)) if co.z > 0.03 else WINE if co.z > 0.016 else OLDGOLD)
        out += move([o], T(side * (HX - 0.002), y, 0.0078) @ R(luck.uniform(-16, 16), 'Z') @ R(90 * side, 'Y') @ R(90, 'Z'))
    return out


def build():
    begin(33)
    luck = random.Random(5)
    wool, gilt = white('wool', 0.93), white('gilt', 0.55, 0.25)
    round_ = lambda a, r: V((0, -sin(a) * r, cos(a) * r))

    # ---- the roll, built round the x axis at zero
    n = 48
    step = TAU * R0 / n

    def on_roll(x, s):
        a = s / R0
        lump = 0.5 + 0.5 * noise.noise(V((x * 2.2, cos(a) * 1.3, sin(a) * 1.3)))
        return V((x, 0, 0)) + round_(a, R0 - 0.009 * lump - 0.004 * ease(abs(x), HX - 0.05, HX))
    roll = [weave('roll', wool, [i * step for i in range(n + 1)], TAU * R0 / 4, on_roll, lambda s: round_(s / R0, 1), 1.0, step)]
    turns, each = 8, 15
    pitch = (R0 - 0.030) / turns
    for e in (-1, 1):                                            # its ends: the edge of the carpet, wound up
        lines, tones = [], []
        for i in range(turns * each + 1):
            a = i / each * TAU
            k = i / each
            r = R0 - 0.010 - pitch * k
            slip = 0.022 * sin(k * 1.35 + e) * ease(k, 0.4, 1.6)
            wave = 0.004 * noise.noise(V((cos(a) * 3, sin(a) * 3, k + 5 * e)))
            row = []
            for f, x in ((0.50, HX - 0.034), (0.16, HX + 0.002), (-0.22, HX + 0.002), (-0.50, HX - 0.034)):
                q = min(R0 - 0.010, r + pitch * f)
                row.append(V((e * (x + slip + wave), 0, 0)) + round_(a, max(0.012, q)))
            lines.append(row)
        roll.append(sheet('end', wool, lines, lambda i, j, p: mix((INK, GOLD, RED, INK)[j], WINE, 0.10 + 0.50 * max(0.0, noise.noise(p * 11))), (e, 0, 0)))
        ring = [[V((e * (HX if j == 0 else HX - 0.030), 0, 0)) + round_(k / n * TAU, R0 - (0.012 if j == 0 else 0.030)) for k in range(n)] for j in range(2)]
        roll.append(sheet('lip', wool, ring, lambda i, j, p: (OLDGOLD, INK)[i], (e, 0, 0), wrap=True))
    ends = {}
    for name, e in (('tassels_left', -1), ('tassels_right', 1)):
        parts = []
        for k in range(10):
            a = (k + 0.3 * sin(k * 2.7)) / 10 * TAU
            o = tassel(gilt, luck.uniform(0.125, 0.155), 0.0270, 8, k * 1.7)
            lean = luck.uniform(5, 13)                           # leaning in, towards the axis: so that none of them touches the floor
            parts += move([o], T(V((e * (HX - 0.012), 0, 0)) + round_(a, R0 - 0.030)) @ R(math.degrees(a), 'X') @ R(e * 90 + e * lean, 'Y') @ R(luck.uniform(-14, 14), 'X'))
        rod = lathe('rod', gilt, [(0.0125, -0.10), (0.0125, 0.030), (0.021, 0.034), (0.023, 0.040), (0.015, 0.046), (0.026, 0.056), (0.030, 0.068), (0.026, 0.080), (0.012, 0.090), (0.006, 0.098), (0.0, 0.101)], 10, (e * HX, 0, 0), (0, e * 90, 0))
        parts.append(paint(rod, lambda co, n_: mix(srgb('#f0be5c'), OLDGOLD, 0.25 + 0.7 * noise.noise(co * 25))))
        ends[name] = V((e * HX, 0, 0)), parts
    AXIS = V((0, 0, R0))
    crease(roll, 1, 14, 0.07, 0.40, 1.0)
    for _, parts in ends.values():
        crease(parts, 2, 8, 0.03, 0.55)
    move(roll + [o for _, parts in ends.values() for o in parts], T(AXIS))

    # ---- flat carpet: a face, a back of jute, two edges, and round ends that hide the hinges
    def slab(y0, y1, seed, period, step_, count_, start_s=0.0, round_ends=True, cells=1):
        s_of = lambda i: start_s + i * step_
        face = weave('face', wool, [s_of(i) for i in range(count_ + 1)], period, lambda x, s: V((x, lerp(y0, y1, (s - start_s) / (count_ * step_)), THICK)), lambda s: V((0, 0, 1)), seed, step_)
        xs = [lerp(-HX, HX, i / 6) for i in range(7)]
        under = sheet('under', wool, [[V((x, lerp(y0, y1, k / cells), 0.0)) for x in xs] for k in range(cells + 1)], lambda i, j, p: mix(JUTE, dim(JUTE, 0.35), 0.30 + 0.25 * (j % 2) + 1.0 * noise.noise(p * 5)), (0, 0, -1))
        parts = [face, under]
        for e in (-1, 1):
            parts.append(sheet('edge', wool, [[V((e * HX, lerp(y0, y1, k / cells), z)) for k in range(cells + 1)] for z in (0.0, THICK)], lambda i, j, p: (dim(OLDGOLD, 0.5), OLDGOLD)[i], (e, 0, 0)))
        for y, way in ((y0, 1), (y1, -1)) if round_ends else ():
            xs = [-HX + 0.001, -0.90, -0.80, 0.80, 0.90, HX - 0.001]
            lines = [[V((x, y + way * cos(a) * THICK * 0.48, THICK / 2 + sin(a) * THICK * 0.48)) for x in xs] for a in (math.radians(d) for d in (-88, -30, 30, 88))]
            parts.append(sheet('hinge', wool, lines, lambda i, j, p: dim(JUTE, 0.62) if i < 2 else dim(OLDGOLD if abs(p.x) > 0.85 else WINE, 0.8), (0, way, 0)))
        return parts
    tongue = []
    for i in range(N):
        y0 = -FIRST - i * SEG
        parts = slab(y0, y0 - SEG, 2.0, 0.40, 0.04, 4, i * SEG)
        parts += small_tassels(wool, [(e, y0 - f * SEG) for e in (-1, 1) for f in (0.25, 0.75)], luck)
        if i == N - 1:
            strands = []
            for k in range(58):
                x = lerp(-HX + 0.012, HX - 0.012, k / 57)
                a = math.radians(luck.uniform(-15, 15) + 6 * sin(k * 0.7))
                strands.append(((x, y0 - SEG + 0.004, 0.0085), V((sin(a), -cos(a), 0.035)) * luck.uniform(0.062, 0.095), 0.0068))
            parts.append(spikes('fringe', wool, strands, dim(OLDGOLD, 0.9), GOLD))
        tongue.append(parts)
    long = FAR + FIRST
    tail = slab(-FIRST, FAR, 3.0, long / 5, long / 50, 50, 0.0, False, 6) + small_tassels(wool, [(e, -FIRST + long * (k + 0.5) / 13) for e in (-1, 1) for k in range(13)], luck)
    print('SIZE', {'roll': count(roll), 'tassels': count(ends['tassels_left'][1]), 'tongue': [count(p) for p in tongue], 'tail': count(tail)})
    node('roll', AXIS, roll)
    for name, (at, parts) in ends.items():
        node(name, AXIS + at, parts, 'roll')
    for i, parts in enumerate(tongue):
        node(TONGUE[i], (0, -FIRST - i * SEG, THICK / 2), parts, TONGUE[i - 1] if i else None)
    node('tail', (0, -FIRST, 0), tail)
    rests('tail', size=(1, 0.001, 1))


def clips(stage):
    def chain(up, yaw=0.0, wring=0.0):
        """The tongue from the slope of every piece in degrees (up is positive)."""
        out, before = {}, 0.0
        for i, name in enumerate(TONGUE):
            out[name] = {'r': (-(up[i] - before), wring * max(0, i - 2) / N, yaw if i == 0 else 0.0)}
            before = up[i]
        return out

    def follow(h):
        """Slopes of the pieces so that every hinge stands h(s) above the floor."""
        z = [max(0.0, h(i * SEG)) for i in range(N + 1)]
        z[N] = max(z[N], 0.38 * z[N - 1])                         # so that the fringe stays above the floor
        return [math.degrees(math.asin(clamp((b - a) / SEG, -0.95, 0.95))) for a, b in zip(z, z[1:])]

    def ends(flare, turn):
        return {'tassels_left': {'r': (turn, 0, 0), 's': (flare, 1, 1)}, 'tassels_right': {'r': (turn, 0, 0), 's': (flare, 1, 1)}}

    # ---- creep: one turn in 1.6 s; the waves in the tongue stand still on the floor while the carpet passes over them
    def creep(t):
        a = t / 1.6 * TAU
        h = lambda s: (0.004 + 0.040 * ease(s, 0.05, 1.3)) * (0.5 - 0.5 * cos(TAU * s / 0.864 + 2 * a)) * ease(s, 0.0, 0.3) + 0.050 * ease(s, 1.15, 1.6) * (0.5 + 0.5 * sin(a + 0.8))
        return {'roll': {'r': (360 * t / 1.6, 0, 0), 'l': (0, 0, 0)}, **ends(0.90 + 0.05 * sin(2 * a), 7 * sin(a)), **chain(follow(h), 1.6 * sin(a))}
    baked(stage, 'creep', 1.6, lambda i, t: creep(t))

    # ---- chase: two turns in 0.6 s, the tip of the tongue whips
    def chase(t):
        a = t / 0.6 * TAU
        h = lambda s: (0.006 + 0.105 * ease(s, 0.1, 1.5)) * (0.5 - 0.5 * cos(TAU * s / 0.80 + 2 * a)) * ease(s, 0.0, 0.35) + 0.07 * ease(s, 1.0, 1.6) * (0.55 + 0.45 * sin(a))
        jump = 0.016 * abs(sin(a))
        return {'roll': {'r': (720 * t / 0.6, 0, 0), 'l': (0.012 * sin(a), 0, jump)}, **ends(1.16 + 0.08 * sin(2 * a), 9 * sin(2 * a)), **chain(follow(h), 2.2 * sin(a + 1))}
    baked(stage, 'chase', 0.6, lambda i, t: chase(t))

    # ---- tuck: the tongue stands up behind whoever is on it and comes down over them onto the roll
    slopes = between([(0.0, dict(up=(0,) * N, back=(0,), push=(0,))), (0.10, dict(up=(0, 0, 1, 2, 4, 7, 11, 16, 20, 24), back=(-16,), push=(0.03,))), (0.27, dict(up=(0, 14, 46, 72, 84, 86, 80, 70, 60, 52), back=(-22,), push=(0.04,))),
                      (0.41, dict(up=(0, 2, 32, 66, 97, 121, 136, 144, 149, 152), back=(14,), push=(-0.02,))), (0.52, dict(up=(0, 0, 24, 62, 97, 126, 155, 180, 186, 192), back=(16,), push=(-0.05,))),
                      (0.60, dict(up=(0, 0, 27, 64, 96, 123, 150, 174, 180, 185), back=(6,), push=(-0.03,))), (0.70, dict(up=(0, 0, 25, 62, 96, 124, 152, 176, 181, 188), back=(8,), push=(-0.035,)))])

    def tuck(t):
        q = slopes(t)
        up = list(q['up'])
        return {'roll': {'r': (q['back'][0], 0, 0), 'l': (0, q['push'][0] * 0.6, 0)}, **ends(1 + 0.35 * bell(t - 0.52, 0.07) - 0.10 * bell(t - 0.25, 0.08), -20 * bell(t - 0.55, 0.06)), **chain(up, 0.0, 3.0 * bell(t - 0.30, 0.10))}
    baked(stage, 'tuck', 0.7, lambda i, t: tuck(t))
    y, z = -FIRST, THICK / 2
    for name, s in zip(TONGUE, slopes(0.70)['up']):
        y, z = y - cos(math.radians(s)) * SEG, z + sin(math.radians(s)) * SEG
        print('  tucked', name, 'ends at y', round(y, 3), 'z', round(z, 3), 'over the roll', round(math.hypot(y + 0.021, z - R0) - R0 - THICK / 2, 3))

    # ---- unroll: it shudders, runs back from its own tongue, gets thinner and thinner, and lies flat
    thin = 0.030
    go = lambda t: ease(t, 0.12, 1.06) * 0.75 + 0.25 * clamp((t - 0.12) / 0.94) * ease(t, 0.12, 0.3)
    radius = lambda t: math.sqrt(R0 ** 2 - (R0 ** 2 - thin ** 2) * go(t))
    turn, total = [0.0], round(1.2 * FPS)
    for i in range(total):
        for k in range(8):
            a, b = (i + k / 8) / FPS, (i + (k + 1) / 8) / FPS
            turn.append(turn[-1] + (go(b) - go(a)) * FAR / radius((a + b) / 2))
    whole_ = round(turn[-1] / math.pi) * math.pi / turn[-1]     # it ends on a half turn, so that it can be pressed flat
    print('  unroll turns', round(turn[-1] / TAU, 2), 'stretched by', round(whole_, 3))

    def unroll(i, t):
        r, y = radius(t), go(t) * FAR
        shake = ease(t, 0.0, 0.03) * (1 - ease(t, 0.12, 0.20)) * sin(t * 95)
        press = ease(t, 1.03, 1.12)
        flop = 0.35 * bell(t - 1.00, 0.04)
        sy, sz = lerp(r, 0.050, press) / R0, lerp(r * (1 + flop * 0), 0.0100, press) / R0
        h = lambda s: 0.030 * ease(s, 0.1, 0.5) * (0.5 - 0.5 * cos(TAU * (s / 0.7 + 1.3 * t))) * (1 - ease(t, 0.15, 0.75)) * ease(t, 0, 0.12)
        return {'roll': {'r': (2.5 * shake - math.degrees(turn[i * 8] * whole_), 0, 0), 'l': (0.006 * shake, y, sz * R0 - R0), 's': (1, sy, sz)}, **ends(1 - 0.25 * go(t), 0), **chain(follow(h)),
                'tail': {'s': true_size('tail', (1, max(0.001, (y + FIRST) / (FAR + FIRST) if y > 0 else 0.001), 1))}}
    baked(stage, 'unroll', 1.2, unroll)


def pictures(which):
    st = Studio(NAME)
    corridor(st, 1.25, 0.9, '#3a2c24')
    if 'views' in which:
        st.show('creep', 0.35)
        a = st.shot((1.9, -3.9, 1.6), (0, -0.55, 0.15), 40, 620, 620, 16)
        b = st.shot((-2.1, -1.5, 0.75), (-0.35, -0.25, 0.18), 34, 620, 620, 16)
        st.show('tuck', 0.7)
        c = st.shot((2.6, -1.9, 1.0), (0, -0.2, 0.30), 38, 620, 620, 16)
        st.show('unroll', 1.2)
        d = st.shot((2.2, -3.6, 2.1), (0, 0.5, 0.0), 30, 620, 620, 16)
        st.save([[a, b, c, d]], 'runner-views')
    if 'moves' in which:
        eye, look = (2.9, -2.3, 1.15), (0, -0.60, 0.2)
        rows = [st.strip('creep', 1.6, eye, look, 34, loop=True), st.strip('chase', 0.6, eye, look, 34, loop=True), st.strip('tuck', 0.7, (3.1, -1.9, 1.15), (0, -0.55, 0.45), 32), st.strip('unroll', 1.2, (3.6, -2.7, 1.9), (0, 0.4, 0.1), 28)]
        st.save(rows, 'runner-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.0006, turn_limit=0.0006)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 600)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
