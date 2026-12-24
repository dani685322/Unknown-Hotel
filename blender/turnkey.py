"""THE TURNKEY (file: turnkey.glb). The runner of the hotel's chase, an original resident of this hotel.

The night jailer of a hotel that never had a jail: about 3 m tall, broad and hunched, built of old iron and brass keys and
chains. His chest is one great old padlock with a big keyhole that glows faintly, and its shackle stands up behind his head.
His head is a small iron cage hung with key rings, two amber eyes in the black of it, and the lower half of the cage drops
open as a jaw full of brass teeth. Great room keys stand out of his back and shoulders where they struck him, more lie
along his forearms and shins, and his claws are long skeleton keys.

    blender --background --factory-startup --threads 3 --python blender/turnkey.py

Writes only src/assets/creatures/turnkey.glb. Metres, Z up, he looks towards -Y. His own left is +x.

Clips:  gather  3.2 s   a heap on the floor leaps and builds him from the feet up; the great keys fly out of the walls and
                        stab into his back, the shackle slams, his eyes catch and he bellows; ends standing, ready
        run     2/3 s   a loop, 5.28 m of ground (7.92 m/s): a heavy, lunging sprint, claws reaching, jaw clanging
        rattle  1.2 s   a loop: he thrashes and strains as if held from behind, gnashing
        grab    0.85 s  for a camera 2 m in front of him at a height of 2.4 m: the jaw gapes, the key claws close round it
        banish  1.4 s   he stops dead, the lock springs open, the great keys fly off and he falls into a heap round his padlock

The swarm_* nodes are loose bunches of keys that only show in gather and banish; at rest they are shrunk to nothing.
The file is packed with one-byte normals and colours (KHR_mesh_quantization, which three.js r128 reads, as the rooms do).
"""
import json
import math
import os
import random
import struct
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guest_kit import *

V = Vector
I3 = Matrix.Identity(3)
V0 = Vector((0.0, 0.0, 0.0))
UP = Vector((0.0, 0.0, 1.0))

begin(45)
moves.FPS = 30
rng = random.Random(45)

# ================================================================ materials and colours
METAL = white('metal', 0.40, 0.45)      # keys, chains, iron: all colour is in the vertices
BRASSY = white('brass', 0.42, 0.55)     # the face of the padlock
EYE = material('glow-amber', '#1e0c00', 0.6, emit='#ff8a08')
LOCK = material('glow-lock', '#0c0501', 0.6, emit='#b0580e')
MATS = [METAL, BRASSY, EYE, LOCK]
M_METAL, M_BRASS, M_EYE, M_LOCK = range(4)

TONES = {name: (srgb(light), srgb(dark)) for name, (light, dark) in {
    'iron': ('#69605a', '#231f1c'), 'black': ('#4a433f', '#151211'), 'brass': ('#cf9c44', '#5a3a14'),
    'old': ('#8d6d30', '#32230c'), 'gold': ('#f6c964', '#96661c'), 'claw': ('#b39461', '#3a2914'), 'tooth': ('#f2dfae', '#8c6c38'),
    'steel': ('#a7a19a', '#55504b')}.items()}
RUST, VERDIGRIS = srgb('#6c3218'), srgb('#47634e')
DEEP, BLACK = srgb('#0d0a08'), srgb('#000000')


def metal(tone, p, seed=0.0, worn=0.0):
    light, dark = TONES[tone]
    t = 0.50 - 1.15 * noise.noise(p * 8.0 + V((seed, seed * 0.37, 0))) - worn
    c = mix(light, dark, t)
    if tone in ('iron', 'black'):
        r = noise.noise(p * 3.3 + V((seed * 1.7, 4.1, 0)))
        if r > 0.22:
            c = mix(c, RUST, (r - 0.22) * 2.0)
    elif tone not in ('tooth', 'claw'):
        g = noise.noise(p * 4.2 + V((3.3, seed, 1.0)))
        if g > 0.34:
            c = mix(c, VERDIGRIS, (g - 0.34) * 1.7)
    return c


def pick(weights):
    total = sum(w for _, w in weights)
    x = rng.random() * total
    for name, w in weights:
        x -= w
        if x <= 0:
            return name
    return weights[-1][0]


BODY = (('iron', 0.50), ('old', 0.28), ('brass', 0.17), ('gold', 0.05))
BACK = (('iron', 0.62), ('old', 0.28), ('brass', 0.10))
STYLES = (('ring', 0.38), ('square', 0.32), ('oval', 0.14), ('heart', 0.12), ('clover', 0.04))


# ================================================================ a mesh that is gathered piece by piece
class Shape:
    def __init__(self):
        self.v, self.n, self.c, self.f, self.m = [], [], [], [], []
        self.keys = 0

    def vert(self, co, normal, color):
        self.v.append(Vector(co))
        self.n.append(Vector(normal).normalized())
        self.c.append(color)
        return len(self.v) - 1

    def face(self, idx, hint=None, mat=M_METAL):
        """Winds the face so that it looks towards `hint` (or towards its own vertex normals)."""
        if hint is None:
            hint = Vector((0, 0, 0))
            for i in idx:
                hint += self.n[i]
        p = [self.v[i] for i in idx]
        nx = ny = nz = 0.0
        for a, b in zip(p, p[1:] + p[:1]):
            nx += (a.y - b.y) * (a.z + b.z)
            ny += (a.z - b.z) * (a.x + b.x)
            nz += (a.x - b.x) * (a.y + b.y)
        if nx * hint.x + ny * hint.y + nz * hint.z < 0:
            idx = list(reversed(idx))
        self.f.append(list(idx))
        self.m.append(mat)

    def add(self, other, matrix=None):
        base = len(self.v)
        turn = matrix.to_3x3() if matrix is not None else None
        for co, n, c in zip(other.v, other.n, other.c):
            self.v.append(matrix @ co if matrix is not None else co.copy())
            self.n.append((turn @ n).normalized() if matrix is not None else n.copy())
            self.c.append(c)
        for f, m in zip(other.f, other.m):
            self.f.append([i + base for i in f])
            self.m.append(m)
        self.keys += other.keys
        return self

    def triangles(self):
        return sum(len(f) - 2 for f in self.f)

    def object(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.v], [], self.f)
        used = sorted(set(self.m))
        for i in used:
            mesh.materials.append(MATS[i])
        mesh.polygons.foreach_set('material_index', [used.index(i) for i in self.m])
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
        layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        layer.data.foreach_set('color', np.array([(c[0], c[1], c[2], 1.0) for c in self.c], np.float32).ravel())
        mesh.color_attributes.active_color = layer
        mesh.normals_split_custom_set_from_vertices([tuple(n) for n in self.n])
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def frame(x, face):
    """Axes X (along), Y (across) and Z (the flat side, towards `face`)."""
    x = x.normalized()
    z = face - x * face.dot(x)
    z = z.normalized() if z.length > 1e-5 else x.orthogonal().normalized()
    return x, z.cross(x), z


# ================================================================ shapes of keys and chains
def loop(sh, at, x, y, z, pts, thick, color, mat=M_METAL):
    """A closed ring of triangular section through `pts` = [(along x, along y)]."""
    rows = []
    for px, py in pts:
        out = x * px + y * py
        out = out.normalized()
        c = at + x * px + y * py
        a, b, d = c + out * thick, c - out * thick * 0.55 + z * thick * 0.92, c - out * thick * 0.55 - z * thick * 0.92
        rows.append((sh.vert(a, out, color(a, 0.22)), sh.vert(b, z - out * 0.45, color(b, 0.0)), sh.vert(d, -z - out * 0.45, color(d, 0.0))))
    for r0, r1 in zip(rows, rows[1:] + rows[:1]):
        for j in range(3):
            k = (j + 1) % 3
            sh.face([r0[j], r1[j], r1[k], r0[k]], mat=mat)


def rod(sh, path, radius, sides, color, mat=M_METAL, caps=(False, True), tip=0.0):
    """A round bar along `path`; radius a number or one for every point. `tip`: draws the end out to a point this far."""
    pts = [Vector(p) for p in path]
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(pts)
    side, rows = None, []
    for i, p in enumerate(pts):
        way = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if side is None:
            side = way.orthogonal().normalized()
        side = (side - way * side.dot(way)).normalized()
        up = way.cross(side)
        row = []
        for k in range(sides):
            a = (k + 0.25) / sides * TAU
            d = side * cos(a) + up * sin(a)
            q = p + d * radii[i]
            row.append(sh.vert(q, d, color(q, 0.0)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            sh.face([r0[k], r0[j], r1[j], r1[k]], mat=mat)
    for end, on in ((0, caps[0]), (-1, caps[1])):
        if not on:
            continue
        way = (pts[-1] - pts[-2]).normalized() if end == -1 else (pts[0] - pts[1]).normalized()
        if tip and end == -1:
            q = pts[-1] + way * tip
            top = sh.vert(q, way, color(q, 0.3))
            for k in range(sides):
                sh.face([rows[end][k], rows[end][(k + 1) % sides], top], mat=mat)
        else:
            sh.face(list(rows[end]), way, mat=mat)


BOWS = {
    'ring': [(1.04 * cos(i * TAU / 5), 1.04 * sin(i * TAU / 5)) for i in range(5)],
    'oval': [(0.74 * cos(i * TAU / 5), 1.18 * sin(i * TAU / 5)) for i in range(5)],
    'square': [(1.10, 0.0), (0.0, 1.0), (-1.10, 0.0), (0.0, -1.0)],
    'heart': [(1.0, 0.0), (-0.05, 1.0), (-0.92, 0.55), (-0.92, -0.55), (-0.05, -1.0)],
    'clover': [((1 + 0.30 * cos(3 * a)) * cos(a), (1 + 0.30 * cos(3 * a)) * sin(a)) for a in (math.pi + i * TAU / 9 for i in range(9))],
}
FRONT_OF_BOW = {'ring': 1.0, 'oval': 0.74, 'square': 1.10, 'heart': 1.0, 'clover': 0.72}
BITS = {  # (along, out) in shares of length and height; the last edge lies on the stem
    'D': ([(-1.0, 0.0), (-0.92, 1.0), (-0.04, 0.86), (-0.04, 0.0)], [(0, 1, 2), (0, 2, 3)]),
    'A': ([(-1.0, 0.0), (-1.0, 1.0), (-0.55, 1.0), (-0.55, 0.52), (0.0, 0.52), (0.0, 0.0)], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]),
    'B': ([(-1.0, 0.0), (-1.0, 0.62), (-0.60, 1.0), (-0.05, 1.0), (-0.05, 0.0)], [(0, 1, 2), (0, 2, 3), (0, 3, 4)]),
    'C': ([(-1.0, 0.0), (-1.0, 1.0), (-0.66, 1.0), (-0.66, 0.45), (-0.33, 0.45), (-0.33, 0.9), (0.0, 0.9), (0.0, 0.0)],
          [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 7), (4, 5, 6), (4, 6, 7)]),
}


def ears(pts):
    """Triangles of a simple cut-out, whichever way round it is drawn."""
    pts = [V((px, py, 0)) for px, py in pts]
    n = len(pts)
    idx = list(range(n))
    if sum(pts[i].x * pts[(i + 1) % n].y - pts[(i + 1) % n].x * pts[i].y for i in range(n)) < 0:
        idx.reverse()

    def turn(a, b, c):
        return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
    tris = []
    while len(idx) > 3:
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if turn(pts[a], pts[b], pts[c]) <= 1e-9:
                continue
            if any(min(turn(pts[a], pts[b], pts[p]), turn(pts[b], pts[c], pts[p]), turn(pts[c], pts[a], pts[p])) >= -1e-9 for p in idx if p not in (a, b, c)):
                continue
            tris.append((a, b, c))
            idx.pop(k)
            break
        else:
            break
    tris.append(tuple(idx))
    return tris


GREAT_BIT = [(-1.0, 0.0), (-1.0, 1.0), (-0.72, 1.0), (-0.72, 0.44), (-0.52, 0.44), (-0.52, 0.84), (-0.30, 0.84), (-0.30, 0.44),
             (-0.20, 0.44), (-0.20, 1.0), (0.0, 1.0), (0.0, 0.0)]
BITS['G'] = (GREAT_BIT, ears(GREAT_BIT))


def plate(sh, at, x, y, z, pts, tris, thick, color, open_edge=True, mat=M_METAL):
    """A flat cut-out in the plane x, y, `thick` to each side. `open_edge`: the edge from the last point to the first is hidden."""
    pts = [V((px, py)) for px, py in pts]
    front = [sh.vert(at + x * p.x + y * p.y + z * thick, z, color(at + x * p.x + y * p.y, 0.14)) for p in pts]
    back = [sh.vert(at + x * p.x + y * p.y - z * thick, -z, color(at + x * p.x + y * p.y, 0.0)) for p in pts]
    for t in tris:
        sh.face([front[i] for i in t], z, mat)
        sh.face([back[i] for i in t], -z, mat)
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
    for i in range(len(pts) - (1 if open_edge else 0)):
        j = (i + 1) % len(pts)
        d = pts[j] - pts[i]
        out = x * d.y - y * d.x
        if area < 0:
            out = -out
        sh.face([front[i], front[j], back[j], back[i]], out, mat)


def key(sh, bow, tip, face, tone=None, style=None, r=None, s=None, bit=None, side=None, sides=3, mat=M_METAL, worn=0.0):
    """An old key: the middle of its bow at `bow`, its stem to `tip`, its flat side towards `face`."""
    bow, tip = Vector(bow), Vector(tip)
    tone = tone or pick(BODY)
    style = style or pick(STYLES)
    r = r or rng.uniform(0.052, 0.074)
    s = s or rng.uniform(0.015, 0.021)
    bit = bit or rng.choice('DDDDBBAC')
    side = side or rng.choice((-1, 1))
    seed = rng.uniform(0, 30)
    x, y, z = frame(tip - bow, Vector(face))

    def color(p, lift):
        return metal(tone, p, seed, worn + lift)
    loop(sh, bow, x, y, z, [(px * r, py * r) for px, py in BOWS[style]], s * 1.12, color, mat)
    start_ = bow + x * r * FRONT_OF_BOW[style]
    rod(sh, [start_, tip], s, sides, color, mat, caps=(False, False))
    long = (tip - start_).length
    pts, tris = BITS[bit]
    bl, bh = min(long * 0.42, r * 1.55), r * 1.15
    plate(sh, tip - x * 0.012 + y * side * s * 0.6, x, y * side, z, [(u * bl, v * bh) for u, v in pts], tris, s * 0.95, color, True, mat)
    sh.keys += 1


GREAT_BOWS = {
    'clover': [((1 + 0.26 * cos(3 * a)) * cos(a), (1 + 0.26 * cos(3 * a)) * sin(a)) for a in (math.pi + i * TAU / 12 for i in range(12))],
    'ring': [(cos(i * TAU / 10), sin(i * TAU / 10)) for i in range(10)],
    'heart': [(1.05, 0.0), (0.45, 0.82), (-0.30, 1.05), (-0.95, 0.70), (-0.78, 0.0), (-0.95, -0.70), (-0.30, -1.05), (0.45, -0.82)],
}


