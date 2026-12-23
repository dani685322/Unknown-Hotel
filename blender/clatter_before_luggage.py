"""Clatter: the runaway of the diggings. An iron ore cart that has reared up and flies, its open mouth a howling face.

The bent rim is its lips, rail nails are its teeth, two miner's lamps that do not match are its eyes, the tipping gate is
its jaw and carries a heap of brass room keys that rattles over the embers in its throat. Broken rails with their sleepers
gallop behind it like legs. Original design for this game. It takes the place of the Rosace in the Cellars: same origin
(middle of the face), same clips and lengths.

    blender --background --factory-startup --python blender/clatter.py -- [views] [moves]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frights
from frights import *
import rosace_before_hook as rz
from rosace_before_hook import ramp, bump, smax, lumps, ellipse, path_distance

NAME = 'clatter'
BIG, SMALL = (-0.40, 0.43), (0.39, 0.42)
JAW = Vector((0, 0.28, -0.42))


# ================================================================ shape of the bent tub
def smin(a, b, k):
    return -smax(-a, -b, k)


def outline(x, z):
    """Signed distance to the rim of the tub, seen from the front. Dented, and not straight any more."""
    u, w = x + 0.045 * np.sin(1.9 * z + 0.5) - 0.07 * z, z + 0.10 * x
    wide = 0.80 - 0.03 * ramp(-0.3, -1.1, z) - 0.10 * ramp(0.55, 0.98, z) - 0.085 * bump(z + 0.13, 0.20)
    r = 0.26
    qx, qz = np.abs(u) - (wide - r), np.abs(w + 0.12) - (1.04 - r)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
    d = d + 0.085 * bump(np.hypot(x - 0.84, (z + 0.02) * 0.8), 0.20) + 0.17 * bump(np.hypot(x - 0.66, z - 0.95), 0.24)
    d = d + 0.30 * np.clip(1 - np.abs(x - 0.25 - 0.25 * (z - 0.9)) / 0.10, 0, 1) * ramp(0.62, 1.0, z)  # split at the crown
    return d + 0.05 * bump(np.hypot(x + 0.82, z + 0.62), 0.16) + 0.05 * bump(np.hypot(x + 0.30, z - 0.95), 0.12)


def wall_(x, y, z):
    """The outer wall of the tub, which narrows towards its bottom at the back."""
    return outline(x, z) + 0.20 * np.maximum(0, y - rim(x, z)) + 0.020 * lumps(x + y, z - y, 3.0, 10)


def rim(x, z):
    """How far forward (y) the rim stands."""
    return -0.30 - 0.13 * ramp(-0.55, -1.05, z) - 0.09 * ramp(0.45, 0.95, z) + 0.05 * lumps(x, z, 2.4, 3) + 0.05 * bump(np.abs(x) - 0.8, 0.2) * bump(z + 0.3, 0.3)


def mouth(x, z):
    d = ellipse(x, z, 0.0, -0.44, 0.60, 0.47, 3)
    d = smin(d, np.maximum(outline(x, z) + 0.05, z + 0.50), 0.05)
    return d + 0.030 * lumps(x, z, 8.5, 5) + 0.05 * bump(x + 0.13, 0.05) * bump(z - 0.02, 0.09) - 0.05 * bump(x - 0.23, 0.045) * bump(z - 0.02, 0.1)


def left(x, z):
    return ellipse(x, z, BIG[0], BIG[1], 0.255, 0.215, -14) + 0.012 * lumps(x, z, 10, 4)


def right(x, z):
    return ellipse(x, z, SMALL[0], SMALL[1] - 0.02, 0.165, 0.235, 14) + 0.012 * lumps(x, z, 11, 6)


BROWS = [[(-0.80, 0.70), (-0.62, 0.715), (-0.36, 0.615), (-0.06, 0.40)], [(0.72, 0.82), (0.52, 0.78), (0.28, 0.69), (0.09, 0.45)]]
TEARS = [[(-0.62, 0.06), (-0.70, 0.22), (-0.66, 0.36)], [(0.30, 0.09), (0.36, 0.17)], [(0.60, 0.02), (0.66, 0.16), (0.60, 0.27), (0.66, 0.40)], [(0.10, 0.98), (0.05, 0.84), (0.12, 0.74)]]


def height(x, z):
    """The face plate: iron that something hammered from behind until it had a brow, a nose and cheeks."""
    o, m, a, b = outline(x, z), mouth(x, z), left(x, z), right(x, z)
    h = -rim(x, z) + 0.17 * np.sqrt(np.clip(-o / 0.55, 0, 1))
    for path, k in zip(BROWS, (0.26, 0.17)):
        d, t = path_distance(x, z, path)
        h = h + k * np.clip(1 - d / 0.13, 0, 1) ** 0.8 * (0.55 + 0.45 * ramp(0, 0.5, t))
    nose = np.clip(1 - np.abs(x - 0.012 - 0.03 * np.sin(z * 9)) / (0.055 + 0.10 * ramp(0.44, 0.13, z)), 0, 1)
    h = h + 0.19 * nose * ramp(0.60, 0.17, z) * ramp(0.07, 0.13, z)
    h = h + 0.085 * bump(m - 0.015, 0.045) - 0.045 * bump(m - 0.11, 0.035)
    h = h + 0.07 * bump(np.hypot(x + 0.56, (z - 0.13) * 1.4), 0.13) + 0.07 * bump(np.hypot(x - 0.55, (z - 0.12) * 1.4), 0.12)
    turn = np.arctan2(x, z + 0.44)
    h = h + 0.030 * (np.abs(np.sin(turn * 9 + 0.6)) * 2 - 1) * bump(m - 0.10, 0.07)
    h = h + 0.030 * np.abs(np.sin(x * 26 + 0.4)) * bump(np.hypot(x, (z - 0.66) * 1.1), 0.13)
    h = h - 0.05 * bump(a - 0.03, 0.05) * ramp(0.55, 0.35, z) - 0.05 * bump(b - 0.03, 0.05) * ramp(0.55, 0.35, z)
    h = h + 0.022 * ((np.abs(z - 0.835 - 0.03 * x) < 0.055) & (o < -0.05))
    return h + 0.022 * lumps(x, z, 3.1, 8) + 0.008 * lumps(x, z, 9, 9)


def tub(x, y, z):
    o, yr = outline(x, z), rim(x, z)
    oo = wall_(x, y, z)
    band = (np.abs(y - 0.10) < 0.05) | (np.abs(y - 0.52) < 0.05)
    outer = smax(oo - 0.020 * band, y - 0.70, 0.12)
    inner = smax(oo + 0.055, y - 0.64, 0.10)
    shell = np.maximum(np.maximum(outer, -inner), yr - y)
    lip = np.sqrt(o * o + (y - yr) ** 2) - (0.060 + 0.016 * lumps(x, z, 5, 11))
    shell = smin(shell, lip, 0.03)
    h = height(x, z)
    plate = np.maximum(-y - h, y + h - 0.06) * 0.72
    plate = np.maximum(np.maximum(plate, o - 0.01), -mouth(x, z))
    whole = np.minimum(shell, plate)
    for path in TEARS:
        d, t = path_distance(x, z, path)
        whole = np.maximum(whole, np.minimum(0.026 * (1.2 - t) - d, 0.12 - (y + h)))
    nostrils = np.minimum(ellipse(x, z, -0.085, 0.165, 0.028, 0.062, 28), ellipse(x, z, 0.105, 0.160, 0.024, 0.050, -28))
    holes = np.minimum(np.minimum(left(x, z), right(x, z)), nostrils)
    return np.maximum(whole, -np.maximum(holes, y + h - 0.30))


def gate(x, y, z):
    """Below zero: belongs to the tipping gate, which is the jaw."""
    return np.maximum(z - (-0.47 + 0.10 * ramp(0.4, 0.85, np.abs(x)) + 0.03 * lumps(x, z, 8, 12)), y - 0.30 - 0.30 * (z + 0.45))


# ================================================================ colour
def tones():
    return {k: rz.rgb(v) for k, v in dict(rust='#a85a33', dark='#30272a', orange='#cf8242', paint='#a9c2ab', steel='#f2e9da', soot='#0c090a', wood='#8a6444', grey='#5c4a3c').items()}


def flat(tone, p):
    return np.broadcast_to(tone, p.shape)


def bright(p):
    """Speckle for loose iron."""
    return lumps(p[:, 0] * 1.7 + p[:, 1], p[:, 2] + p[:, 1] * 0.6, 8, 30)


# ================================================================ loose parts
def nail(mat, at, way, long, thick, out, T, bend=0.0):
    """A rail nail: square shaft, chisel point, a head that hooks over to one side."""
    at, way = Vector(at), Vector(way).normalized()
    out = Vector(out)
    out = (out - way * out.dot(way)).normalized()
    side = way.cross(out)
    bm = bmesh.new()

    def ring(t, w, d, push=0.0):
        c = at + way * long * t + out * (bend * long * t * t + push)
        return [bm.verts.new(c + side * (sx * w * thick) + out * (sy * d * thick)) for sx, sy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]

    def skin(rings):
        for a, b in zip(rings, rings[1:]):
            for i in range(4):
                bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    skin([ring(-0.02, 1.0, 1.0), ring(0.62, 0.92, 0.88), ring(1.0, 0.36, 0.08)])
    k = thick / long
    skin([ring(-0.70 * k, 1.35, 1.45, 0.34 * thick), ring(-0.02, 1.75, 1.95, 0.42 * thick)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj, foot, along = add('nail', bm, mat, False), np.array(at), np.array(way)
    k = random.uniform(0.0, 1.0)

    def shade(p, n):
        t = (p - foot) @ along / long
        c = rz.mix(flat(T['rust'] * (0.7 + 0.5 * k), p), T['steel'], ramp(0.08, 0.55, t))
        return rz.mix(c, T['dark'], 0.75 * ramp(0.14, 0.02, np.abs(t - 0.02)))
    return rz.tint(obj, shade)


def rail(mat, points, T, size=1.0):
    """A broken rail: foot, web and head, following a path."""
    shape = [(-0.050, -0.055), (0.050, -0.055), (0.050, -0.040), (0.012, -0.022), (0.012, 0.022), (0.032, 0.030), (0.030, 0.058), (-0.030, 0.058), (-0.032, 0.030), (-0.012, 0.022), (-0.012, -0.022), (-0.050, -0.040)]
    pts = [Vector(p) for p in points]
    bm, rings, up = bmesh.new(), [], None
    for i, p in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, -1, 0.2)) if up is None else up
        up = (up - along * up.dot(along)).normalized()
        side = along.cross(up)
        end = i in (0, len(pts) - 1)
        rings.append([bm.verts.new(p + side * (u * size) + up * (v * size) + along * (random.uniform(-0.06, 0.06) if end else 0)) for u, v in shape])
    n = len(shape)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = sharpen(add('rail', bm, mat), 32)
    shine = {i for r in range(len(pts)) for i in (r * n + 6, r * n + 7)}
    return rz.tint(obj, lambda p, normal: rz.mix(rz.mix(flat(T['rust'], p), T['dark'], 0.7 * ramp(-0.3, 0.6, bright(p))), T['orange'], 0.5 * ramp(0.3, 0.8, -bright(p))))


def plank(mat, at, way, long, wide, thick, T, face=(0, -1, 0), tone=1.0):
    """A sleeper, snapped at one end and splintered."""
    at, way = Vector(at), Vector(way).normalized()
    piece = rz.shard(mat, at, way, long, wide, thick, facing=face, blunt=0.62, split=True)
    foot, along = np.array(at), np.array(way)
    return rz.tint(piece, lambda p, n: rz.mix(flat(T['wood'] * tone, p), T['wood'] * np.array((1.45, 1.35, 1.15)), 0.8 * ramp(0.75, 1.0, (p - foot) @ along / long)) * (0.80 + 0.35 * bright(p))[:, None])


def lump(mat, at, size, tone):
    return rz.tint(rz.slab(mat, at, size, random.uniform(0.6, 0.9)), lambda p, n: flat(tone, p) * (0.8 + 0.4 * bright(p))[:, None])


def soft(obj):
    """Round shading for small dark things: a third of the points."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def wheel(mat, T, r=0.30, broken=False):
    """A flanged cart wheel, its axle along x, its outer side towards +x."""
    bm, sides = bmesh.new(), 20
    section = [(r * 0.80, -0.045), (r * 1.0, -0.062), (r * 1.10, -0.050), (r * 1.08, -0.030), (r * 0.955, -0.018), (r * 0.93, 0.050), (r * 0.80, 0.045)]
    rings = []
    for k in range(sides):
        a = k / sides * TAU
        chip = 0.90 if broken and k in (3, 4) else 1.0
        rings.append([bm.verts.new((x, cos(a) * q * chip, sin(a) * q * chip)) for q, x in section])
    for k in range(sides):
        a, b = rings[k], rings[(k + 1) % sides]
        for i in range(len(section)):
            j = (i + 1) % len(section)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [sharpen(add('rim', bm, mat), 30)]
    parts.append(sharpen(lathe('hub', mat, [(0, 0.10), (0.040, 0.10), (0.052, 0.075), (0.075, 0.055), (0.080, -0.05), (0, -0.06)], 9, rot=(0, 90, 0)), 35))
    for k in range(5):
        if broken and k == 1:
            continue
        a = k / 5 * TAU + 0.3
        path = [(0.0, cos(a + b) * q, sin(a + b) * q) for q, b in ((0.05, 0.0), (r * 0.5, 0.22), (r * 0.86, 0.10))]
        parts.append(limb('spoke', mat, path, lambda t, s: (0.024, 0.034), lambda t, s, p: (1, 1, 1), 4))
    parts.append(nail(mat, (0.04, 0, 0.03), (0.25, 0.3, 1), 0.10, 0.018, (1, 0, 0), T))
    for p in parts[:-1]:
        rz.tint(p, lambda q, n: rz.mix(rz.mix(flat(T['rust'], q), T['dark'], 0.75 * ramp(-0.2, 0.6, bright(q))), T['steel'], 0.75 * ramp(r * 0.90, r * 1.0, np.hypot(q[:, 1], q[:, 2]))))
    return parts


