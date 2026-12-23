"""Rosace: the hotel's plaster ceiling rose, torn loose and howling. Original design for this game.

Holds the shared mask builder too; girandole.py imports it. The mask is sculpted as a distance field in numpy,
meshed with OpenVDB, then reduced, so forms flow into each other instead of being stacked primitives.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
import openvdb

VOXEL = 0.014


# ---------------------------------------------------------------- numpy helpers
def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, width):
    return np.exp(-(x / width) ** 2)


def smax(a, b, k):
    h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


def lumps(x, z, scale, seed=0):
    """Linear value noise in -1..1. The creases of its lattice look like snapped plaster."""
    table = np.random.default_rng(seed).uniform(-1, 1, (64, 64))
    u, v = np.asarray(x) * scale + 31.3, np.asarray(z) * scale + 27.7
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    get = lambda p, q: table[p % 64, q % 64]
    return (get(i, j) * (1 - a) + get(i + 1, j) * a) * (1 - b) + (get(i, j + 1) * (1 - a) + get(i + 1, j + 1) * a) * b


def ellipse(x, z, cx, cz, rx, rz, turn=0.0):
    """Roughly signed distance to a tilted ellipse."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p, q = ((x - cx) * c + (z - cz) * s) / rx, (-(x - cx) * s + (z - cz) * c) / rz
    return (np.sqrt(p * p + q * q) - 1) * min(rx, rz)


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


# ---------------------------------------------------------------- meshing and colour
def sculpt(name, mat, void, field, inside, low, high, faces, hole_faces, crisp=38):
    """
    Turns a distance field (negative inside) into two reduced meshes: the skin with crisp breaks, and the black
    lining where `inside(x, y, z)` is true. They are parted before reducing, so the rims stay clean.
    """
    axes = [np.arange(a, b, VOXEL) for a, b in zip(low, high)]
    x, y, z = np.meshgrid(*axes, indexing='ij')
    grid = openvdb.FloatGrid(1.0)
    grid.copyFromArray(np.clip(field(x, y, z), -1, 1).astype(np.float32))
    points, _, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    points = points * VOXEL + np.array(low)
    a, b, c = points[quads[:, 0]], points[quads[:, 1]], points[quads[:, 2]]
    if np.einsum('ij,ij->', a, np.cross(b, c)) < 0:
        quads = quads[:, ::-1]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], quads.tolist())
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    keep_big_islands(obj)
    centre = np.empty(len(obj.data.polygons) * 3, np.float32)
    obj.data.polygons.foreach_get('center', centre)
    mask = inside(*centre.reshape(-1, 3).T)
    hole = obj.copy()
    hole.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(hole)
    hole.data.materials.clear()
    hole.data.materials.append(void)
    for part, drop in ((obj, mask), (hole, ~mask)):
        bm = bmesh.new()
        bm.from_mesh(part.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(drop)], context='FACES')
        bm.to_mesh(part.data)
        bm.free()
    reduce(hole, hole_faces)
    reduce(obj, faces)
    return sharpen(obj, crisp), hole