def great_key(sh, bow, tip, face, style='ring', r=0.115, s=0.030, tone='brass', side=1, bit_scale=1.0, worn=0.0):
    """One of the big room keys that struck him: a heavy ornate bow, a thick turned shank and a three-toothed bit."""
    bow, tip = Vector(bow), Vector(tip)
    seed = rng.uniform(0, 30)
    x, y, z = frame(tip - bow, Vector(face))

    def color(p, lift):
        return metal(tone, p, seed, worn + lift + 0.06)

    def shank(p, lift):  # bright as the bow, so that from down the hall the whole of it reads as one key
        return metal(tone, p, seed + 3, worn + lift + 0.04)
    loop(sh, bow, x, y, z, [(px * r, py * r) for px, py in GREAT_BOWS[style]], s * 1.18, color)
    if style == 'ring':  # a cross in the bow: a wheel of a key, not a plain loop
        rod(sh, [bow - y * r * 0.95, bow + y * r * 0.95], s * 0.52, 4, color, caps=(False, False))
        rod(sh, [bow - x * r * 0.95, bow + x * r * 0.95], s * 0.52, 4, color, caps=(False, False))
    start_ = bow + x * r * (0.80 if style == 'heart' else 0.92)
    rod(sh, [start_, tip + x * 0.035], [s * 1.08, s * 0.90], 6, shank, caps=(False, True))
    band(sh, start_ + x * 0.050, x, s * 1.34, 0.040, 0.020, 8, 'gold')
    pts, tris = BITS['G']
    bl, bh = r * 1.50 * bit_scale, r * 1.20 * bit_scale
    plate(sh, tip + y * side * s * 0.55, x, y * side, z, [(u * bl, v * bh) for u, v in pts], tris, s * 0.55, color, True)
    sh.keys += 1


def link(sh, at, x, y, length=0.104, width=0.068, thick=0.0125, tone='black', seed=0.0):
    x, y = x.normalized(), y.normalized()
    z = x.cross(y)
    half, wide = length / 2, width / 2
    loop(sh, at, x, y, z, [(-half, 0), (-half * 0.52, wide), (half * 0.52, wide), (half, 0), (half * 0.52, -wide), (-half * 0.52, -wide)], thick,
         lambda p, lift: metal(tone, p, seed, lift))


def chain(sh, points, length=0.104, width=0.068, thick=0.0125, tone=None, phase=0):
    """Real links along a smooth path, each a quarter turned from the last."""
    pts = curve(points, 10)
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    n = max(1, round(walk[-1] / (length * 0.70)))
    i = 0
    for k in range(n):
        d = walk[-1] * (k + 0.5) / n
        while i < len(walk) - 2 and walk[i + 1] < d:
            i += 1
        t = (d - walk[i]) / max(1e-9, walk[i + 1] - walk[i])
        at = pts[i].lerp(pts[i + 1], clamp(t))
        way = (pts[i + 1] - pts[i]).normalized()
        a = way.cross(UP)
        a = a.normalized() if a.length > 1e-3 else V((1, 0, 0))
        b = way.cross(a).normalized()
        flat = (a + b * 0.35) if (k + phase) % 2 else (b - a * 0.35)
        link(sh, at, way, flat, length, width, thick, tone or ('iron' if rng.random() < 0.35 else 'black'), rng.uniform(0, 30))


def band(sh, at, axis, radius, width=0.05, thick=0.028, segs=12, tone='black', squash=1.0, side=None, mat=M_METAL):
    """A forged strap round something."""
    axis = axis.normalized()
    a = side.normalized() if side is not None else axis.orthogonal().normalized()
    a = (a - axis * a.dot(axis)).normalized()
    b = axis.cross(a)
    seed = rng.uniform(0, 30)
    rows = []
    for i in range(segs):
        t = i / segs * TAU
        d = a * cos(t) + b * sin(t) * squash
        n = (a * cos(t) * squash + b * sin(t)).normalized()
        row = []
        for off, w, nn in ((-thick * 0.5, width / 2, axis), (thick * 0.5, width / 2 * 0.8, n + axis * 0.8), (thick * 0.5, -width / 2 * 0.8, n - axis * 0.8), (-thick * 0.5, -width / 2, -axis)):
            p = at + d * radius + n * off + axis * w
            row.append(sh.vert(p, nn, metal(tone, p, seed, 0.18 if off > 0 else -0.1)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:] + rows[:1]):
        for j in range(3):
            sh.face([r0[j], r1[j], r1[j + 1], r0[j + 1]], mat=mat)