def chain(mat, points, T, link=0.118, thick=0.0160, first=0):
    """Iron links along a path, each turned a quarter from the last."""
    path = curve(points, 14)
    length = sum((b - a).length for a, b in zip(path, path[1:]))
    count_ = max(2, round(length / (link * 0.78)))
    at = even(points, count_ + 1)
    links = []
    for i, (a, b) in enumerate(zip(at, at[1:])):
        way = (b - a).normalized()
        ring = torus('link', mat, link * 0.36, thick, sides=6, tube_sides=3, scale=(1, 1.62, 1))
        turn = way.to_track_quat('Y', 'Z').to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2 * ((i + first) % 2) + 0.35, 4, 'Y')
        ring.data.transform(Matrix.Translation((a + b) / 2) @ turn)
        links.append(rz.tint(ring, lambda p, n, k=random.uniform(0.7, 1.15): rz.mix(flat(T['grey'] * 1.4 * k, p), T['rust'], 0.5 + 0.5 * bright(p))))
    return links, count_


def room_key(brass, T, long, bow, kind):
    """An old room key along +z, its bow at the origin."""
    if kind == 0:
        parts = [torus('k', brass, bow, bow * 0.25, rot=(90, 0, 0), sides=9, tube_sides=3)]
    elif kind == 1:
        parts = [torus('k', brass, bow, bow * 0.24, rot=(90, 0, 0), sides=9, tube_sides=3, scale=(1.3, 1, 0.8))]
    else:
        parts = [torus('k', brass, bow * 0.55, bow * 0.2, (cos(a) * bow * 0.62, 0, sin(a) * bow * 0.62), (90, 0, 0), 7, 3) for a in (0.3, 2.4, 4.5)]
    w = bow * 0.24
    parts.append(cone('k', brass, w * 1.1, w, long - bow, (0, 0, (long + bow) / 2), sides=5))
    for z, reach_ in ((0.93, 1.05), (0.80, 0.75)):
        parts.append(box('k', brass, (bow * reach_, w * 0.9, long * 0.085), (bow * reach_ / 2, 0, long * z), smooth=True))
    k = random.uniform(0.75, 1.1)
    gold, old = rz.rgb('#ffd068'), rz.rgb('#96622a')
    return [rz.tint(p, lambda q, n: rz.mix(flat(gold * k, q), old, 0.30 + 0.6 * bright(q * 2))) for p in parts]


