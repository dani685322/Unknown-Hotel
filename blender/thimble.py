"""Thimble (file: timothy.glb): what is left of the hotel's sewing room. An original resident of this hotel.

A dented silver thimble 5 cm high that stands on six straight darning needles, as on stilts. They run through six holes in
its rim and slide in them, so every point stays where it was set down. A red tomato pincushion for a cap, a thread through
one needle's eye. Two pinholes in front; otherwise he has nothing that could be called a face.

    blender --background --factory-startup --threads 3 --python blender/thimble.py -- make check pictures

He takes the place of the old Timothy in small_ones.py (kept in small_ones_before_trades.py). Built ten times too large.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade_kit import *

NAME = 'timothy'
LENGTHS = {'hop': 0.45, 'run': 0.4, 'tick': 1.0, 'caught': 0.6}
LOOPS = ('run', 'tick')
NODES = ['root', 'body', 'cap'] + [f'needle_{i}' for i in range(1, 7)] + ['thread']
S = 0.1
RIM, TALL = 0.46, 0.50                     # height of the open rim, and the thimble itself
LONG, ABOVE = 0.80, 0.24                  # a needle, and how much of it shows above the rim
AROUND = [30, 90, 150, 210, 270, 330]     # where the needles stand; 0 is in front
TIED = 4                                  # the needle with the thread
R_HOLE, R_FOOT = 0.215, 0.335


def spot(deg, r, z=0.0):
    a = math.radians(deg)
    return V((sin(a) * r, -cos(a) * r, z))


HOLE = [spot(d, R_HOLE, RIM + 0.035) for d in AROUND]
FOOT = [spot(d + 4 * sin(i * 2.3), R_FOOT * (1 + 0.06 * sin(i * 1.7))) for i, d in enumerate(AROUND)]


def needle_frame(way):
    """A needle along `way` (from the point up to the eye)."""
    z = way.normalized()
    x = V((z.y, -z.x, 0)) if math.hypot(z.x, z.y) > 1e-4 else V((1, 0, 0))
    x.normalize()
    return Matrix((x, z.cross(x), z)).transposed()


def build():
    begin(12)
    silver, felt = white('silver', 0.26, 0.40), white('felt', 0.85)
    BRIGHT, GREY, TARNISH, PIT = srgb('#f3f8fc'), srgb('#a4b2bc'), srgb('#46484c'), srgb('#1c1e22')
    RED, WINE, LEAF, THREAD = srgb('#c42a28'), srgb('#6a1014'), srgb('#3f6a3a'), srgb('#d8483c')

    # ---- the thimble: rows of dimples, a rolled rim, a band with a wave engraved in it
    form = [(0.232, 0.000), (0.246, 0.008), (0.250, 0.022), (0.244, 0.036), (0.230, 0.042), (0.228, 0.050), (0.226, 0.075), (0.224, 0.100), (0.226, 0.108), (0.222, 0.116)]
    rows_ = 13
    for i in range(rows_ + 1):
        t = i / rows_
        form.append((lerp(0.219, 0.176, t ** 1.15), lerp(0.128, 0.410, t)))
    form += [(0.168, 0.432), (0.150, 0.456), (0.120, 0.476), (0.080, 0.490), (0.040, 0.497), (0.0, 0.499)]
    N = 44
    dents = [(V((sin(0.75), -cos(0.75))), 0.27, 0.115, 0.034), (V((sin(-2.2), -cos(-2.2))), 0.20, 0.10, 0.030), (V((sin(2.6), -cos(2.6))), 0.36, 0.09, 0.026)]
    grid_, tint = [], []
    for i, (r, z) in enumerate(form):
        row, line = [], []
        dimpled = 10 <= i <= 10 + rows_ + 3
        for k in range(N):
            a = k / N * TAU
            pit = dimpled and (i + k) % 2 == 0
            q = r - (0.0080 if pit else 0.0) * (1 if i < 24 else 0.6)
            p = V((sin(a) * q, -cos(a) * q, z))
            for way, h, wide, deep in dents:
                d = (V((p.x, p.y, 0)).normalized() - V((way.x, way.y, 0))).length * r
                p -= V((way.x, way.y, 0)) * deep * math.exp(-(d / wide) ** 2 - ((z - h) / wide) ** 2)
            row.append(p)
            c = mix(BRIGHT, GREY, 0.25 + 0.8 * noise.fractal(p * 6, 1, 2, 3))
            if pit:
                c = mix(c, PIT, 0.80)
            elif dimpled:
                c = mix(c, BRIGHT, 0.35)
            if i in (5, 6, 7):
                c = mix(c, TARNISH, 0.75 if abs((z - 0.075) / 0.022 - sin(a * 11)) < 0.75 or i in (5,) else 0.1)
            c = mix(c, TARNISH, 0.55 * ease(noise.noise(p * 4 + V((3, 0, 0))), 0.15, 0.5))
            line.append(c)
        grid_.append(row)
        tint.append(line)
    bm = bmesh.new()  # every pit is a small bowl of its own: each square is split along the ridge between its two pits
    verts = [[bm.verts.new(p) for p in row] for row in grid_]
    for i, (low, high) in enumerate(zip(verts, verts[1:])):
        for k in range(N):
            j = (k + 1) % N
            a, b, c, d = low[k], low[j], high[j], high[k]
            for tri in (((a, b, d), (b, c, d)) if (i + k) % 2 == 0 else ((a, b, c), (a, c, d))):
                if len({(round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)) for v in tri}) == 3:
                    bm.faces.new(tri)
    shell = colored('shell', bm, silver, [c for line in tint for c in line])
    inside = lathe('inside', silver, [(0.0, 0.36), (0.12, 0.34), (0.185, 0.20), (0.215, 0.02), (0.232, 0.0)], 22)
    paint(inside, lambda co, n: mix(PIT, GREY, 0.35 * ease(-co.z, -0.10, 0.0)))
    body = [shell, inside]
    for s in (-1, 1):  # two pinholes, pushed through from the outside
        a = s * 0.21
        r = 0.2035
        at, n = V((sin(a) * r, -cos(a) * r, 0.300)), V((sin(a), -cos(a), 0.12)).normalized()
        body.append(paint(aim(lathe('pinhole', silver, [(0.0175, -0.004), (0.0165, 0.0050), (0.0125, 0.0060), (0.0095, 0.0015), (0, 0.0010)], 10), at, n), lambda co, n_, at=at, n=n: PIT if (co - at - n * (co - at).dot(n)).length < 0.0105 else BRIGHT))
    for h in HOLE:  # a little collar where each needle goes through the rim
        out = V((h.x, h.y, 0)).normalized()
        body.append(paint(torus('eyelet', silver, 0.020, 0.0065, (h.x + out.x * 0.024, h.y + out.y * 0.024, 0.032), (0, 0, 0), 9, 4), lambda co, n: mix(GREY, BRIGHT, 0.6)))
    move(body, Matrix.Translation((0, 0, RIM)))

    # ---- the cap: a tomato pincushion, tied into eight, a felt star on top, four glass-headed pins
    top = RIM + 0.470
    lines = []
    for i in range(12):
        t = i / 11
        b = lerp(-1.35, 1.52, t)
        row = []
        for k in range(32):
            a = k / 32 * TAU
            groove = 1 - 0.20 * (1 - abs(sin(a * 4)) ** 0.45) * cos(b) ** 0.5
            r = 0.205 * cos(b) ** 0.75 * groove
            row.append(V((sin(a) * r, -cos(a) * r, 0.110 * sin(b) - 0.035 * math.exp(-(r / 0.05) ** 2) * (b > 0) + 0.075)))
        lines.append(row)
    cushion = sheet('cushion', felt, lines, lambda i, j, p: mix(mix(RED, WINE, 0.25 + 0.8 * noise.fractal(p * 9, 1, 2, 2)), WINE, 0.75 * (1 - abs(sin(j / 32 * TAU * 4)) ** 0.45)), (0, 0, 1), wrap=True)
    cap = [cushion]
    for k in range(4):  # the strings in the grooves
        a = k / 4 * math.pi
        cap.append(dye(tube('string', felt, [V((sin(a) * r, -cos(a) * r, z)) for r, z in ((-0.168, 0.085), (-0.140, 0.135), (-0.070, 0.158), (0.0, 0.150), (0.070, 0.158), (0.140, 0.135), (0.168, 0.085))], 0.0065, 4), srgb('#8a2420')))
    for k in range(5):  # leaves
        a = k / 5 * TAU + 0.3
        d, side = V((sin(a), -cos(a), 0)), V((cos(a), sin(a), 0))
        leaf = [[d * r - side * w + V((0, 0, z)), d * r + V((0, 0, z + 0.010)), d * r + side * w + V((0, 0, z))] for r, w, z in ((0.0, 0.016, 0.158), (0.045, 0.030, 0.172), (0.095, 0.022, 0.166), (0.140, 0.004, 0.146))]
        cap.append(sheet('leaf', felt, leaf, lambda i, j, p: mix(LEAF, srgb('#1c341c'), 0.2 + 0.4 * (j != 1)), (0, 0, 1)))
    cap.append(dye(ball('knot', felt, (0, 0, 0.170), (0.024, 0.024, 0.018), 1), LEAF))
    for (x, y, lean, turn, long), glass in zip(((0.10, -0.09, 38, 40, 0.15), (-0.125, -0.03, 48, -75, 0.12), (-0.02, 0.12, 34, 170, 0.17), (0.115, 0.075, 52, 120, 0.10)), ('#f2ead2', '#2f6f86', '#f2b13a', '#f2ead2')):
        foot = V((x, y, 0.135))
        way = Matrix.Rotation(math.radians(turn), 3, 'Z') @ Matrix.Rotation(math.radians(lean), 3, 'X') @ V((0, 0, 1))
        cap.append(dye(tube('pin', felt, [foot - way * 0.03, foot + way * long], 0.0055, 4), BRIGHT))
        cap.append(dye(ball('glass', felt, foot + way * long, 0.021, 2), srgb(glass), 0.2, 30))
    move(cap, Matrix.Translation((0.012, 0.010, top)) @ Matrix.Rotation(math.radians(-8), 4, 'X') @ Matrix.Rotation(math.radians(9), 4, 'Y'))

    # ---- darning needles: a long eye at the top, a sharp point below. Built from the hole, along z
    needles = []
    for i in range(6):
        low = -(LONG - ABOVE)
        up = ABOVE + 0.03 * sin(i * 2.1)
        stem = [(0.0, low), (0.0065, low + 0.05), (0.0125, low + 0.16), (0.0155, low + 0.32), (0.0155, up - 0.135)]
        parts = [lathe('stem', silver, stem, 7)]
        eye = [V((sin(q) * 0.0165, 0, up - 0.070 - cos(q) * 0.070)) for q in (k / 14 * TAU for k in range(14))]
        parts.append(tube('eye', silver, eye, 0.0080, 5, closed=True))
        for o in parts:
            paint(o, lambda co, n: mix(BRIGHT, GREY, 0.2 + 0.7 * noise.noise(co * 14 + V((i, 0, 0)))) if co.z > low + 0.10 else BRIGHT)
        needles.append(parts)
    # ---- the thread: knotted in the eye, hanging down and trailing behind him
    start_ = V((0, 0, 0))
    drop = -(RIM + 0.035 + ABOVE - 0.09)
    way = [start_, V((0.03, 0.06, 0.03)), V((0.02, 0.16, -0.10)), V((-0.04, 0.27, drop * 0.72)), V((-0.02, 0.42, drop + 0.012)), V((0.12, 0.62, drop + 0.012)), V((0.06, 0.88, drop + 0.012)), V((-0.12, 1.08, drop + 0.012)), V((-0.02, 1.34, drop + 0.012)), V((0.10, 1.52, drop + 0.012))]
    path = curve(way, 5)
    thread = [paint(tube('thread', felt, path, lambda t: 0.0105 * (1 - 0.25 * t), 5), lambda co, n: mix(THREAD, WINE, 0.35 + 0.5 * sin(co.y * 120 + co.x * 60))),
              dye(torus('loop', felt, 0.022, 0.0095, (0, 0, 0), (90, 0, 0), 9, 4), THREAD, 0.3)]
    for k in range(3):  # its end is frayed
        thread.append(dye(tube('fray', felt, [way[-1], way[-1] + V((0.03 * (k - 1), 0.05, 0.006)), way[-1] + V((0.055 * (k - 1), 0.085, 0.0))], 0.004, 3), THREAD))
    bake_ao(body + cap, 16, 0.16, 0.40, 1.0)
    for parts in needles + [thread]:
        bake_ao(parts, 8, 0.03, 0.7, 1.0)
    print('SIZE', {'body': count(body), 'cap': count(cap), 'needle': count(needles[0]), 'thread': count(thread)})
    # everything at rest where `tick` begins; then brought to its real size
    REST[:] = [needle_frame(HOLE[i] - FOOT[i]) for i in range(6)]
    for i, parts in enumerate(needles):
        move(parts, Matrix.Translation(HOLE[i]) @ REST[i].to_4x4())
    move(thread, Matrix.Translation(eye_of(TIED - 1, HOLE[TIED - 1], REST[TIED - 1])))
    for parts in [body, cap, thread, *needles]:
        move(parts, Matrix.Scale(S, 4))
    node('body', V((0, 0, RIM)) * S, body)
    node('cap', V((0.012, 0.010, top)) * S, cap, 'body')
    for i, parts in enumerate(needles):
        node(f'needle_{i + 1}', HOLE[i] * S, parts)
    node('thread', eye_of(TIED - 1, HOLE[TIED - 1], REST[TIED - 1]) * S, thread)


REST = []


def eye_of(i, at, frame):
    return at + frame @ V((0, 0, ABOVE + 0.03 * sin(i * 2.1) - 0.045))


def clips(stage):
    ANG = Angles()

    def pose(lift=(0, 0, 0), tilt=(0, 0, 0), cap=(0, 0, 0), cap_up=0.0, size=(1, 1, 1), feet=None, thread=(0, 0, 0), free=None):
        """feet: where the points are. A needle leads from its hole to its point and slides in the hole. free: (spread, reach) while they hang."""
        turn, base = turned(tilt), V((0, 0, RIM))
        out = {'body': {'l': tuple(V(lift) * S), 'r': tilt, 's': size}, 'cap': {'r': cap, 'l': (0, 0, cap_up * S)}}
        for i in range(6):
            hole = base + V(lift) + turn @ (V((HOLE[i].x * size[0], HOLE[i].y * size[1], (HOLE[i].z - RIM) * size[2])))
            foot = V((feet or {}).get(i, FOOT[i]))
            if free and i in free:
                w, spread, long = free[i]
                hang = hole + turn @ (V((FOOT[i].x - HOLE[i].x, FOOT[i].y - HOLE[i].y, 0)) * spread + V((0, 0, -long)))
                foot = foot.lerp(hang, w)
            f = needle_frame(hole - foot)
            at = foot + f @ V((0, 0, LONG - ABOVE))         # the needle keeps its length: it slides
            out[f'needle_{i + 1}'] = {'l': tuple((at - HOLE[i]) * S), 'r': ANG(f'needle_{i + 1}', f @ REST[i].transposed())}
            if i == TIED - 1:
                eye = eye_of(i, at, f)
                home = eye_of(i, HOLE[i], REST[i])
                out['thread'] = {'l': tuple((eye - home) * S), 'r': thread}
        return out

    def play_(name, f):
        ANG.before.clear()
        baked(stage, name, LENGTHS[name], lambda i, t: pose(**f(t)))

    # ---- tick: he stands in the corner and counts the seconds. One point taps, tick and tock
    def tick(t):
        a = t * TAU
        beat = lambda t0, wide: bell((t - t0 + 0.5) % 1 - 0.5, wide)
        up = {}
        for i, t0 in ((0, 0.25), (5, 0.75)):          # the two in front, one for each half of the second
            raise_ = ease((t - t0 + 0.5) % 1, 0.20, 0.36) * (1 - ease((t - t0 + 0.5) % 1, 0.44, 0.50))
            up[i] = FOOT[i] + V((0, -0.03 * raise_, 0.115 * raise_))
        hit = beat(0.25, 0.035) - beat(0.75, 0.035)
        jolt = beat(0.27, 0.03) + beat(0.77, 0.03)
        return dict(lift=(0.022 * sin(a - 0.6), 0, -0.012 * jolt + 0.006 * sin(2 * a)), tilt=(3 + 1.5 * sin(2 * a + 0.5), 7.5 * sin(a - 0.5) + 1.5 * hit, 4 * sin(a)),
                    cap=(-2 + 5 * (beat(0.31, 0.05) + beat(0.81, 0.05)), -7 * sin(a - 1.1), 5 * sin(a - 0.4)), feet=up, thread=(0, 0, 2.5 * sin(a - 0.8)))
    play_('tick', tick)

    # ---- run: three points down, three in the air, five steps to the second; the rim rattles, the thread whips
    REACH = 0.17                                      # each point is set down this far ahead

    def run(t):
        a = t / 0.4 * TAU
        feet = {}
        for i in range(6):
            p = (t / 0.4 + (0.5 if i % 2 else 0.0) + 0.03 * sin(i * 2.0)) % 1
            if p < 0.42:                              # on the floor, carried backwards (+y) at an even speed
                y, z = lerp(-REACH, REACH, p / 0.42), 0.0
            else:
                u = (p - 0.42) / 0.58
                y, z = lerp(REACH, -REACH, ease(u)) - 0.03 * sin(u * TAU), 0.15 * sin(math.pi * u) ** 0.8
            feet[i] = FOOT[i] * 0.96 + V((0, y, z))
        return dict(lift=(0.018 * sin(a), 0, 0.030 + 0.034 * abs(sin(a + 0.3))), tilt=(13 + 3.5 * sin(2 * a + 0.4), 6 * sin(a + 0.4), 7 * sin(a)), cap=(-9 + 7 * sin(2 * a - 0.9), -6 * sin(a - 0.5), 0),
                    cap_up=0.012 * max(0, sin(2 * a - 0.6)), feet=feet, thread=(1.5 + 1.5 * sin(2 * a), 0, 9 * sin(a - 0.9)))
    play_('run', run)

    # ---- hop: out of the drawer. He ends where he began; the way itself belongs to the game
    leap = between([
        (0.0, dict(lift=(0, 0, 0), tilt=(3, 0, 0), cap=(-2, 0, 0), up=(0,), air=(0,), spread=(1.0,), long=(0.56,), size=(1, 1, 1))),
        (0.085, dict(lift=(0, 0.03, -0.17), tilt=(-10, 0, 0), cap=(6, 0, 0), up=(-0.01,), air=(0,), spread=(1.0,), long=(0.56,), size=(1.06, 1.06, 0.90))),
        (0.150, dict(lift=(0, -0.04, 0.20), tilt=(12, 0, 0), cap=(-10, 0, 0), up=(0.0,), air=(0.0,), spread=(0.5,), long=(0.60,), size=(0.95, 0.95, 1.10))),
        (0.225, dict(lift=(0, -0.02, 0.62), tilt=(4, 6, 0), cap=(-4, 5, 0), up=(0.045,), air=(1.0,), spread=(0.35,), long=(0.60,), size=(1, 1, 1))),
        (0.300, dict(lift=(0, 0.0, 0.36), tilt=(-9, -3, 0), cap=(8, 0, 0), up=(0.10,), air=(1.0,), spread=(1.5,), long=(0.50,), size=(1, 1, 1))),
        (0.345, dict(lift=(0, 0.0, 0.01), tilt=(-5, 0, 0), cap=(10, 0, 0), up=(0.08,), air=(0.0,), spread=(1.2,), long=(0.54,), size=(1.0, 1.0, 1.0))),
        (0.380, dict(lift=(0, 0.0, -0.12), tilt=(8, 0, 0), cap=(-14, -4, 0), up=(-0.01,), air=(0.0,), spread=(1.0,), long=(0.56,), size=(1.05, 1.05, 0.93))),
        (0.45, dict(lift=(0, 0, 0), tilt=(3, 0, 0), cap=(-2, 0, 0), up=(0,), air=(0,), spread=(1.0,), long=(0.56,), size=(1, 1, 1)))])

    def hop(t):
        q = leap(t)
        w = ease(t, 0.150, 0.190) * (1 - ease(t, 0.300, 0.345))
        return dict(lift=q['lift'], tilt=q['tilt'], cap=q['cap'], cap_up=q['up'][0], size=q['size'], free={i: (w, q['spread'][0], q['long'][0]) for i in range(6)}, thread=(-22 * bell(t - 0.24, 0.06), 0, 6 * sin(t * 20) * w))
    play_('hop', hop)

    # ---- caught: picked up by the rim, all six go stiff; then he hangs his cap, and the needles hang too
    held = between([
        (0.0, dict(lift=(0, 0, 0), tilt=(3, 0, 0), cap=(-2, 0, 0), up=(0,), spread=(1.0,), long=(0.56,))),
        (0.10, dict(lift=(0, 0, 0.34), tilt=(-8, 7, 0), cap=(-10, 0, 0), up=(0.06,), spread=(3.6,), long=(0.40,))),
        (0.19, dict(lift=(0, 0, 0.44), tilt=(-5, -8, 0), cap=(4, 4, 0), up=(0.0,), spread=(3.1,), long=(0.44,))),
        (0.27, dict(lift=(0, 0, 0.42), tilt=(-2, 6, 0), cap=(-2, -3, 0), up=(0.0,), spread=(3.3,), long=(0.43,))),
        (0.42, dict(lift=(0, 0, 0.40), tilt=(17, -2, 0), cap=(16, 0, 0), up=(0.0,), spread=(0.35,), long=(0.60,))),
        (0.60, dict(lift=(0, 0, 0.40), tilt=(23, 3, 7), cap=(24, 5, 0), up=(0.0,), spread=(0.55,), long=(0.58,)))])

    def caught(t):
        q = held(t)
        w = ease(t, 0.02, 0.07)
        kick = 0.35 * bell(t - 0.20, 0.09)
        return dict(lift=q['lift'], tilt=q['tilt'], cap=q['cap'], cap_up=q['up'][0], free={i: (w, q['spread'][0] * (1 + kick * sin(t * 75 + i * 2.1)), q['long'][0] + 0.02 * sin(i * 1.9)) for i in range(6)}, thread=(-30 * ease(t, 0.02, 0.2), 0, 7 * sin(t * 13) * (1 - ease(t, 0.3, 0.6))))
    play_('caught', caught)


def pictures(which):
    st = Studio(NAME)
    st.corridor(0.11, 1.15, '#5a3a26')
    mid = V((0, 0.0, 0.060))
    if 'views' in which:
        st.show('tick', 0.0)
        a = st.shot((0.09, -0.30, 0.105), mid, 62, 620, 620, 16)
        b = st.shot((0.24, 0.16, 0.13), mid + V((0, 0.04, -0.01)), 50, 620, 620, 16)
        c = st.shot((-0.02, -0.17, 0.105), (0, 0, 0.078), 62, 620, 620, 16)
        st.show('run', 0.12)
        d = st.shot((-0.24, -0.18, 0.07), mid + V((0, 0.03, -0.01)), 55, 620, 620, 16)
        st.save([[a, b, c, d]], 'thimble-views')
    if 'moves' in which:
        eye = (0.15, -0.30, 0.11)
        rows = [st.strip('hop', 0.45, eye, mid + V((0, 0, 0.015)), 46), st.strip('run', 0.4, (0.32, -0.10, 0.08), mid + V((0, 0.03, -0.005)), 46, loop=True), st.strip('tick', 1.0, eye, mid, 52, loop=True), st.strip('caught', 0.6, eye, mid + V((0, 0, 0.02)), 46)]
        st.save(rows, 'thimble-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.00008)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, LOOPS, 200)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