def lump(sh, at, radii, sub=2, rough=0.30, turn=None, color=None, mat=M_METAL, normal=None):
    """A knot of dark iron: what one glimpses between the keys. `normal`: one normal for all of it (a pit of shadow)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    verts = [v.co.copy() for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    turn = turn or I3
    seed = rng.uniform(0, 30)
    ids = []
    for c in verts:
        k = 1.0 + rough * noise.noise(c * 2.6 + V((seed, 0, 0))) * 2
        p = Vector(at) + turn @ V((c.x * radii[0] * k, c.y * radii[1] * k, c.z * radii[2] * k))
        n = turn @ V((c.x / radii[0], c.y / radii[1], c.z / radii[2]))
        tint = color(p) if color else mix(srgb('#46301f'), DEEP, 0.45 + 1.7 * noise.noise(p * 13 + V((seed, 0, 0))))
        ids.append(sh.vert(p, normal or n, tint))
    for f in faces:
        p = [sh.v[ids[i]] for i in f]
        out = (p[1] - p[0]).cross(p[2] - p[0])
        if out.dot((p[0] + p[1] + p[2]) / 3 - Vector(at)) < 0:
            out = -out
        sh.face([ids[i] for i in f], out, mat)


def core(sh, a, b, ra, rb, sides=6, rings_=3):
    """The dark middle of a bundle."""
    a, b = Vector(a), Vector(b)
    u = (b - a).normalized()
    s = u.orthogonal().normalized()
    t = u.cross(s)
    seed = rng.uniform(0, 30)
    rows = []
    for i in range(rings_):
        f = i / (rings_ - 1)
        c = a.lerp(b, f)
        r = lerp(ra, rb, f) * (0.70 if i in (0, rings_ - 1) else 1.0)
        row = []
        for k in range(sides):
            ang = (k + i * 0.5) / sides * TAU
            d = s * cos(ang) + t * sin(ang)
            p = c + d * r * (1 + 0.45 * noise.noise(c * 5 + d * 3 + V((seed, 0, 0))))
            row.append(sh.vert(p, d, mix(srgb('#3a302a'), DEEP, 0.45 + 1.4 * noise.noise(p * 9))))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            sh.face([r0[k], r0[j], r1[j], r1[k]])
    sh.face(list(rows[0]), -u)
    sh.face(list(rows[-1]), u)


def disc(sh, at, way, radius, height, segs=10, tone='black', rivet='gold'):
    """A hinge knuckle: a short drum with a bevelled face and a rivet in the middle."""
    way = way.normalized()
    a = way.orthogonal().normalized()
    b = way.cross(a)
    seed = rng.uniform(0, 30)
    rows = []
    for r, h, k in ((radius, 0.0, -0.1), (radius, height * 0.6, 0.0), (radius * 0.74, height, 0.2)):
        row = []
        for i in range(segs):
            t = i / segs * TAU
            d = a * cos(t) + b * sin(t)
            p = at + d * r + way * h
            row.append(sh.vert(p, d + way * (h / height - 0.3), metal(tone, p, seed, k)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            sh.face([r0[i], r0[j], r1[j], r1[i]])
    p = at + way * height * 1.02
    mid = sh.vert(p, way, metal(tone, p, seed, 0.1))
    for i in range(segs):
        sh.face([rows[-1][i], rows[-1][(i + 1) % segs], mid], way)
    if rivet:
        stud(sh, at + way * height, way, radius * 0.30, radius * 0.26, lambda q: metal(rivet, q, seed, 0.2))


def stud(sh, at, way, radius, height, color):
    """A rivet head: four faces."""
    way = way.normalized()
    a = way.orthogonal().normalized()
    b = way.cross(a)
    base = []
    for i in range(4):
        d = a * cos(i * TAU / 4) + b * sin(i * TAU / 4)
        base.append(sh.vert(at + d * radius, d + way * 0.45, color(at + d * radius)))
    top = sh.vert(at + way * height, way, color(at + way * height))
    for i in range(4):
        sh.face([base[i], base[(i + 1) % 4], top])


def bundle(sh, a, b, ra, rb, count_, tones=BODY, lengths=(0.62, 1.0), flip=0.28, bands=(), r=(0.056, 0.078), s=(0.017, 0.024), outer=0):
    """A limb: keys lying round a dark middle, bound with straps."""
    a, b = Vector(a), Vector(b)
    u = b - a
    long = u.length
    u /= long
    side = u.orthogonal().normalized()
    other = u.cross(side)
    core(sh, a, b, ra * 0.78, rb * 0.78)
    for k in range(count_ + outer):
        extra = k >= count_
        phi = ((k + rng.uniform(-0.22, 0.22)) / (outer if extra else count_) + (0.031 if extra else 0.0)) * TAU
        radial = side * cos(phi) + other * sin(phi)
        length = long * (rng.uniform(0.36, 0.55) if extra else rng.uniform(*lengths))
        begin_ = rng.uniform(-0.05, max(-0.04, long - length + 0.05))
        r0 = lerp(ra, rb, clamp(begin_ / long)) * rng.uniform(0.92, 1.08) * (1.14 if extra else 1.0)
        r1 = lerp(ra, rb, clamp((begin_ + length) / long)) * rng.uniform(0.86, 1.06) * (1.22 if extra else 1.0)
        p0 = a + u * begin_ + radial * r0
        p1 = a + u * (begin_ + length) + radial * r1 + u.cross(radial) * rng.uniform(-0.04, 0.04)
        if rng.random() < flip:
            p0, p1 = p1, p0
        face = radial + u.cross(radial) * rng.uniform(-0.35, 0.35)
        key(sh, p0, p1, face, tone=pick(tones), r=rng.uniform(*r), s=rng.uniform(*s))
    for share, grow, width in bands:
        band(sh, a + u * long * share, u, lerp(ra, rb, share) * grow, width, 0.036, 9, 'black')


def fang(sh, base, end, thick, tone='tooth'):
    """A pointed tooth, a little hooked."""
    base, end = Vector(base), Vector(end)
    mid = base.lerp(end, 0.55)
    seed = rng.uniform(0, 30)
    rod(sh, [base, mid, end], [thick, thick * 0.74, thick * 0.24], 4, lambda p, lift: metal(tone, p, seed, 0.08 + lift), caps=(False, True), tip=thick * 0.9)


# ================================================================ measures
PC = V((0.0, -0.18, 1.90))                                   # the middle of the padlock
PAD = Matrix.Translation(PC) @ Matrix.Rotation(math.radians(14), 4, 'X')     # it leans forward: he is hunched


def pad(x, y, z):
    return PAD @ V((x, y, z))


HEAD = V((0.0, -0.76, 2.39))
NECK = V((0.0, -0.45, 2.29))
JAW = HEAD + V((0.0, 0.17, -0.060))                           # the hinge at the back of the cage
EYES = HEAD + V((0.0, -0.178, 0.024))
KEYHOLE = pad(0.0, -0.290, -0.03)
K = 1.42                                                      # how much bigger the keyhole is than a plain lock's

PIV, PARENT = {}, {}
SIDES = (('left', 1), ('right', -1))


def joint(name, parent, at):
    PIV[name], PARENT[name] = Vector(at), parent


joint('root', None, (0, 0, 0))
joint('pelvis', 'root', (0, 0.08, 1.28))
for side_, s_ in SIDES:
    joint(f'{side_}Leg', 'pelvis', (s_ * 0.29, 0.08, 1.28))
    joint(f'{side_}Shin', f'{side_}Leg', (s_ * 0.38, -0.15, 0.72))
    joint(f'{side_}Foot', f'{side_}Shin', (s_ * 0.40, 0.08, 0.17))
joint('spine', 'pelvis', (0, 0.07, 1.40))
joint('chest', 'spine', (0, -0.02, 1.55))
joint('shackle', 'chest', pad(0.34, 0.02, 0.45))
joint('keyhole', 'chest', KEYHOLE)
joint('swag', 'chest', (0, -0.30, 1.86))
joint('tail', 'chest', (0.0, 0.04, 2.30))
joint('crownL', 'chest', pad(0.34, 0.16, 0.22))
joint('crownR', 'chest', pad(-0.34, 0.16, 0.22))
joint('head', 'chest', NECK)
joint('jaw', 'head', JAW)
joint('eyes', 'head', EYES)
for side_, s_ in SIDES:
    joint(f'{side_}Shoulder', 'chest', (s_ * 0.595, -0.03, 2.13))
    joint(f'{side_}Arm', 'chest', (s_ * 0.65, -0.02, 2.04))
    joint(f'{side_}Forearm', f'{side_}Arm', (s_ * 0.755, 0.04, 1.44))
    joint(f'{side_}Hand', f'{side_}Forearm', (s_ * 0.755, -0.14, 0.89))
    joint(f'{side_}Claws', f'{side_}Hand', (s_ * 0.755, -0.17, 0.77))
    joint(f'{side_}Chain', f'{side_}Forearm', (s_ * 0.915, -0.10, 0.92))
SWARM = 5
for i_ in range(SWARM):
    joint(f'swarm_{i_}', 'root', (0, 0, 0))
ORDER = list(PIV)


# ================================================================ the padlock
OUTLINE = [(0.0, -0.50), (0.20, -0.475), (0.37, -0.375), (0.485, -0.19), (0.535, 0.05), (0.53, 0.28), (0.485, 0.42), (0.35, 0.475), (0.17, 0.49)]
OUTLINE = OUTLINE + [(0.0, 0.495)] + [(-x, z) for x, z in reversed(OUTLINE[1:])]


def padlock():
    sh = Shape()
    layers = [(0.90, 0.235), (1.0, 0.17), (1.0, -0.17), (0.955, -0.228), (0.835, -0.228), (0.815, -0.195), (0.46, -0.232)]
    n = len(OUTLINE)
    rings_ = [[V((x * k, y, z * k)) for x, z in OUTLINE] for k, y in layers]

    def shade(kind, p):
        if kind == 'side':
            c = metal('black', p, 3.0, -0.05)
        elif kind == 'edge':
            c = metal('iron', p, 5.0, 0.36)
        elif kind == 'rim':  # a gilt rim: the outline says padlock from the far end of the hall
            c = metal('gold', p, 7.0, -0.12)
        elif kind == 'step':
            c = dim(metal('black', p, 9.0), 0.40)
        else:  # the brass face: black with age round the keyhole, so the glow stands out of it
            d = math.hypot(p.x, p.z + 0.03)
            c = metal('old', p, 11.0, -0.10)
            c = mix(c, metal('brass', p, 13.0, -0.05), ease(d, 0.18, 0.45))
            c = dim(c, 0.34 + 0.72 * ease(d, 0.14, 0.40))
            scratch = noise.noise(V((p.x * 26 + p.z * 9, p.z * 3, 2.0)))
            if scratch > 0.42:
                c = mix(c, TONES['gold'][0], (scratch - 0.42) * 1.6)
        return c
    kinds = [('side', 'side'), ('side', 'side'), ('edge', 'edge'), ('rim', 'rim'), ('step', 'step'), ('face', 'face')]
    for b, (ka, kb) in enumerate(kinds):
        lo, hi = rings_[b], rings_[b + 1]
        mat = M_BRASS if ka == 'face' else M_METAL
        normals = []
        for i in range(n):
            along = lo[(i + 1) % n] - lo[i - 1] + hi[(i + 1) % n] - hi[i - 1]
            across = hi[i] - lo[i]
            nrm = across.cross(along).normalized()
            out = V((lo[i].x * 1.0, -0.20 if b >= 2 else 0.05, lo[i].z * 1.0))
            if b == 0:
                out = V((lo[i].x, 0.5, lo[i].z))
            if nrm.dot(out) < 0:
                nrm = -nrm
            if b >= 3:
                nrm = (nrm + V((0, -0.6, 0))).normalized()
            normals.append(nrm)
        va = [sh.vert(lo[i], normals[i], shade(ka, lo[i])) for i in range(n)]
        vb = [sh.vert(hi[i], normals[i], shade(kb, hi[i])) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            sh.face([va[i], va[j], vb[j], vb[i]], mat=mat)
    # the domed middle of the face, and the back
    last = rings_[-1]
    mid = V((0, -0.246, 0))
    inner = [sh.vert(p, V((p.x * 0.25, -1, p.z * 0.25)), shade('face', p)) for p in last]
    c = sh.vert(mid, V((0, -1, 0)), shade('face', mid))
    for i in range(n):
        sh.face([inner[i], inner[(i + 1) % n], c], V((0, -1, 0)), M_BRASS)
    back = rings_[0]
    mid = V((0, 0.25, 0))
    ids = [sh.vert(p, V((p.x * 0.3, 1, p.z * 0.3)), metal('black', p, 15.0)) for p in back]
    c = sh.vert(mid, V((0, 1, 0)), metal('black', mid, 15.0))
    for i in range(n):
        sh.face([ids[i], ids[(i + 1) % n], c], V((0, 1, 0)))
    for x, z in ((-0.30, 0.30), (0.30, 0.30), (-0.34, -0.14), (0.34, -0.14), (0.0, -0.36)):
        stud(sh, V((x, 0.237, z)), V((0, 1, 0)), 0.044, 0.032, lambda q: metal('brass', q, 21.0, 0.0))
    # rivets round the rim
    for i in range(14):
        t = (i + 0.5) / 14
        k = t * n
        j = int(k) % n
        x0, z0 = OUTLINE[j]
        x1, z1 = OUTLINE[(j + 1) % n]
        x, z = lerp(x0, x1, k - int(k)) * 0.893, lerp(z0, z1, k - int(k)) * 0.893
        stud(sh, V((x, -0.228, z)), V((0, -1, 0)), 0.036, 0.026, lambda q: metal('gold', q, 17.0, 0.08))
    # a strap riveted across the lower half
    for s in (-1, 1):
        pts = [V((s * 0.230, -0.238, -0.255)), V((s * 0.33, -0.228, -0.240)), V((s * 0.43, -0.205, -0.210))]
        rod(sh, pts, [0.026, 0.024, 0.020], 4, lambda p, lift: metal('black', p, 19.0, 0.1 + lift))
    rod(sh, [V((x * 0.66, -0.236, z * 0.66 - 0.012)) for x, z in OUTLINE + OUTLINE[:2]], 0.017, 3, lambda p, lift: metal('brass', p, 18.0, 0.05 + lift), caps=(False, False))
    escutcheon(sh)
    # where the shackle goes in
    for x in (-0.34, 0.34):
        band(sh, V((x, 0.02, 0.475)), UP, 0.102, 0.080, 0.046, 10, 'iron')
    return sh


HOLE = [(K * 0.058 * cos(math.radians(a)), K * (0.040 + 0.058 * sin(math.radians(a)))) for a in (-52, -28, -2, 24, 50, 76, 104, 130, 156, 182, 208, 232)] + [(-0.052 * K, -0.105 * K), (0.052 * K, -0.105 * K)]


def escutcheon(sh):
    """The boss round the keyhole, the hole itself, and the little lid that hangs aside."""
    mid = V((0.0, -0.03))
    n = len(HOLE)
    around = []
    for x, z in HOLE:
        d = V((x, z - 0.0)).normalized()
        around.append((d.x * 0.162 * 1.30, d.y * 0.162 * 1.30))

    def pos(x, z, y):
        return V((mid.x + x, y, mid.y + z))

    def ring(pts, y, color, normal, mat=M_METAL):
        return [sh.vert(pos(x, z, y), normal(x, z), color(pos(x, z, y))) for x, z in pts]

    def join_(a, b, hint=None, mat=M_METAL):
        for i in range(n):
            j = (i + 1) % n
            sh.face([a[i], a[j], b[j], b[i]], hint, mat)
    gold = lambda p: metal('gold', p, 21.0, 0.05)
    worn = lambda p: metal('brass', p, 23.0, -0.05)
    dark = lambda p: dim(metal('old', p, 25.0), 0.5)
    out = [(x * 1.14, z * 1.14) for x, z in around]
    lip = [(x * 0.90, z * 0.90) for x, z in around]
    rim = [(x * 1.20, z * 1.20 + 0.0) for x, z in HOLE]
    a, b = ring(out, -0.236, dark, lambda x, z: V((x * 6, -0.6, z * 6))), ring(around, -0.302, gold, lambda x, z: V((x * 2, -1, z * 2)))
    join_(a, b, None)
    c, d = ring(around, -0.302, gold, lambda x, z: V((0, -1, 0))), ring(lip, -0.298, worn, lambda x, z: V((0, -1, 0)))
    join_(c, d, V((0, -1, 0)))
    e, f = ring(lip, -0.294, dark, lambda x, z: V((0, -1, 0))), ring(rim, -0.296, dark, lambda x, z: V((0, -1, 0)))
    join_(e, f, V((0, -1, 0)))
    g, h = ring(rim, -0.296, gold, lambda x, z: V((x * 8, -1, z * 8))), ring(HOLE, -0.304, gold, lambda x, z: V((0, -1, 0)))
    join_(g, h, V((0, -1, 0)))
    # the walls of the hole go back into black
    i0 = ring(HOLE, -0.304, lambda p: dim(TONES['old'][1], 0.35), lambda x, z: V((-x, -0.3, -z)))
    i1 = ring(HOLE, -0.251, lambda p: BLACK, lambda x, z: V((-x, -0.3, -z)))
    for i in range(n):
        j = (i + 1) % n
        x, z = HOLE[i]
        sh.face([i0[i], i0[j], i1[j], i1[i]], V((-x, -0.05, -z + 0.0)))
    floor_ = ring(HOLE, -0.250, lambda p: BLACK, lambda x, z: V((0, 1, 0)))
    sh.face(floor_, V((0, -1, 0)))
    # four screws
    for x, z in ((0.165, 0.165), (-0.165, 0.165), (0.165, -0.165), (-0.165, -0.165)):
        stud(sh, pos(x * 0.93, z * 0.93, -0.296), V((0, -1, 0)), 0.023, 0.016, lambda q: metal('iron', q, 27.0, 0.1))
    # the lid of the keyhole, swung aside on its rivet
    pivot_ = V((mid.x, -0.312, mid.y + 0.208))
    turn = Matrix.Rotation(math.radians(-72), 3, 'Y')
    x_, y_, z_ = turn @ V((0, 0, -1)), turn @ V((1, 0, 0)), V((0, -1, 0))
    outline = [(u * 1.3, v * 1.3) for u, v in ((0.0, -0.022), (0.055, -0.026), (0.095, -0.062), (0.140, -0.052), (0.162, 0.0), (0.140, 0.052), (0.095, 0.062), (0.055, 0.026), (0.0, 0.022))]
    plate(sh, pivot_, x_, y_, z_, outline, [(0, 1, 7), (0, 7, 8), (1, 2, 6), (1, 6, 7), (2, 3, 5), (2, 5, 6), (3, 4, 5)], 0.009,
          lambda p, lift: metal('brass', p, 29.0, lift), False)
    stud(sh, pivot_ + V((0, -0.008, 0)), V((0, -1, 0)), 0.034, 0.025, lambda q: metal('gold', q, 31.0, 0.15))


def keyhole_glow():
    """What burns, very low, deep in the lock: the shape of a keyhole in amber round a black one, brightest at the foot."""
    sh = Shape()
    at = V((0.0, -0.256, -0.03))
    tint = (1.0, 1.0, 1.0)
    outer = [at + V((x * 0.90, 0, z * 0.90 - 0.003)) for x, z in HOLE]
    inner = [at + V((x * 0.52, -0.001, z * 0.52 + 0.016)) for x, z in HOLE]
    a = [sh.vert(p, V((0, -1, 0)), tint) for p in outer]
    b = [sh.vert(p, V((0, -1, 0)), tint) for p in inner]
    for i in range(len(HOLE)):
        j = (i + 1) % len(HOLE)
        sh.face([a[i], a[j], b[j], b[i]], V((0, -1, 0)), M_LOCK)
    return Shape().add(sh, PAD)


def chest():
    sh = Shape().add(padlock(), PAD)
    # the knot behind the lock
    lump(sh, pad(0, 0.19, 0.02), (0.40, 0.13, 0.38), 1, 0.45, turn=PAD.to_3x3())
    # a mantle of keys down his back, row over row
    rows = ((0.40, 0.50, 0.33, 5), (0.15, 0.56, 0.35, 5), (-0.09, 0.55, 0.36, 4), (-0.31, 0.45, 0.30, 2))
    for z, rx, ry, n in rows:
        for k in range(n):
            b = math.radians(lerp(-94, 94, (k + rng.uniform(0.2, 0.8)) / n))
            top = pad(rx * sin(b), 0.07 + ry * cos(b), z + rng.uniform(-0.03, 0.05))
            drop = V((sin(b) * 0.16 + rng.uniform(-0.12, 0.12), cos(b) * 0.14, -1)).normalized()
            key(sh, top, top + drop * rng.uniform(0.32, 0.46), V((sin(b), cos(b), 0.25)), tone=pick(BACK), r=rng.uniform(0.072, 0.094), s=rng.uniform(0.021, 0.027))
    # keys down both flanks of the lock
    for s in (-1, 1):
        for k in range(3):
            top = pad(s * rng.uniform(0.55, 0.62), lerp(-0.10, 0.12, rng.random()), lerp(0.28, -0.24, k / 2))
            drop = V((s * rng.uniform(0.0, 0.12), rng.uniform(-0.12, 0.05), -1)).normalized()
            key(sh, top, top + drop * rng.uniform(0.26, 0.36), V((s, -0.55, 0.15)), r=rng.uniform(0.055, 0.070))
    return sh


# The great keys in his back: (where it goes in, which way it stands out, how long, the bow's shape, is the bit outwards)
CROWN = {
    'crownL': (((0.385, 0.17, 0.33), (0.40, 0.20, 0.89), 0.57, 'clover', False),
               ((0.46, 0.19, 0.10), (0.83, 0.36, 0.43), 0.50, 'ring', True),
               ((0.22, 0.27, 0.16), (0.28, 0.80, 0.53), 0.62, 'heart', False)),
    'crownR': (((-0.385, 0.17, 0.31), (-0.48, 0.20, 0.86), 0.55, 'ring', True),
               ((-0.45, 0.19, 0.05), (-0.78, 0.42, 0.46), 0.42, 'heart', False),
               ((-0.18, 0.27, 0.30), (-0.14, 0.66, 0.74), 0.62, 'clover', False)),
}


def crown(name):
    sh = Shape()
    for k, (root_, way, long, style, bit_out) in enumerate(CROWN[name]):
        a = pad(*root_)
        w = (PAD.to_3x3() @ V(way)).normalized()
        face = V((0, -1, 0.12))
        side = 1 if name == 'crownL' else -1
        if bit_out:  # its bow is buried in him, the teeth stand out
            great_key(sh, a - w * 0.02, a + w * long, face, style, r=0.108, s=0.035, tone=('brass', 'brass', 'gold')[k], side=-side, bit_scale=1.22)
        else:  # stuck in by its bit, which still shows where it went in
            great_key(sh, a + w * long, a + w * 0.05, face, style, r=0.122, s=0.035, tone=('gold', 'brass', 'brass')[k] if name == 'crownL' else ('brass', 'gold', 'gold')[k], side=side, bit_scale=1.08)
    return sh


def shackle():
    path = []
    base = V((0.0, 0.02, 0.45))
    lean = math.radians(-30)
    local = [V((-0.34, 0.02, 0.34)), V((-0.34, 0.02, 0.48))]
    for i in range(13):
        a = math.pi - math.pi * i / 12
        local.append(V((0.34 * cos(a), 0.02, 0.63 + 0.34 * sin(a))))
    local += [V((0.34, 0.02, 0.48)), V((0.34, 0.02, 0.34))]
    for p in local:
        k = ease(p.z, 0.44, 0.70)
        d = p - base
        turned_ = Matrix.Rotation(lean * k, 3, 'X') @ d
        path.append(PAD @ (base + turned_))
    sh = Shape()

    def color(p, lift):  # steel, rusting where it goes into the lock
        high = ease(p.z, 2.42, 2.80)
        c = metal('iron', p, 33.0, 0.0 + lift)
        c = mix(c, metal('steel', p, 35.0, 0.10), 0.25 + 0.6 * high)
        return c
    radii = [0.080] * len(path)
    rod(sh, path, radii, 9, color, caps=(True, True))
    # two forged collars on it
    for i in (4, len(path) - 5):
        band(sh, path[i], path[i + 1] - path[i - 1], 0.093, 0.058, 0.032, 9, 'gold')
    return sh


def swag():
    sh = Shape()
    pts = [V((0.56, -0.28, 1.86)), V((0.40, -0.44, 1.52)), V((0.16, -0.50, 1.36)), V((-0.16, -0.50, 1.36)), V((-0.40, -0.44, 1.52)), V((-0.56, -0.28, 1.86))]
    chain(sh, pts, 0.150, 0.098, 0.018)
    for x, z, long in ((0.20, 1.37, 0.26), (0.0, 1.33, 0.34), (-0.22, 1.37, 0.24)):
        at = V((x, -0.505, z - 0.082))
        key(sh, at, at + V((x * 0.15, -0.03, -long)), V((0, -1, 0)), tone=pick((('gold', 1), ('brass', 2))), r=0.058, s=0.018)
    return sh


def tail():
    """Two chains that hang from behind the lock and trail when he runs."""
    sh = Shape()
    for s in (-1, 1):
        a, b, c, d = V((s * 0.20, 0.02, 2.30)), V((s * 0.24, 0.29, 2.10)), V((s * 0.26, 0.39, 1.80)), V((s * 0.27, 0.43, 1.45))
        end = d + V((s * 0.02, 0.02, -0.24 if s > 0 else -0.10))
        chain(sh, [a, b, c, d, end], 0.195, 0.124, 0.024, phase=s > 0)
        if s > 0:  # a broken leg iron
            band(sh, end + V((0, 0, -0.085)), V((0, 1, 0.2)), 0.078, 0.052, 0.040, 9, 'iron')
        else:
            for k in range(2):
                p = end + V((0, 0, -0.03))
                key(sh, p, p + V(((k - 0.5) * 0.14, 0.04 * k, -0.26)), V((0, 1, 0)), r=0.056)
    return sh


# ================================================================ the head
CAGE = 0.272  # how far the bars stand from the middle of the head
BARS = (-126, -54, -10, 34, 90, 146, 190)  # degrees round the cage: the two front ones stand wide, so both eyes look out


def cage_iron(p, lift=0.0):
    return metal('black', p, 37.0, 0.16 + lift)


def head():
    """The upper half of the cage with its teeth, the key rings, the brow and the neck."""
    sh = Shape()
    at = HEAD
    profile = ((CAGE - 0.004, -0.044), (CAGE + 0.006, 0.055), (0.246, 0.152), (0.164, 0.244), (0.030, 0.288))
    for ang in BARS:
        a = math.radians(ang)
        pts = [at + V((r * cos(a), r * sin(a), z)) for r, z in profile]
        rod(sh, pts, 0.0195, 4, cage_iron, caps=(False, False))
    band(sh, at + V((0, 0, -0.044)), UP, CAGE - 0.006, 0.042, 0.042, 14, 'brass')          # the upper lip
    band(sh, at + V((0, 0, 0.165)), UP, 0.232, 0.032, 0.028, 12, 'iron')
    lump(sh, at + V((0, 0, 0.294)), (0.064, 0.064, 0.040), 1, 0.0, color=lambda p: metal('brass', p, 39.0))
    loop(sh, at + V((0, 0, 0.380)), V((1, 0, 0)), UP, V((0, -1, 0)), [(0.068 * cos(i * TAU / 8), 0.068 * sin(i * TAU / 8)) for i in range(8)], 0.019,
         lambda p, lift: metal('brass', p, 41.0, lift))
    # the black of it: nothing at all behind the eyes
    lump(sh, at + V((0, 0.062, -0.008)), (0.200, 0.130, 0.205), 2, 0.04, color=lambda p: BLACK, normal=V((0, 1, 0)))
    # the upper teeth
    for ang, long, thick in ((-141, 0.066, 0.022), (-119, 0.122, 0.030), (-100, 0.070, 0.022), (-80, 0.070, 0.022), (-61, 0.122, 0.030), (-39, 0.066, 0.022)):
        a = math.radians(ang)
        base = at + V(((CAGE + 0.004) * cos(a), (CAGE + 0.004) * sin(a), -0.044))
        fang(sh, base, base + V((-0.012 * cos(a), -0.012 * sin(a), -long)), thick)
    # two skeleton keys cross over the front of the cage: his frown
    for s in (-1, 1):
        a, b = at + V((s * 0.290, -0.200, 0.180)), at + V((0.0, -0.296, 0.082))
        key(sh, a, b, V((0, -1, 0.4)), tone='gold', style='ring', r=0.052, s=0.023, bit='D', side=1 if s < 0 else -1)
    # key rings at his temples, with their little keys
    brass = lambda p, lift: metal('brass', p, 45.0, lift)
    for s in (-1, 1):
        ring_at = at + V((s * 0.308, -0.01, -0.010))
        loop(sh, ring_at, V((0, 1, 0)), UP, V((1, 0, 0)), [(0.084 * cos(i * TAU / 8), 0.084 * sin(i * TAU / 8)) for i in range(8)], 0.016, brass)
        for k in range(3):
            top = ring_at + V((s * 0.010, (k - 1) * 0.052, -0.090 + 0.010 * abs(k - 1)))
            way = V((s * 0.06, (k - 1) * 0.28, -1)).normalized()
            key(sh, top, top + way * rng.uniform(0.18, 0.27), V((s, -0.3, 0)), r=0.036, s=0.012)
    # the neck: a thick short bunch of keys out of the top of the lock, strapped once
    base, top_ = V((0, -0.22, 2.40)), at + V((0, 0.19, 0.040))
    core(sh, base, top_, 0.115, 0.098, 6, 3)
    for k in range(6):
        a = math.radians(k * 360 / 6 + 12)
        out = V((cos(a), sin(a) * 0.35, sin(a)))
        key(sh, base + out * 0.118, top_ + out * 0.100, out, tone=pick(BODY), r=0.048, s=0.018)
    band(sh, base.lerp(top_, 0.55), top_ - base, 0.128, 0.052, 0.030, 10, 'iron')
    return sh


def jaw():
    """The lower half of the cage, hinged at the back: it drops open, full of teeth."""
    sh = Shape()
    at = HEAD
    band(sh, at + V((0, 0, -0.096)), UP, CAGE - 0.014, 0.042, 0.042, 14, 'brass')          # the lower lip
    for ang in BARS:
        a = math.radians(ang)
        pts = [at + V((r * cos(a), r * sin(a), z)) for r, z in ((CAGE - 0.016, -0.098), (0.240, -0.176), (0.188, -0.230))]
        rod(sh, pts, 0.0195, 4, cage_iron, caps=(False, False))
    band(sh, at + V((0, 0, -0.231)), UP, 0.188, 0.046, 0.036, 12, 'iron')
    lump(sh, at + V((0, 0, -0.240)), (0.180, 0.180, 0.022), 1, 0.0, color=lambda p: dim(metal('black', p, 43.0), 0.45), normal=V((0, 0, -1)))
    for ang, long, thick in ((-130, 0.072, 0.022), (-109, 0.114, 0.029), (-90, 0.062, 0.021), (-71, 0.114, 0.029), (-50, 0.072, 0.022)):
        a = math.radians(ang)
        base = at + V(((CAGE - 0.022) * cos(a), (CAGE - 0.022) * sin(a), -0.092))
        fang(sh, base, base + V((-0.006 * cos(a), -0.006 * sin(a), long)), thick)
    for x in (-0.165, 0.165):  # the hinge pins, at the back of the jaw
        disc(sh, at + V((x * 1.24, 0.160, -0.066)), V((1 if x > 0 else -1, 0.25, 0)), 0.047, 0.032, 8, 'iron')
    return sh


def eyes():
    """Two slanted amber slivers in the black, their inner ends low: a scowl."""
    sh = Shape()
    for s in (-1, 1):
        turn = Matrix.Rotation(math.radians(-24 * s), 3, 'Y')
        lump(sh, EYES + V((s * 0.096, 0.0, 0)), (0.064, 0.024, 0.031), 1, 0.0, turn=turn, color=lambda p: (1.0, 1.0, 1.0), mat=M_EYE)
    return sh


# ================================================================ shoulders, arms, hands
def shoulder(s):
    """A great key ring over the shoulder, its keys spread like an epaulette."""
    sh = Shape()
    at = V((s * 0.608, -0.035, 2.14))
    normal = V((s * 0.50, -0.80, 0.34)).normalized()
    u = V((s, 0, 0)) - normal * normal.x * s
    u.normalize()
    w = normal.cross(u)
    if w.z < 0:
        w = -w
    radius = 0.215
    ring = [at + (u * cos(i * TAU / 14) + w * sin(i * TAU / 14)) * radius for i in range(14)]
    rod(sh, ring + ring[:2], 0.046, 5, lambda p, lift: metal('black', p, 47.0, 0.25 + lift), caps=(False, False))
    lump(sh, at + V((-s * 0.06, 0.05, -0.07)), (0.13, 0.13, 0.12), 2, 0.60)
    n = 8
    for k in range(n):
        a = math.radians(lerp(-48, 212, k / (n - 1)))
        d = u * cos(a) + w * sin(a)
        top = at + d * (radius + 0.015) + normal * rng.uniform(-0.03, 0.04)
        way = (d * 0.55 + V((0, 0, -1.0)) + normal * 0.10).normalized()
        if sin(a) > 0.7:
            way = (d * 0.9 + V((0, 0.25, -0.35))).normalized()
        long = rng.uniform(0.22, 0.30) if k % 2 else rng.uniform(0.18, 0.24)
        key(sh, top, top + way * long, normal, r=rng.uniform(0.062, 0.080), s=rng.uniform(0.018, 0.023))
    for k in range(2):  # and two lying over the back of it
        a = math.radians(lerp(55, 125, k))
        d = u * cos(a) + w * sin(a)
        top = at + d * radius * 0.75 + V((0, 0.02 + 0.06 * (k % 2), 0.02))
        key(sh, top, top + (d * 0.25 + V((-s * 0.10, 0.75, -0.55))).normalized() * rng.uniform(0.28, 0.34), V((0, 0.5, 1)), tone=pick(BACK), r=0.070, s=0.021)
    return sh


def upper_arm(s, side):
    sh = Shape()
    a, b = PIV[f'{side}Arm'], PIV[f'{side}Forearm']
    bundle(sh, a + V((0, 0, 0.02)), b + V((0, 0, -0.02)), 0.148, 0.122, 7, bands=((0.62, 1.12, 0.064),), outer=1)
    return sh


def forearm(s, side):
    sh = Shape()
    a, b = PIV[f'{side}Forearm'], PIV[f'{side}Hand']
    way = (b - a).normalized()
    bundle(sh, a - way * 0.02, b + way * 0.02, 0.148, 0.162, 7, bands=((0.30, 1.07, 0.058),), outer=1)
    disc(sh, a + V((s * 0.125, 0, 0)), V((s, 0.1, 0)), 0.098, 0.056, 9)
    # one great key bound along the outside of it, its bow at the elbow
    out = V((s * 0.80, -0.55, 0.0)).normalized()
    great_key(sh, a + way * 0.015 + out * 0.205, b - way * 0.135 + out * 0.212, out, 'ring' if s > 0 else 'clover', r=0.092, s=0.026, tone='brass', side=s, bit_scale=0.92)
    # the manacle
    at = b - way * 0.055
    band(sh, at, way, 0.180, 0.140, 0.044, 12, 'iron', side=V((1, 0, 0)))
    for k in (-1, 1):
        band(sh, at + way * k * 0.054, way, 0.204, 0.028, 0.020, 12, 'gold', side=V((1, 0, 0)))
    for k in range(4):
        t = math.radians(-90 + 45 * (k - 1.5))
        p = at + V((cos(t) * 0.205 * s, sin(t) * 0.205, 0))
        stud(sh, p, V((cos(t) * s, sin(t), 0)), 0.034, 0.030, lambda q: metal('gold', q, 49.0, 0.1))
    return sh


def hand(s, side):
    sh = Shape()
    w, k_ = PIV[f'{side}Hand'], PIV[f'{side}Claws']
    lump(sh, w.lerp(k_, 0.5), (0.13, 0.12, 0.13), 1, 0.30)
    band(sh, k_ + V((0, 0, 0.035)), UP, 0.124, 0.060, 0.046, 10, 'black', squash=0.8, side=V((1, 0, 0)))
    for i in range(3):
        a = math.radians(60 + 100 * i)
        top = w + V((cos(a) * 0.125, sin(a) * 0.105, 0.015))
        key(sh, top, top + V((cos(a) * 0.01, sin(a) * 0.01, -rng.uniform(0.19, 0.25))), V((cos(a), sin(a), 0)), r=0.052, s=0.018)
    # the thumb: one more long key, opposite the four
    t = w.lerp(k_, 0.6) + V((-s * 0.075, 0.07, -0.01))
    pts = [t, t + V((-s * 0.080, 0.040, -0.150)), t + V((-s * 0.105, -0.040, -0.310)), t + V((-s * 0.068, -0.175, -0.400))]
    claw(sh, pts, V((0.0, -1, 0)), V((s * 0.3, -1, 0.3)), thick=0.034, bow_r=0.058, hand=s)
    return sh


def claw(sh, pts, face, curl, thick=0.033, bow_r=0.070, tone='claw', hand=1):
    """A long skeleton key used as a talon: bent, drawn out to a point, with its toothed bit standing out near the end."""
    path = curve(pts, 2)
    n = len(path)
    radii = [lerp(thick, thick * 0.36, i / (n - 1)) for i in range(n)]
    seed = rng.uniform(0, 30)

    def color(p, lift):
        return metal(tone, p, seed, 0.02 + lift)
    rod(sh, path, radii, 5, color, caps=(False, True), tip=0.100)
    way = (path[1] - path[0]).normalized()
    x, y, z = frame(way, Vector(face))
    loop(sh, path[0] - x * bow_r * 0.75, x, y, z, [(px * bow_r, py * bow_r) for px, py in BOWS['ring']], 0.024, color)
    band(sh, path[0] + x * 0.060, way, thick * 1.5, 0.034, 0.022, 6, 'gold')
    # the bit: a notched flag, half turned towards whoever it comes for
    i = int(0.62 * (n - 1))
    along = (path[min(i + 1, n - 1)] - path[i - 1]).normalized()
    inward = Vector(curl).normalized()
    inward = (inward - along * inward.dot(along)).normalized()
    across = along.cross(inward)
    out = (inward * 0.55 + across * 0.83 * hand).normalized()   # the bits of both hands turn in, towards his middle
    pts_, tris = BITS['C']
    plate(sh, path[i] + out * radii[i] * 0.5, along, out, along.cross(out), [((u + 0.5) * 0.140, v * 0.094) for u, v in pts_], tris, 0.015, color)
    sh.keys += 1


def claws(s, side):
    sh = Shape()
    k = PIV[f'{side}Claws']
    for i, (ox, long) in enumerate(((-0.118, 0.92), (-0.040, 1.10), (0.040, 1.14), (0.118, 0.96))):
        pts = [k + V((ox * 0.62, 0.005, 0.015)), k + V((ox * 1.18, -0.035, -0.205 * long)), k + V((ox * 1.66, -0.115, -0.415 * long)),
               k + V((ox * 1.92, -0.245, -0.560 * long)), k + V((ox * 1.92, -0.355, -0.588 * long))]
        claw(sh, pts, V((0.0, -1, 0)), V((0, -1, 0.3)), hand=s)
    return sh


def wrist_chain(s, side):
    """What is left of the fetters: a chain from the cuff with an open iron at its end."""
    sh = Shape()
    a = PIV[f'{side}Chain']
    end = a + V((s * 0.012, -0.02, -0.52))
    chain(sh, [a + V((0, 0, 0.02)), a.lerp(end, 0.5) + V((s * 0.012, 0, 0)), end], 0.150, 0.100, 0.021, phase=0)
    band(sh, end + V((0, 0, -0.080)), V((1, 0.3, 0)), 0.076, 0.052, 0.040, 9, 'iron')
    return sh


# ================================================================ belly, hips, legs
def spine_():
    sh = Shape()
    core(sh, V((0, 0.08, 1.26)), V((0, 0.03, 1.66)), 0.255, 0.325, 8, 3)
    for k in range(6):
        a = math.radians(lerp(-205, 25, (k + rng.uniform(0.2, 0.8)) / 6))  # sides and back; the lock covers the front
        radial = V((cos(a), -sin(a), 0))
        top = V((0, 0.07, 1.60 + rng.uniform(-0.04, 0.04))) + radial * 0.34
        low = V((0, 0.09, 1.30 + rng.uniform(-0.06, 0.04))) + radial * 0.30
        if rng.random() < 0.3:
            top, low = low, top
        key(sh, top, low, radial, tone=pick(BACK), r=rng.uniform(0.062, 0.078), s=rng.uniform(0.019, 0.024))
    for k in range(2):  # crosswise in front, under the lock
        x = lerp(-0.18, 0.18, k)
        a_ = V((x - 0.14, -0.19 - 0.02 * (k % 2), 1.33 + 0.10 * (k % 2)))
        b_ = V((x + 0.15, -0.20, 1.43 - 0.09 * (k % 2)))
        key(sh, a_, b_, V((0, -1, 0)), tone=pick(BODY), r=0.064, s=0.019)
    band(sh, V((0, 0.07, 1.43)), V((0, -0.08, 1)), 0.355, 0.086, 0.038, 16, 'black', squash=0.82, side=V((1, 0, 0)))
    return sh


def pelvis():
    sh = Shape()
    lump(sh, (0, 0.09, 1.27), (0.28, 0.20, 0.13), 1, 0.55, color=lambda p: mix(srgb('#271c16'), DEEP, 0.5 + 1.6 * noise.noise(p * 13)))
    band(sh, V((0, 0.09, 1.285)), V((0.04, 0.02, 1)), 0.412, 0.104, 0.050, 18, 'black', squash=0.76, side=V((1, 0, 0)))
    for k in range(7):  # keys that hang from the belt, at the sides and behind
        a = math.radians(lerp(-22, 202, (k + rng.uniform(0.25, 0.75)) / 7))
        top = V((0.44 * cos(a), 0.09 + 0.34 * sin(a), 1.235))
        way = V((cos(a) * 0.16 + rng.uniform(-0.08, 0.08), sin(a) * 0.16, -1)).normalized()
        key(sh, top, top + way * rng.uniform(0.26, 0.44), V((cos(a), sin(a), 0)), tone=pick(BACK if sin(a) > 0.3 else BODY), r=rng.uniform(0.056, 0.076), s=rng.uniform(0.018, 0.023))
    for k, (x, long) in enumerate(((-0.14, 0.36), (-0.048, 0.48), (0.052, 0.42), (0.145, 0.32))):  # the apron in front
        top = V((x, -0.250, 1.21 - 0.01 * (k % 2)))
        key(sh, top, top + V((x * 0.12, -0.02 - 0.015 * (k % 2), -long)), V((0, -1, 0)), tone=pick((('brass', 2), ('old', 2), ('gold', 1))), r=0.060, s=0.019)
    for x in (-0.15, 0.15):
        disc(sh, V((x * 1.9, -0.17, 1.29)), V((x * 2, -1, 0)), 0.082, 0.048, 9, 'old')
    jailers_ring(sh)
    return sh


def jailers_ring(sh):
    """The jailer's own ring at his left side, heavy with great keys."""
    at = V((0.49, -0.27, 1.12))
    normal = V((0.45, -0.9, 0.0)).normalized()
    x, y, z = frame(V((0, 0, -1)), normal)
    loop(sh, at, x, y, z, [(0.135 * cos(i * TAU / 12), 0.135 * sin(i * TAU / 12)) for i in range(12)], 0.026,
         lambda p, lift: metal('gold', p, 51.0, lift - 0.1))
    chain(sh, [V((0.45, -0.22, 1.29)), at + V((0, 0, 0.125))], 0.10, 0.068, 0.014, tone='iron')
    for k in range(4):
        a = lerp(-0.9, 0.9, k / 3)
        d = x * cos(a) + y * sin(a)
        top = at + d * 0.160 + normal * (0.018 * (k % 3 - 1))
        way = (d * 0.55 + V((0, 0, -1))).normalized()
        key(sh, top, top + way * rng.uniform(0.28, 0.40), normal, tone=pick((('brass', 3), ('gold', 1), ('iron', 1))), r=0.052, s=0.017)