# ================================================================ the whole thing
def build():
    begin(7)
    T = tones()
    iron, brass = white('iron', 0.62, 0.22), white('brass', 0.34, 0.45)
    soot = material('soot', '#0a0708', 1.0)
    ember = material('glow-ember', '#ff5a10', 0.6, emit='#ff5208')
    flame = material('glow-lamp', '#ffd890', 0.4, emit='#ffb648')

    # ---- tub, face and gate
    low, high = (-1.02, -0.86, -1.34), (1.02, 0.80, 1.10)

    def dark(x, y, z):
        """What is black: the inside of the tub, and the back of the face plate."""
        inner = wall_(x, y, z) < -0.014
        return inner & (y > np.where(mouth(x, z) < 0, rim(x, z) + 0.05, -height(x, z) + 0.035)) & (y < 0.675)
    skull, throat = rz.sculpt('skull', iron, soot, lambda x, y, z: np.maximum(tub(x, y, z), -gate(x, y, z)), dark, low, high, 3500, 360, 60)
    jaw, floor = rz.sculpt('gate', iron, iron, lambda x, y, z: np.maximum(tub(x, y, z), gate(x, y, z) + 0.016), dark, low, (1.02, 0.80, -0.2), 1150, 160, 60)

    def skin(p, n):
        x, y, z = p.T
        s, t = x + 0.7 * y, z - 0.4 * y
        o, m = outline(x, z), mouth(x, z)
        front = ramp(0.0, -0.12, y)
        eyes = np.minimum(left(x, z), right(x, z))
        brow = np.minimum(path_distance(x, z, BROWS[0])[0], path_distance(x, z, BROWS[1])[0])
        c = rz.mix(flat(T['rust'], p), T['dark'], 0.75 * ramp(0.0, 0.7, lumps(s, t, 3.4, 21)))
        c = rz.mix(c, T['orange'], 0.7 * ramp(0.25, 0.8, lumps(s, t, 5.0, 22)))
        flakes = lumps(s, t, 4.2, 23) + 0.5 * lumps(s, t, 11, 24) + 0.50 * front * ramp(0.09, 0.16, m) + 0.25 * bump(brow, 0.09) * front - 0.55 * ramp(0.05, -0.02, np.abs(o) - 0.05)
        c = rz.mix(c, T['paint'], 0.88 * ramp(0.12, 0.24, flakes))
        edge = np.maximum(bump(np.sqrt(o * o + (y - rim(x, z)) ** 2), 0.075) * 0.9, front * bump(m - 0.01, 0.028))
        c = rz.mix(c, T['steel'], 0.62 * edge * ramp(-0.5, 0.3, lumps(s, t, 7, 25)))
        c = rz.mix(c, T['steel'], 0.55 * front * ramp(0.05, 0.0, np.abs(x - 0.01)) * ramp(0.5, 0.3, z) * ramp(0.1, 0.15, z))
        c = rz.mix(c, T['soot'], front * 0.9 * np.exp(-np.maximum(eyes, 0) / 0.030) + 0.55 * front * bump(m - 0.085, 0.03))
        weep = bump(x + 0.52, 0.04) * ramp(0.24, 0.12, z) * ramp(-0.35, 0.1, z) + bump(x - 0.43, 0.035) * ramp(0.2, 0.1, z) * ramp(-0.3, 0.05, z) + bump(x + 0.33, 0.025) * ramp(0.24, 0.16, z) * ramp(0.02, 0.1, z)
        c = rz.mix(c, T['soot'], 0.75 * front * np.clip(weep, 0, 1))
        for path in TEARS:
            c = rz.mix(c, T['soot'], 0.6 * front * np.exp(-path_distance(x, z, path)[0] / 0.03))
        return c * (0.92 + 0.10 * lumps(s, t, 13, 26))[:, None]
    rz.tint(skull, skin)
    rz.tint(jaw, skin)
    rz.tint(floor, lambda p, n: flat(T['soot'] * 1.6, p))

    # ---- rivets: along the rim, the brow strap and the bands round the tub
    bolts, jaw_bolts = [], []

    def rivet(at, way, size=0.021):
        b = lathe('rivet', iron, [(size, -0.004), (size * 0.8, size * 0.55), (0, size * 0.8)], 6)
        aim(b, at, way)
        rz.tint(b, lambda p, n, k=random.uniform(0.75, 1.2): rz.mix(flat(T['orange'] * k, p), T['steel'], 0.35))
        (jaw_bolts if float(gate(np.array(at[0]), np.array(at[1]), np.array(at[2]))) < 0 else bolts).append(b)
    for k in range(11):
        x = lerp(-0.60, 0.50, k / 10)
        z = 0.835 + 0.03 * x
        rivet((x, -float(height(np.array(x), np.array(z))), z), (0, -1, 0.1), 0.024)
    for k in range(30):  # round the tub, on its two bands
        a = k / 30 * TAU
        y = 0.10 if k % 2 else 0.52
        way = Vector((sin(a), 0, cos(a)))
        t = 0.4
        while float(outline(np.array(way.x * t), np.array(way.z * t - 0.1))) + 0.20 * (y + 0.33) < 0.018:
            t += 0.01
        rivet((way.x * t, y, way.z * t - 0.1), way)

    # ---- teeth
    upper, lower = [], []
    for turn, long, thick, lean in ((-83, .15, .040, .1), (-69, .25, .046, .0), (-55, .20, .042, .2), (-42, .37, .052, .0), (-30, .24, .046, -.2), (-18, .43, .056, .1), (-6, .22, .044, .1), (5, .33, .052, -.1), (17, .20, .042, .3),
                                    (28, .45, .056, .0), (40, .25, .046, .1), (52, .33, .050, -.1), (66, .19, .042, .2), (80, .24, .044, .0)):
        a = math.radians(turn)
        dx, dz = sin(a), cos(a)
        t = 0.25
        while float(mouth(np.array(dx * t), np.array(-0.44 + dz * t))) < 0.028:
            t += 0.005
        x, z = dx * t, -0.44 + dz * t
        y = -float(height(np.array(x), np.array(z))) - 0.012
        upper.append(nail(iron, (x, y, z), (-dx * 0.45 + 0.25 * lean, random.uniform(-0.02, 0.16), -dz - 0.30), long, thick, (dx, -1.1, dz), T, -0.10))
    for turn, long, thick, lean in ((-97, .17, .042, .1), (-111, .30, .050, .0), (-124, .20, .044, .2), (-137, .36, .052, -.1), (-151, .22, .046, .2), (-165, .31, .052, .0), (-178, .19, .042, -.2), (169, .39, .054, .1), (156, .22, .044, .0),
                                    (143, .29, .050, .2), (129, .19, .042, -.2), (115, .33, .050, .0), (100, .18, .042, .1)):
        a = math.radians(turn)
        dx, dz = sin(a), cos(a)
        t = 0.3
        while float(outline(np.array(dx * t), np.array(-0.52 + dz * t))) < -0.012:
            t += 0.005
        x, z = dx * t, -0.52 + dz * t
        y = float(rim(np.array(x), np.array(z))) - 0.055
        lower.append(nail(iron, (x, y, z), (-dx * 0.55 + 0.25 * lean, random.uniform(-0.05, 0.14), -dz * 0.8 + 0.35), long, thick, (dx, -1.1, dz), T, -0.08))

    # ---- the eyes: a bull's-eye lamp too big for its socket, and a safety lamp that dangles from its hook
    big = [sharpen(lathe('dish', iron, [(0.06, -0.14), (0.15, -0.09), (0.196, -0.005), (0.208, 0.015), (0.196, 0.040), (0.170, 0.026), (0.150, -0.01)], 20), 40)]
    rz.tint(big[0], lambda p, n: rz.mix(flat(rz.rgb('#c08a3c'), p), T['dark'], 0.4 + 0.6 * bright(p)))
    glass = lathe('glass', flame, [(0.156, 0.004), (0.138, 0.050), (0.096, 0.082), (0.045, 0.095), (0, 0.097)], 20)
    for off in (-0.088, 0.004, 0.094):  # the bars of its guard, like a cell
        half = math.sqrt(0.196 ** 2 - off ** 2)
        wire = [(off + 0.10 * q * abs(off), half * q, 0.026 + 0.100 * (1 - q * q) * (1 - (off / 0.2) ** 2)) for q in (-1, -0.72, -0.3, 0.3, 0.72, 1)]
        big.append(rz.tint(tube('wire', iron, wire, 0.0100, 4), lambda p, n: flat(T['dark'] * 0.8, p)))
    slit = [(0.046 + 0.012 * q, 0.105 * q - 0.012, 0.088 + 0.020 * (1 - q * q)) for q in (-1, -0.6, -0.2, 0.2, 0.6, 1)]  # the burnt streak in the glass: it looks at you
    big.append(rz.tint(tube('slit', iron, slit, lambda t: 0.003 + 0.023 * math.sin(math.pi * t) ** 1.3, 6), lambda p, n: flat(T['soot'], p)))
    look = Vector((0.12, -1, -0.10))
    aim(big + [glass], (BIG[0], -0.385, BIG[1]), look)

    HOOK = Vector((SMALL[0] + 0.02, -0.50, 0.660))
    small = [sharpen(lathe('foot', brass, [(0, -0.385), (0.074, -0.385), (0.080, -0.345), (0.062, -0.318), (0.050, -0.316)], 12), 30), sharpen(lathe('cap', brass, [(0.050, -0.138), (0.074, -0.132), (0.070, -0.112), (0.040, -0.070), (0.012, -0.052), (0, -0.05)], 12), 30)]
    small += [cone('bar', brass, 0.0075, 0.0075, 0.20, (cos(a) * 0.062, sin(a) * 0.062, -0.228), sides=4) for a in (k / 6 * TAU + 0.52 for k in range(6))]
    small.append(torus('hook', brass, 0.034, 0.0085, (0, 0, -0.018), (90, 0, 20), 9, 4))
    for p in small:
        rz.tint(p, lambda q, n: rz.mix(flat(rz.rgb('#e0ab50'), q), rz.rgb('#5a3a1c'), 0.45 + 0.6 * bright(q * 2)))
    light = lathe('light', flame, [(0.044, -0.318), (0.054, -0.24), (0.048, -0.17), (0.034, -0.138)], 10)
    wick = rz.tint(ball('wick', brass, (0.004, -0.052, -0.236), (0.019, 0.016, 0.042), 1), lambda p, n: flat(T['soot'], p))
    lantern = small + [light, wick]
    move(lantern, Matrix.Translation(HOOK) @ Matrix.Rotation(math.radians(9), 4, 'Y'))

    # ---- throat: embers of ore at the back, room keys on the gate
    fire, ore = [], []
    bed = ball('bed', ember, (0.0, 0.52, -0.66), (0.47, 0.17, 0.34), 2, (-22, 0, 0))
    rough_up(bed, 0.07, 6)
    fire.append(bed)
    tree = BVHTree.FromPolygons([v.co.copy() for v in bed.data.vertices], [list(q.vertices) for q in bed.data.polygons])
    for k in range(46):  # black ore on top of it, so that the glow shows only between the pieces
        a, r = k * 2.39996, math.sqrt((k + 0.5) / 46)
        x, z = cos(a) * r * 0.50, -0.66 + sin(a) * r * 0.36
        hit = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0] or Vector((x, 0.52, z))
        ore.append(soft(lump(iron, hit + Vector((0, 0.022, 0)), random.uniform(0.066, 0.108) * (1.0 if r < 0.8 else 1.45), T['dark'] * 0.40)))
    heap = reduce(ball('heap', brass, (0, 0.02, -1.05), (0.54, 0.32, 0.26), 2), 180)
    rough_up(heap, 0.09, 11)

    rz.tint(heap, lambda p, n: flat(rz.rgb('#8a5a22'), p) * (0.6 + 0.6 * bright(p * 2.4))[:, None])
    keys = [heap]

    def top(x, y):
        return -1.05 + 0.26 * math.sqrt(max(0.0, 1 - (x / 0.54) ** 2 - ((y - 0.02) / 0.32) ** 2))
    for k in range(16):
        x, y = lerp(-0.42, 0.42, ((k * 7) % 16) / 15) + random.uniform(-0.03, 0.03), random.uniform(-0.27, 0.06)
        parts = room_key(brass, T, random.uniform(0.26, 0.36), random.uniform(0.052, 0.068), k % 3)
        if k % 4 == 1:  # the oval plate that hangs from it
            parts.append(rz.tint(cone('tag', brass, 0.055, 0.055, 0.010, (0.03, 0, -0.11), (90, 0, 0), 10), lambda p, n: flat(rz.rgb('#ffd878'), p)))
        n = Vector((x / 0.52 ** 2, (y - 0.02) / 0.32 ** 2 - 1.4, (top(x, y) + 1.05) / 0.26 ** 2 * 0.25 + 1.2)).normalized()
        way = Vector((random.uniform(-1, 1), random.uniform(-0.3, 0.7), random.uniform(-0.8, 0.9)))
        way = (way - n * way.dot(n) * 0.8).normalized()
        turn = way.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(random.uniform(-0.7, 0.7), 4, 'Z')
        keys += move(parts, Matrix.Translation(Vector((x, y - 0.02, top(x, y) + 0.030)) - way * 0.07) @ turn)

    # ---- wheels: two hang from torn stubs and stand out like ears, two still share their axle
    wheels = {}
    for s, side in ((-1, 'left'), (1, 'right')):
        parts = wheel(iron, T, 0.29 if s < 0 else 0.27, s > 0)
        if s < 0:
            move(parts, Matrix.Scale(-1, 4, (1, 0, 0)))
        wheels[side] = (Vector((s * 1.03, -0.02 if s < 0 else -0.06, 0.36 if s < 0 else 0.22)), parts, s)
    axle = [dye(cone('axle', iron, 0.032, 0.032, 1.96, rot=(0, 90, 0), sides=7), srgb('#6a4632'), 0.4)]
    for s in (-1, 1):
        parts = wheel(iron, T, 0.27)
        if s < 0:
            move(parts, Matrix.Scale(-1, 4, (1, 0, 0)))
        axle += move(parts, Matrix.Translation((s * 0.95, 0, 0)))
    AXLE = Vector((0, 0.46, -0.70))
    move(axle, Matrix.Translation(AXLE))
    stubs = []
    for s, side in ((-1, 'left'), (1, 'right')):
        at = wheels[side][0]
        stubs.append(dye(tube('stub', iron, curve([(s * 0.60, 0.30, at.z + 0.04), (s * 0.84, 0.20, at.z + 0.05), (at.x - s * 0.01, at.y + 0.02, at.z)], 4), 0.034, 6), srgb('#6a4632'), 0.4))
        for z in (-0.10, 0.12):  # the bearing block, half torn off
            stubs.append(dye(box('block', iron, (0.10, 0.16, 0.07), (s * 0.80, 0.26, at.z + 0.04 + z), (0, s * 14, 0)), srgb('#7c4a2e'), 0.5))

    # ---- legs: rails with a knee in them, sleepers still nailed across
    legs = {}
    PATHS = {'leg_1': (-1, [(0.45, 0.56, 0.42), (0.88, 0.60, 0.88), (1.04, 0.56, 0.99), (1.17, 0.46, 0.70), (1.23, 0.20, -0.05), (1.07, -0.20, -0.72)]),
             'leg_2': (1, [(0.45, 0.56, 0.25), (0.92, 0.62, 0.62), (1.07, 0.58, 0.74), (1.19, 0.48, 0.44), (1.23, 0.22, -0.30), (1.05, -0.18, -0.98)]),
             'leg_3': (-1, [(0.40, 0.66, -0.35), (0.78, 0.92, 0.00), (0.98, 0.94, -0.02), (1.13, 0.86, -0.46), (0.98, 0.56, -1.08)]),
             'leg_4': (1, [(0.40, 0.66, -0.45), (0.72, 0.94, -0.14), (0.92, 0.98, -0.18), (1.08, 0.88, -0.60), (0.88, 0.52, -1.14)])}
    for name, (s, pts) in PATHS.items():
        pts = [Vector((s * x, y, z)) for x, y, z in pts]
        parts = [rail(iron, [pts[0].lerp(pts[1], -0.1)] + pts[1:], T, 1.15)]
        for k, (i, t, long) in enumerate(((0, 0.75, 0.42), (len(pts) - 2, 0.12, 0.40))):
            i = min(i, len(pts) - 2)
            p, along = pts[i].lerp(pts[i + 1], t), (pts[i + 1] - pts[i]).normalized()
            across = along.cross(Vector((0, 1, 0))).normalized() * (1 if k % 2 else -1)
            if (p + across * long * 0.62).length > 1.62 or abs((p + across * long * 0.62).x) > 1.38:
                across = -across
            across = (across + along * random.uniform(-0.25, 0.25)).normalized()
            parts.append(plank(iron, p - across * long * 0.38 + Vector((0, -0.085, 0)), across, long, 0.135, 0.085, T, tone=random.uniform(0.8, 1.15)))
            parts.append(nail(iron, p + across * 0.05 + along * 0.03 + Vector((0, -0.12, 0)), (0, 1, 0), 0.12, 0.026, across, T))
        down = (pts[-1] - pts[-2]).normalized()
        for spread, long in ((-0.75, 0.20), (0.0, 0.27), (0.75, 0.22)):  # claws
            claw = nail(iron, pts[-1] - down * 0.05 + Vector((spread * 0.055, 0, 0)), down + Vector((spread * 0.55, -0.12, 0)), long, 0.050, (0, -1, 0), T, 0.35)
            parts.append(claw)
        legs[name] = pts[0], parts

    # ---- chains: two that stream behind, one caught round the brow
    chains = {}
    for s, side, a, b in ((-1, 'left', [(-0.66, 0.02, 0.76), (-0.80, 0.35, 0.86), (-0.92, 0.75, 0.74)], [(-0.92, 0.75, 0.74), (-1.00, 1.15, 0.58), (-1.02, 1.60, 0.62)]),
                          (1, 'right', [(0.72, 0.05, 0.62), (0.86, 0.36, 0.74), (0.96, 0.72, 0.62)], [(0.96, 0.72, 0.62), (1.03, 1.10, 0.46), (1.00, 1.52, 0.50)])):
        links, k = chain(iron, a, T)
        tip, _ = chain(iron, b, T, first=k)
        hook = nail(iron, Vector(b[-1]), Vector(b[-1]) - Vector(b[-2]), 0.16, 0.04, (0, 0, 1), T, 0.5)
        chains[side] = Vector(a[0]), links, Vector(b[0]), tip + [hook]
    over = [(-0.70, 0.60), (-0.50, 0.86), (-0.22, 0.80), (0.02, 0.62), (0.20, 0.80), (0.44, 0.93)]
    drape, _ = chain(iron, [(x, -float(height(np.array(x), np.array(z))) - 0.030, z) for x, z in over], T, 0.105, 0.0135)

    # ---- where the plate has split it stands up in rags
    rags = []
    for x, z, dx, dz, long, wide in ((-0.60, 0.84, -0.7, 1.0, 0.24, 0.17), (-0.34, 0.88, -0.1, 1.0, 0.17, 0.15), (-0.04, 0.90, 0.1, 1.0, 0.21, 0.19), (0.17, 0.84, -0.4, 1.0, 0.25, 0.13), (0.36, 0.82, 0.5, 1.0, 0.27, 0.15), (0.60, 0.78, 0.9, 0.8, 0.22, 0.17),
                                     (-0.71, -0.14, -1.0, 0.25, 0.20, 0.16), (0.68, -0.20, 1.0, 0.1, 0.18, 0.15), (0.70, 0.05, 1.0, 0.5, 0.15, 0.12)):
        y = float(rim(np.array(x), np.array(z)))
        rag = rz.shard(iron, (x, y + 0.01, z), (dx, 0.30, dz), long, wide, 0.026, bend=-long * 0.35)
        foot = np.array((x, y, z))
        rags.append(rz.tint(rag, lambda p, n, foot=foot, long=long: rz.mix(rz.mix(flat(T['paint'], p), T['rust'], 0.5 + 0.9 * bright(p)), T['steel'], 0.8 * ramp(0.6, 1.0, np.linalg.norm(p - foot, axis=1) / long))))

    # ---- the tail: what it tore out of the track
    tail = []
    for i in range(24):
        t = i / 23
        a = i * 2.39996 + random.uniform(-0.25, 0.25)
        r = lerp(0.92, 0.34, t ** 1.2) * random.uniform(0.88, 1.05)
        at = Vector((sin(a) * r, 0.86 + 0.92 * t, cos(a) * r * 0.95))
        back = Vector((sin(a) * 0.4, 0.9, cos(a) * 0.4))
        if i % 4 == 0:
            tail.append(plank(iron, at, back, random.uniform(0.30, 0.48), 0.12, 0.07, T, (cos(a), 0, -sin(a)), random.uniform(0.7, 1.1)))
        elif i % 4 == 2:
            tail.append(nail(iron, at, back + Vector((random.uniform(-1, 1), 0, random.uniform(-1, 1))), 0.17, 0.036, (cos(a), 0, -sin(a)), T))
        else:
            tail.append(soft(lump(iron, at, lerp(0.10, 0.055, t) * random.uniform(0.8, 1.2), T['dark'] * 1.5 if i % 3 else T['rust'])))

    # ---- shadows, then the joints
    front = [skull, throat, *bolts, *upper, *big, glass, *ore, *fire, *stubs, *drape, *rags]
    mouthful = [jaw, floor, *jaw_bolts, *lower]
    rz.bake_keeping(front + mouthful + keys, upper + lower + keys, rays=22, reach=0.32, floor=0.26, power=1.0)
    bake_ao(lantern, 14, 0.08, 0.45, 1.0)
    for parts in [axle, tail, *(w[1] for w in wheels.values()), *(l[1] for l in legs.values()), *(c[1] for c in chains.values()), *(c[3] for c in chains.values())]:
        bake_ao(parts, 12, 0.14, 0.38, 1.0)
    for what, group in (('face', front), ('jaw', mouthful), ('keys', keys), ('lantern', lantern), ('axle', axle), ('tail', tail), ('legs', sum((l[1] for l in legs.values()), [])), ('chains', sum((c[1] + c[3] for c in chains.values()), [])), ('nails', upper + lower), ('drape', drape), ('rivets', bolts + jaw_bolts)):
        print('COUNT', what, count(group))
    node('head', (0, 0, 0), front)
    node('jaw', JAW, mouthful, 'head')
    node('keys', (0, 0.02, -1.0), keys, 'jaw')
    node('lantern', HOOK, lantern, 'head')
    for side, (at, parts, s) in wheels.items():
        node(f'wheel_{side}', at, move(parts, Matrix.Translation(at)), 'head')
    node('axle', AXLE, axle, 'head')
    for side, (at, links, joint, tip) in chains.items():
        node(f'chain_{side}', at, links, 'head')
        node(f'chain_{side}_tip', joint, tip, f'chain_{side}')
    for name, (at, parts) in legs.items():
        node(name, at, parts)
    node('shards', (0, 0, 0), tail)
    return clips


