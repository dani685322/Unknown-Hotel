"""Tools for broken plaster and carved ornament: noise and colour on whole arrays, splinters, acanthus leaves, lumps.

Used by rosace.py and girandole.py. A tool file: it builds nothing by itself and brings hotel_kit.py along.
What is left to chance comes from `random`, so call hotel_kit.start(seed) (or small_ones.begin) first.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *


# ---------------------------------------------------------------- numpy helpers
def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, width):
    return np.exp(-(x / width) ** 2)


def lumps(x, z, scale, seed=0):
    """Linear value noise in -1..1. The creases of its lattice look like snapped plaster."""
    table = np.random.default_rng(seed).uniform(-1, 1, (64, 64))
    u, v = np.asarray(x) * scale + 31.3, np.asarray(z) * scale + 27.7
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    get = lambda p, q: table[p % 64, q % 64]
    return (get(i, j) * (1 - a) + get(i + 1, j) * a) * (1 - b) + (get(i, j + 1) * (1 - a) + get(i + 1, j + 1) * a) * b


def path_distance(x, z, path):
    """Distance to a polyline, and how far along it (0..1) the nearest point is."""
    best, where = np.full(np.shape(x), 9.0), np.zeros(np.shape(x))
    n = len(path) - 1
    for k, (p, q) in enumerate(zip(path, path[1:])):
        dx, dz = q[0] - p[0], q[1] - p[1]
        t = np.clip(((x - p[0]) * dx + (z - p[1]) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1)
        d = np.hypot(x - p[0] - dx * t, z - p[1] - dz * t)
        near = d < best
        best, where = np.where(near, d, best), np.where(near, (k + t) / n, where)
    return best, where


def jag(points, wobble=0.045, rounds=2):
    """Breaks a line into a crooked crack."""
    pts = [tuple(p) for p in points]
    for r in range(rounds):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            push = random.uniform(-1, 1) * min(wobble / (r + 1), length * 0.3)
            m = random.uniform(0.38, 0.62)
            out += [(a[0] + (b[0] - a[0]) * m - (b[1] - a[1]) / length * push, a[1] + (b[1] - a[1]) * m + (b[0] - a[0]) / length * push), b]
        pts = out
    return pts


# ---------------------------------------------------------------- colour
def rgb(value):
    return np.array(srgb(value))


def tint(obj, shade):
    """Like paint(), on whole arrays: shade(points, normals) returns an (n, 3) colour."""
    mesh = obj.data
    count = len(mesh.vertices)
    points, normals = np.empty(count * 3, np.float32), np.empty(count * 3, np.float32)
    mesh.vertices.foreach_get('co', points)
    mesh.vertices.foreach_get('normal', normals)
    paint(obj)
    colour = np.ones((count, 4), np.float32)
    colour[:, :3] = np.clip(shade(points.reshape(-1, 3), normals.reshape(-1, 3)), 0, 1)
    mesh.color_attributes['Col'].data.foreach_set('color', colour.ravel())
    return obj


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


# ---------------------------------------------------------------- parts
def shard(mat, base, aim, length, width, thick, facing=(0, -1, 0), bend=0.0, blunt=0.0, split=False):
    """A snapped sliver of plaster or lath: irregular section, off-centre ridge, crooked tip. Flat facets."""
    base, aim = Vector(base), Vector(aim).normalized()
    side = aim.cross(Vector(facing)).normalized()
    front = side.cross(aim).normalized()
    ridge = random.uniform(-0.35, 0.35)
    section = [(-0.5, -0.25), (-0.36, 0.3), (ridge, 0.55), (0.42, 0.24), (0.5, -0.3), (0.0, -0.5)]
    lean = random.uniform(-0.3, 0.3) * width
    bm = bmesh.new()
    rings = []
    levels = [(-0.12, 1.0), (0.38, random.uniform(0.74, 0.9)), (0.74, random.uniform(0.4, 0.58)), (1.0, max(0.05, blunt))]
    for t, size in levels:
        centre = base + aim * length * t + side * lean * t * t + front * bend * t * t
        step = [random.uniform(-0.07, 0.07) * length if (split and t == 1.0) else 0 for _ in section]
        rings.append([bm.verts.new(centre + side * u * width * size + front * v * thick * (size ** 0.7) + aim * s) for (u, v), s in zip(section, step)])
    for low, high in zip(rings, rings[1:]):
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(rings[-1])
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return sharpen(add('shard', bm, mat), 24)


def leaf(mat, base, out, length, width, curl=1.6, rise=0.5, lobes=4, faces=190, thick=0.03, sway=0.0):
    """An acanthus leaf: raised midrib, swept lobes, tip curling away from the viewer."""
    base, out = Vector(base), Vector(out).normalized()
    front = Vector((0, -1, 0))
    front = (front - out * front.dot(out)).normalized()
    side = out.cross(front)
    rows, columns = 25, 9
    at, up, angle = 0.0, 0.0, rise
    top, under = [], []
    for i in range(rows):
        u = i / (rows - 1)
        if i:
            angle = rise - (rise + curl) * u ** 1.5
            at += math.cos(angle) * length / (rows - 1)
            up += math.sin(angle) * length / (rows - 1)
        saw = (u * lobes + 0.15) % 1.0
        body = 1.18 * (u + 0.22) ** 0.4 * (1 - u) ** 0.62
        half = width / 2 * body * (0.52 + 0.53 * min(1, saw / 0.78) if saw < 0.80 else 0.66) + 0.004
        row_top, row_under = [], []
        for j in range(columns):
            v = j / (columns - 1) * 2 - 1
            a = abs(v)
            relief = 0.030 * math.exp(-(v / 0.17) ** 2) - 0.022 * math.exp(-((a - 0.42) / 0.16) ** 2) + 0.020 * math.exp(-((a - 0.72) / 0.2) ** 2) - 0.05 * a ** 3
            swept = at + 0.34 * a ** 1.5 * width * (0.25 + min(saw, 0.8)) * (1 - 0.6 * u)
            p = base + out * swept + side * (v * half + sway * u * u) + front * (up + relief * width / 0.28)
            row_top.append(p)
            row_under.append(p - front * (thick * (1 - 0.88 * a ** 2) * (1 - 0.6 * u)))
        top.append(row_top)
        under.append(row_under)
    bm = bmesh.new()
    a = [[bm.verts.new(p) for p in row] for row in top]
    b = [[bm.verts.new(p) for p in row] for row in under]
    for i in range(rows - 1):
        for j in range(columns - 1):
            bm.faces.new((a[i][j], a[i][j + 1], a[i + 1][j + 1], a[i + 1][j]))
            bm.faces.new((b[i][j], b[i + 1][j], b[i + 1][j + 1], b[i][j + 1]))
    rim = [(0, j) for j in range(columns)] + [(i, columns - 1) for i in range(1, rows)] + [(rows - 1, j) for j in range(columns - 2, -1, -1)] + [(i, 0) for i in range(rows - 2, 0, -1)]
    for (i, j), (k, l) in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((a[i][j], b[i][j], b[k][l], a[k][l]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return sharpen(reduce(add('leaf', bm, mat), faces), 50)


def slab(mat, loc, size, flat=0.4):
    """A broken lump of moulding: convex, chipped, thicker one side."""
    bm = bmesh.new()
    turn = Matrix.Rotation(random.uniform(0, 6.28), 4, Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized())
    for _ in range(13):
        p = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        p = Vector((p.x * random.uniform(0.75, 1.2), p.y * 0.72, p.z * flat))
        bm.verts.new(turn @ (p * size) + Vector(loc))
    hull = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return sharpen(add('slab', bm, mat), 20)