def thigh(s, side):
    sh = Shape()
    a, b = PIV[f'{side}Leg'], PIV[f'{side}Shin']
    bundle(sh, a + V((0, 0, 0.03)), b + V((0, 0, 0.0)), 0.188, 0.156, 8, bands=((0.66, 1.12, 0.068),), outer=1, lengths=(0.66, 0.98), r=(0.064, 0.086), s=(0.021, 0.028))
    return sh


def shin(s, side):
    sh = Shape()
    a, b = PIV[f'{side}Shin'], PIV[f'{side}Foot']
    bundle(sh, a + V((0, 0, -0.01)), b + V((0, 0, 0.03)), 0.150, 0.142, 6, bands=((0.88, 1.18, 0.090),), outer=1, r=(0.062, 0.082), s=(0.021, 0.027))
    # a great key strapped down the front of the leg: its bow is the knee
    u = (b - a).normalized()
    out = V((s * 0.20, -1.0, 0.0)).normalized()
    out = (out - u * out.dot(u)).normalized()
    great_key(sh, a + u * 0.020 + out * 0.190, b - u * 0.085 + out * 0.180, out, 'clover' if s > 0 else 'ring', r=0.094, s=0.028, tone='old', side=s, bit_scale=0.95)
    band(sh, a + u * 0.30, u, 0.176, 0.058, 0.034, 10, 'black')
    return sh