# ================================================================ movement
PHASE = {'leg_1': 0.0, 'leg_2': 0.5, 'leg_3': 0.62, 'leg_4': 0.14}
SIDE = {'leg_1': -1, 'leg_2': 1, 'leg_3': -1, 'leg_4': 1}


def knock(x):
    """Wheels over a joint in the rails: ta-tack, then quiet. x counts joints."""
    x %= 1.0
    hit = lambda d, k: math.exp(-13 * d) * cos(d * 26) * k if d >= 0 else 0.0
    return hit(x, 1.0) + hit(x - 0.27, 0.75)


def gallop(u, strides=4, size=1.0):
    pose = {}
    for k, shift in PHASE.items():
        a = TAU * (u * strides + shift)
        s, far = SIDE[k], k in ('leg_1', 'leg_2')
        pose[k] = {'r': (-4 + (24 if far else 30) * size * sin(a), s * (1 + 3 * size * cos(a)), s * (2 + 3 * size * sin(a + 0.6)))}
    return pose


def streaming(a, size=1.0, spread=0.0):
    pose = {}
    for side, s, lag in (('left', -1, 0.0), ('right', 1, 1.9)):
        pose[f'chain_{side}'] = {'r': (5 * size * sin(4 * a + lag) + 2 * sin(7 * a), 0, s * (-1 + spread) + 4 * size * sin(5 * a + lag))}
        pose[f'chain_{side}_tip'] = {'r': (15 * size * sin(4 * a + lag - 1.3), 0, s * (-2 + spread) + 9 * size * sin(5 * a + lag - 1.2))}
    return pose