def keep_big_islands(obj, least=400):
    """Drops crumbs that the carving left floating."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen = set()
    for start_vert in list(bm.verts):
        if start_vert in seen:
            continue
        island, stack = [], [start_vert]
        seen.add(start_vert)
        while stack:
            v = stack.pop()
            island.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o not in seen:
                    seen.add(o)
                    stack.append(o)
        if len(island) < least:
            bmesh.ops.delete(bm, geom=island, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()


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


def ribbon(mat, path, surface, width, lift=0.0, taper=True):
    """A thin glowing sliver lying in a crack. `surface(x, z)` is how far the skin stands towards the viewer."""
    bm, rows, n = bmesh.new(), [], len(path)
    for i, (x, z) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(n - 1, i + 1)]
        length = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        nx, nz = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
        t = i / (n - 1)
        w = width * (min(1, 0.08 + 6 * t) * (1 - t) ** 0.75 * 1.5 if taper else 1) * random.uniform(0.65, 1.2) + 0.002
        y = -float(surface(np.array(x), np.array(z))) - lift
        rows.append((bm.verts.new((x - nx * w, y, z - nz * w)), bm.verts.new((x + nx * w, y, z + nz * w))))
    for (a, b), (c, d) in zip(rows, rows[1:]):
        face = bm.faces.new((a, b, d, c))
        face.normal_update()
        if face.normal.y > 0:
            face.normal_flip()
    return add('crack', bm, mat, False)


def flame(mat, path, y, width):
    """A licking tongue of fire: fat near the foot, drawn out to a hair, with a ridge so it has some body."""
    bm, rows = bmesh.new(), []
    for i, (x, z) in enumerate(path):
        t = i / (len(path) - 1)
        w = width * (math.sin(math.pi * min(1, t * 1.15 + 0.22)) ** 1.3 if t < 0.55 else 0.95 * ((1 - t) / 0.55) ** 1.25) + 0.001
        rows.append([bm.verts.new((x + k * w, y - (0.5 * w if k == 0 else 0), z)) for k in (-1, 0, 1)])
    for low, high in zip(rows, rows[1:]):
        for i in range(2):
            bm.faces.new((low[i], low[i + 1], high[i + 1], high[i]))
    return add('flame', bm, mat)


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


def bake_keeping(objs, bright, **settings):
    """bake_ao over everything, except that `bright` parts (teeth) only take a third of the shadow."""
    def colours(obj):
        data = np.empty(len(obj.data.vertices) * 4, np.float32)
        obj.data.color_attributes['Col'].data.foreach_get('color', data)
        return data
    before = [(o, colours(o)) for o in bright]
    bake_ao(objs, **settings)
    for obj, old in before:
        obj.data.color_attributes['Col'].data.foreach_set('color', old * 0.67 + colours(obj) * 0.33)


def fit(objs, scale, shift):
    for obj in objs:
        place(obj, shift, (0, 0, 0), scale)


# ---------------------------------------------------------------- Rosace
def build():
    start(11)
    plaster = material('plaster', '#f1efe6', 0.85)
    void = material('void', '#050405', 1.0)
    ember = material('glow-ember', '#ff5608', 0.6, emit='#ff5608')
    pale, raw, soot, stain, wood = (rgb(c) / rgb('#f1efe6') for c in ('#f1efe6', '#c4baa6', '#1d1816', '#8b7c64', '#6b4526'))

    cracks = [jag(p) for p in (
        [(0.50, 0.86), (0.42, 0.72)],
        [(-0.10, 1.02), (-0.03, 0.78), (-0.12, 0.60)],
        [(-0.52, 0.16), (-0.60, -0.10), (-0.76, -0.22), (-0.88, -0.16)],
        [(0.60, 0.40), (0.76, 0.30), (0.89, 0.33)],
        [(0.36, 0.24), (0.52, 0.02), (0.50, -0.16)],
        [(-0.34, 0.80), (-0.42, 0.90)],
    )]
    twigs = [jag(p, 0.03) for p in ([(-0.60, -0.08), (-0.74, 0.06)], [(-0.05, 0.84), (0.10, 0.90)], [(0.77, 0.31), (0.84, 0.16)])]
    jaw_cracks = [jag(p) for p in ([(0.14, -0.98), (0.10, -1.12), (0.18, -1.22)], [(-0.40, -0.72), (-0.60, -0.80), (-0.72, -0.72)], [(0.46, -0.66), (0.66, -0.74)])]

    def warp(x, z):
        return x + 0.030 * np.sin(2.3 * z + 0.6), z + 0.055 * x

    def rho(x, z):
        rx = 0.97 - 0.15 * ramp(-0.1, -1.2, z)
        return np.sqrt((x / rx) ** 2 + (z / np.where(z > 0, 1.06, 1.22)) ** 2)

    def mouth(x, z):
        x, z = warp(x, z)
        wide = 0.40 + 0.13 * ramp(0.05, -0.85, z)
        x = x - 0.02 + 0.07 * ramp(-0.2, -1.0, z)
        return (np.sqrt((x / wide) ** 2 + ((z + 0.50) / 0.55) ** 2) - 1) * 0.46 + 0.020 * lumps(x, z, 9, 3)

    def left(x, z):
        x, z = warp(x, z)
        return ellipse(x, z, -0.42, 0.45, 0.30, 0.34, 16) + 0.012 * lumps(x, z, 10, 4)

    def right(x, z):
        x, z = warp(x, z)
        return ellipse(x, z, 0.37, 0.44, 0.185, 0.25, -28) + 0.012 * lumps(x, z, 11, 5)

    def missing(x, z):
        """The piece of rim that broke away, upper right."""
        edge = 0.05 * lumps(x, z, 8, 6)
        big = np.maximum(0.94 - (x * 0.80 + z * 0.78), np.maximum(-(x - 0.28) * 0.95 + (z - 0.9) * 0.25, 0.50 - z))
        for cx, cz, size in ((-1.02, -0.36, 0.17), (-0.66, 0.92, 0.13), (0.97, -0.30, 0.11), (0.52, -1.10, 0.13)):
            big = np.minimum(big, np.abs(x - cx) * 0.75 + np.abs(z - cz) * 0.66 - size)
        return big + edge

    def height(x, z, grooves=True):
        r = rho(x, z)
        u, w = warp(x, z)
        m, a, b = mouth(x, z), left(x, z), right(x, z)
        face = 0.10 + 0.50 * np.sqrt(np.clip(1 - (r / 0.93) ** 2, 0, 1))
        # Features: heavy brows lifted in the middle, wedge nose, cheeks, lips stretched round the howl.
        face = face + 0.125 * bump(a - 0.055, 0.055) * ramp(0.30, 0.58, w) + 0.12 * bump(b - 0.05, 0.05) * ramp(0.32, 0.54, w)
        face = face + 0.045 * bump(a - 0.03, 0.03) * ramp(0.42, 0.18, w) + 0.04 * bump(b - 0.03, 0.03) * ramp(0.42, 0.22, w)
        nose = bump(u - 0.01, 0.055 + 0.075 * ramp(0.42, 0.14, w)) * ramp(0.74, 0.20, w) * ramp(0.055, 0.13, w)
        face = face + 0.12 * nose
        face = face + 0.10 * bump(np.hypot(u + 0.62, (w - 0.02) * 1.3), 0.17) + 0.09 * bump(np.hypot(u - 0.58, (w - 0.05) * 1.3), 0.16)
        face = face + 0.075 * bump(m - 0.035, 0.038) - 0.055 * bump(m - 0.125, 0.04) + 0.045 * bump(m - 0.215, 0.04) - 0.03 * bump(m - 0.29, 0.035)
        face = face - 0.06 * bump(u - 0.015 - 0.05 * (w - 0.7), 0.03) * ramp(0.52, 0.66, w) * ramp(0.95, 0.78, w)
        # The ceiling rose: a cove, a rope of eggs and a thin outer fillet.
        angle = np.arctan2(x, z)
        eggs = np.abs(np.cos(angle * 14)) ** 0.7
        frame = 0.16 + 0.115 * np.sqrt(np.clip(1 - ((r - 0.875) / 0.062) ** 2, 0, 1)) * (0.18 + 0.82 * eggs)
        frame = np.where(r > 0.955, 0.19, frame) - 0.10 * bump(r - 0.795, 0.03)
        out = smax(face * ramp(1.02, 0.80, r), frame * ramp(0.70, 0.80, r) - 0.2 * ramp(0.99, 1.06, r), 0.03)
        # Plates of plaster that have slipped along the cracks.
        out = out + 0.012 * lumps(x, z, 2.2, 8)
        if grooves:
            for path, wide in [(p, 0.036) for p in cracks + jaw_cracks] + [(p, 0.024) for p in twigs]:
                d, t = path_distance(x, z, path)
                out = out - 0.075 * np.clip(1 - d / (wide * (1.15 - 0.6 * t)), 0, 1) ** 0.6
        return out

    def cavities(x, y, z):
        h0 = 0.42
        deep = np.maximum(0, y + h0)
        throat = smax(mouth(x, z) + 0.20 * deep, y - 0.17, 0.12)
        eyes = np.minimum(left(x, z) + 0.30 * deep, right(x, z) + 0.30 * deep)
        nostril = np.minimum(ellipse(x, z, -0.062, 0.165, 0.036, 0.066, 24), ellipse(x, z, 0.070, 0.155, 0.030, 0.055, -24))
        return np.minimum(np.minimum(throat, smax(eyes, y - 0.0, 0.08)), smax(nostril, y + 0.42, 0.03))

    def split(x, z):
        """Above zero: skull. Below: jaw. Climbs from the mouth corners to the ears."""
        return z - (-0.50 + 0.26 * ramp(0.42, 1.0, np.abs(x)) + 0.05 * x + 0.035 * lumps(x, z, 9, 12))

    def body(x, y, z):
        r = rho(x, z)
        d = smax((-y - height(x, z)) * 0.72, (r - 1.0 + 0.012 * lumps(x, z, 14, 9)) * 0.95 + 0.55 * np.maximum(0, y + 0.03), 0.018)
        d = smax(d, y - 0.13 - 0.05 * lumps(x, z, 5, 10), 0.03)
        return np.maximum(d, -missing(x, z) - 0.05 * y)

    def bowl(x, y, z):
        """The gullet behind the jaw, so an open mouth never shows daylight."""
        return (np.sqrt((x / 0.60) ** 2 + ((y - 0.0) / 0.34) ** 2 + ((z + 0.48) / 0.68) ** 2) - 1) * 0.34 + 0.05 * lumps(x + y, z, 6, 40)

    def skull_field(x, y, z):
        top = np.maximum(body(x, y, z), -split(x, z) * 0.9)
        return np.maximum(np.minimum(top, np.maximum(bowl(x, y, z), -y + 0.02)), -cavities(x, y, z))

    def jaw_field(x, y, z):
        d = np.maximum(body(x, y, z), split(x, z) * 0.9 + 0.014)
        return np.maximum(np.maximum(d, -cavities(x, y, z)), -bowl(x, y, z) + 0.02)

    low, high = (-1.14, -0.88, -1.36), (1.14, 0.44, 1.24)
    def dark(x, y, z):
        lip = np.minimum(np.minimum(mouth(x, z), left(x, z)), right(x, z))
        inside = (cavities(x, y, z) < 0.012) & (y > -height(x, z, False) + 0.045)
        behind = (split(x, z) < 0.02) & (y > -0.14) & (y < 0.13)
        return (inside & (lip < 0.03)) | (inside & (y > -0.5) & (np.abs(x) < 0.13) & (z > 0) & (z < 0.22)) | (behind & (bowl(x, y, z) > -0.03) & (np.abs(x) < 0.56))

    def dark_jaw(x, y, z):
        return dark(x, y, z) | (bowl(x, y, z) < 0.06) | ((mouth(x, z) < 0.05) & (y > -height(x, z, False) + 0.10))

    skull, socket = sculpt('skull_skin', plaster, void, skull_field, dark, low, high, 5600, 700)
    jaw, gum = sculpt('jaw_skin', plaster, void, jaw_field, dark_jaw, low, (1.14, 0.44, 0.0), 2200, 260)

    def skin(points, normals):
        x, y, z = points.T
        near = np.minimum(np.minimum(mouth(x, z), left(x, z)), right(x, z))
        colour = np.broadcast_to(pale, points.shape)
        colour = mix(colour, stain, 0.40 * ramp(0.2, 0.9, lumps(x, z, 2.6, 21)) + 0.25 * ramp(0.75, 1.0, rho(x, z)))
        colour = mix(colour, soot, 0.85 * ramp(0.02, 0.16, y))
        colour = mix(colour, soot, 0.80 * np.exp(-np.maximum(near, 0) / 0.035) * ramp(-0.62, -0.3, y + 0.1 * lumps(x, z, 6, 2)))
        weep = bump(x + 0.50 + 0.03 * np.sin(9 * z), 0.05) * ramp(0.2, 0.05, z) * ramp(-0.5, 0.0, z) + bump(x - 0.40, 0.035) * ramp(0.24, 0.1, z) * ramp(-0.3, 0.05, z)
        colour = mix(colour, soot, 0.62 * np.clip(weep, 0, 1))
        for path in cracks + twigs + jaw_cracks:
            colour = mix(colour, soot, 0.7 * np.exp(-path_distance(x, z, path)[0] / 0.022))
        colour = mix(colour, raw, 0.8 * ramp(0.35, 0.8, normals[:, 1]))
        return colour * (0.93 + 0.07 * lumps(x, z, 12, 22))[:, None]

    for part in (skull, jaw):
        tint(part, skin)

    # Acanthus moulding round the rim, torn off where the plaster broke.
    skull_leaves, jaw_leaves = [], []
    count = 19
    for i in range(count):
        angle = (i + 0.3 + random.uniform(-0.16, 0.16)) / count * math.tau
        dx, dz = math.sin(angle), math.cos(angle)
        reach = 0.90 / float(rho(np.array(dx), np.array(dz)))
        x, z = dx * reach, dz * reach
        if float(missing(np.array(x), np.array(z))) < 0.0:
            continue
        below = float(split(np.array(x), np.array(z)))
        if abs(below) < 0.05:
            continue
        big = random.uniform(0.88, 1.1) * (1.0 if below < 0 else 1)
        tips = leaf(plaster, (x, -0.07, z), (dx, 0, dz), 0.50 * big * (1.16 if i % 4 == 1 else 0.94), 0.50 * big, curl=random.uniform(0.9, 1.7), rise=random.uniform(0.30, 0.7), sway=random.uniform(-0.09, 0.09), faces=215)
        root = Vector((x, -0.10, z))
        shade = random.uniform(0.8, 1.0)
        tint(tips, lambda p, n: mix(mix(np.broadcast_to(pale, p.shape), stain, 0.5 * ramp(0.05, 0.4, np.linalg.norm(p - np.array(root), axis=1))), raw, 0.7 * ramp(0.2, 0.7, n[:, 1])) * shade)
        (skull_leaves if below > 0 else jaw_leaves).append(tips)

    # Teeth: snapped plaster and splintered lath, no two alike.
    def tooth_at(turn, inward, length, width, lath, group, depth):
        """`turn` in degrees round the mouth, 0 = top."""
        a = math.radians(turn)
        dx, dz = math.sin(a), math.cos(a)
        t = 0.2
        while float(mouth(np.array(-0.01 + dx * t), np.array(-0.50 + dz * t))) < 0.012:
            t += 0.005
        x, z = -0.01 + dx * t, -0.50 + dz * t
        y = -float(height(np.array(x), np.array(z), False)) + depth
        aim = Vector((-dx * inward, random.uniform(-0.18, 0.12), -dz))
        t = shard(plaster, (x, y, z), aim, length, width, 0.035 if lath else width * 0.62, blunt=0.55 if lath else 0.06, split=lath, bend=random.uniform(-0.03, 0.05))
        tone, root = (wood if lath else pale), np.array((x, y, z))
        tint(t, lambda p, n: mix(np.broadcast_to(tone, p.shape), soot if not lath else tone * 0.45, 0.75 * ramp(0.10, -0.02, np.linalg.norm(p - root, axis=1))))
        group.append(t)

    upper, lower = [], []
    for turn, size, wide, lath in ((-74, .15, .085, 0), (-60, .25, .10, 0), (-46, .17, .07, 1), (-34, .33, .115, 0), (-19, .22, .10, 0), (-7, .40, .125, 0), (8, .19, .09, 0), (17, .28, .06, 1), (29, .30, .12, 0), (44, .16, .09, 0), (55, .27, .10, 0), (71, .13, .08, 0)):
        tooth_at(turn, 0.35, size, wide, lath, upper, random.uniform(0.05, 0.10))
    for turn, size, wide, lath in ((-112, .13, .08, 0), (-126, .24, .10, 0), (-139, .15, .06, 1), (-152, .31, .12, 0), (-167, .18, .10, 0), (179, .25, .11, 0), (166, .13, .06, 1), (153, .34, .115, 0), (138, .17, .09, 0), (124, .22, .09, 0), (111, .12, .07, 0)):
        tooth_at(turn, 0.3, size, wide, lath, lower, random.uniform(0.05, 0.10))

    # Laths showing where the rim is gone.
    laths = []
    for z, a, b in ((0.98, 0.14, 0.62), (0.84, 0.32, 0.98), (0.70, 0.50, 0.93), (0.56, 0.62, 1.10)):
        strip = shard(plaster, (a, -0.03 + random.uniform(-0.02, 0.02), z), (1, random.uniform(-0.12, 0.02), random.uniform(-0.09, 0.09)), b - a, 0.085, 0.04, blunt=0.8, split=True)
        tint(strip, lambda p, n: np.broadcast_to(wood * random.uniform(0.8, 1.15), p.shape))
        laths.append(strip)

    # What it was nailed to: laths still stuck across the back.
    for z, a, b in ((0.62, -0.62, 0.48), (0.34, -0.80, 0.70), (0.06, -0.70, 0.86), (-0.74, -0.56, 0.72), (-0.95, -0.62, 0.40)):
        strip = shard(plaster, (a, 0.17 if z > -0.5 else 0.20, z), (1, 0, random.uniform(-0.10, 0.10)), b - a, 0.10, 0.05, blunt=0.85, split=True)
        tint(strip, lambda p, n: np.broadcast_to(wood * random.uniform(0.7, 1.1), p.shape))
        laths.append(strip)

    # Fire: slivers in the cracks, and a burning rose at the back of the throat.
    under = lambda x, z: height(x, z) + 0.022
    fire = [ribbon(ember, p, under, 0.013) for p in cracks] + [ribbon(ember, p, under, 0.008) for p in twigs]
    jaw_fire = [ribbon(ember, p, under, 0.012) for p in jaw_cracks]
    for x, z, tall, lean, width, back in ((0.00, -0.93, 0.66, 0.06, 0.062, 0.02), (-0.17, -0.95, 0.44, -0.07, 0.050, -0.02), (0.16, -0.93, 0.47, 0.09, 0.052, 0.0),
                                          (-0.29, -0.86, 0.27, -0.02, 0.034, -0.05), (0.28, -0.84, 0.25, 0.03, 0.034, -0.05), (-0.08, -0.97, 0.27, 0.05, 0.040, -0.07), (0.09, -0.97, 0.20, -0.04, 0.036, -0.08)):
        swing = random.uniform(0.7, 1.3)
        tongue = [(x + lean * t + 0.055 * swing * math.sin(t * 5.2 + x * 9) * t, z + tall * t) for t in (k / 9 for k in range(10))]
        fire.append(flame(ember, tongue, back, width))

    # The comet tail: plaster, laths and torn leaves, wide at the front and closing behind.
    shards = []
    for i in range(34):
        t = i / 33
        a = i * 2.39996 + random.uniform(-0.25, 0.25)
        r = (1.12 - 0.62 * t ** 1.3) * random.uniform(0.90, 1.08)
        loc = Vector((math.sin(a) * r, 0.18 + 0.44 * t + random.uniform(-0.03, 0.03), math.cos(a) * r))
        size = (0.155 - 0.095 * t) * random.uniform(0.7, 1.25)
        kind = i % 5
        if kind == 1:
            piece = shard(plaster, loc, (math.sin(a) * 0.55, 0.9, math.cos(a) * 0.55), size * 3.0, 0.055, 0.03, facing=(math.cos(a), 0, -math.sin(a)), blunt=0.6, split=True)
            tone = wood
        elif kind == 3 and t < 0.6:
            piece = leaf(plaster, loc, (math.sin(a + 0.7), 0.5, math.cos(a + 0.7)), size * 2.0, size * 1.6, faces=110)
            tone = pale
        else:
            piece, tone = slab(plaster, loc, size, random.uniform(0.35, 0.6)), pale * random.uniform(0.75, 1)
        tint(piece, lambda p, n: mix(np.broadcast_to(tone, p.shape), tone * 0.5, ramp(0.1, 0.8, lumps(p[:, 0] + p[:, 1], p[:, 2], 7, 30))))
        shards.append(piece)

    head_parts = [skull, socket, *skull_leaves, *upper, *laths]
    jaw_parts = [jaw, gum, *jaw_leaves, *lower]
    bake_keeping(head_parts + jaw_parts, upper + lower, rays=24, reach=0.35, floor=0.30, power=1.0)
    bake_ao(shards, reach=0.2, floor=0.3)
    size, up = 0.92, 0.06
    fit(head_parts + jaw_parts + fire + jaw_fire + shards, size, (0, 0, up))
    head = pivot('head', (0, 0, 0), head_parts + fire)
    pivot('jaw', (0, 0.28, -0.44), jaw_parts + jaw_fire, head)
    pivot('shards', (0, 0, 0), shards)
    finish('rosace')


if __name__ == '__main__':
    build()