def foot(s, side):
    sh = Shape()
    a = PIV[f'{side}Foot']
    lump(sh, a + V((0, -0.02, -0.05)), (0.15, 0.18, 0.098), 1, 0.22)
    for k, (x, long) in enumerate(((-0.12, 0.40), (0.0, 0.46), (0.12, 0.40))):
        top = a + V((x * 0.6, -0.02, -0.065 + 0.012 * (k == 1)))
        tip = V((a.x + x * 1.55, a.y - long, 0.040))
        key(sh, top, tip, V((0, 0.1, 1)), tone=pick((('iron', 3), ('old', 2))), style='oval', r=0.056, s=0.034, bit='B', side=1 if x >= 0 else -1, sides=4)
    top, tip = a + V((0, 0.02, -0.06)), V((a.x + s * 0.02, a.y + 0.21, 0.038))
    key(sh, top, tip, V((0, 0, 1)), tone='iron', r=0.054, s=0.030, bit='A', sides=4)
    for k in range(2):  # crosswise over the instep
        y = a.y + 0.05 - 0.12 * k
        z = 0.155 - 0.030 * k
        p0, p1 = V((a.x - 0.16, y + 0.02, z - 0.045)), V((a.x + 0.16, y - 0.02, z - 0.02))
        if k % 2:
            p0, p1 = p1, p0
        key(sh, p0, p1, V((0, -0.35, 1)), r=0.054, s=0.018)
    band(sh, a + V((0, 0, -0.005)), UP, 0.164, 0.060, 0.034, 12, 'black')
    return sh