def spin(turns):
    x = 360 * turns
    return {'wheel_left': {'r': (x, 0, 0)}, 'wheel_right': {'r': (x, 0, 0)}, 'axle': {'r': (x, 0, 0)}}


def clips(stage):
    bpy.data.objects['wheel_left'].delta_rotation_euler = [math.radians(v) for v in (0, 12, 46)]
    bpy.data.objects['wheel_right'].delta_rotation_euler = [math.radians(v) for v in (0, -20, -38)]

    def fly(u, t, angles):
        a, k = TAU * u, knock(u * 4)
        chatter = abs(sin(4 * a + 0.3)) ** 0.8
        return {
            'root': {'l': (0.034 * sin(a) + 0.010 * sin(9 * a), 0.02 * sin(4 * a), 0.040 * k + 0.030 * sin(2 * a)), 'r': (3.0 * k + 2.5 * sin(2 * a + 1), 2.6 * sin(3 * a) + 1.2 * k, 3.5 * sin(a + 0.8))},
            'head': {'r': (1.5 * sin(8 * a), 1.2 * sin(11 * a), 0)},
            'jaw': {'r': (5 + 19 * chatter + 4 * k, 1.6 * sin(9 * a), 0)},
            'keys': {'l': (0.012 * sin(13 * a), 0, 0.035 * abs(sin(8 * a + 0.7))), 'r': (5 * sin(8 * a), 6 * sin(9 * a + 1), 4 * sin(7 * a))},
            'lantern': {'r': (-7 + 12 * sin(4 * a - 0.8) + 5 * k, 13 * sin(3 * a - 0.9) + 5 * sin(6 * a), 14 * sin(2 * a))},
            'shards': {'r': (0, 360 * u, 0)}, **spin(5 * u), **gallop(u), **streaming(a),
        }
    play(stage, 'fly', 60, fly)

    # It clangs its gate shut, rears, and throws everything it has at you.
    howl = between([
        (0.00, {'tilt': (3,), 'roll': (0,), 'turn': (0,), 'push': (0,), 'up': (0,), 'jaw': (12,), 'legs': (0,), 'keys': (0,)}),
        (0.09, {'tilt': (20,), 'roll': (-7,), 'turn': (4,), 'push': (-0.10,), 'up': (-0.04,), 'jaw': (-19,), 'legs': (-16,), 'keys': (0,)}),
        (0.13, {'tilt': (21,), 'roll': (-8,), 'turn': (4,), 'push': (-0.11,), 'up': (-0.04,), 'jaw': (-20,), 'legs': (-18,), 'keys': (0,)}),
        (0.23, {'tilt': (-13,), 'roll': (6,), 'turn': (-3,), 'push': (0.32,), 'up': (0.05,), 'jaw': (40,), 'legs': (26,), 'keys': (0.12,)}),
        (0.34, {'tilt': (-7,), 'roll': (-6,), 'turn': (5,), 'push': (0.30,), 'up': (0.03,), 'jaw': (33,), 'legs': (18,), 'keys': (0.02,)}),
        (0.60, {'tilt': (-10,), 'roll': (5,), 'turn': (-4,), 'push': (0.37,), 'up': (0.04,), 'jaw': (39,), 'legs': (24,), 'keys': (0.05,)}),
        (0.90, {'tilt': (-9,), 'roll': (3,), 'turn': (0,), 'push': (0.40,), 'up': (0.03,), 'jaw': (31,), 'legs': (18,), 'keys': (0.0,)})])

    def scream(u, t, angles):
        q = {k: v[0] for k, v in howl(t).items()}
        a, rage = TAU * t / 0.9, ease(t, 0.16, 0.26) * (1 - 0.45 * ease(t, 0.6, 0.9))
        shake = rage * sin(t * 62)
        pose = {
            'root': {'l': (0.012 * shake, -q['push'], q['up']), 'r': (q['tilt'] + 1.5 * shake, q['roll'] + 2.6 * rage * sin(t * 47), q['turn'] + 2.2 * rage * sin(t * 55))},
            'head': {'r': (0, 0, 0)}, 'jaw': {'r': (q['jaw'] + 3.5 * rage * sin(t * 74), 3 * rage * sin(t * 40), 0)},
            'keys': {'l': (0.02 * shake, -0.3 * q['keys'], q['keys'] + 0.025 * rage * abs(sin(t * 58))), 'r': (10 * rage * sin(t * 51), 8 * rage * sin(t * 43), 0)},
            'lantern': {'r': (-30 * rage + 18 * sin(t * 24), 26 * rage * sin(t * 21), 20 * sin(t * 17))},
            'shards': {'r': (0, 300 * t, 0), 's': (1 + 0.20 * rage, 1, 1 + 0.20 * rage)}, **spin(2.6 * t), **streaming(a, 0.9, -4 * rage)}
        for k, s in SIDE.items():
            b = t * 34 + PHASE[k] * TAU
            pose[k] = {'r': (-q['legs'] + 6 * rage * sin(b), -s * 0.15 * q['legs'] + s * 3 * rage * cos(b), 0)}
        return pose
    play(stage, 'scream', 27, scream)

    # The crucifix: it jumps the rails, bursts apart and is crushed like a tin.
    ruin = between([
        (0.00, {'size': (1,), 'tilt': (0,), 'roll': (0,), 'turn': (0,), 'back': (0,), 'jaw': (12,), 'burst': (0,), 'squash': (1,)}),
        (0.08, {'size': (1.08,), 'tilt': (-26,), 'roll': (-9,), 'turn': (12,), 'back': (0.12,), 'jaw': (42,), 'burst': (0.04,), 'squash': (0.94,)}),
        (0.18, {'size': (1.04,), 'tilt': (-14,), 'roll': (13,), 'turn': (-15,), 'back': (0.22,), 'jaw': (30,), 'burst': (0.06,), 'squash': (1.04,)}),
        (0.30, {'size': (1.08,), 'tilt': (-24,), 'roll': (-15,), 'turn': (13,), 'back': (0.28,), 'jaw': (44,), 'burst': (0.12,), 'squash': (0.90,)}),
        (0.42, {'size': (1.02,), 'tilt': (-12,), 'roll': (10,), 'turn': (-8,), 'back': (0.34,), 'jaw': (36,), 'burst': (0.22,), 'squash': (1.03,)}),
        (0.54, {'size': (1.08,), 'tilt': (-20,), 'roll': (-6,), 'turn': (4,), 'back': (0.38,), 'jaw': (46,), 'burst': (0.34,), 'squash': (0.84,)}),
        (0.68, {'size': (0.80,), 'tilt': (30,), 'roll': (24,), 'turn': (0,), 'back': (0.46,), 'jaw': (10,), 'burst': (0.30,), 'squash': (0.62,)}),
        (0.84, {'size': (0.40,), 'tilt': (140,), 'roll': (70,), 'turn': (0,), 'back': (0.55,), 'jaw': (0,), 'burst': (0.12,), 'squash': (0.55,)}),
        (1.00, {'size': (0.01,), 'tilt': (300,), 'roll': (120,), 'turn': (0,), 'back': (0.60,), 'jaw': (0,), 'burst': (0,), 'squash': (0.6,)})])

    def banish(u, t, angles):
        q = {k: v[0] for k, v in ruin(t).items()}
        jolt, b = 1 - ease(t, 0.5, 0.7), q['burst']
        pose = {
            'root': {'l': (0.02 * jolt * sin(t * 60), q['back'], 0.03 * jolt * sin(t * 47) + 0.55 * b + 0.07 * ease(t, 0, 0.08)), 'r': (q['tilt'], q['roll'], q['turn']), 's': (q['size'],) * 3},
            'head': {'s': (q['squash'], 1 + 0.4 * (1 - q['squash']), 1 + 0.35 * (1 - q['squash']) if q['squash'] > 0.8 else 1.07 - (0.8 - q['squash']))},
            'jaw': {'r': (q['jaw'] + 4 * jolt * sin(t * 70), 0, 0)}, 'keys': {'l': (0, -0.5 * b, 0.8 * b), 'r': (60 * b, 0, 0)},
            'lantern': {'r': (30 * sin(t * 22), 40 * sin(t * 19), 0)}, 'shards': {'r': (0, 420 * t * t, 0), 's': (1 + b, 1 + b, 1 + b)}, **streaming(TAU * t, 1.0, 2 * b)}
        for k, v in spin(3.2 * t * (1 - 0.4 * t)).items():
            way = {'wheel_left': (-1, -0.4, 0.4), 'wheel_right': (1, -0.5, 0.3), 'axle': (0, 0.5, -0.5)}[k]
            pose[k] = {**v, 'l': tuple(c * b * 0.8 for c in way)}
        for k, s in SIDE.items():
            a = t * 30 + PHASE[k] * TAU
            pose[k] = {'r': (22 * jolt * sin(a) - 70 * b, s * (6 * jolt * cos(a) - 24 * b), 0), 'l': (s * 0.22 * b, 0.4 * b, 0.70 * b), 's': (max(0.3, q['size']) ** 0.3,) * 3}
        return pose
    play(stage, 'banish', 30, banish)


