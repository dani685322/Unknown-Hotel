"""The Miscount (file: dupe.glb): what stands behind the wrong one of two doors. An original resident of this hotel.

Nothing but old doors. Every door the hotel ever counted twice was taken off its hinges and put here: panelled, planked,
glazed, padded, arched; no two alike, leaning on each other. Every number is the wrong way round, and every handle sits
on the side of the hinges, so that none of them could ever have been opened. One number is there twice.

    blender --background --factory-startup --threads 3 --python blender/miscount.py -- make check pictures

It stands in a doorway 2.1 m wide and 2.9 m high, just behind the wall (y from 0.03 on), and fills it.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade_kit import *

NAME = 'dupe'
LENGTHS = {'wait': 2.0}
NODES = ['root', 'stack'] + [f'door_{i}' for i in range(1, 6)]
WALNUT, DARK, RAW, PALE = srgb('#6e452a'), srgb('#26150d'), srgb('#b98750'), srgb('#e2c08a')
GOLD, OLD, IRON, CREAM, INK = srgb('#e6ae50'), srgb('#6e4a20'), srgb('#2c2826'), srgb('#efe2c0'), srgb('#1a120e')


def lines(low, high, marks, most):
    """Grid lines at all marks, and enough between them for the grain to show."""
    marks = sorted({round(m, 4) for m in [low, high, *marks] if low <= m <= high})
    out = []
    for a, b in zip(marks, marks[1:]):
        n = max(1, math.ceil((b - a) / most))
        out += [lerp(a, b, i / n) for i in range(n)]
    return out + [high]


def door(wood, brass, wide, high, panels=(), color=WALNUT, under=RAW, seed=0.0, wear=0.35, planks=0, arch=0.0, hinge=-1, number='', plate='brass', glass=(), pad=None, studs=0, straps=False, knob='brass', look=0.62, thick=0.045, fine=(0.095, 0.13)):
    """One old door: standing on z = 0, its middle at x = 0, its front looking to -Y at y = 0. panels: (x0, x1, z0, z1) as parts of its size."""
    steps = [(0.0, 0.0), (0.012, 0.010), (0.024, 0.016), (0.036, 0.016), (0.062, 0.006)]
    fields = [(lerp(-wide / 2, wide / 2, a), lerp(-wide / 2, wide / 2, b), c * high, d * high, kind) for kind, group in (('panel', panels), ('glass', glass)) for a, b, c, d in group]
    if pad:
        fields.append((-wide / 2 + 0.07, wide / 2 - 0.07, 0.07, high - 0.07, 'pad'))
    mx, mz = [], []
    for x0, x1, z0, z1, kind in fields:
        for d, _ in steps:
            mx += [x0 + d, x1 - d]
            mz += [z0 + d, z1 - d]
    for i in range(1, planks):
        x = lerp(-wide / 2, wide / 2, i / planks)
        mx += [x - 0.006, x, x + 0.006]
    xs, zs = lines(-wide / 2, wide / 2, mx, fine[0]), lines(0.0, high, mz, fine[1])

    def field(x, z):
        for x0, x1, z0, z1, kind in fields:
            if x0 - 1e-5 <= x <= x1 + 1e-5 and z0 - 1e-5 <= z <= z1 + 1e-5:
                return kind, min(x - x0, x1 - x, z - z0, z1 - z), ((x - x0) / (x1 - x0), (z - z0) / (z1 - z0))
        return None, 0, None

    def relief(x, z):
        kind, d, uv = field(x, z)
        if kind == 'panel':
            return table(steps, d)
        if kind == 'glass':
            return 0.018 * ease(d, 0.0, 0.014)
        if kind == 'pad':  # buttoned leather
            u, v = uv[0] * 4, uv[1] * 9
            return -0.030 * ease(d, 0.0, 0.05) * (0.45 + 0.55 * abs(sin(math.pi * (u + v))) ** 0.6 * abs(sin(math.pi * (u - v))) ** 0.6)
        if planks:
            p = ((x + wide / 2) / wide * planks) % 1
            return 0.012 * (min(p, 1 - p) * wide / planks < 0.003)
        return 0.0
    top = lambda x: (high - arch * (1 - math.sqrt(max(0.0, 1 - (2 * x / wide) ** 2)))) / high if arch else 1.0
    shift = V((seed * 3.1, 0, seed * 1.7))

    def shade(i, j, p):
        x, z = xs[j], zs[i]
        kind, d, uv = field(x, z)
        q = V((x, 0, z)) + shift
        streak = noise.noise(V((q.x * 30, 1, q.z * 1.6))) * 0.8 + noise.noise(V((q.x * 75, 5, q.z * 3.5))) * 0.4
        c = mix(color, dim(color, 0.42), 0.36 + 0.75 * streak)
        if kind == 'glass':
            frost = noise.fractal(q * 9, 1, 2, 2)
            return mix(srgb('#a9b8a8'), srgb('#4c5c58'), 0.40 + 0.9 * frost) if d > 0.012 else dim(color, 0.35)
        if kind == 'pad':
            return mix(pad, dim(pad, 0.30), 0.35 + 0.6 * noise.noise(q * 5))
        edge = min(x + wide / 2, wide / 2 - x, z, high - z)
        worn = 0.42 * noise.fractal(q * 8, 1, 2, 3) + 0.42 * bell(edge, 0.035) + 0.38 * bell(z, 0.12) + 0.40 * math.exp(-((x - hinge * (wide / 2 - 0.10)) / 0.10) ** 2 - ((z - 1.0) / 0.20) ** 2)
        c = mix(c, mix(under, dim(under, 0.5), 0.5 + streak), ease(worn, 0.62 - wear, 0.86 - wear))
        if kind == 'panel' and 0.008 < d < 0.03:
            c = dim(c, 0.55)
        if planks and relief(x, z) > 0.005:
            c = dim(c, 0.25)
        return mix(c, DARK, 0.5 * bell(z, 0.09))
    front = sheet('front', wood, [[V((x, relief(x, z), z * top(x))) for x in xs] for z in zs], shade, (0, -1, 0))
    sharpen(front, 24)
    parts = [front]
    rim = [V((x, 0, 0)) for x in xs] + [V((xs[-1], 0, z * top(xs[-1]))) for z in zs[1:]] + [V((x, 0, zs[-1] * top(x))) for x in reversed(xs[:-1])] + [V((xs[0], 0, z * top(xs[0]))) for z in reversed(zs[1:-1])]
    parts.append(sheet('edge', wood, [rim, [p + V((0, thick, 0)) for p in rim], [V((0, thick, high / 2)) + (p - V((0, 0, high / 2))) * 0.02 for p in rim]], lambda i, j, p: mix(dim(under, 0.55), DARK, 0.4 + 0.7 * noise.noise(p * 9 + shift)) if i < 2 else DARK, (0, 1, 0), wrap=True))
    mid = parts[-1]
    if sum((f.normal.x * f.center.x + f.normal.z * (f.center.z - high / 2)) * f.area for f in mid.data.polygons) < 0:
        mid.data.flip_normals()
    metal = lambda co, n: mix(GOLD if knob != 'iron' else srgb('#5c544c'), OLD if knob != 'iron' else IRON, 0.30 + 0.9 * noise.noise(co * 22 + shift))
    # ---- hinges and handle on one and the same side
    x = hinge * wide / 2
    for z in (0.14, 0.52, 0.86):
        barrel = cone('hinge', brass, 0.014, 0.014, 0.12, (x + hinge * 0.006, -0.006, z * high * (top(x) if z > 0.8 else 1)), sides=7)
        parts.append(paint(barrel, metal))
        parts.append(paint(box('leaf', brass, (0.05, 0.004, 0.10), (x - hinge * 0.026, -0.002, z * high * (top(x) if z > 0.8 else 1))), metal))
    if straps:
        for z in (0.14, 0.52, 0.86):
            long = wide * 0.72
            strap = [[V((x - hinge * long * t, -0.006, z * high * (top(x) if z > 0.8 else 1) + s * w)) for s in (-1, 1)] for t, w in ((0.0, 0.030), (0.7, 0.020), (0.88, 0.036), (1.0, 0.002))]
            parts.append(sheet('strap', brass, strap, lambda i, j, p: mix(srgb('#4a4440'), IRON, 0.4 + noise.noise(p * 14)), (0, -1, 0)))
    kx, kz = hinge * (wide / 2 - 0.085), 1.00 if high > 1.6 else high * 0.55
    parts.append(paint(box('escutcheon', brass, (0.052, 0.008, 0.21), (kx, -0.003, kz - 0.03), bevel=0.003, segments=1), metal))
    parts.append(dye(lathe('keyhole', brass, [(0.0085, 0), (0, 0.0005)], 8, (kx, -0.0075, kz - 0.085), (90, 0, 0)), INK))
    parts.append(dye(box('keyhole', brass, (0.007, 0.001, 0.022), (kx, -0.0076, kz - 0.097)), INK))
    handle = lathe('knob', brass, [(0.017, 0.0), (0.012, 0.012), (0.011, 0.028), (0.025, 0.036), (0.034, 0.048), (0.034, 0.058), (0.024, 0.070), (0, 0.074)], 12, (kx, -0.006, kz + 0.02), (90, 0, 0))
    parts.append(paint(handle, (lambda co, n: mix(srgb('#f4ecdc'), srgb('#b8a888'), 0.3 + noise.noise(co * 20))) if knob == 'china' else metal))
    for i in range(studs):  # brass nails round the padding
        t = i / studs * 4
        side, u = int(t), t % 1
        w, h = wide / 2 - 0.045, high / 2 - 0.045
        px, pz = ((lerp(-w, w, u), -h), (w, lerp(-h, h, u)), (lerp(w, -w, u), h), (-w, lerp(h, -h, u)))[side]
        parts.append(dye(lathe('stud', brass, [(0.011, 0), (0.008, 0.006), (0, 0.008)], 5, (px, 0, pz + high / 2), (90, 0, 0)), GOLD, 0.4))
    # ---- the number, the wrong way round
    if number:
        z = high * look if high > 1.6 else high * 0.80
        size = 0.125
        w = 0.085 + 0.095 * len(number)
        if plate == 'oval':
            o = lathe('plate', brass, [(1.0, 0.0), (0.96, 0.010), (0.86, 0.010), (0.80, 0.006), (0.0, 0.006)], 20)
            move([o], Matrix.Translation((0, -0.012, z)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((w * 0.62, 0.105, 1, 1)))
            paint(o, lambda co, n: CREAM if math.hypot(co.x / (w * 0.62), (co.z - z) / 0.105) < 0.85 else GOLD)
            ink = INK
        elif plate == 'painted':
            o, ink = None, CREAM
        else:
            o = paint(box('plate', brass, (w, 0.010, 0.175), (0, -0.014, z), bevel=0.005, segments=1), metal)
            ink = INK
        if o:
            move([o], Matrix.Translation((0, -0.034 if pad else 0, 0)))
            parts.append(o)
        n = numeral(number, size, brass if plate != 'painted' else wood, ink, 0.17, mirror=True)
        move([n], Matrix.Translation((0, (-0.0225 if o else -0.004) - (0.034 if pad else 0), z)))
        parts.append(n)
    return parts


def lean(parts, at, back=0, roll=0, yaw=0):
    """Puts a door in its place: its foot at `at`, leaning back, over to the side, and turned."""
    r = lambda a, ax: Matrix.Rotation(math.radians(a), 4, ax)
    move(parts, Matrix.Translation(at) @ r(yaw, 'Z') @ r(roll, 'Y') @ r(-back, 'X'))
    low = min(v.co.z for o in parts for v in o.data.vertices)
    return move(parts, Matrix.Translation((0, 0, at[2] + 0.002 - low))) if abs(roll) < 45 else parts


def build():
    begin(41)
    wood, brass = white('wood', 0.62), white('brass', 0.32, 0.45)
    six = [(a, b, c, d) for a, b in ((0.13, 0.45), (0.55, 0.87)) for c, d in ((0.09, 0.33), (0.41, 0.72), (0.78, 0.93))]
    four = [(a, b, c, d) for a, b in ((0.13, 0.45), (0.55, 0.87)) for c, d in ((0.10, 0.42), (0.52, 0.92))]
    D = lambda *a, **k: door(wood, brass, *a, **k)
    B = lambda *a, **k: door(wood, brass, *a, fine=(0.19, 0.30), **k)
    # ---- at the back: a wall of them, upright, and one laid across on top
    back = []
    back += lean(B(0.98, 2.62, six, srgb('#5a3420'), RAW, 1.0, 0.15, number='17', hinge=1, plate='oval'), (-0.80, 0.93, 0), 3, 0, 4)
    back += lean(B(0.92, 2.36, four, srgb('#39543f'), srgb('#9a7a50'), 2.0, 0.34, number='60', hinge=-1, plate='painted'), (0.10, 0.99, 0), 2, -1, -2)
    back += lean(B(1.00, 2.74, [(0.14, 0.86, 0.08, 0.36), (0.14, 0.86, 0.44, 0.92)], srgb('#70301f'), srgb('#c09058'), 3.0, 0.25, number='38', hinge=-1), (0.93, 0.95, 0), 3, 1.5, -5)
    back += lean(B(0.80, 2.30, four, srgb('#4a3a2c'), RAW, 4.0, 0.2, hinge=1), (-1.15, 0.84, 2.56), 6, 90, 0)
    back += lean(B(0.74, 2.2, (), DARK, DARK, 5.0, 0.0, hinge=1, planks=5), (0.98, 0.99, 2.70), 0, -90, 0)
    # ---- the closet they stand in: dark boards behind, beside and above, so that no light comes past them
    for a, b, c, out in (((-1.30, 1.20), (1.30, 1.20), 3.3, (0, -1, 0)), ((-1.30, 0.03), (-1.30, 1.20), 3.3, (1, 0, 0)), ((1.30, 1.20), (1.30, 0.03), 3.3, (-1, 0, 0))):
        back.append(sheet('boards', wood, [[V((lerp(a[0], b[0], i / 9), lerp(a[1], b[1], i / 9), z)) for i in range(10)] for z in (0, 1.1, 2.2, c)], lambda i, j, p: dim(DARK, 0.25 + 0.5 * (j % 2)), out))
    back.append(sheet('boards', wood, [[V((x, y, 3.3)) for x in (-1.3, 0, 1.3)] for y in (0.03, 1.2)], lambda i, j, p: dim(DARK, 0.3), (0, 0, -1)))
    # ---- before them, one leaning on the next, each a node of its own: they settle one after the other
    front = [
        ((-0.60, 0.70, 0), D(0.90, 2.42, (), srgb('#54402c'), srgb('#a88a58'), 6.0, 0.28, planks=6, arch=0.42, hinge=1, number='23', plate='brass', straps=True, knob='iron', look=0.60), (9, -7.0, 9)),
        ((0.62, 0.66, 0), D(0.86, 2.24, [(0.15, 0.85, 0.08, 0.36)], srgb('#d8ccb0'), srgb('#8a6a44'), 7.0, 0.30, glass=[(0.15, 0.49, 0.45, 0.92), (0.51, 0.85, 0.45, 0.92)], hinge=-1, number='', knob='china'), (10, 8.0, -12)),
        ((0.03, 0.50, 0), D(0.84, 2.06, (), srgb('#4a1a18'), srgb('#6a3a24'), 8.0, 0.1, pad=srgb('#8a2a26'), studs=44, hinge=1, number='64', plate='oval', look=0.70), (11, -3.5, 3)),
        ((-0.66, 0.36, 0), D(0.78, 1.78, six, srgb('#41637a'), srgb('#d9c8a0'), 9.0, 0.42, hinge=1, number='23', plate='painted', look=0.555, knob='brass'), (12, -11.0, 16)),
        ((0.62, 0.30, 0), D(0.70, 1.34, [(0.16, 0.84, 0.10, 0.60)], srgb('#7a4c2c'), PALE, 10.0, 0.3, hinge=-1, number='9', plate='oval'), (14, 9.0, -17))]
    print('SIZE', {'back': count(back), 'front': [count(p) for _, p, _ in front]})
    for at, parts, (b, r, y) in front:
        lean(parts, at, b, r, y)
    whole = back + [o for _, parts, _ in front for o in parts]
    low = min(v.co.z for o in whole for v in o.data.vertices)
    near = min(v.co.y for o in whole for v in o.data.vertices)
    print('LOWEST', round(low, 3), 'NEAREST', round(near, 3))
    bake_ao(whole, 14, 0.45, 0.16, 1.25)
    node('stack', (0, 0.6, 0), back)
    for i, (at, parts, _) in enumerate(front):
        node(f'door_{i + 1}', at, parts, 'stack')


def clips(stage):
    def wait(t):
        a = t / 2.0 * TAU
        out = {'stack': {'r': (0.10 * sin(a), 0.12 * sin(a + 0.6), 0), 'l': (0, 0, -0.0015 * (1 + sin(a)))}}
        # a knock runs through the stack: every door gives way a little, holds, and creeps back
        for i, (t0, much, side) in enumerate(((0.42, 0.55, -1), (0.62, 0.65, 1), (0.30, 0.8, 1), (0.16, 1.2, -1), (0.80, 1.5, 1))):
            u = ((t - t0) % 2.0) / 2.0
            give = ease(u, 0.0, 0.035) * (1 - ease(u, 0.25, 1.0)) + 0.35 * bell(u - 0.062, 0.018) * -1 + 0.12 * bell(u - 0.10, 0.018)
            out[f'door_{i + 1}'] = {'r': (0.9 * much * give, side * 0.8 * much * give, side * 0.5 * much * give), 'l': (side * 0.004 * much * give, 0.0, 0.0)}
        return out
    baked(stage, 'wait', 2.0, lambda i, t: wait(t % 2.0))


def pictures(which):
    st = Studio(NAME)

    def doorway():
        for s in (-1, 1):
            st.solid((s * 2.05, 0.0, 2.0), (2.0, 0.04, 4.0), '#4a3f30')
            st.solid((s * 1.12, -0.04, 1.47), (0.16, 0.12, 2.94), '#4a2a18')
        st.solid((0, 0.0, 3.5), (2.2, 0.04, 1.1), '#4a3f30')
        st.solid((0, -0.04, 3.0), (2.4, 0.12, 0.16), '#4a2a18')
    st.corridor(1.5, 0.75)
    doorway()
    if 'views' in which:
        st.show('wait', 0.0)
        a = st.shot((0.0, -3.3, 1.65), (0, 0.4, 1.42), 32, 620, 620, 16)
        b = st.shot((1.0, -1.9, 1.65), (-0.1, 0.5, 1.35), 30, 620, 620, 16)
        c = st.shot((-0.45, -0.75, 1.6), (-0.35, 0.6, 1.2), 28, 620, 620, 16)
        st.dark(0.05)
        d = st.shot((0.0, -3.3, 1.65), (0, 0.4, 1.42), 32, 620, 620, 16)
        st.save([[a, b, c, d]], 'miscount-views')
    if 'moves' in which:
        if 'views' in which:
            for o in st.lamps:
                o.data.energy *= 20
        st.save([st.strip('wait', 2.0, (0.0, -2.9, 1.65), (0, 0.4, 1.42), 30, loop=True)], 'miscount-moves')


if __name__ == '__main__':
    ask = wanted()
    began = time.time()
    if 'make' in ask:
        build()
        send(NAME, clips, LENGTHS, way_limit=0.0004, turn_limit=0.0004)
        print('MADE', round(time.time() - began), 's')
    if 'check' in ask:
        check(NAME, NODES, LENGTHS, ('wait',), 700)
    if 'pictures' in ask:
        pictures([w for w in ask if w in ('views', 'moves')] or ['views', 'moves'])
    print('TIME', round(time.time() - began), 's')