def swarm_bunch(variant):
    """A loose bunch of keys, round the origin."""
    sh = Shape()
    if variant == 0:
        loop(sh, V((0, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), UP, [(0.090 * cos(i * TAU / 8), 0.090 * sin(i * TAU / 8)) for i in range(8)], 0.020,
             lambda p, lift: metal('brass', p, 53.0, lift))
        for k in range(6):
            a = math.radians(-100 + 60 * k)
            d = V((cos(a), sin(a), 0))
            top = d * 0.12 + V((0, 0, 0.018 * (k % 3 - 1)))
            key(sh, top, top + d * rng.uniform(0.20, 0.34), UP + d * 0.1, r=0.058, s=0.018)
    else:
        for k, (a, z) in enumerate(((10, -0.05), (75, 0.04), (135, -0.02), (200, 0.05), (265, -0.04), (320, 0.02))):
            a = math.radians(a)
            d = V((cos(a), sin(a), rng.uniform(-0.45, 0.45))).normalized()
            top = V((0, 0, z)) - d * 0.11
            key(sh, top, top + d * rng.uniform(0.26, 0.40), UP, r=0.062, s=0.019)
        chain(sh, [V((-0.17, -0.09, 0.02)), V((0.0, 0.04, 0.07)), V((0.19, 0.08, -0.02))], 0.095, 0.064, 0.013)
    return sh


# ================================================================ nodes
def build():
    shapes = {'pelvis': pelvis(), 'spine': spine_(), 'chest': chest(), 'shackle': shackle(), 'keyhole': keyhole_glow(), 'swag': swag(),
              'tail': tail(), 'crownL': crown('crownL'), 'crownR': crown('crownR'), 'head': head(), 'jaw': jaw(), 'eyes': eyes()}
    for side, s in SIDES:
        shapes[f'{side}Leg'], shapes[f'{side}Shin'], shapes[f'{side}Foot'] = thigh(s, side), shin(s, side), foot(s, side)
        shapes[f'{side}Shoulder'], shapes[f'{side}Arm'], shapes[f'{side}Forearm'] = shoulder(s), upper_arm(s, side), forearm(s, side)
        shapes[f'{side}Hand'], shapes[f'{side}Claws'] = hand(s, side), claws(s, side)
        shapes[f'{side}Chain'] = wrist_chain(s, side)
    bunches = [swarm_bunch(0), swarm_bunch(1)]
    for i in range(SWARM):
        shapes[f'swarm_{i}'] = bunches[i % 2]
    total = sum(shapes[n].triangles() for n in shapes)
    keys = sum(shapes[n].keys for n in shapes)
    print('SHAPES', total, 'triangles drawn,', sum(len(shapes[n].v) for n in shapes if not n.startswith('swarm')) + len(bunches[0].v) + len(bunches[1].v), 'vertices stored,', keys, 'keys')
    print('  ', {n: shapes[n].triangles() for n in ORDER if n in shapes and not n.startswith(('right', 'swarm'))})

    objects = {}
    for name in ORDER:
        if name in shapes:
            objects[name] = shapes[name].object(f'{name}_shape')
    visible = [o for n, o in objects.items() if not n.startswith('swarm') and n not in ('eyes', 'keyhole')]
    bake_ao(visible, 16, 0.24, 0.30, 1.15)
    for i in (0, 1):
        bake_ao([objects[f'swarm_{i}']], 10, 0.10, 0.5, 1.0)
    for i in range(2, SWARM):
        src, dst = objects[f'swarm_{i % 2}'].data.color_attributes['Col'], objects[f'swarm_{i}'].data.color_attributes['Col']
        values = np.empty(len(src.data) * 4, np.float32)
        src.data.foreach_get('color', values)
        dst.data.foreach_set('color', values)

    # what each node is made of, round its own joint: the poses use it to keep things on the floor
    for name in shapes:
        pts = np.array([tuple(v - PIV[name]) for v in shapes[name].v], np.float64)
        LOCAL[name] = pts
    for name in ORDER:
        parent = PARENT[name]
        node(name, PIV[name], [objects[name]] if name in objects else [], parent)


LOCAL = {}


# ================================================================ poses
def rot(x=0.0, y=0.0, z=0.0):
    return turned((x, y, z))


def solve(q):
    """World place and turn of every node. q: off, rot (local), legs and arms (reached for), world (given outright)."""
    W = {}
    off, local, world, legs, arms = q.get('off', {}), q.get('rot', {}), q.get('world', {}), q.get('legs', {}), q.get('arms', {})
    for name in ORDER:
        if name in W:
            continue
        if name in world:
            W[name] = world[name]
            continue
        parent = PARENT[name]
        if parent is None:
            W[name] = (PIV[name] + off.get(name, V0), local.get(name, I3))
            continue
        pp, rp = W[parent]
        pos = pp + rp @ (PIV[name] - PIV[parent] + off.get(name, V0))
        if name in legs:
            target, foot_turn, pole = legs[name]
            side = name[:-3]
            a, b, c = PIV[name], PIV[f'{side}Shin'], PIV[f'{side}Foot']
            r1, r2 = reach(pos, a, b, c, target, pole, name)
            W[name] = (pos, r1)
            knee = pos + r1 @ (b - a)
            W[f'{side}Shin'] = (knee, r2)
            W[f'{side}Foot'] = (knee + r2 @ (c - b), foot_turn)
            continue
        if name in arms:
            target, hand_turn, pole = arms[name]
            side = name[:-3]
            a, b, c = PIV[name], PIV[f'{side}Forearm'], PIV[f'{side}Hand']
            r1, r2 = reach(pos, a, b, c, target, pole, name)
            W[name] = (pos, r1)
            elbow = pos + r1 @ (b - a)
            W[f'{side}Forearm'] = (elbow, r2)
            W[f'{side}Hand'] = (elbow + r2 @ (c - b), hand_turn if hand_turn is not None else r2)
            continue
        W[name] = (pos, rp @ local.get(name, I3))
    return W


def channels(W, angles, scales=None, only=None):
    """From world places back to what each node is keyed with."""
    out = {}
    for name in ORDER:
        if only is not None and name not in only:
            continue
        pos, turn = W[name]
        parent = PARENT[name]
        if parent is None:
            at, local = pos - PIV[name], turn
        else:
            pp, rp = W[parent]
            back = rp.transposed()
            at = back @ (pos - pp) - (PIV[name] - PIV[parent])
            local = back @ turn
        k = scales.get(name, 1.0) if scales else 1.0
        out[name] = {'l': tuple(at), 'r': angles(name, local), 's': (k, k, k)}
    return out


STAND = dict(hips=(0.0, 0.0, -0.035), pelvis=(0, 0, 0), spine=(3, 0, 0), chest=(4, 0, 0), head=(-4, 0, 0), head_off=(0, 0, 0), jaw=(5,),
             arm_l=(-5, 4, 0), fore_l=(-13, 0, 0), hand_l=(-4, 0, 0), claws_l=(6,),
             arm_r=(-5, 4, 0), fore_r=(-13, 0, 0), hand_r=(-4, 0, 0), claws_r=(6,),
             foot_l=(0.44, 0.02, 0.17, 0, 8), foot_r=(-0.44, 0.12, 0.17, 0, 8))


def body_pose(p):
    q = {'off': {'pelvis': V(p['hips']), 'head': V(p['head_off'])}, 'rot': {}, 'legs': {}, 'arms': {}}
    r = q['rot']
    for name in ('pelvis', 'spine', 'chest', 'head'):
        r[name] = rot(*p[name])
    r['jaw'] = rot(p['jaw'][0], 0, 0)
    for side, s in SIDES:
        k = side[0]
        pitch, out, twist = p[f'arm_{k}']
        r[f'{side}Arm'] = rot(pitch, -s * out, -s * twist)
        r[f'{side}Forearm'] = rot(*p[f'fore_{k}'])
        pitch, out, twist = p[f'hand_{k}']
        r[f'{side}Hand'] = rot(pitch, -s * out, -s * twist)
        opening = p[f'claws_{k}'][0]
        r[f'{side}Claws'] = rot(opening, 0, 0)
        x, y, z, pitch, yaw = p[f'foot_{k}']
        z = max(z, 0.004 - min(spin_x(v, pitch).z for v in (HEEL, BALL, TOE)))
        q['legs'][f'{side}Leg'] = (V((x, y, z)), rot(pitch, 0, s * yaw), V((0.16 * s, -1, 0)))
    return q


# the sole, seen from the ankle: heel, ball and the point of the long toe
HEEL, BALL, TOE = V((0, 0.20, -0.165)), V((0, -0.22, -0.172)), V((0, -0.46, -0.164))


def spin_x(p, degrees):
    return Matrix.Rotation(math.radians(degrees), 3, 'X') @ p


def on_floor(y, pitch):
    """(y, z) of the ankle when the foot stands where its flat sole would have the ankle at y, rolled on its heel or ball."""
    e = HEEL if pitch < 0 else BALL
    q = spin_x(e, pitch)
    ay, az = y + e.y - q.y, 0.005 - q.z
    low = min(az + spin_x(v, pitch).z for v in (HEEL, BALL, TOE))
    if low < 0:
        az -= low
    return ay, az


# ---------------------------------------------------------------- run
RUN_TIME = 2.0 / 3.0
SPEED = 7.92
STRIDE = SPEED * RUN_TIME     # metres of one loop: 5.28
DUTY = 0.25                   # share of the loop in which one foot is on the ground


def run_foot(f):
    """(y, z, pitch) of an ankle, f the share of the loop since this foot struck."""
    y0 = -0.56
    y1 = y0 + STRIDE * DUTY
    if f <= DUTY:
        u = f / DUTY
        pitch = -9 * (1 - ease(u, 0.0, 0.30)) + 40 * ease(u, 0.52, 1.0)
        y, z = on_floor(y0 + (y1 - y0) * u, pitch)
        return y, z, pitch
    k = (f - DUTY) / (1 - DUTY)
    ay, az = on_floor(y1, 40)
    by, bz = on_floor(y0, -9)
    m = STRIDE * (1 - DUTY) * 0.36
    h0, h1, h2, h3 = 2 * k ** 3 - 3 * k * k + 1, k ** 3 - 2 * k * k + k, -2 * k ** 3 + 3 * k * k, k ** 3 - k * k
    y = h0 * ay + h1 * m + h2 * by + h3 * m
    pitch = lerp(40, -9, ease(k, 0.30, 0.92)) + 36 * sin(math.pi * clamp(k / 0.62))
    z = lerp(az, bz, ease(k)) + 0.50 * sin(math.pi * clamp(k ** 0.80)) ** 1.1
    low = min(spin_x(v, pitch).z for v in (HEEL, BALL, TOE))
    return y, max(z, 0.005 - low), pitch


def footfall(p):
    """1 just after a foot strikes, dying away (twice in a loop)."""
    f = (p % 0.5) / 0.5
    return math.exp(-((f - 0.10) / 0.16) ** 2) + math.exp(-((f - 1.10) / 0.16) ** 2)


def run_params(t):
    p = (t / RUN_TIME) % 1.0
    a = p * TAU
    two = 2 * TAU * (p - DUTY / 2)        # two footfalls: 0 where he is lowest
    one = TAU * (p - DUTY / 2)            # 0 while the left foot bears him
    bob = -0.125 - 0.085 * cos(two)
    q = dict(hips=(0.052 * cos(one), -0.05, bob), pelvis=(8, 4.5 * cos(one), -6.0 * cos(a)),
             spine=(14 + 4.0 * cos(two), 0, 4.0 * cos(a)), chest=(11 + 6.0 * cos(two - 0.7), -4.5 * cos(one), 7.0 * cos(a)),
             head=(-27 - 9.0 * cos(two - 1.4), 6.0 * sin(a), -9.0 * cos(a)), head_off=(0, -0.035 - 0.022 * cos(two - 1.0), -0.01),
             jaw=(17 + 17 * footfall(p - 0.04),))
    for k, ph in (('l', 0.5), ('r', 0.0)):
        c = cos(TAU * (p - ph))          # 1: this arm is thrown forward
        lag = cos(TAU * (p - ph) - 0.9)
        forward, back = max(0.0, c), max(0.0, -c)
        q[f'arm_{k}'] = (-20 - 70 * c + 6 * back, -5.2 + 2.2 * back, 7.0 * forward)
        passing = 1 - abs(c)             # 1: the arm swings under him, where the elbow folds and the claws clear the floor
        q[f'fore_{k}'] = (-30 - 34 * max(0.0, lag) - 6 * back - 42 * passing ** 1.5, 0, 0)
        q[f'hand_{k}'] = (-10 - 16 * sin(TAU * (p - ph) - 0.6) - 16 * passing, 0, 0)
        q[f'claws_{k}'] = (8 + 26 * max(0.0, cos(TAU * (p - ph) - 0.3)),)
        y, z, pitch = run_foot(p if k == 'l' else (p - 0.5) % 1.0)
        q[f'foot_{k}'] = ((0.37 if k == 'l' else -0.37), y, z, pitch, 5)
    return q


def run_pose(t):
    p = (t / RUN_TIME) % 1.0
    q = body_pose(run_params(t))
    two = 2 * TAU * (p - DUTY / 2)
    q['rot']['shackle'] = rot(2.4 * cos(two - 1.8), 1.6 * sin(TAU * p), 0)
    q['rot']['swag'] = rot(12 + 12 * cos(two - 2.1), 0, 0)
    q['rot']['leftShoulder'] = rot(0, -2.5 * cos(two - 1.2), 0)
    q['rot']['rightShoulder'] = rot(0, 2.5 * cos(two - 1.2), 0)
    q['rot']['crownL'] = rot(3.6 * cos(two - 2.0), -3.0 * cos(two - 1.6), 2.0 * sin(TAU * p))
    q['rot']['crownR'] = rot(3.6 * cos(two - 2.3), 3.0 * cos(two - 1.9), 2.0 * sin(TAU * p))
    return q


# ---------------------------------------------------------------- rattle
RATTLE_TIME = 1.2
SURGES = ((0.10, 1.0), (0.50, 0.66), (0.82, 0.90))


def surge(t):
    total = 0.0
    for at, amount in SURGES:
        d = (t - at + 0.6) % RATTLE_TIME - 0.6
        total += amount * math.exp(-((d if d > 0 else d * 1.2) / 0.12) ** 2)
    return total


def wave(t, cycles, phase=0.0):
    return sin(TAU * cycles * t / RATTLE_TIME + phase)


def rattle_params(t):
    s = surge(t)
    # Hunched and pushing: it keeps his keyhole where the ending hangs its sign (keyRunMethods.js: 1.57 m up, 0.58 m out).
    q = dict(hips=(0.030 * wave(t, 9), -0.08 - 0.05 * s, -0.130 - 0.015 * s), pelvis=(-1 + 3 * s, 2.0 * wave(t, 7), 4.0 * wave(t, 3)),
             spine=(4.5 + 5 * s + 2.0 * wave(t, 13), 0, 3.5 * wave(t, 5)), chest=(3 + 7 * s + 2.4 * wave(t, 17), 4.0 * wave(t, 11), 3.5 * wave(t, 9, 1.0)),
             head=(3 - 26 * s + 5 * wave(t, 13, 1.0), 12 * wave(t, 7, 2.0), 26 * wave(t, 3) + 8 * wave(t, 17)), head_off=(0, -0.035 - 0.070 * s, 0.01 * s),
             jaw=(clamp(9 + 24 * s + 12 * wave(t, 11), 0, 36),))
    for k, ph in (('l', 0.0), ('r', 2.1)):
        q[f'arm_{k}'] = (40 - 50 * s + 5.0 * wave(t, 13, ph), 1.0 - 3 * s + 1.5 * wave(t, 11, ph), 0)
        q[f'fore_{k}'] = (-48 - 36 * s + 7 * wave(t, 17, ph), 0, 0)
        q[f'hand_{k}'] = (-10 + 10 * wave(t, 15, ph), 0, 0)
        q[f'claws_{k}'] = (10 + 32 * wave(t, 5, ph),)
    q['foot_l'] = (0.45, -0.36, 0.17, 0, 10)
    q['foot_r'] = (-0.46, 0.44, 0.20, 12, 14)
    return q


def rattle_pose(t):
    q = body_pose(rattle_params(t))
    s = surge(t)
    q['rot']['shackle'] = rot(4.5 * wave(t, 15) + 3.0 * s, 5.0 * wave(t, 19, 1.0), 0)
    q['rot']['swag'] = rot(13 * wave(t, 5, 0.6) + 14 * s - 5, 0, 0)
    q['rot']['leftShoulder'] = rot(6 * s, 5.5 * wave(t, 17), 3.0 * wave(t, 11))
    q['rot']['rightShoulder'] = rot(6 * s, -5.5 * wave(t, 17, 1.3), -3.0 * wave(t, 11, 2.0))
    q['rot']['crownL'] = rot(6 * wave(t, 17, 0.5) * (0.4 + s), -4 * wave(t, 13), 3 * wave(t, 19))
    q['rot']['crownR'] = rot(6 * wave(t, 17, 2.4) * (0.4 + s), 4 * wave(t, 13, 1.0), -3 * wave(t, 19, 2.0))
    return q


def rattle_scales(t):
    return {'eyes': 1.10 + 0.20 * wave(t, 9) * (0.5 + 0.5 * surge(t)), 'keyhole': 1.02 + 0.10 * wave(t, 7) + 0.10 * surge(t)}


# ---------------------------------------------------------------- grab
GRAB_TIME = 0.85
grab_line = between([
    (0.00, {'py': (0.26,), 'pz': (-0.14,), 'spine': (9,), 'chest': (2,), 'nod': (-10,), 'thrust': (0, -0.04, 0), 'jaw': (12,), 'wrist': (0.98, -0.30, 2.04), 'aim': (0.35, -0.55, 0.75), 'open': (22,), 'lead': (0.44, -0.10, 0.17, 0), 'back': (-0.44, 0.52, 0.19, 10), 'roll': (0,)}),
    (0.11, {'py': (0.18,), 'pz': (-0.05,), 'spine': (-2,), 'chest': (-8,), 'nod': (2,), 'thrust': (0, 0.03, 0.02), 'jaw': (26,), 'wrist': (1.18, -0.40, 2.62), 'aim': (0.42, -0.68, 0.60), 'open': (34,), 'lead': (0.45, -0.26, 0.30, -6)}),
    (0.25, {'py': (0.00,), 'pz': (0.0,), 'spine': (0,), 'chest': (-3,), 'nod': (-2,), 'thrust': (0, 0.0, 0.02), 'jaw': (46,), 'wrist': (1.12, -0.62, 2.64), 'aim': (-0.10, -0.96, 0.26), 'open': (22,), 'lead': (0.46, -0.40, 0.17, 0), 'back': (-0.46, 0.38, 0.30, 28)}),
    (0.40, {'py': (-0.06,), 'pz': (0.03,), 'spine': (2,), 'chest': (0,), 'nod': (-7,), 'thrust': (0, -0.03, 0.02), 'jaw': (52,), 'wrist': (1.20, -0.72, 2.52), 'aim': (-0.40, -0.91, 0.08), 'open': (8,), 'roll': (7,)}),
    (0.55, {'py': (-0.08,), 'spine': (4,), 'nod': (-10,), 'thrust': (0, -0.06, 0.01), 'jaw': (6,), 'wrist': (1.19, -0.80, 2.46), 'aim': (-0.62, -0.78, 0.0), 'open': (-4,), 'roll': (12,)}),
    (0.69, {'py': (-0.08,), 'spine': (3,), 'nod': (-4,), 'thrust': (0, -0.04, 0.0), 'jaw': (44,), 'wrist': (1.18, -0.82, 2.45), 'aim': (-0.66, -0.75, -0.02), 'open': (-8,), 'roll': (-8,)}),
    (0.85, {'py': (-0.10,), 'pz': (0.02,), 'spine': (5,), 'chest': (1,), 'nod': (-9,), 'thrust': (0, -0.07, 0.0), 'jaw': (38,), 'wrist': (1.16, -0.84, 2.44), 'aim': (-0.70, -0.71, -0.03), 'open': (-10,), 'roll': (-4,)})])


def grab_pose(t):
    g = grab_line(t)
    hold = ease(t, 0.38, 0.50)
    j = lambda f, ph: sin(t * f + ph)
    q = dict(STAND)
    q.update(hips=(0.012 * hold * j(71, 0), g['py'][0], g['pz'][0]), pelvis=(3, 0, 0), spine=(g['spine'][0] + 0.8 * hold * j(63, 1), 0, 0),
             chest=(g['chest'][0] + 1.1 * hold * j(83, 2), 0, 0), head=(g['nod'][0] + 1.6 * hold * j(57, 0), g['roll'][0] + 2.0 * hold * j(47, 1), 2.6 * hold * j(39, 2)),
             head_off=g['thrust'], jaw=(max(0.0, g['jaw'][0] + 2.0 * hold * j(91, 0)),), foot_l=(*g['lead'], 8), foot_r=(*g['back'], 10), claws_l=g['open'], claws_r=g['open'])
    q = body_pose(q)
    for side, s in SIDES:
        wx, wy, wz = g['wrist']
        ax, ay, az = g['aim']
        target = V((s * wx + 0.012 * hold * j(67, s), wy + 0.012 * hold * j(59, s + 1), wz + 0.014 * hold * j(73, s + 2)))
        way = V((s * ax, ay, az)).normalized()
        curl = V((-s * 0.75, 0.0, -0.75))  # seen from where you stand: two hands at the edges, four keys each, hooking round past your ears
        curl = (curl - way * curl.dot(way)).normalized()
        turn = axes(way, curl) @ axes(V((0, 0, -1)), V((0, -1, 0))).transposed()
        q['arms'][f'{side}Arm'] = (target, turn, V((s * 1.0, 0.30, -0.55)))
    q['rot']['shackle'] = rot(2.5 * hold * j(77, 0), 2.0 * hold * j(89, 1), 0)
    q['rot']['swag'] = rot(30 * ease(t, 0.10, 0.30) - 22 * ease(t, 0.30, 0.60) + 6 * hold * j(33, 0), 0, 0)
    flare = ease(t, 0.10, 0.35)
    q['rot']['crownL'] = rot(-8 * flare + 2.0 * hold * j(79, 0), 8 * flare, 0)
    q['rot']['crownR'] = rot(-8 * flare + 2.0 * hold * j(87, 1), -8 * flare, 0)
    return q


def grab_scales(t):
    return {'eyes': 1.0 + 0.28 * ease(t, 0.15, 0.40) + 0.08 * sin(t * 61), 'keyhole': 1.0 + 0.2 * ease(t, 0.2, 0.4)}


# ---------------------------------------------------------------- loose things that swing by themselves
DANGLE = {'tail': V((0.0, 0.28, -0.62)), 'leftChain': V((0.01, -0.01, -0.36)), 'rightChain': V((-0.01, -0.01, -0.36))}
FEEL = {'tail': (16.0, 3.0, 45), 'leftChain': (2.5, 5.5, 160), 'rightChain': (2.5, 5.5, 160)}


def dangle(pose_at, seconds, frames_, loop_, wind, laps=5, sub=8, lead=0.5, calm=1.0):
    """Weights on short chains, run through the clip. Gives {node: [(place, turn)] for every picture}."""
    total = frames_ * sub
    h = seconds / total
    base = [solve(pose_at(seconds * i / total)) for i in range(total + 1)]
    states, out = {}, {}
    for name in DANGLE:
        parent = PARENT[name]
        stiff, damp, most = FEEL[name]
        damp = damp * calm
        arm_ = DANGLE[name]
        length, bdir = arm_.length, arm_.normalized()

        def parent_at(i):
            return states[parent][i] if parent in states else base[i][parent]

        def hang_from(i):
            pp, rp = parent_at(i)
            return pp + rp @ (PIV[name] - PIV[parent]), rp
        p0, r0 = hang_from(0)
        m = p0 + (r0 @ bdir).lerp(V((0, 0, -1)), 0.5).normalized() * length
        before = m.copy()
        line = [None] * (total + 1)
        first = 0 if loop_ else -int(lead / h)
        for lap in range(laps if loop_ else 1):
            last = lap == laps - 1 or not loop_
            for i in range(first, total + 1 if last else total):
                j = max(0, i)
                p, rp = hang_from(j)
                rest = (rp @ bdir).normalized()
                acc = V((0, 0, -9.8)) + wind + (p + rest * length - m) * stiff
                new = m + (m - before) * max(0.0, 1 - damp * h) + acc * h * h
                if name.endswith('Chain'):  # it may not swing out sideways, nor in through his arm
                    s_ = 1 if name.startswith('left') else -1
                    new.x = s_ * clamp(s_ * new.x, s_ * p.x - 0.07, s_ * p.x + 0.0)
                d = (new - p).normalized()
                angle = d.angle(rest, 0.0)
                if angle > math.radians(most):
                    d = rest.slerp(d, math.radians(most) / angle)
                new = p + d * length
                if name.endswith('Chain') and new.z < 0.10:  # its iron scrapes the floor, never goes under it
                    new.z = 0.10
                    d = (new - p).normalized()
                    new = p + d * length
                before, m = m, new
                if last and i >= 0:
                    line[j] = (p, rest.rotation_difference(d).to_matrix() @ rp)
        if loop_:  # a chain never swings quite the same twice: what is left over is spread over the whole loop, so it closes
            drift = (line[0][1] @ line[total][1].transposed()).to_quaternion()
            still = I3.to_quaternion()
            line = [(p, still.slerp(drift, i / total).to_matrix() @ turn) for i, (p, turn) in enumerate(line)]
            line[total] = line[0]
        states[name] = line
        out[name] = [line[i * sub] for i in range(frames_ + 1)]
    return out


def swinging(pose_at, seconds, loop_, wind, scales=None, calm=1.0):
    """A clip of a pose with its loose things swinging."""
    frames_ = math.ceil(seconds * moves.FPS - 1e-6)
    loose = dangle(pose_at, seconds, frames_, loop_, wind, calm=calm)

    def at(t, angles):
        i = min(frames_, round(t / seconds * frames_))
        q = pose_at(t)
        q['world'] = {name: loose[name][i] for name in DANGLE}
        W = solve(q)
        for name in DANGLE:  # each hangs from where its parent is in this very picture
            parent = PARENT[name]
            pp, rp = W[parent]
            W[name] = (pp + rp @ (PIV[name] - PIV[parent]), W[name][1])
        return channels(W, angles, scales(t) if scales else None, only=BODY_NODES)
    return at


BODY_NODES = [n for n in ORDER if not n.startswith('swarm')]


# ---------------------------------------------------------------- gather and banish: every piece on its own way
def low_of(name, turn):
    """How far below its joint the lowest point of a node lies when turned so."""
    pts = LOCAL[name]
    return float((pts @ np.array(turn).T)[:, 2].min())


def flat(name, yaw, tip_=0.0):
    """A turn that lays a piece on its flattest side."""
    pts = LOCAL[name] - LOCAL[name].mean(axis=0)
    _, vectors = np.linalg.eigh(np.cov(pts.T))
    thin = Vector(vectors[:, 0].tolist()).normalized()
    if thin.z < 0:
        thin = -thin
    turn = thin.rotation_difference(UP).to_matrix()
    return rot(tip_, 0, yaw) @ turn


def lying(name, x, y, turn, lift=0.0):
    return V((x, y, max(0.0, -low_of(name, turn)) + lift)), turn


def ease_back(u, over=1.15):
    u = clamp(u)
    return 1 + (over + 1) * (u - 1) ** 3 + over * (u - 1) ** 2


def between_turns(a, b, t):
    return a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix()


def off_floor(name, pos, turn, give=0.0):
    need = -low_of(name, turn) - give
    return (V((pos.x, pos.y, need)), turn) if pos.z < need else (pos, turn)


# where everything lies in the heap he rises out of: x, y, how high on the others, yaw
HEAP = {
    'pelvis': (0.05, 0.12, 0.0, 30), 'chest': (-0.02, -0.14, 0.20, 8), 'spine': (-0.34, 0.26, 0.04, 100), 'shackle': (-0.50, -0.40, 0.06, 75),
    'head': (0.50, -0.36, 0.08, -40), 'jaw': (0.20, -0.78, 0.02, 55), 'swag': (0.10, -0.46, 0.14, -15),
    'leftShoulder': (0.62, 0.16, 0.06, 40), 'rightShoulder': (-0.66, 0.02, 0.08, -50), 'leftArm': (0.44, 0.50, 0.03, 120), 'rightArm': (-0.30, -0.58, 0.03, 20),
    'leftForearm': (0.20, -0.62, 0.07, -70), 'rightForearm': (-0.66, 0.46, 0.0, 200), 'leftHand': (0.86, -0.10, 0.0, 15), 'rightHand': (-0.88, -0.24, 0.0, 160),
    'leftClaws': (0.70, -0.62, 0.0, 60), 'rightClaws': (-0.74, -0.62, 0.02, -100),
    'leftLeg': (0.34, 0.26, 0.08, 75), 'rightLeg': (-0.40, 0.12, 0.10, -65), 'leftShin': (0.14, 0.60, 0.0, 10), 'rightShin': (-0.12, 0.62, 0.02, 165),
    'leftFoot': (0.66, 0.56, 0.0, 130), 'rightFoot': (-0.56, 0.70, 0.0, -120),
    'tail': (0.80, 0.34, 0.0, 70), 'leftChain': (0.98, -0.42, 0.0, 30), 'rightChain': (-0.96, -0.50, 0.0, -30)}
# when each piece leaps and when it is in its place: from the ground up
FLIGHT = {
    'leftFoot': (0.40, 0.76, 0.40, 0), 'rightFoot': (0.48, 0.84, 0.40, 0), 'leftShin': (0.56, 0.96, 0.55, 0), 'rightShin': (0.63, 1.03, 0.55, 0),
    'leftLeg': (0.72, 1.13, 0.60, 0), 'rightLeg': (0.80, 1.20, 0.60, 0), 'pelvis': (0.93, 1.36, 0.45, 0), 'spine': (1.05, 1.50, 0.60, 0),
    'chest': (1.22, 1.84, 0.50, 0), 'swag': (1.86, 2.24, 0.80, 1),
    'leftShoulder': (1.62, 2.02, 0.75, 1), 'rightShoulder': (1.70, 2.10, 0.75, -1), 'leftArm': (1.72, 2.14, 0.60, 0), 'rightArm': (1.79, 2.21, 0.60, 0),
    'leftForearm': (1.85, 2.26, 0.70, 0), 'rightForearm': (1.91, 2.32, 0.70, 0), 'leftHand': (1.94, 2.36, 0.90, 1), 'rightHand': (1.99, 2.41, 0.90, -1),
    'leftClaws': (2.02, 2.46, 1.00, -1), 'rightClaws': (2.06, 2.50, 1.00, 1),
    'tail': (1.80, 2.32, 0.55, 1), 'leftChain': (2.18, 2.64, 0.60, 1), 'rightChain': (2.24, 2.70, 0.60, -1), 'head': (2.02, 2.46, 0.85, 1), 'jaw': (2.20, 2.60, 0.75, -1),
    'shackle': (1.96, 2.46, 0.75, -1)}
# the great keys come out of the walls and stab into him: where from, when, and how often they turn on the way
FROM_WALL = {'crownL': ((4.9, -0.9, 2.3), 2.20, 2.56, 1), 'crownR': ((-4.9, -0.2, 1.7), 2.36, 2.72, -1)}
SLAM = (2.62, 2.72)
LIGHT = {f'{side}{part}' for side, _ in SIDES for part in ('Claws', 'Hand', 'Chain')} | {'head', 'jaw', 'swag'}

ready_line = between([
    (0.00, {**STAND, 'spine': (6, 0, 0), 'chest': (9, 0, 0), 'head': (12, 0, 0), 'arm_l': (-10, 2, 0), 'arm_r': (-10, 2, 0), 'jaw': (0,)}),
    (2.52, {}),
    (2.62, {'chest': (2, 0, 0), 'spine': (1, 0, 0), 'head': (16, 0, 0)}),
    (2.74, {'hips': (0.0, 0.0, -0.11), 'chest': (16, 0, 0), 'spine': (10, 0, 0), 'head': (18, 0, 0), 'jaw': (0,), 'arm_l': (-14, 6, 0), 'arm_r': (-14, 6, 0), 'fore_l': (-40, 0, 0), 'fore_r': (-40, 0, 0)}),
    (2.90, {'hips': (0.0, -0.02, -0.01), 'chest': (-13, 0, 0), 'spine': (-5, 0, 0), 'head': (-30, 0, 11), 'arm_l': (-42, 27, 0), 'arm_r': (-42, 27, 0),
            'fore_l': (-62, 0, 0), 'fore_r': (-62, 0, 0), 'claws_l': (40,), 'claws_r': (40,), 'jaw': (54,)}),
    (3.01, {'head': (-27, 0, -10), 'jaw': (50,), 'arm_l': (-36, 22, 0), 'arm_r': (-36, 22, 0)}),
    (3.20, {**STAND})])


def shackle_open(pose_, amount, swing_):
    """The shackle drawn up out of the lock and swung round on its left leg."""
    pos, turn = pose_
    axis = PAD.to_3x3() @ (Matrix.Rotation(math.radians(-16), 3, 'X') @ V((0, 0, 1)))
    axis.normalize()
    return pos + axis * 0.20 * amount, Matrix.Rotation(math.radians(swing_), 3, axis) @ turn


HEAP_TURNS = {}


def heap_pose(name):
    if name not in HEAP_TURNS:
        x, y, lift, yaw = HEAP[name]
        if name == 'chest':
            turn = rot(0, 0, yaw) @ rot(-84, 0, 0)        # on its back, face up
        elif name == 'head':
            turn = rot(0, 0, yaw) @ rot(0, 82, 0)
        elif name == 'jaw':
            turn = rot(0, 0, yaw) @ rot(172, 0, 0)        # upside down, its teeth on the boards
        else:
            turn = flat(name, yaw)
        HEAP_TURNS[name] = lying(name, x, y, turn, lift)
    return HEAP_TURNS[name]


# loose bunches: each makes its flights one after another: (from (None: out of the heap), when, until, into which part)
SWARMS = [
    [(None, 0.30, 1.05, 'pelvis'), ((-4.9, 0.6, 2.9), 1.40, 2.06, 'leftShoulder')],
    [(None, 0.62, 1.42, 'spine'), ((4.9, -2.2, 0.9), 1.62, 2.30, 'leftForearm')],
    [((-4.9, -1.4, 1.9), 0.34, 1.32, 'spine'), ((4.9, 1.2, 3.1), 1.48, 2.18, 'rightForearm')],
    [((4.9, -0.6, 2.4), 0.66, 1.66, 'chest'), ((-4.9, -2.6, 0.8), 1.86, 2.52, 'rightShoulder')],
    [((-4.9, -3.0, 1.3), 1.02, 1.94, 'chest'), ((4.9, -1.6, 2.7), 2.04, 2.66, 'head')]]
HEAP_SPOT = [(0.30, -0.42), (-0.55, 0.36)]


def flight(i, t, stand, shake):
    """Where loose bunch i is at t, its turn and how big it is (nothing between its flights)."""
    name = f'swarm_{i}'
    seed = i * 1.7
    last = None
    for n, (far, leaves, lands, into) in enumerate(SWARMS[i]):
        if far is None:
            start_ = V((HEAP_SPOT[i][0], HEAP_SPOT[i][1], 0.09 + 0.05 * (i % 2)))
            start_turn = rot(6 * sin(seed), 8 * cos(seed), 70 * i)
        else:
            start_ = V(far)
            start_turn = rot(70 * sin(seed + n), 40, 110 * i + 80 * n)
        if t > lands:
            continue
        if t < leaves:
            if far is None:  # jumping about in the heap until its turn
                jig = shake * ease(t, leaves - 0.3, leaves)
                pos = start_ + V((0, 0, max(0.0, sin(t * 29 + seed * 5)) ** 3 * 0.06 * jig))
                return (V((pos.x, pos.y, max(pos.z, -low_of(name, start_turn)))), rot(8 * jig * sin(t * 33 + seed), 0, 0) @ start_turn), 1.0
            return (start_, start_turn), 0.001
        goal = stand[into][0] + V((0.12 * sin(seed * 3 + n), -0.10, 0.10 * cos(seed * 2 + n)))
        u = clamp((t - leaves) / (lands - leaves))
        k = u * u * (3 - 2 * u) if far is None else 0.30 * u + 0.70 * u * u
        pos = start_.lerp(goal, k)
        swirl = sin(math.pi * u)
        pos = pos + V((0.45 * swirl * sin(u * 7 + seed), 0.45 * swirl * cos(u * 7 + seed) - (0.3 * swirl if far is None else 0), (0.9 if far is None else 0.55) * swirl))
        turn = rot(620 * u * (1 if (i + n) % 2 else -1), 360 * u, 0) @ start_turn
        if far is None:
            size = 1.0 - ease(u, 0.82, 1.0)
            if u < 0.5:
                pos = V((pos.x, pos.y, max(pos.z, -low_of(name, turn))))
        else:
            size = ease(u, 0.0, 0.10) * (1.0 - ease(u, 0.86, 1.0))
        return (pos, turn), max(0.001, size)
    far, leaves, lands, into = SWARMS[i][-1]
    return (stand[into][0].copy(), I3), 0.001


def gather_at(t, angles):
    stand = solve(body_pose(ready_line(t)))
    world, scales = {}, {}
    shake = ease(t, 0.0, 0.30)
    for name in BODY_NODES:
        if name not in FLIGHT:
            continue
        leaves, lands, arc, turns_ = FLIGHT[name]
        h_pos, h_turn = heap_pose(name)
        goal_pos, goal_turn = stand[name]
        seed = (ORDER.index(name) * 2.39996) % TAU
        if t <= leaves:
            # it jingles where it lies, harder as its turn comes
            if name in LIGHT:
                near = shake * (0.35 + 0.65 * ease(t, leaves - 0.45, leaves))
                hop = max(0.0, sin(t * 15 + seed * 3)) ** 3 * 0.070 * near
                wob = rot(6.0 * near * sin(t * 19 + seed), 6.0 * near * sin(t * 17 + seed * 2), 3.0 * near * sin(t * 13 + seed))
                pos, turn = h_pos + V((0.014 * near * sin(t * 21 + seed), 0.014 * near * cos(t * 18 + seed), hop)), wob @ h_turn
            else:  # a heavy piece only stirs just before it goes
                near = ease(t, leaves - 0.30, leaves)
                pos, turn = h_pos + V((0, 0, 0.030 * near)), rot(4.0 * near * sin(t * 16 + seed), 3.0 * near * cos(t * 14 + seed), 0) @ h_turn
        elif t < lands:
            u = (t - leaves) / (lands - leaves)
            e = ease(u)
            pos = h_pos.lerp(goal_pos, ease_back(u, 0.9) if name == 'chest' else e)
            pos = pos + V((0, 0, arc * sin(math.pi * u) * (1 - 0.35 * u)))
            side = V((-(goal_pos.y - h_pos.y), goal_pos.x - h_pos.x, 0))
            side = side.normalized() if side.length > 1e-3 else V((1, 0, 0))
            pos += side * 0.34 * turns_ * sin(math.pi * u)
            axis = V((cos(seed), sin(seed), 0.6)).normalized()
            turn = Matrix.Rotation(math.radians(360 * turns_ * (1 - ease(u, 0.0, 0.92))), 3, axis) @ between_turns(h_turn, goal_turn, e) if turns_ else between_turns(h_turn, goal_turn, e)
        else:
            after = t - lands
            ring_ = math.exp(-after * 13) * sin(after * 44)
            pos = goal_pos + V((0, 0, -0.035 * ring_ if name != 'leftFoot' and name != 'rightFoot' else 0.0))
            turn = goal_turn @ rot(3.5 * ring_ * sin(seed), 3.5 * ring_ * cos(seed), 0) if not name.endswith('Foot') else goal_turn
        if name == 'shackle':
            if lands <= t:
                k = 1.0 - ease(t, SLAM[0], SLAM[1]) ** 2
                pos, turn = shackle_open(stand[name], k, 62 * ease(k, 0.0, 0.7))
                if t > SLAM[1]:
                    after = t - SLAM[1]
                    pos = pos + V((0, 0, 0.022 * math.exp(-after * 16) * sin(after * 60)))
            elif t > leaves:
                u = (t - leaves) / (lands - leaves)
                goal_pos, goal_turn = shackle_open(stand[name], 1.0, 62)
                pos = h_pos.lerp(goal_pos, ease(u)) + V((0, 0, arc * sin(math.pi * u)))
                turn = between_turns(h_turn, goal_turn, ease(u))
        if t < lands:
            pos, turn = off_floor(name, pos, turn, 0.01)
        world[name] = (pos, turn)

    # the great keys: out of the walls, spinning, and in
    for name, (far, leaves, lands, turns_) in FROM_WALL.items():
        goal_pos, goal_turn = stand[name]
        out = (PIV[name] - PC).normalized()
        u = clamp((t - leaves) / (lands - leaves))
        pos = V(far).lerp(goal_pos, u * u * (3 - 2 * u) * 0.35 + 0.65 * u * u) + V((0, 0, 0.45 * sin(math.pi * u)))
        turn = Matrix.Rotation(math.radians(360 * turns_ * (1 - u) ** 1.5), 3, V((0.25, 1.0, 0.15)).normalized()) @ goal_turn
        if t >= lands:
            after = t - lands
            ring_ = math.exp(-after * 10) * sin(after * 38)
            pos, turn = goal_pos - out * 0.05 * ring_, goal_turn @ rot(6 * ring_, 7 * ring_, 0)
        world[name] = (pos, turn)
        scales[name] = 0.001 if t <= leaves else max(0.001, ease(u, 0.0, 0.12))

    # his eyes and the lock light up once the shackle has slammed home
    scales['eyes'] = 0.001 if t < 2.73 else 1.0 * ease(t, 2.73, 2.80) + 0.75 * bell(t - 2.86, 0.07) + 0.001
    scales['keyhole'] = 0.001 if t < 2.75 else ease(t, 2.75, 2.86) + 0.35 * bell(t - 2.90, 0.07) + 0.001
    q = body_pose(ready_line(t))
    q['world'] = world
    W = solve(q)
    for name in ('eyes', 'keyhole'):
        parent = PARENT[name]
        pp, rp = W[parent]
        W[name] = (pp + rp @ (PIV[name] - PIV[parent]), rp)
    # the loose bunches
    for i in range(SWARM):
        name = f'swarm_{i}'
        W[name], scales[name] = flight(i, t, stand, shake)
    return channels(W, angles, scales)


# ---------------------------------------------------------------- banish
BANISH_TIME = 1.4
FALLEN = {  # x, y, on top of how much, turn
    'chest': (0.0, -0.34, 0.13, (-58, 9, 10)), 'pelvis': (0.02, 0.06, 0.0, None), 'spine': (-0.20, 0.22, 0.02, None), 'shackle': (0.62, -0.70, 0.0, None),
    'head': (-0.62, -0.66, 0.0, (8, 74, -34)), 'jaw': (-0.22, -0.98, 0.0, (172, 8, 40)), 'swag': (0.06, -0.78, 0.04, None),
    'crownL': (0.92, 0.10, 0.02, None), 'crownR': (-0.96, 0.22, 0.02, None),
    'leftShoulder': (0.68, -0.10, 0.04, None), 'rightShoulder': (-0.70, -0.12, 0.05, None), 'leftArm': (0.66, 0.34, 0.0, None), 'rightArm': (-0.64, 0.30, 0.0, None),
    'leftForearm': (0.56, -0.44, 0.04, None), 'rightForearm': (-0.46, -0.40, 0.06, None), 'leftHand': (0.90, -0.46, 0.0, None), 'rightHand': (-0.92, -0.42, 0.0, None),
    'leftClaws': (0.82, -0.86, 0.0, None), 'rightClaws': (-0.86, -0.84, 0.0, None),
    'leftLeg': (0.34, 0.28, 0.06, None), 'rightLeg': (-0.34, -0.02, 0.10, None), 'leftShin': (0.34, -0.12, 0.10, None), 'rightShin': (-0.10, 0.50, 0.03, None),
    'leftFoot': (0.46, 0.12, 0.0, (0, 0, 24)), 'rightFoot': (-0.48, 0.14, 0.0, (0, 0, -30)),
    'tail': (0.10, 0.60, 0.04, None), 'leftChain': (0.24, -0.58, 0.22, None), 'rightChain': (-0.26, -0.62, 0.20, None)}  # (the two fetters are led by hand)
DROPS = {  # when each piece gives way
    'crownL': 0.36, 'crownR': 0.40, 'jaw': 0.45, 'head': 0.50, 'leftClaws': 0.45, 'rightClaws': 0.50, 'leftShoulder': 0.53, 'rightShoulder': 0.58,
    'leftHand': 0.52, 'rightHand': 0.57, 'leftForearm': 0.57, 'rightForearm': 0.62, 'leftArm': 0.62, 'rightArm': 0.66, 'leftChain': 0.50, 'rightChain': 0.54,
    'tail': 0.57, 'swag': 0.50, 'leftShin': 0.56, 'rightShin': 0.62,
    'leftLeg': 0.62, 'rightLeg': 0.68, 'leftFoot': 0.70, 'rightFoot': 0.74, 'pelvis': 0.66, 'spine': 0.68, 'chest': 0.74, 'shackle': 0.62}

stiff_pose = {**STAND, 'hips': (0.0, 0.02, -0.01), 'spine': (-2, 0, 0), 'chest': (-6, 0, 0), 'head': (-18, 0, 0), 'arm_l': (4, 11, 0), 'arm_r': (4, 11, 0), 'jaw': (44,),
              'fore_l': (-8, 0, 0), 'fore_r': (-8, 0, 0), 'claws_l': (34,), 'claws_r': (34,), 'foot_l': (0.45, -0.20, 0.17, 0, 9), 'foot_r': (-0.45, 0.30, 0.17, 0, 12)}
FALLEN_TURNS = {}


def fallen_pose(name):
    if name not in FALLEN_TURNS:
        x, y, lift, turn = FALLEN[name]
        seed = (ORDER.index(name) * 73.0) % 360.0
        if turn is None:
            turn_ = flat(name, seed, 6 * sin(seed))
        else:
            turn_ = rot(*turn)
        FALLEN_TURNS[name] = lying(name, x, y, turn_, lift)
    return FALLEN_TURNS[name]


def banish_at(t, angles):
    held = solve(rattle_pose(0.0))
    stiff = solve(body_pose(stiff_pose))
    k = ease(t, 0.0, 0.14)                       # he stops dead
    now = {n: (held[n][0].lerp(stiff[n][0], k), between_turns(held[n][1], stiff[n][1], k)) for n in BODY_NODES}
    middle = V((0.0, -0.10, 1.65))
    crack = ease(t, 0.20, 0.30) * 0.45 + ease(t, 0.34, 0.40) * 0.55          # it gives, holds, gives again
    world, scales = {}, {}
    for name in BODY_NODES:
        if name in ('root', 'eyes', 'keyhole'):
            continue
        seed = (ORDER.index(name) * 2.39996) % TAU
        pos, turn = now[name]
        away = (pos - middle)
        away = away.normalized() if away.length > 0.05 else V((0, -1, 0))
        shiver = (ease(t, 0.16, 0.22) * (1 - ease(t, 0.40, 0.50)))
        cracked = pos + away * 0.060 * crack + V((0.008 * shiver * sin(t * 95 + seed), 0.008 * shiver * cos(t * 83 + seed), 0))
        cracked_turn = rot(5.0 * crack * sin(seed * 3), 5.0 * crack * cos(seed * 5), 3.0 * crack * sin(seed)) @ turn
        if name == 'shackle':
            spring = ease_back((t - 0.24) / 0.14, 2.0) if t > 0.24 else 0.0
            cracked, cracked_turn = shackle_open((cracked, cracked_turn), spring, 66 * ease(t, 0.30, 0.46))
        leaves = DROPS[name]
        cracked, cracked_turn = off_floor(name, cracked, cracked_turn, 0.005)
        if t <= leaves:
            world[name] = (cracked, cracked_turn)
            continue
        end_pos, end_turn = fallen_pose(name)
        high = max(0.02, cracked.z - end_pos.z)
        fall = max(0.20, math.sqrt(2 * high / 9.8) * 1.05)
        fall = min(fall, 1.20 - leaves)
        u = (t - leaves) / fall
        flung = name.startswith('crown')  # the great keys are thrown off, spinning
        if flung:
            fall = 0.62
            u = (t - leaves) / fall
        if u < 1:
            x = lerp(cracked.x, end_pos.x, 1 - (1 - u) ** 1.6)
            y = lerp(cracked.y, end_pos.y, 1 - (1 - u) ** 1.6)
            z = cracked.z + (end_pos.z - cracked.z) * u ** 1.9 + (0.55 if flung else 0.07) * sin(math.pi * clamp(u * (1.0 if flung else 1.7)))
            p = V((x, y, z))
            r = between_turns(cracked_turn, end_turn, ease(u, 0.0, 1.0))
            if flung:
                s_ = 1 if name.endswith('L') else -1
                r = Matrix.Rotation(math.radians(360 * s_ * (1 - (1 - u) ** 1.6)), 3, V((0.2, 1.0, 0.0)).normalized()) @ r
        else:
            after = (u - 1) * fall
            hop = 0.07 * min(1.0, high) * max(0.0, sin(math.pi * clamp(after / 0.13)))
            p = end_pos + V((0, 0, hop))
            r = end_turn @ rot(7 * sin(seed) * max(0.0, sin(math.pi * clamp(after / 0.13))), 0, 0)
        if name.endswith('Chain'):  # it goes where the lock goes, and ends lying down its face
            s_ = 1 if name.startswith('left') else -1
            lock_pos, lock_turn = world['chest']
            e = ease(t, leaves, 1.18)
            p = cracked.lerp(lock_pos + lock_turn @ (pad(s_ * 0.34, -0.29, 0.40) - PIV['chest']), e) + V((0, 0, 0.20 * sin(math.pi * e)))
            r = between_turns(cracked_turn, lock_turn @ rot(14, 0, -s_ * 4), e)
        p, r = off_floor(name, p, r, 0.01)
        world[name] = (p, r)
    q = body_pose(stiff_pose)
    q['world'] = world
    W = solve(q)
    for name in ('eyes', 'keyhole'):
        parent = PARENT[name]
        pp, rp = W[parent]
        W[name] = (pp + rp @ (PIV[name] - PIV[parent]), rp)
    flicker = 1.0 if t < 0.42 else 0.5 + 0.5 * (1 if sin(t * 97) > -0.2 else 0)
    scales['eyes'] = max(0.001, (1.0 + 0.8 * bell(t - 0.22, 0.07)) * flicker * (1 - ease(t, 0.84, 1.12)))
    scales['keyhole'] = max(0.001, (1.0 + 0.9 * bell(t - 0.25, 0.08)) * flicker * (1 - ease(t, 0.55, 0.80)))
    # keys burst out of the breaking lock
    for i in range(SWARM):
        name = f'swarm_{i}'
        a = i / SWARM * TAU + 0.4
        leaves = 0.36 + 0.025 * (i % 4)
        start_ = V((0.18 * cos(a), -0.34, 1.82 + 0.18 * sin(a * 2)))
        dist = 1.05 + 0.34 * ((i * 3) % 4) / 3
        end_turn = rot(5 * sin(i * 2.0), 6 * cos(i * 3.0), 57 * i)
        end_ = V((cos(a) * dist, sin(a) * dist * 0.75 - 0.25, max(0.0, -low_of(name, end_turn))))
        fall = 0.56 + 0.04 * (i % 3)
        u = clamp((t - leaves) / fall)
        pos = V((lerp(start_.x, end_.x, u), lerp(start_.y, end_.y, u), start_.z + (end_.z - start_.z) * u * u + 0.62 * sin(math.pi * u) * (1 - u * 0.5)))
        turn = rot(400 * (1 - u) * (1 if i % 2 else -1), 250 * (1 - u), 0) @ end_turn
        after = t - leaves - fall
        if after > 0:
            pos = end_ + V((0, 0, 0.06 * max(0.0, sin(math.pi * clamp(after / 0.14)))))
            turn = end_turn
        pos = V((pos.x, pos.y, max(pos.z, -low_of(name, turn) - 0.005)))
        W[name] = (pos, turn)
        scales[name] = max(0.001, ease(t, leaves, leaves + 0.07))
    return channels(W, angles, scales)


# ================================================================ clips and the file
def clips(stage):
    play(stage, 'gather', 3.2, gather_at)
    play(stage, 'run', RUN_TIME, swinging(run_pose, RUN_TIME, True, V((0, 7.0, 0))), True)
    play(stage, 'rattle', RATTLE_TIME, swinging(rattle_pose, RATTLE_TIME, True, V((0, 0, 0)), rattle_scales), True)
    play(stage, 'grab', GRAB_TIME, swinging(grab_pose, GRAB_TIME, False, V((0, 0.5, 0)), grab_scales, calm=3.0))
    play(stage, 'banish', BANISH_TIME, banish_at)


def read_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20 + size]), data[28 + size:]