# ================================================================ pictures
class Set(frights.Studio):
    """The studio of frights.py, with file names of its own."""
    label = NAME

    def __init__(self, sky, strength=1.0):
        super().__init__(sky, strength)
        # On the processor: several Blenders drawing on one graphics card at a time made its driver give up on all of them.
        self.scene.render.engine = 'CYCLES'
        self.scene.cycles.device = 'CPU'
        self.scene.cycles.use_denoising = True
        self.scene.cycles.max_bounces = 3

    def shot(self, eye, target, lens, wide, high, samples=12):
        scene = self.scene
        self.camera.location, self.camera.data.lens = eye, lens
        self.camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.cycles.samples = samples
        path = os.path.join(tempfile.gettempdir(), f'_{self.label}.png')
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
        out.filepath_raw = os.path.join(FOLDER, f'{self.label}-{label}.png')
        out.file_format = 'PNG'
        out.save()
        print('PICTURE', out.filepath_raw)
        bpy.data.images.remove(out)


def lights_off(objs, off=True):
    for o in objs:
        o.hide_render = off


def pictures(wanted):
    show_colours()
    st = Set((0.010, 0.008, 0.009))
    mark = {m.name: m.frame for m in st.scene.timeline_markers}
    st.scene.frame_set(mark['fly'] + 4)
    wall, ground = st.paint('wall', '#5a3526', 0.9), st.paint('ground', '#4a4038', 0.8)
    hall = [box('floor', ground, (9, 40, 0.1), (0, 10, -1.95)), box('wall', wall, (0.2, 40, 5), (-4, 10, 0.6)), box('wall', wall, (0.2, 40, 5), (4, 10, 0.6))]
    key = st.lamp((1.4, -3.4, 1.3), '#ffb870', 260, 0.10)
    over = st.lamp((-2.6, 0.2, 2.6), '#ffc98a', 240, 0.2)
    cold = st.lamp((2.4, 3.2, 1.6), '#6f8cff', 260, 0.3)
    glow = st.lamp((0, -2.1, 0.2), '#ff6a24', 60, 0.05)  # the game's own light before its face
    if 'views' in wanted:
        lights_off([glow])
        a = st.shot((0.15, -4.6, -0.25), (0, 0, -0.25), 46, 760, 760, 8)
        b = st.shot((3.0, -3.3, 0.1), (0, 0.25, -0.25), 46, 760, 760, 8)
        c = st.shot((-3.75, -0.75, 0.3), (0, 0.40, -0.20), 36, 760, 760, 8)
        lights_off([key, over, cold])
        lights_off([glow], False)
        d = st.shot((0.15, -4.6, -0.25), (0, 0, -0.25), 46, 760, 760, 8)
        st.save([[a, b], [c, d]], 'views')
        lights_off([key, over, cold], False)
        e = st.shot((-0.35, -1.9, -0.05), (-0.02, 0, -0.10), 34, 1000, 1000, 8)
        st.save([[e]], 'face')
        far = st.shot((0.6, -15, -0.25), (0, 0, -0.2), 40, 760, 420, 8)
        lights_off([key, over, cold])
        st.save([[far, st.shot((0.6, -15, -0.25), (0, 0, -0.2), 40, 760, 420, 8)]], 'far')
        lights_off([key, over, cold], False)
    lights_off([glow])
    if 'moves' in wanted:
        view = ((1.5, -4.6, -0.1), (0, 0, -0.25), 40)
        st.strip('fly', 60, 'fly', view, (400, 400), True)
        st.strip('scream', 27, 'scream', view)
        st.strip('banish', 30, 'banish', view)