def write_glb(path, doc, blob):
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def pack(path, hidden):
    """Normals in one byte each and colours in one byte a channel (KHR_mesh_quantization, which three.js r128 reads, as the
    Key Office does), shorter numbers in the text, and the loose bunches nothing unless a clip says otherwise."""
    doc, blob = read_glb(path)
    kinds = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    widths = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read(i):
        a = doc['accessors'][i]
        view = doc['bufferViews'][a['bufferView']]
        n = widths[a['type']]
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * n, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)

    heaps, accessors, new_of = {}, [], {}

    def store(values, heap, kind, component, **extra):
        h = heaps.setdefault(heap, bytearray())
        h.extend(b'\0' * (-len(h) % 4))
        accessors.append({'bufferView': list(heaps).index(heap), 'byteOffset': len(h), 'componentType': component, 'count': len(values), 'type': kind, **extra})
        h.extend(values.tobytes())
        return len(accessors) - 1

    def short(values, up):
        return [float((math.ceil if up else math.floor)(float(v) * 100000) / 100000) for v in values]

    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            at = prim['attributes']
            pos = read(at['POSITION']).astype('<f4')
            nor = read(at['NORMAL'])
            if nor.dtype == np.dtype('<f4'):
                nor = np.round(np.clip(nor, -1, 1) * 127).astype('i1')
            four = np.zeros((len(nor), 4), 'i1')
            four[:, :3] = nor[:, :3]
            col = read(at['COLOR_0'])
            col = np.round(np.clip(col / {np.dtype('<u2'): 65535.0, np.dtype('u1'): 255.0}.get(col.dtype, 1.0), 0, 1) * 255).astype('u1')
            if col.shape[1] == 3:
                col = np.concatenate([col, np.full((len(col), 1), 255, 'u1')], 1)
            index = read(prim['indices']).ravel().astype('<u2')
            prim['attributes'] = {'POSITION': store(pos, 'pos', 'VEC3', 5126, min=short(pos.min(0), False), max=short(pos.max(0), True)),
                                  'NORMAL': store(four, 'nor', 'VEC3', 5120, normalized=True),
                                  'COLOR_0': store(col.copy(), 'col', 'VEC4', 5121, normalized=True)}
            prim['indices'] = store(index, 'idx', 'SCALAR', 5123)
    for anim in doc['animations']:
        for s in anim['samplers']:
            for end in ('input', 'output'):
                i = s[end]
                if i not in new_of:
                    a = doc['accessors'][i]
                    extra = {k: a[k] for k in ('min', 'max', 'normalized') if k in a}
                    new_of[i] = store(read(i).copy(), f'anim{a["componentType"]}', a['type'], a['componentType'], **extra)
                s[end] = new_of[i]
    strides = {'pos': 12, 'nor': 4, 'col': 4}
    out, views = bytearray(), []
    for name, h in heaps.items():
        out.extend(b'\0' * (-len(out) % 4))
        view = {'buffer': 0, 'byteOffset': len(out), 'byteLength': len(h)}
        if name in strides:
            view.update(target=34962, byteStride=strides[name])
        elif name == 'idx':
            view['target'] = 34963
        views.append(view)
        out.extend(h)
    out.extend(b'\0' * (-len(out) % 4))
    doc['accessors'], doc['bufferViews'], doc['buffers'] = accessors, views, [{'byteLength': len(out)}]
    for key_ in ('extensionsUsed', 'extensionsRequired'):
        doc[key_] = sorted(set(doc.get(key_, [])) | {'KHR_mesh_quantization'})
    for n in doc['nodes']:
        for what in ('translation', 'rotation'):
            if what in n:
                n[what] = [round(v, 6) for v in n[what]]
        if n.get('name') in hidden:
            n['scale'] = [0.001, 0.001, 0.001]
    write_glb(path, doc, bytes(out))


def save():
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for obj in bpy.data.objects:
        if 'hinge' in obj:
            del obj['hinge']
    clips(moves.Stage())
    bpy.context.scene.frame_set(0)
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, 'turnkey.glb')
    fresh = path + '.new.glb'  # the game never sees a half-written file
    bpy.ops.export_scene.gltf(filepath=fresh, export_format='GLB', export_yup=True, export_apply=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_merge_animation='NLA_TRACK', export_anim_slide_to_zero=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_normals=True,
                              export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False,
                              export_lights=False, export_optimize_animation_keep_anim_object=True)
    slim(fresh, lambda clip, node_: False)
    pack(fresh, {f'swarm_{i}' for i in range(SWARM)})
    os.replace(fresh, path)
    print(f'MODEL turnkey: {sum(count([o]) for o in meshes)} triangles, {sum(len(o.data.materials) for o in meshes)} draw calls, {os.path.getsize(path) / 1024:.0f} KB')


if __name__ == '__main__':
    began = time.time()
    build()
    print('BUILT', round(time.time() - began, 1), 's')
    save()
    print('TIME', round(time.time() - began, 1), 's')