def reaches(low=-1.70, wide=1.50):
    """Which part goes furthest to the side and down, clip by clip."""
    scene = bpy.context.scene
    marks = sorted((m.frame, m.name) for m in scene.timeline_markers)
    for (frame, clip), after in zip(marks, [f - 10 for f, _ in marks[1:]] + [scene.frame_end]):
        most = {}
        for f in range(frame, after + 1):
            scene.frame_set(f)
            for o in bpy.data.objects:
                if o.type == 'MESH':
                    co = np.empty(len(o.data.vertices) * 3, np.float32)
                    o.data.vertices.foreach_get('co', co)
                    m = np.array(o.matrix_world)
                    p = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
                    a = most.setdefault(o.name.replace('_mesh', ''), [0, 9, -9])
                    a[0], a[1], a[2] = max(a[0], float(np.abs(p[:, 0]).max())), min(a[1], float(p[:, 2].min())), max(a[2], float(p[:, 2].max()))
        print(f'  covers most {clip}:', {k: [round(x, 2) for x in v] for k, v in most.items() if v[0] > wide or v[1] < low or v[2] > 1.2})
    scene.frame_set(1)


def weight(name):
    doc, blob, size = read_glb(os.path.join(MODELS, f'{name}.glb'))
    moving = {s[k] for a in doc['animations'] for s in a['samplers'] for k in ('input', 'output')}
    bytes_ = lambda i: doc['bufferViews'][doc['accessors'][i]['bufferView']]['byteLength']
    prims = [p for m in doc['meshes'] for p in m['primitives']]
    print(f'  parts weigh: movement {sum(map(bytes_, moving)) // 1024} KB, shape {sum(bytes_(i) for p in prims for i in [*p["attributes"].values(), p["indices"]]) // 1024} KB, text {size // 1024} KB, points {sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims)}, colours', {(doc['accessors'][p['attributes']['COLOR_0']]['componentType'], doc['accessors'][p['attributes']['COLOR_0']]['type']) for p in prims if 'COLOR_0' in p['attributes']})


def store(name):
    """The finished scene, to open in Blender and look around."""
    scenes = os.path.join(HERE, 'scenes')
    os.makedirs(scenes, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(scenes, f'{name}.blend'), compress=True)


if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    export(NAME, build())
    check(NAME, ('fly',))
    bounds(NAME)
    reaches()
    weight(NAME)
    if set(asked) & {'views', 'moves'}:
        pictures(asked)
    store(NAME)
