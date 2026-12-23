"""Things held in the right hand, and the puzzle pieces. Original designs. Writes src/assets/rooms/items.glb.

    blender --background --factory-startup --python blender/items.py [-- held_key padlock ...]   (names: build only those, no file)

All helpers take GAME axes (x right, y up, front +z). Every piece is a top-level empty at the origin.
Held things are modelled in the axes of the camera (x right, y up, -z ahead) around the point where they are gripped,
so they only need a position in front of the lens (HOLD), no rotation. `items_preview.py` makes the pictures and icons.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# The helpers (plate, loft, spun, settle ...) come from the living furniture: that file up to its build steps.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'furniture_live.py'), encoding='utf8') as live_file:
    exec(compile(live_file.read().split('\nstart(47)')[0], 'furniture_live.py', 'exec'))

GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'items.glb')
# Where the game shows each held thing, in camera space; rotation (0, 0, 0).
HOLD = {'held_lighter': (0.300, -0.225, -0.560), 'held_flashlight': (0.310, -0.235, -0.560), 'held_key': (0.300, -0.190, -0.540),
        'held_lockpick': (0.290, -0.185, -0.540), 'held_vitamins': (0.300, -0.215, -0.540), 'held_crucifix': (0.300, -0.260, -0.580)}
V = lambda *p: Vector(p)


# ---------------------------------------------------------------- helpers
GAME = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def axes(at, x, y, z):
    """A matrix in game axes that carries local x, y, z to the given directions."""
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(at)
    return m


def carry(objs, m):
    turn = GAME @ m @ GAME.inverted()
    for obj in objs:
        obj.data.transform(turn)
        obj.data.update()
    return objs


def turn_z(objs, degrees, at=(0, 0, 0)):
    return carry(objs, Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(degrees), 4, 'Z'))


def tint(obj, colours):
    """Colours vertex by vertex, before the dirt and shadows of `settle` are multiplied in."""
    paint(obj)
    for entry, c in zip(obj.data.color_attributes['Col'].data, colours):
        c = c if isinstance(c, tuple) else (c, c, c)
        entry.color = (*c, 1)
    return obj


def patch(mat, at, nu, nv, colour=None):
    """A sheet of nu x nv squares: at(u, v) gives the point, colour(u, v) its tint. u to the right and v up looks at the front."""
    grid = [(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    obj = mesh([at(u, v) for u, v in grid], faces, mat, angle=None)
    return tint(obj, [colour(u, v) for u, v in grid]) if colour else obj


def roundrect(w, d, r, k=3):
    """Corners of a rounded rectangle, counter-clockwise as (x, y)."""
    out = []
    for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(k + 1):
            a = math.pi / 2 * (q + j / k)
            out.append((sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)))
    return out


def tower(mat, w, d, r, rows, k=3, at=(0, 0, 0), caps=(True, True), angle=40):
    """A standing case with rounded corners: rows of (inset, y)."""
    return loft(mat, [[(at[0] + x, at[1] + y, at[2] - z) for x, z in roundrect(w - 2 * i, d - 2 * i, max(0.0004, r - i), k)] for i, y in rows], caps, angle)


def stroke(mat, pts, half, high, at):
    """A raised line with a ridge, as on engraved dials. at(x, y, h) puts a point of the page in space."""
    p = [Vector(q) for q in pts]
    closed = (p[0] - p[-1]).length < 1e-6
    verts, n = [], len(p)
    for k in range(n):
        a = p[k] - p[k - 1] if k else (p[-1] - p[-2] if closed else p[1] - p[0])
        b = p[k + 1] - p[k] if k < n - 1 else (p[1] - p[0] if closed else p[-1] - p[-2])
        a, b = a.normalized(), b.normalized()
        s = Vector((-a.y - b.y, a.x + b.x))
        s = s / max(0.6, s.dot(Vector((-a.y, a.x))))
        c = p[k] - (a * half if not k and not closed else -a * half if k == n - 1 and not closed else Vector((0, 0)))
        verts += [at(*(c + s * half), 0), at(*c, high), at(*(c - s * half), 0)]
    faces = [f for k in range(n - 1) for f in ((3 * k + 2, 3 * k + 5, 3 * k + 4, 3 * k + 1), (3 * k + 1, 3 * k + 4, 3 * k + 3, 3 * k))]
    return mesh(verts, faces, mat, angle=None)


ROUND = [(-0.27 * math.sin(math.tau * k / 9), 0.5 * math.cos(math.tau * k / 9)) for k in range(10)]
SIX = [(0.21, 0.42), (0.02, 0.50), (-0.19, 0.32), (-0.27, -0.06), (-0.18, -0.40), (0.03, -0.50), (0.25, -0.30), (0.18, 0.0), (-0.06, 0.05), (-0.26, -0.12)]
DIGITS = [[ROUND], [[(-0.20, 0.28), (0.03, 0.50), (0.03, -0.50)]], [[(-0.26, 0.27), (-0.14, 0.46), (0.10, 0.49), (0.26, 0.30), (0.18, 0.04), (-0.27, -0.50), (0.30, -0.50)]],
          [[(-0.26, 0.40), (0.0, 0.50), (0.22, 0.38), (0.20, 0.14), (-0.04, 0.03), (0.22, -0.10), (0.26, -0.34), (0.0, -0.50), (-0.28, -0.38)]],
          [[(0.13, -0.50), (0.13, 0.50), (-0.30, -0.20), (0.32, -0.20)]], [[(0.24, 0.50), (-0.19, 0.50), (-0.23, 0.06), (0.06, 0.13), (0.26, -0.06), (0.24, -0.34), (0.0, -0.50), (-0.28, -0.38)]],
          [SIX], [[(-0.28, 0.50), (0.28, 0.50), (-0.06, -0.50)]],
          [[(0.0, 0.05), (-0.21, 0.18), (-0.19, 0.42), (0.0, 0.50), (0.19, 0.42), (0.21, 0.18), (0.0, 0.05), (-0.26, -0.12), (-0.24, -0.40), (0.0, -0.50), (0.24, -0.40), (0.26, -0.12), (0.0, 0.05)]],
          [[(-x, -y) for x, y in SIX]]]


def short_strokes(line, most=0.60):
    """Long strokes in two or three pieces, so that they follow the round of the wheel."""
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        n = max(1, math.ceil(abs(b[1] - a[1]) / most))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


DIGITS = [[short_strokes(line) for line in lines] for lines in DIGITS]
LETTERS = {'H': [[(-0.28, -0.5), (-0.28, 0.5)], [(0.28, -0.5), (0.28, 0.5)], [(-0.28, 0), (0.28, 0)]], 'O': [ROUND], 'T': [[(0, -0.5), (0, 0.5)], [(-0.32, 0.5), (0.32, 0.5)]],
           'E': [[(0.24, 0.5), (-0.24, 0.5), (-0.24, -0.5), (0.24, -0.5)], [(-0.24, 0.02), (0.14, 0.02)]], 'L': [[(-0.22, 0.5), (-0.22, -0.5), (0.26, -0.5)]]}


def own(name, objs, at, parent, uv=None):
    """A mesh that is itself the named child (flame, lens, lamps), with its origin at `at`."""
    obj = join(objs, 'part')
    obj.data.transform(Matrix.Translation(-B(at)))
    obj.name = obj.data.name = name
    obj.parent, obj.location = parent, B(at)
    if uv:
        layer = obj.data.uv_layers.new(name='UVMap')
        for loop in obj.data.loops:
            p = obj.data.vertices[loop.vertex_index].co
            layer.data[loop.index].uv = (0.5 + p.x / uv[0], 0.5 + p.z / uv[1])
    return obj


def again(name, mesh_data, at, root, node=True):
    """The same mesh once more (it is stored once in the file): in an empty called `name`, or itself called so."""
    obj = bpy.data.objects.new(name + '_mesh' if node else name, mesh_data)
    bpy.context.scene.collection.objects.link(obj)
    if node:
        obj.parent = pivot(name, B(at), None, root)
    else:
        obj.parent, obj.location = root, B(at)
    return obj


def fine(objs, hook=None, reach=0.05, floor=0.30, grain=28.0):
    """`settle` for things seen from half a metre away."""
    return settle(objs, reach, floor, 0.0008, False, hook, grain, (0.96, 1.05))


# ---------------------------------------------------------------- the right hand
FINGERS = ((0.0300, 0.0920, 0.043, 0.028, 0.0225, 0.0096), (0.0103, 0.0965, 0.047, 0.031, 0.0235, 0.0099), (-0.0098, 0.0940, 0.044, 0.029, 0.0230, 0.0094), (-0.0285, 0.0860, 0.034, 0.021, 0.0200, 0.0082))
FLESH, KNUCKLE, CREASE = (1.0, 0.965, 0.94), (1.02, 0.93, 0.88), (0.70, 0.60, 0.55)


class Solid:
    """How far a point is from the surface of some meshes (negative inside)."""

    def __init__(self, objs):
        verts, faces = [], []
        for o in objs:
            first = len(verts)
            verts += [v.co.copy() for v in o.data.vertices]
            faces += [[i + first for i in p.vertices] for p in o.data.polygons]
        self.tree = BVHTree.FromPolygons(verts, faces)

    def near(self, p):
        at, normal, _, far = self.tree.find_nearest(B(p))
        side = B(p) - at
        out = side.normalized() if side.length > 1e-7 and side.dot(normal) >= 0 else normal
        return (far if side.dot(normal) >= 0 else -far), V(out.x, out.z, -out.y)


def limb(rows, sides=7):
    """Skin over rings (centre, sideways, outwards, half width, half height, tint)."""
    rings, colours = [], []
    for c, s, u, rx, ry, tone in rows:
        rings.append([c + s * math.cos(a) * rx + u * math.sin(a) * ry for a in (math.tau * k / sides for k in range(sides))])
        colours += [tone] * sides
    return tint(loft(bone, rings), colours)


def digit(points, backs, r, root, thumb=False):
    """A finger or thumb along its joints: knuckles, a crease at every joint, a flat pad and a nail. `backs`: where the back of each segment looks."""
    seg = [(b - a).normalized() for a, b in zip(points, points[1:])]
    up = [(u - d * u.dot(d)).normalized() for u, d in zip(backs, seg)]
    rows, last = [], len(seg) - 1

    def ring(c, d, u, k, tone=FLESH, flat=0.93):
        u = (u - d * u.dot(d)).normalized()
        rows.append((c, d.cross(u), u, r * k, r * k * flat, tone))
    ring(points[0], seg[0], up[0], root[0])
    if thumb:
        ring(points[0].lerp(points[1], 0.55), seg[0], up[0], root[1])
    for j in range(1, len(points) - 1):
        size = 1 - 0.055 * (j - 1)
        q = r * 0.85
        a, b, c = points[j] - seg[j - 1] * q, points[j], points[j] + seg[j] * q
        bulge = (b - (a + 2 * b + c) / 4) * 0.8
        for t, k, tone in ((0.3, 1.07, KNUCKLE), (0.8, 1.05, FLESH)) if j == 1 else ((0.22, 1.03, KNUCKLE), (0.5, 0.94, CREASE), (0.78, 1.02, KNUCKLE)):
            p = a.lerp(b, t).lerp(b.lerp(c, t), t) + bulge * math.sin(math.pi * t)
            ring(p, seg[j - 1].lerp(seg[j], t).normalized(), up[j - 1].lerp(up[j], t), size * k)
        if j < last:
            ring(points[j].lerp(points[j + 1], 0.52), seg[j], up[j], size * 0.945)
    end, d, u, size = points[-1], seg[-1], up[-1], 1 - 0.055 * (last - 1)
    long = (points[-1] - points[-2]).length
    ring(end - d * long * 0.48 - u * r * 0.03, d, u, size * 0.96)
    ring(end - d * r * 0.72 - u * r * 0.05, d, u, size * 0.88, KNUCKLE)
    ring(end - d * r * 0.24 - u * r * 0.10, d, u, size * 0.62, KNUCKLE)
    ring(end - u * r * 0.12, d, u, size * 0.26, KNUCKLE)
    limb(rows)
    side, verts, colours, m = d.cross(u), [], [], 3
    for back, k, high, tone in ((1.62, 0.80, 0.985, 0.86), (1.05, 0.97, 1.03, 1.0), (0.46, 0.90, 0.95, 1.0), (0.10, 0.70, 0.74, 1.16)):
        for i in range(m + 1):
            a = math.radians(-52 + 104 * i / m)
            trim = 0.20 * abs(i / m * 2 - 1) ** 2 * (1 if back > 1.5 else -1 if back < 0.2 else 0)
            verts.append(end - d * r * (back - trim) + side * math.sin(a) * r * k * size * 0.88 + u * (math.cos(a) * r * high * size * 0.92 - r * 0.02))
            colours.append(tone)
    obj = mesh(verts, [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(3) for i in range(m)], bone_nail, angle=None)
    tint(obj, colours)
    if B(u).dot(sum((f.normal for f in obj.data.polygons), Vector())) < 0:
        obj.data.flip_normals()


def chain(base, target, lengths, start, solid, r, turns=60):
    """Joints from base to target with fixed lengths, kept off the solid: for a thumb or finger that must touch a certain place."""
    p = [base]
    for d, long in zip(start, lengths):
        p.append(p[-1] + d.normalized() * long)
    for _ in range(turns):
        p[-1] = target.copy()
        for k in range(len(lengths) - 1, 0, -1):
            p[k] = p[k + 1] + (p[k] - p[k + 1]).normalized() * lengths[k]
        for k in range(len(lengths)):
            for t in (0.5, 1.0):
                far, out = solid.near(p[k].lerp(p[k + 1], t))
                if far < r * 0.92:
                    p[k + 1] = p[k + 1] + out * (r * 0.92 - far)
            p[k + 1] = p[k] + (p[k + 1] - p[k]).normalized() * lengths[k]
    return p


def hand(wrist, F, N, solid, fingers, thumb, cup=0.006):
    """The right hand. F: from the wrist to the knuckles, N: where the back of the hand looks. `fingers`, from the index to the little finger:
    ('curl', splay, highest bends) closes until it touches the solid; ('bend', splay, bends); ('reach', splay, target, first bends).
    thumb: (target of its tip, first direction, second direction)."""
    F = F.normalized()
    N = (N - F * N.dot(F)).normalized()
    T = N.cross(F)
    at = lambda t, n, f: wrist + T * t + N * n + F * f
    rings, tones, n = [], [], 12
    for f, w, h, t0, n0 in ((-0.030, 0.0245, 0.0190, 0, 0), (0.008, 0.0255, 0.0178, 0, 0), (0.040, 0.0360, 0.0182, 0.0015, 0), (0.072, 0.0415, 0.0162, 0.0005, 0), (0.091, 0.0395, 0.0132, 0.0005, -0.001), (0.0985, 0.0330, 0.0078, 0.001, -0.002)):
        for k in range(n):
            a = math.tau * k / n
            c, s = math.cos(a), math.sin(a)
            bend = cup * abs(c) ** 2 * ease(f / 0.07)
            tendon = 0.0007 * math.cos(c * 11) * (1 if s > 0.3 else 0) * ease(f / 0.05)
            tones.append(FLESH if s > -0.2 else (1.03, 0.94, 0.89))
            rings.append(at(t0 + w * math.copysign(abs(c) ** 0.75, c), n0 + h * math.copysign(abs(s) ** 0.85, s) - bend + tendon, f))
    body = tint(loft(bone, [rings[k:k + n] for k in range(0, len(rings), n)], (False, True)), tones)
    own_palm = Solid([body])
    turned_by = lambda splay, q: (F * math.cos(math.radians(splay)) + T * math.sin(math.radians(splay))) * math.cos(math.radians(q)) - N * math.sin(math.radians(q))
    for (t, f, a, b, c, r), (kind, splay, *more) in zip(FINGERS, fingers):
        base = at(t, 0.0012 - cup * (t / 0.0415) ** 2 - 0.03 * abs(t), f)
        lengths = (a, b, c)
        if kind == 'reach':
            target, bends = more
            q = [sum(bends[:k + 1]) for k in range(3)]
            joints = chain(base, target, lengths, [turned_by(splay, v) for v in q], solid, r)
        else:
            joints, total = [base], 0
            for k, long in enumerate(lengths):
                size = r * (1 - 0.055 * k)

                def clear(bend):
                    d = turned_by(splay, total + bend)
                    points = [joints[-1] + d * long * s for s in ((0.45, 0.7, 1.0) if k == 0 else (0.3, 0.6, 0.9, 1.1))]
                    return min(solid.near(p)[0] for p in points) > size * 0.90 and (k < 2 or min(own_palm.near(p)[0] for p in points) > size * 0.9)
                bend = more[0][k]
                if kind == 'curl':
                    bend = -24
                    while bend < more[0][k] and (clear(bend + 2) or not clear(bend) and bend < 0):
                        bend += 2
                total += bend
                joints.append(joints[-1] + turned_by(splay, total) * long)
        inner = at(t * 0.80, 0.0005, f - 0.040)
        points = [inner] + joints
        seg = [(q - p).normalized() for p, q in zip(points, points[1:])]
        backs = [N] + [-seg[k].cross(T) if seg[k].cross(T).length > 0.05 else N for k in range(1, 4)]   # in the plane of the bend
        digit(points, backs, r, (0.80, 0.92))
    target, d1, d2 = thumb
    base = at(0.0215, -0.0090, 0.0230)
    joints = chain(base, target, (0.041, 0.030, 0.0255), (d1, d2, d2), solid, 0.0110)
    away = solid.near(joints[-1])[1]
    digit([base + (base - joints[1]) * 0.12] + joints[1:], [away.lerp(T, 0.5), away.lerp(T, 0.2), away], 0.0110, (1.42, 1.48), True)
    web = [at(0.030, -0.006, 0.050), at(0.0345, -0.007, 0.066), base.lerp(joints[1], 0.62)]   # skin between thumb and palm
    middle = sum(web, Vector()) / 3
    along, across = (joints[1] - base).normalized(), F
    skin = bead(bone, (0, 0, 0), (1, 1, 1), 7, 4)
    third = along.cross(across).normalized()
    carry([skin], axes(middle, along * 0.024, third * 0.0105, third.cross(along).normalized() * 0.020))
    if along.cross(third).dot(third.cross(along).normalized()) < 0:
        skin.data.flip_normals()
    tint(skin, [FLESH] * len(skin.data.vertices))


def sleeve(wrist, D, roll=0.0, start=0.110):
    """The sleeve of the left `arm`, cut shorter: dark cloth, turned-up cuff with one brass button, white shirt cuff. D: from the elbow to the wrist."""
    first, n, rings, tones = len(parts), 12, [], []
    rows = [start + (0.380 - start) * k / 6 for k in range(7)]
    for i, s in enumerate(rows):
        r = 0.0700 - 0.0155 * (s - 0.004) / 0.376
        for k in range(n):
            a = math.tau * k / n
            fold = 0.0062 * math.sin(i * 2.9 + 1.1 * math.sin(a + 0.4) + 0.7 * math.sin(2 * a)) * (1.25 - s * 1.4)
            fold += 0.0070 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, s * 15)))
            tones.append(max(0.45, min(1.7, 1 + fold * 62 + 0.12 * math.sin(3 * a))))
            rings.append(((r + fold) * math.cos(a) * 0.96, (r + fold) * math.sin(a), -s))
    tint(loft(coat_dark, [rings[k:k + n] for k in range(0, len(rings), n)], (False, False), out=1), tones)
    cuff = lambda s, r: [(r * math.cos(math.tau * k / n) * 0.97, r * math.sin(math.tau * k / n), -s) for k in range(n)]
    loft(coat_cuff, [cuff(0.352, 0.0520), cuff(0.348, 0.0605), cuff(0.356, 0.0630), cuff(0.405, 0.0600), cuff(0.410, 0.0545)], (False, False), 55)
    loft(shirt_white, [cuff(0.390, 0.0450), cuff(0.434, 0.0425), cuff(0.437, 0.0385), cuff(0.408, 0.0340)], (False, False), 55)
    for r, s in ((0.0560, 0.4085), (0.0350, 0.4095)):   # darkness up the sleeve
        flat(coat_deep, [(r * math.cos(-math.tau * k / 12) * 0.97, r * math.sin(-math.tau * k / 12)) for k in range(12)], -s)
    seam = [(math.sin(math.radians(-118)) * r, math.cos(math.radians(-118)) * r, -s) for s, r in ((start, 0.067), (0.20, 0.062), (0.352, 0.056))]
    rod(coat_cuff, seam, 0.0022, 3)
    button = len(parts)
    spun(brass, [(0.0078, 0), (0.0080, 0.0024), (0.0062, 0.0040), (0.0040, 0.0032), (0, 0.0034)], sides=10)
    carry(parts[button:], Matrix.Rotation(math.radians(34 + roll), 4, 'Z') @ Matrix.Translation(V(0, 0.0590, -0.386)))
    D = D.normalized()
    up = (V(0, 1, 0) - D * D.y).normalized()
    carry(parts[first:], axes(wrist, D.cross(up), up, -D) @ Matrix.Translation(V(0, 0, 0.450)))


def fist(yaw, lift, lean=0.0):
    """F and N of a hand that holds something upright: the fingers point left by `yaw`, rise by `lift`; the palm looks left and back at the player."""
    y, p, q = (math.radians(v) for v in (yaw, lift, lean))
    F = V(-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p))
    N = V(math.cos(y), 0, -math.sin(y))
    return F, (Matrix.Rotation(q, 3, F) @ N)


def skin_shade(p, n, name):
    if not name.startswith('bone'):
        return 1.0
    return 1 + 0.07 * noise.noise(Vector((p[0] * 70, p[1] * 70, p[2] * 70)))


def held(name, thing, build_hand, children=()):
    """thing() models the object, build_hand(solid) the hand round it; children are (function, ...) that add their own nodes."""
    random.seed(11)
    thing()
    build_hand(Solid(list(parts)))
    root = pivot(name, (0, 0, 0), [fine(take(), skin_shade)])
    for child in children:
        child(root)
    return root


# ---------------------------------------------------------------- lighter
LID, WICK = (-0.0275, 0.0402, 0.0), (0.0, 0.0615, 0.0)


def crown(mat, size, at, low, high, inset=0.0008):
    return plate(mat, [(a * size, b * size) for a, b in CROWN], [(0, low), (inset, high)], at, back=False)


def thing_lighter():
    tower(brass, 0.056, 0.024, 0.0075, [(0.0024, -0.0400), (0, -0.0378), (0, -0.0310), (0.0011, -0.0300), (0, -0.0290), (0, 0.0335), (0.0011, 0.0345), (0, 0.0355), (0, 0.0386), (0.0014, 0.0402)], 2, angle=48)
    crown(gold_pale, 0.0195, (0, 0.0040, 0), 0.0118, 0.0140)
    rod(gold_pale, [(0.0185 * math.cos(a), 0.0035 + 0.0235 * math.sin(a), 0.0122) for a in (math.tau * k / 16 for k in range(16))], 0.0010, 3, True)
    for s in (-1, 1):   # small leaves over and under the crown
        plate(gold_pale, [(-0.0065, 0.0035 + s * 0.0165), (0, 0.0035 + s * 0.0165 - 0.0018), (0.0065, 0.0035 + s * 0.0165), (0, 0.0035 + s * 0.0165 + 0.0018)], [(0, 0.0118), (0.0008, 0.0134)], back=False)
    for z0, z1 in ((-0.0088, -0.0030), (0.0030, 0.0088)):
        rod(brass, [(LID[0] - 0.0012, LID[1], z0), (LID[0] - 0.0012, LID[1], z1)], 0.0024, 6)
    tower(steel, 0.034, 0.0150, 0.0060, [(0.0, 0.0400), (0, 0.0590), (0.0018, 0.0600), (0.0022, 0.0560)], 2, caps=(False, False))
    flat(ink, [(x, z) for x, z in roundrect(0.0300, 0.0110, 0.0045, 2)], 0.0565)
    carry(parts[-1:], Matrix.Rotation(math.radians(-90), 4, 'X'))
    for x in (-0.0095, 0, 0.0095):
        for y in (0.0455, 0.0530):
            flat(ink, [(x + 0.0022 * math.cos(math.tau * k / 6), y + 0.0022 * math.sin(math.tau * k / 6)) for k in range(6)], 0.0077)
    n = 9   # striking wheel with teeth
    ring = [((0.0078 if k % 2 else 0.0066) * math.cos(math.pi * k / n), (0.0078 if k % 2 else 0.0066) * math.sin(math.pi * k / n)) for k in range(2 * n)]
    plate(steel, ring, [(0, -0.0038), (0, 0.0038)], (0.0190, 0.0545, 0), angle=20)
    for s in (-1, 1):
        plate(brass, [(0.0140, 0.0400), (0.0262, 0.0400), (0.0252, 0.0565), (0.0215, 0.0585), (0.0165, 0.0560)], [(0, s * 0.0058 - 0.0007), (0, s * 0.0058 + 0.0007)])
    rod(shirt, [(0, 0.0550, 0), (0.0002, 0.0600, 0), (0, 0.0625, 0)], lambda t: 0.0022 - 0.0008 * t, 5)


def lighter_lid():
    x, y = LID[0] + 0.0275, LID[1]
    tower(brass, 0.056, 0.024, 0.0075, [(0.0020, 0.012), (0.0020, 0.0004), (0, 0.0004), (0, 0.0060), (0.0011, 0.0070), (0, 0.0080), (0, 0.0282), (0.0026, 0.0310)], 2, at=(x, y, 0), caps=(False, True), angle=48)
    flat(ink, roundrect(0.0520, 0.0200, 0.0055, 3)[::-1], -0.012)
    carry(parts[-1:], Matrix.Translation(V(x, y, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
    rod(brass, [(LID[0] - 0.0012, y, -0.0031), (LID[0] - 0.0012, y, -0.0027)], 0.0024, 6)


def lighter_flame():
    """A teardrop 5 cm high that leans a little; blue at the root, white in the belly."""
    rows, rings, tones = 8, [], []
    for k in range(rows + 1):
        t = k / rows
        r = 0.0088 * (math.sin(math.pi * min(1, t * 0.94 + 0.05) ** 0.62) ** 0.9 * (1 - 0.28 * t)) if k < rows else 0.0003
        c = V(0.0016 * math.sin(t * 3.2), 0.050 * t, 0)
        rings.append([V(*WICK) + c + V(r * math.cos(math.tau * j / 8), 0, -r * math.sin(math.tau * j / 8)) for j in range(8)])
        tones += [(0.45, 0.62, 1.0) if k == 0 else (1.0, 0.86 + 0.14 * math.sin(math.pi * t), 0.42 + 0.45 * math.sin(math.pi * min(1, t * 1.4)))] * 8
    return tint(loft(glow_flame, rings), tones)


def held_lighter():
    F, N = fist(48, 20, -6)
    grip = V(0, -0.017, 0)
    wrist = grip + N.normalized() * 0.0435 - F * 0.088

    def around(solid):
        hand(wrist, F, N, solid, [('curl', 2, (80, 95, 60)), ('curl', 0, (80, 95, 60)), ('curl', -2, (82, 95, 60)), ('curl', -5, (84, 95, 60))], (V(0.0130, 0.0470, 0.0175), V(-0.35, 0.75, 0.35), V(-0.6, 0.8, -0.1)))
        sleeve(wrist, V(-0.62, 0.42, -0.66))

    def moving(root):
        lighter_lid()
        lid = pivot('lid', B(LID), [fine(take())], root)
        lid.rotation_euler.y = -math.radians(118)   # open; 0 closes it
        lighter_flame()
        own('flame', take(), WICK, root)
    held('held_lighter', thing_lighter, around, (moving,))


# ---------------------------------------------------------------- flashlight
GLASS_Z = -0.1400


def thing_flashlight():
    rows = [(0.0186, -0.0560)]   # leather in padded rings, sewn
    for k in range(7):
        z = -0.0540 + k * 0.0164
        rows += [(0.0200, z + 0.0050), (0.0200, z + 0.0114), (0.0190, z + 0.0164)]
    spun(leather_black, rows, sides=12, page=True, angle=70)
    spun(brass, [(0.0202, 0.0600), (0.0224, 0.0612), (0.0224, 0.0660), (0.0205, 0.0676), (0.0205, 0.0760), (0.0216, 0.0790), (0.0120, 0.0860), (0, 0.0880)], sides=14, page=True, angle=35)
    keep(torus('part', brass, 0.0095, 0.0014, B((0, -0.007, 0.0925)), (0, 0, 0), 10, 3))
    carry(parts[-1:], Matrix.Translation(V(0, -0.007, 0.0925)) @ Matrix.Rotation(math.radians(62), 4, 'X') @ Matrix.Translation(V(0, 0.007, -0.0925)))
    head = [(0.0300, -0.1385), (0.0318, -0.1460), (0.0362, -0.1460), (0.0374, -0.1425), (0.0374, -0.1330), (0.0350, -0.1310), (0.0350, -0.1200), (0.0325, -0.1090), (0.0256, -0.0930), (0.0222, -0.0850), (0.0222, -0.0750), (0.0244, -0.0735), (0.0244, -0.0685), (0.0216, -0.0670), (0.0204, -0.0560)]
    spun(brass, head, sides=16, page=True, angle=35)
    for k in range(5):   # screws round the head
        a = math.radians(-100 + 50 * k)
        dome(gold_light, 0, 0, 0, 0.0023, 5, False)
        carry(parts[-1:], Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation(V(0, 0.0368, -0.1375)))
    # The slide switch, on top.
    plate(brass, roundrect(0.0105, 0.0330, 0.0050, 2), [(0, 0), (0, 0.0024), (0.0012, 0.0032)], back=False)
    carry(parts[-1:], Matrix.Translation(V(0, 0.0186, -0.0350)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
    block(gold_light, 0.0074, 0.0042, 0.0092, 0, 0.0232, -0.0400, 0.0014)


def flashlight_lens():
    return spun(glow_lens, [(0, GLASS_Z - 0.0030), (0.0180, GLASS_Z - 0.0018), (0.0312, GLASS_Z + 0.0012)], sides=16, page=True, angle=60)


def held_flashlight():
    # It lies across the palm: the hand comes from the right, palm up, the fingers close over the top, the thumb lies along it.
    N = V(0.06, -1.0, 0.10)
    F = V(-0.84, 0.10, -0.52)
    F = (F - N.normalized() * F.dot(N.normalized())).normalized()
    wrist = V(0, 0, 0.012) + N.normalized() * 0.0355 - F * 0.074

    def around(solid):
        hand(wrist, F, N, solid, [('curl', 4, (75, 95, 60)), ('curl', 1, (75, 95, 60)), ('curl', -2, (78, 95, 60)), ('curl', -5, (80, 95, 60))], (V(0.0120, 0.0255, -0.0580), V(0.5, 0.3, -0.9), V(-0.3, 0.5, -0.9)))
        sleeve(wrist, V(-0.62, 0.40, -0.68), 10)

    def moving(root):
        flashlight_lens()
        own('lens', take(), (0, 0, GLASS_Z), root)
        pivot('beam', B((0, 0, GLASS_Z - 0.0035)), None, root)
    held('held_flashlight', thing_flashlight, around, (moving,))


# ---------------------------------------------------------------- key
KEY_TURN = 122
HOOK = (-0.0385, -0.0085, 0.0045)   # where the tag's ring hangs
TAG = (0, -0.0480)                    # middle of the tag below the hook


def thing_key():
    first, z = len(parts), 0.0
    for a in (90, 180, 270):
        keep(torus('part', brass, 0.0160, 0.0044, B((0.0190 * math.cos(math.radians(a)), 0.0190 * math.sin(math.radians(a)), z)), (90, 0, 0), 13, 5))
    dome(gold_light, 0, 0, z + 0.0025, 0.0088, 8)
    shank = [(0.0064, -0.002), (0.0064, 0.021), (0.0116, 0.024), (0.0116, 0.030), (0.0070, 0.033), (0.0100, 0.039), (0.0064, 0.045), (0.0060, 0.120), (0.0088, 0.123), (0.0088, 0.128), (0.0058, 0.131), (0.0058, 0.163), (0, 0.167)]
    part = len(parts)
    spun(brass, shank, sides=9, angle=50)
    turn_z(parts[part:], -90)
    bit = [(0.130, -0.003), (0.130, -0.034), (0.1365, -0.040), (0.1395, -0.040), (0.1395, -0.028), (0.1440, -0.028), (0.1440, -0.040), (0.1530, -0.040), (0.1530, -0.021), (0.1570, -0.021), (0.1570, -0.036), (0.1605, -0.036), (0.1605, -0.003)]
    plate(brass, bit, [(0, -0.0040), (0, 0.0032), (0.0010, 0.0042)], (0, 0, z))
    flat(brass_dark, [(0.1330, -0.010), (0.1330, -0.017), (0.1590, -0.017), (0.1590, -0.010)], 0.0044, (0, 0, z))
    a = math.radians(KEY_TURN)
    turn_z(parts[first:], KEY_TURN, (-0.026 * -math.cos(a), 0.026 * math.sin(a), 0))
    keep(torus('part', gold_light, 0.0105, 0.0013, B((HOOK[0] + 0.0030, HOOK[1] + 0.0090, 0.0010)), (90, 0, 24), 12, 3))


def key_tag():
    x, y, z = HOOK
    for k in range(3):   # links
        keep(torus('part', brass, 0.0042, 0.0011, B((x, y - 0.0030 - 0.0062 * k, z)), (90, 0, 90 if k % 2 == 0 else 0), 7, 3))
        for v in parts[-1].data.vertices:
            v.co.z = (y - 0.0030 - 0.0062 * k) + (v.co.z - (y - 0.0030 - 0.0062 * k)) * 1.15
    cx, cy = x + TAG[0], y + TAG[1]
    keep(torus('part', brass, 0.0052, 0.0017, B((cx, cy + 0.0235, z)), (90, 0, 0), 9, 3))
    outer = oval(0.0580, 0.0420, 22)
    plate(brass, outer, [(0, -0.0016), (0, 0.0014), (0.0012, 0.0026), (0.0030, 0.0026), (0.0040, 0.0012)], (cx, cy, z))
    flat(tag_face, oval(0.0506, 0.0346, 22), 0.0014, (cx, cy, z))


def held_key():
    F, N = fist(52, 14, -4)
    T = N.cross(F)
    wrist = V(0.0, 0, 0) - T * 0.038 + N * 0.044 - F * 0.088

    def around(solid):
        hand(wrist, F, N, solid, [('reach', 2, V(0.004, -0.002, -0.0130), (45, 65, 30)), ('bend', 0, (64, 82, 48)), ('bend', -2, (72, 88, 52)), ('bend', -5, (78, 90, 54))], (V(-0.004, 0.004, 0.0155), V(-0.3, 0.6, 0.7), V(-0.9, 0.3, 0.1)))
        sleeve(wrist, V(-0.62, 0.44, -0.65))

    def moving(root):
        key_tag()
        pivot('tag', B(HOOK), [fine(take())], root)
    held('held_key', thing_key, around, (moving,))


# ---------------------------------------------------------------- lockpicks
def one_pick(handle, turn, tip, grip=0.034, long=0.098):
    """A pick drawn upright from its handle, then turned."""
    first = len(parts)
    spun(handle, [(0, -grip), (0.0030, -grip), (0.0044, -grip + 0.0030), (0.0036, -grip + 0.0070), (0.0044, -grip * 0.45), (0.0036, 0.0060), (0.0050, 0.0080), (0.0050, 0.0110), (0.0030, 0.0135)], sides=8, angle=50)
    rod(steel, [(0, 0.012, 0), (0, long * 0.6, 0), (0, long * 0.86, 0)] + [(a, long * 0.86 + b, 0) for a, b in tip], lambda t: 0.0026 - 0.0008 * t, 6)
    return turn_z(parts[first:], turn)


def thing_lockpick():
    one_pick(ebony, 38, [(0.0010, 0.006), (0.0045, 0.012), (0.0105, 0.0145)])
    # The tension wrench: a flat bar with a twist and a square foot.
    first = len(parts)
    loft(steel, [[(s * c + x, y, t * 0.0011 * (1 if k < 3 else 1.3)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, (x, y, c) in enumerate(((0, -0.036, 0.0036), (0, 0.030, 0.0036), (0, 0.082, 0.0030)))], angle=30)
    loft(steel, [[(x, y + s * 0.0030, t * 0.0013) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, y in ((0.0028, 0.0808), (-0.0180, 0.0845))], angle=30)
    turn_z(parts[first:], 8, (0.0030, 0, 0.0052))


def leather_roll(wrist, F, N):
    """The open roll: a coil against the ball of the thumb, its leather lying along the fingers, with loops full of picks."""
    T, first = N.cross(F), len(parts)
    spiral = [(0.0430 + r * math.cos(a), 0.0330 + r * math.sin(a)) for r, a in ((0.0035 + 0.0085 * t, math.radians(250 + 900 * (1 - t))) for t in (k / 20 for k in range(21)))]
    sheet(leather, spiral + [(0.0600, 0.0218), (0.0780, 0.0190), (0.0940, 0.0180), (0.1120, 0.0230), (0.1270, 0.0315), (0.1370, 0.0440)], 0.0028, 0.074)
    sheet(leather_light, [(0.0620, 0.0238), (0.0780, 0.0212), (0.0940, 0.0202), (0.1110, 0.0250), (0.1235, 0.0322)], 0.0028, 0.034)   # pocket
    carry(parts[-1:], Matrix.Translation(V(0, 0, -0.0170)))
    for k, (x, y) in enumerate(((0.0680, 0.0258), (0.0800, 0.0236), (0.0920, 0.0232), (0.1040, 0.0258), (0.1140, 0.0300))):
        rod(thread_pale, [(x - 0.0055, y + 0.0004, -0.0335), (x - 0.0055, y + 0.0004, -0.0005)], 0.0006, 3)
        rod(steel if k % 2 else brass, [(x, y - 0.0005, -0.010), (x, y + 0.0006, 0.014 + 0.004 * (k % 3)), (x + 0.003 * (k % 2), y + 0.0006, 0.022 + 0.004 * (k % 3))], lambda t: 0.0021 - 0.0008 * t, 5)
    carry(parts[first:], axes(wrist - T * 0.012, F, -N, T))


def held_lockpick():
    F, N = fist(50, 16, 4)
    T = N.cross(F)
    wrist = -T * 0.043 + N * 0.044 - F * 0.090

    def around(solid):
        leather_roll(wrist, F, N)
        low = (24, 40, 46)
        hand(wrist, F, N, solid, [('reach', 3, V(0.0, -0.003, -0.0140), (38, 62, 28)), ('bend', 0, low), ('bend', -2, low), ('bend', -7, (12, 22, 26))], (V(-0.003, 0.002, 0.0180), V(-0.3, 0.6, 0.7), V(-0.9, 0.3, 0.1)))
        sleeve(wrist, V(-0.62, 0.44, -0.65))
    held('held_lockpick', thing_lockpick, around)


# ---------------------------------------------------------------- vitamins
def thing_vitamins():
    spun(glass, [(0, -0.0480), (0.0230, -0.0500), (0.0285, -0.0478), (0.0300, -0.0440), (0.0300, 0.0250), (0.0288, 0.0320), (0.0245, 0.0385), (0.0172, 0.0425), (0.0165, 0.0470)], sides=20, angle=60)
    spun(enamel, [(0.0190, 0.0440), (0.0205, 0.0452), (0.0205, 0.0480), (0.0195, 0.0490), (0.0195, 0.0610), (0.0205, 0.0620), (0.0200, 0.0650), (0.0165, 0.0668), (0, 0.0668)], sides=18, angle=35)
    for k in range(12):   # grip ribs
        a = math.radians(-100 + 17 * k)
        block(paper_grey, 0.0018, 0.0112, 0.0014, 0.0197 * math.sin(a), 0.0550, 0.0197 * math.cos(a), 0)
        carry(parts[-1:], Matrix.Translation(V(0.0197 * math.sin(a), 0, 0.0197 * math.cos(a))) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation(V(-0.0197 * math.sin(a), 0, -0.0197 * math.cos(a))))
    first = len(parts)
    wrap(paper_cream, 0.03040, -98, 98, -0.0410, 0.0220, 14)
    for y0, y1 in ((-0.0395, -0.0372), (0.0182, 0.0205)):
        wrap(paper_red, 0.03075, -98, 98, y0, y1, 14)
    wrap(cross_red, 0.03090, -13, 13, -0.0235, 0.0145, 4)   # the red cross
    wrap(cross_red, 0.03090, -36, -13, -0.0110, 0.0020, 3)
    wrap(cross_red, 0.03090, 13, 36, -0.0110, 0.0020, 3)
    for y, a in ((-0.0282, 30), (-0.0322, 22)):   # small print
        wrap(ink, 0.03090, -a, a, y - 0.0009, y + 0.0009, 5)
    carry(parts[first:], Matrix.Rotation(math.radians(-14), 4, 'Y'))


def held_vitamins():
    F, N = fist(50, 18, -4)
    wrist = V(0, -0.012, 0) + N.normalized() * 0.0470 - F * 0.084

    def around(solid):
        hand(wrist, F, N, solid, [('curl', 3, (80, 95, 60)), ('curl', 1, (80, 95, 60)), ('curl', -2, (82, 95, 60)), ('curl', -5, (84, 95, 60))], (V(0.0020, 0.0360, 0.0360), V(-0.45, 0.65, 0.4), V(-0.9, 0.5, 0.0)))
        sleeve(wrist, V(-0.62, 0.42, -0.66))
    held('held_vitamins', thing_vitamins, around)


# ---------------------------------------------------------------- crucifix
CROSS_Y, CROSS_K = 0.118, 1.16


def thing_crucifix():
    first = len(parts)

    def branch(long, flare=1.0):
        side = [(0.0095, 0.0095), (0.0112, long - 0.026), (0.0205 * flare, long - 0.0235), (0.0240 * flare, long - 0.0150), (0.0165 * flare, long - 0.0095), (0.0125, long - 0.0015)]
        return side + [(0, long + 0.0055)] + [(-a, b) for a, b in reversed(side[1:])]
    pts = []
    for turn, long in ((0, 0.074), (90, 0.068), (180, 0.172), (270, 0.068)):
        a = math.radians(turn)
        pts += [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in branch(long)]
    plate(glow_cross, pts, [(-0.0016, -0.0010), (-0.0016, 0.0010)], angle=None, back=False)   # the thin line of light along the edge
    plate(ebony, pts, [(0.0010, -0.0060), (0.0002, 0.0050), (0.0016, 0.0066)])
    b = 0.0050
    inlay = [(b, b), (b, 0.052), (-b, 0.052), (-b, b), (-0.046, b), (-0.046, -b), (-b, -b), (-b, -0.148), (b, -0.148), (b, -b), (0.046, -b), (0.046, b)]
    plate(brass, inlay, [(0, 0.0062), (0.0004, 0.0082), (0.0016, 0.0088)], back=False)
    for k in range(4):   # rays between the arms
        a = math.radians(45 + 90 * k)
        d, s = V(math.cos(a), math.sin(a)), V(-math.sin(a), math.cos(a))
        for t, long in ((-0.30, 0.0245), (0, 0.0330), (0.30, 0.0245)):
            e = (d + s * t).normalized()
            q = V(-e.y, e.x)
            plate(brass, [tuple(e * 0.008 - q * 0.0026), tuple(e * long), tuple(e * 0.008 + q * 0.0026)], [(0, -0.0015), (0.0004, 0.0058)], back=False)
    flower(brass, 0.0150, 0, 0, 0.0080, 0, 6, 0.0050)
    dome(gold_light, 0, 0, 0.0125, 0.0050, 8)
    for x, y in ((0, 0.0625), (0.0565, 0), (-0.0565, 0), (0, -0.1605)):
        plate(brass, [(0.0105, 0), (0.0036, 0.0036), (0, 0.0105), (-0.0036, 0.0036), (-0.0105, 0), (-0.0036, -0.0036), (0, -0.0105), (0.0036, -0.0036)], [(0, 0.0064), (0.0008, 0.0084)], (x, y, 0), back=False)
        dome(gold_light, x, y, 0.0088, 0.0036, 7)
    keep(torus('part', brass, 0.0068, 0.0016, B((0, 0.0860, 0)), (90, 0, 0), 9, 3))
    for o in parts[first:]:
        place(o, B((0, CROSS_Y, 0)), (0, 0, 0), CROSS_K)


def held_crucifix():
    F, N = fist(54, 16, -4)
    wrist = V(0, 0, 0) + N.normalized() * 0.0300 - F * 0.090

    def around(solid):
        hand(wrist, F, N, solid, [('curl', 2, (78, 100, 62)), ('curl', 0, (80, 100, 62)), ('curl', -2, (82, 100, 62)), ('curl', -5, (84, 100, 62))], (V(-0.0130, 0.0310, 0.0190), V(-0.3, 0.7, 0.6), V(-0.9, 0.3, -0.1)))
        sleeve(wrist, V(-0.62, 0.46, -0.64))
    held('held_crucifix', thing_crucifix, around)


# ---------------------------------------------------------------- padlock
WHEEL_Y, WHEEL_Z, WHEEL_R, PITCH, FRONT = -0.160, 0.050, 0.036, 0.0545, 0.066


def lion(at, size, faces):
    """A lion's mask: the face modelled like clay, the mane in two rows of separate locks, eyes and nose cut in after."""
    first = len(parts)
    bead(brass, (0, 0.02, 0.02), (0.40, 0.47, 0.24), 14, 8)
    for s in (-1, 1):
        bead(brass, (s * 0.115, -0.215, 0.33), (0.135, 0.110, 0.135), 10, 6)      # muzzle
        bead(brass, (s * 0.265, -0.040, 0.19), (0.115, 0.150, 0.095), 8, 6)       # cheekbone
        rod(brass, curve([(s * 0.050, 0.130, 0.330), (s * 0.150, 0.215, 0.320), (s * 0.300, 0.165, 0.200)], 4), lambda t: 0.062 * (1 - 0.40 * t), 6)   # brow
        bead(brass, (s * 0.330, 0.360, 0.150), (0.100, 0.115, 0.070), 8, 5)       # ear
    rod(brass, curve([(0, 0.36, 0.21), (0, 0.13, 0.30), (0, -0.09, 0.42)], 4), lambda t: 0.070 + 0.028 * t, 8)
    bead(brass, (0, -0.430, 0.20), (0.125, 0.075, 0.110), 8, 5)                   # chin
    objs = parts[first:]
    del parts[first:]
    keep(fuse(objs, 'part', 0.026, 1, faces))
    for count, r0, r1, z0, z1, wide, off in ((8, 0.34, 0.70, 0.150, 0.110, 0.150, 0.5), (13, 0.50, 0.90, 0.060, 0.020, 0.150, 0.0)):   # locks, each with a ridge and a curled tip
        for k in range(count):
            a = math.radians(-58 + 296 * (k + off) / (count - 1 + 2 * off))
            d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0) * (1 if math.cos(a) > 0 else -1)
            rings = []
            for t, w, high in ((0.0, 0.70, 0.5), (0.45, 1.05, 1.0), (0.80, 0.62, 0.72), (1.0, 0.04, 0.0)):
                c = d * (r0 + (r1 - r0) * t) - s * 0.16 * t * t + V(0, 0, z0 + (z1 - z0) * t)
                rings.append([c - s * wide * w, c - V(0, 0, 0.05), c + s * wide * w, c + V(0, 0, 0.115 * high)])
            loft(brass if off else brass_dark if k % 2 else brass, rings, (False, False), 60)
    nose = [(-0.085, -0.075), (-0.030, -0.150), (0.030, -0.150), (0.085, -0.075), (0.0, -0.045)]
    plate(ink, nose, [(0, 0.40), (0.012, 0.505)], back=False)
    for s in (-1, 1):
        plate(ink, [(s * x, y) for x, y in ((0.090, 0.070), (0.150, 0.028), (0.225, 0.070), (0.160, 0.105))][::s], [(0, 0.20), (0.006, 0.292)], back=False)
        plate(gold_light, [(s * x, y) for x, y in ((0.135, 0.062), (0.160, 0.046), (0.182, 0.066), (0.158, 0.088))][::s], [(0, 0.29), (0.004, 0.300)], back=False)
    flat(ink, [(-0.15, -0.330), (0, -0.375), (0.15, -0.330), (0.09, -0.300), (0, -0.318), (-0.09, -0.300)], 0.318)
    return carry(parts[first:], Matrix.Translation(V(*at)) @ Matrix.Scale(size, 4))


def digit_wheel(k, root):
    x = (k - 2) * PITCH
    if k:
        return again(f'wheel{k + 1}', bpy.data.objects['wheel1'].children[0].data, (x, WHEEL_Y, WHEEL_Z), root)
    keep(lathe('part', drum_brass, [(WHEEL_R, -0.0215), (WHEEL_R, 0.0215)], 18))
    carry(parts[-1:], Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(10), 4, 'Y'))
    for d, lines in enumerate(DIGITS):   # the next higher digit stands above and comes down to the front when the wheel turns by +36 degrees
        for line in lines:
            def on_drum(px, py, up, a0=math.radians(36 * d)):
                a = a0 + py * 0.0188 / WHEEL_R
                r = WHEEL_R - 0.0001 + up
                return (px * 0.0262, r * math.sin(a), r * math.cos(a))
            stroke(digit_ink, line, 0.094, 0.0015, on_drum)
    wheel = fine(take(), reach=0.004, floor=0.75)
    wheel.data.transform(Matrix.Translation(B((x, WHEEL_Y, WHEEL_Z))))
    pivot(f'wheel{k + 1}', B((x, WHEEL_Y, WHEEL_Z)), [wheel], root)


def padlock():
    """Hangs with its back against z = 0; the middle of the whole lock (0.36 x 0.5) is the origin."""
    right = [(0.050, -0.2430), (0.098, -0.2290), (0.140, -0.2160), (0.166, -0.2020), (0.1760, -0.1700), (0.1730, -0.1000), (0.1800, -0.0400), (0.1740, 0.0180), (0.1500, 0.0560), (0.1120, 0.0800), (0.060, 0.0860)]
    pts = [(0, -0.2500)] + right + [(-x, y) for x, y in reversed(right)]
    plate(brass, pts, [(0.006, 0), (0, 0.0060), (0, 0.0240), (0.007, 0.0280), (0, 0.0340), (0, 0.0560), (0.010, 0.0680), (0.019, FRONT)], back=False)
    # The wheels' window.
    wide = PITCH * 5
    flat(ink, rect(wide, 0.070, 0, WHEEL_Y), FRONT + 0.0006)
    for s in (-1, 1):
        block(brass, wide + 0.022, 0.0120, 0.0200, 0, WHEEL_Y + s * 0.0385, FRONT + 0.0060, 0.0040)
        block(brass, 0.0110, 0.0760, 0.0200, s * (wide / 2 + 0.0050), WHEEL_Y, FRONT + 0.0060, 0)
    for k in range(4):
        block(brass, 0.0110, 0.0660, 0.0160, (k - 1.5) * PITCH, WHEEL_Y, FRONT + 0.0050, 0)
    for k in range(5):
        turned(brass, [(0.0264, 0), (0.0248, 0.0066), (0.0219, 0.0040)], (k - 2) * PITCH, -0.0925, FRONT, 14, (90, 0, 0))
    lion((0, 0.0100, FRONT - 0.006), 0.100, 310)
    for s in (-1, 1):
        turned(brass, [(0.0290, 0), (0.0285, 0.008), (0.0225, 0.018), (0.0170, 0.018)], s * 0.094, 0.0720, 0.034, 11)
        dome(gold_light, s * 0.150, -0.2080, FRONT + 0.001, 0.0058, 5)
    crown(gold_light, 0.021, (0, -0.2215, 0), FRONT - 0.001, FRONT + 0.0045, 0.0014)
    root = pivot('padlock', (0, 0, 0), [fine(take(), lambda p, n, name: 0.86 + 0.20 * noise.noise(Vector((p[0] * 22, p[1] * 22, p[2] * 22))) if name == 'brass' else 1.0, 0.05, 0.22)])
    foot, r = 0.0880, 0.0165   # the left leg stays in the lock, the right one is short
    arch = [(-0.094, foot - 0.120, 0.034), (-0.094, foot - 0.030, 0.034), (-0.094, foot + 0.040, 0.034)] + [(-0.094 * math.cos(a), foot + 0.0515 + 0.094 * math.sin(a), 0.034) for a in (math.pi * k / 10 for k in range(1, 10))] + [(0.094, foot + 0.040, 0.034), (0.094, foot - 0.050, 0.034)]
    rod(steel, arch, lambda t: r, 8)
    keep(torus('part', brass, 0.0168, 0.0036, B((-0.094, foot + 0.030, 0.034)), (0, 0, 0), 9, 3))
    keep(torus('part', brass, 0.0168, 0.0036, B((0.094, foot + 0.030, 0.034)), (0, 0, 0), 9, 3))
    top = max(v.co.z for o in parts for v in o.data.vertices)
    for o in parts:   # the whole lock is exactly 0.5 high
        for v in o.data.vertices:
            if v.co.z > foot + 0.05:
                v.co.z = foot + 0.05 + (v.co.z - foot - 0.05) * (0.25 - foot - 0.05) / (top - foot - 0.05)
    pivot('shackle', B((-0.094, foot, 0.034)), [fine(take())], root)
    for k in range(5):
        digit_wheel(k, root)
        x = (k - 2) * PITCH
        circle = [(0.022 * math.cos(math.tau * j / 16), 0.022 * math.sin(math.tau * j / 16)) for j in range(16)]
        if k:
            again(f'disc{k + 1}', bpy.data.objects['disc1'].data, (x, -0.0925, FRONT + 0.0052), root, False)
            continue
        plate(enamel, circle, [(0, 0.0020), (0, 0.0052)], (x, -0.0925, FRONT), back=False)
        own(f'disc{k + 1}', [settle(take(), 0.01, 0.9, 0.0008, False, None, 28.0, (1.0, 1.0))], (x, -0.0925, FRONT + 0.0052), root, (0.044, 0.044))


# ---------------------------------------------------------------- code paper
def codepaper():
    """21 x 29.7 cm, lying; its top points away from the reader (-z). Below z = -0.030 it is flat and empty."""
    w, h, clean = 0.210, 0.297, -0.030

    def height(x, z):
        up = max(0.0, (clean - z) / (h / 2 + clean))
        lift = 0.0030 * up * (0.5 + 0.5 * math.cos(z * 95)) + 0.0045 * up ** 2 * (abs(x) / 0.105) ** 3 + 0.0014 * up * noise.noise(Vector((x * 26, z * 26, 2)))
        return 0.0012 + max(0.0, lift) * (1 - 0.9 * math.exp(-(x / 0.05) ** 2 - ((z + 0.118) / 0.03) ** 2))

    def tone(u, v):
        x, z = (u - 0.5) * w, (0.5 - v) * h
        edge = min(1, min(u, 1 - u) * 9, min(v, 1 - v) * 12)
        crease = 0.16 * math.exp(-((z - clean) / 0.0055) ** 2) + 0.13 * math.exp(-((z - 0.066) / 0.0055) ** 2) + 0.10 * math.exp(-(x / 0.0075) ** 2)
        stain = 0.06 * noise.noise(Vector((x * 16, z * 16, 1)))
        t = (0.84 + 0.16 * edge) * (1 - crease) + stain
        return (t, t * (0.985 - 0.03 * (1 - edge)), t * (0.96 - 0.10 * (1 - edge)))
    us, vs = 12, 20
    patch(paper_letter, lambda u, v: ((u - 0.5) * w, height((u - 0.5) * w, (0.5 - v) * h) if v > 0.6 else 0.0012, (0.5 - v) * h), us, vs, tone)
    edges = [(i / us * w - w / 2, h / 2) for i in range(us + 1)] + [(w / 2, h / 2 - h * j / vs) for j in range(1, vs + 1)] + [(w / 2 - i / us * w, -h / 2) for i in range(1, us + 1)] + [(-w / 2, -h / 2 + h * j / vs) for j in range(1, vs + 1)]
    top = lambda x, z: height(x, z) if z < clean - 0.0001 else 0.0012
    mesh([(x, top(x, z), z) for x, z in edges] + [(x, 0.0, z) if z > clean else (x, max(0, top(x, z) - 0.0012), z) for x, z in edges], [(k, k + len(edges), k + 1 + len(edges), k + 1) for k in range(len(edges) - 1)], paper_letter, angle=None)
    # Letterhead: a crown, HOTEL between two rules.
    page = lambda x, z, up=0.0004: (x, height(x, z) + up, z)
    crown_pts = [(a * 0.016, -0.0775 - b * 0.016) for a, b in CROWN]
    mesh([page(x, z) for x, z in crown_pts], [list(range(len(CROWN)))], ink_blue, angle=None)
    for k, letter in enumerate('HOTEL'):
        for line in LETTERS[letter]:
            stroke(ink_blue, line, 0.075, 0.00025, lambda px, py, up, cx=(k - 2) * 0.0165: page(cx + px * 0.0110, -0.0565 - py * 0.0115, 0.0003 + up))
    for z, half in ((-0.0440, 0.075), (-0.0415, 0.045)):
        for s in range(8):
            x0, x1 = -half + 2 * half * s / 8, -half + 2 * half * (s + 1) / 8
            mesh([page(x0, z + 0.0004), page(x1, z + 0.0004), page(x1, z - 0.0004), page(x0, z - 0.0004)], [(0, 1, 2, 3)], ink_blue, angle=None)
    # The paperweight: a brass key-plate shape with a round knob, across the top edge.
    first = len(parts)
    base = [(0.052 * math.cos(a) * (1 + 0.10 * math.cos(4 * a)), 0.0185 * math.sin(a) * (1 - 0.10 * math.cos(4 * a))) for a in (math.tau * k / 24 for k in range(24))]
    plate(brass, base, [(0, 0), (0, 0.0060), (0.0016, 0.0078), (0.0052, 0.0066)], back=False)
    carry(parts[first:], Matrix.Rotation(math.radians(-90), 4, 'X'))
    spun(brass, [(0.0120, 0.0062), (0.0110, 0.0090), (0.0060, 0.0115), (0.0055, 0.0145), (0.0100, 0.0175), (0.0138, 0.0225), (0.0130, 0.0280), (0.0085, 0.0318), (0, 0.0330)], sides=12, angle=50)
    for s in (-1, 1):
        dome(gold_light, s * 0.036, 0.0066, 0, 0.0052, 8, False)
        for t in (-1, 1):
            plate(gold_light, [(s * 0.018, 0), (s * 0.024, t * 0.0050), (s * 0.030, 0)][::s * t], [(0, 0.0060), (0.0006, 0.0082)], back=False)
            carry(parts[-1:], Matrix.Rotation(math.radians(-90), 4, 'X'))
    carry(parts[first:], Matrix.Translation(V(0.0, 0.0012, -0.1240)) @ Matrix.Rotation(math.radians(5), 4, 'Y'))
    pivot('codepaper', (0, 0, 0), [settle(take(), 0.035, 0.42, 0.0008, False, None, 12.0, (1.0, 1.0), -0.0003)])


# ---------------------------------------------------------------- fuse
FUSE_R = 0.0200


def fuse_parts(y=FUSE_R):
    """Along x, 16 cm long, its middle at height y."""
    first = len(parts)
    cap = [(0, -0.0800), (0.0072, -0.0796), (0.0078, -0.0778), (0.0170, -0.0774), (0.0200, -0.0735), (0.0200, -0.0660), (0.0188, -0.0640), (0.0200, -0.0620), (0.0200, -0.0500), (0.0184, -0.0485)]
    spun(brass, cap, sides=16, angle=35)
    spun(porcelain, [(0.0186, -0.0490), (0.0186, -0.0330), (0.0172, -0.0312), (0.0130, -0.0310)], sides=16, angle=50)
    lower = list(parts[first:])
    for o in lower:   # the other end
        twin = o.copy()
        twin.data = o.data.copy()
        bpy.context.scene.collection.objects.link(twin)
        carry([keep(twin)], Matrix.Rotation(math.pi, 4, 'X'))
    for k in range(3):   # thin brass stays inside the glass
        a = math.tau * k / 3 + 0.5
        rod(brass, [(0.0125 * math.cos(a), y0, 0.0125 * math.sin(a)) for y0 in (-0.034, 0.034)], 0.0009, 4)
    glow_line = [(0, -0.032, 0), (0, -0.024, 0)] + [(0.0055 * math.cos(a), -0.021 + 0.042 * t, 0.0055 * math.sin(a)) for t, a in ((k / 27, 3 * math.tau * k / 27) for k in range(28))] + [(0, 0.024, 0), (0, 0.032, 0)]
    rod(glow_fuse, glow_line, 0.0012, 3)
    spun(clear_glass, [(0.0160, -0.0325), (0.0160, 0.0325)], sides=16)
    carry(parts[first:], Matrix.Translation(V(0, y, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'Z'))
    return parts[first:]


def fuse_piece():
    fuse_parts()
    pivot('fuse', (0, 0, 0), [settle(take(), 0.04, 0.45, 0.0008, False, None, 40.0, (0.98, 1.03))])


# ---------------------------------------------------------------- fuse box
SOCKET_Y, SOCKET_Z = 1.030, 0.118
SWITCH = (0.0, 0.400, 0.098)


def fuse_x(k):
    return (k - 2) * 0.205


def fusebox():
    w, h = 1.30, 1.70
    # Cast case: a back, four walls with a rolled rim, a cornice, bolts.
    block(iron, w - 0.02, h - 0.02, 0.020, 0, h / 2, 0.010, 0)
    for s in (-1, 1):
        block(iron, 0.035, h - 0.02, 0.262, s * (w / 2 - 0.0275), h / 2, 0.131, 0)
        block(iron, w - 0.08, 0.045, 0.262, 0, h / 2 + s * (h / 2 - 0.0325), 0.131, 0)
        for t in (-1, 1):
            spun(iron, [(0.030, 0), (0.026, 0.034), (0, 0.042)], s * (w / 2 - 0.085), h / 2 + t * (h / 2 - 0.095), 0.018, 6, True)
    rim = [(-w / 2 + 0.010, 0.010), (w / 2 - 0.010, 0.010), (w / 2 - 0.010, h - 0.010), (-w / 2 + 0.010, h - 0.010)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        rod(iron, [(a[0], a[1], 0.250), (b[0], b[1], 0.250)], 0.010, 5)
    block(slate, 1.16, 1.50, 0.022, 0, h / 2, 0.033, 0)
    top = 0.044
    # Brass bus bars on porcelain, above; the holders below.
    for y in (1.420, 1.480):
        block(brass, 1.02, 0.026, 0.008, 0, y, 0.108, 0)
    for x in (-0.46, 0, 0.46):
        spun(porcelain, [(0.030, 0), (0.030, 0.012), (0.018, 0.018), (0.027, 0.034), (0.017, 0.044), (0.017, 0.062)], x, 1.450, top, 8, True)
    for k in range(5):
        x = fuse_x(k)
        relief(porcelain, outline(0.074, 0.232), [(0, 0), (0, 0.020), (0.006, 0.026)], x, SOCKET_Y, top)
        for s in (-1, 1):
            y = SOCKET_Y + s * 0.0610
            block(brass, 0.030, 0.026, 0.030, x, y, top + 0.038, 0)
            for t in (-1, 1):   # sprung tongs that take the caps of the fuse
                pts = [(0.008, 0.078), (0.0222, 0.102), (0.0195, SOCKET_Z + 0.013), (0.0265, SOCKET_Z + 0.024)]
                loft(brass, [[(x + t * (p + q), y + e, z) for q, e in ((0, -0.012), (0, 0.012), (0.0022, 0.012), (0.0022, -0.012))] for p, z in pts], angle=50)
        # Lamp holder over each fuse, a cable from the bar to the lamp, one from the holder down.
        spun(brass, [(0.034, 0), (0.032, 0.010), (0.024, 0.014), (0.024, 0.032)], x, 1.260, top, 9, True, 40)
        rod(brass, [(x, 1.420, 0.106), (x, 1.292, 0.066)], 0.0045, 3)
        rod(brass, [(x, 1.228, 0.066), (x, SOCKET_Y + 0.105, 0.066)], 0.0045, 3)
        color = cloth_red if k % 2 else cloth_black
        end = (k - 2) * 0.046
        path = curve([(x, SOCKET_Y - 0.105, 0.072), (x, 0.860, 0.080), (x * 0.86, 0.760, 0.066), (end * 1.5, 0.690, 0.070), (end, 0.610, 0.072)], 2)
        braid = rod(color, path, 0.0095, 4)
        tint(braid, [1.25 if (i // 4 + i % 4) % 3 == 0 else 0.85 for i in range(len(braid.data.vertices))])
    # The knife switch: a slab of marble, posts, two brass quadrants for the blades to slide on.
    sx, sy, sz = SWITCH
    block(marble, 0.320, 0.460, 0.030, sx, sy, top + 0.015, 0.010)
    for s in (-1, 1):
        x = sx + s * 0.075
        block(brass, 0.036, 0.050, 0.060, x, sy, top + 0.045, 0)
        for e in (-1, 1):
            outer = [(sz + 0.012 + 0.108 * math.sin(a), sy + 0.108 * math.cos(a)) for a in (math.radians(38 + 26 * j / 2) for j in range(3))]
            inner = [(sz + 0.012 + 0.082 * math.sin(a), sy + 0.082 * math.cos(a)) for a in (math.radians(38 + 26 * j / 2) for j in range(3))]
            foot = [(top + 0.026, sy + 0.098), (top + 0.026, sy + 0.140)]
            side = foot + outer + inner[::-1]
            side = [(z, sy + e * (y - sy)) for z, y in side]
            for t in (1,) if s > 0 else (-1,):   # jaws outside the blades
                loft(brass, [[(x + t * 0.0085 + q, y, z) for z, y in side] for q in (-0.0025, 0.0025)], angle=40)
        for y in (sy + 0.200, sy - 0.200):
            dome(gold_light, x, y, top + 0.030, 0.011, 6)
    for s in (-1, 1):   # supply: two thick cables in through the floor, held by porcelain cleats
        path = curve([(s * 0.300, 0.050, 0.090), (s * 0.300, 0.150, 0.080), (s * 0.270, 0.240, 0.072), (s * 0.170, 0.262, 0.074), (s * 0.085, 0.225, 0.080)], 2)
        braid = rod(cloth_black if s > 0 else cloth_red, path, 0.0140, 5)
        tint(braid, [1.25 if (i // 5 + i % 5) % 3 == 0 else 0.85 for i in range(len(braid.data.vertices))])
        block(porcelain, 0.060, 0.030, 0.050, s * 0.300, 0.140, top + 0.025, 0)
        path = curve([(s * 0.500, 1.450, 0.108), (s * 0.535, 1.440, 0.100), (s * 0.545, 1.300, 0.075), (s * 0.520, 0.900, 0.070), (s * 0.440, 0.620, 0.072), (s * 0.170, 0.560, 0.076), (s * 0.085, 0.545, 0.076)], 2)
        braid = rod(cloth_red if s > 0 else cloth_black, path, 0.0110, 5)
        tint(braid, [1.25 if (i // 5 + i % 5) % 3 == 0 else 0.85 for i in range(len(braid.data.vertices))])
        for y in (1.10, 0.80):
            block(porcelain, 0.050, 0.026, 0.044, s * (0.533 if y > 1 else 0.500), y, top + 0.022, 0)
    root = pivot('fusebox', (0, 0, 0), [settle(take(), 0.16, 0.24, 0.002, False, rusty, 9.0, (0.94, 1.06))])
    for k in range(5):
        node = pivot(f'socket{k + 1}', B((fuse_x(k) + FUSE_R, SOCKET_Y, SOCKET_Z)), None, root)
        node.rotation_euler.y = -math.pi / 2   # +90 degrees about the game's z: a fuse added here stands upright in the tongs
        x = fuse_x(k)
        bulb = [(0.0170, 0.030), (0.0255, 0.047), (0.0225, 0.065), (0, 0.078)]
        if k:
            again(f'lamp{k + 1}', bpy.data.objects['lamp1'].data, (x, 1.260, top + 0.030), root, False)
            continue
        spun(glow_lamp, bulb, x, 1.260, top, 11, True, 70)
        own(f'lamp{k + 1}', take(), (x, 1.260, top + 0.030), root)
    # Switch: two blades, a cross bar, a turned handle. Up at rest (40 degrees from the wall), down after +100 degrees about x.
    first = len(parts)
    for s in (-1, 1):
        block(brass, 0.0090, 0.150, 0.024, s * 0.075, 0.058, 0, 0.002)
        spun(brass, [(0.014, -0.012), (0.014, 0.012)], 0, 0, 0, 10)
        carry(parts[-1:], Matrix.Translation(V(s * 0.075, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
    block(ebony, 0.200, 0.030, 0.034, 0, 0.140, 0, 0.007)
    spun(brass, [(0.013, 0.150), (0.013, 0.166), (0.009, 0.170)], 0, 0, 0, 8)
    spun(handle_red, [(0.010, 0.166), (0.015, 0.176), (0.012, 0.190), (0.019, 0.216), (0.021, 0.236), (0.014, 0.250), (0, 0.254)], 0, 0, 0, 9, angle=60)
    carry(parts[first:], Matrix.Translation(V(*SWITCH)) @ Matrix.Rotation(math.radians(40), 4, 'X'))
    pivot('switch', B(SWITCH), [settle(take(), 0.08, 0.4, 0.001, False, None, 14.0, (0.96, 1.05))], root)
    # Door: a cast panel with ribs, the hotel's crown over a bolt of lightning, louvres, a brass handle.
    z = 0.262
    block(iron, w - 0.020, h - 0.020, 0.022, 0, h / 2, z + 0.013, 0.006)
    relief(iron, outline(w - 0.13, h - 0.13, 0.16, 10), [(0, 0), (0.004, 0.014), (0.024, 0.018), (0.044, 0.002)], 0, h / 2, z + 0.023)
    relief(iron, oval(0.52, 0.64, 22), [(0, 0), (0.005, 0.014), (0.020, 0.016), (0.034, 0.005)], 0, 0.980, z + 0.024)
    crown(brass, 0.170, (0, 1.170, 0), z + 0.030, z + 0.043, 0.006)
    bolt = [(-0.020, 0.105), (-0.085, -0.030), (-0.012, -0.018), (-0.050, -0.145), (0.080, 0.022), (0.010, 0.012), (0.055, 0.105)]
    plate(brass, bolt, [(0, z + 0.028), (0.002, z + 0.040), (0.008, z + 0.044)], (0, 0.940, 0), back=False)
    for k in range(5):
        y = 0.290 + 0.052 * k
        mesh([(-0.30, y - 0.018, z + 0.026), (0.30, y - 0.018, z + 0.026), (0.30, y - 0.014, z + 0.045), (-0.30, y - 0.014, z + 0.045), (-0.30, y + 0.022, z + 0.026), (0.30, y + 0.022, z + 0.026)], [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)], iron)
    for sx2 in (-1, 1):
        for y in (0.085, h - 0.085):
            spun(iron, [(0.024, 0), (0.016, 0.014), (0, 0.018)], sx2 * (w / 2 - 0.075), y, z + 0.024, 8, True)
    for y in (0.300, h - 0.300):   # hinges on the left edge
        rod(iron, [(-w / 2 + 0.016, y - 0.075, z + 0.012), (-w / 2 + 0.016, y + 0.075, z + 0.012)], 0.0155, 8)
        plate(iron, [(-0.62, y - 0.040), (-0.50, y - 0.024), (-0.430, y), (-0.50, y + 0.024), (-0.62, y + 0.040)], [(0, z + 0.022), (0.002, z + 0.033)], back=False)
    relief(brass, oval(0.070, 0.190, 14), [(0, 0), (0.004, 0.010), (0.014, 0.012)], 0.545, 0.850, z + 0.024)
    rod(brass, [(0.545, 0.850, z + 0.028), (0.545, 0.850, z + 0.050)], 0.011, 6)
    rod(brass, [(0.545, 0.880, z + 0.0480), (0.545, 0.850, z + 0.0480), (0.545, 0.780, z + 0.0470)], lambda t: 0.0095 - 0.003 * abs(t - 0.5), 7)
    pivot('door', B((-w / 2 + 0.016, 0, z + 0.012)), [settle(take(), 0.12, 0.30, 0.002, False, rusty, 9.0, (0.94, 1.06))], root)


def rusty(p, n, name):
    """Iron: rust that ran down, edges rubbed bright."""
    if name != 'iron':
        return 1.0
    r = noise.noise(Vector((p[0] * 9, p[1] * 4, p[2] * 9))) + 0.5 * noise.noise(Vector((p[0] * 26, p[1] * 12, p[2] * 26)))
    t = max(0.0, min(1.0, (r - 0.02) * 2.0))
    v = 1 + 0.12 * noise.noise(Vector((p[0] * 40, p[1] * 40, p[2] * 40)))
    return (v * (1 + 1.25 * t), v * (1 + 0.12 * t), v * (1 - 0.45 * t))


# ---------------------------------------------------------------- wall lever
LEVER = (0, 0.440, 0.120)


def links(x, z, y0, y1, long=0.104, wide=0.026, thick=0.0078):
    """A chain; each link turned a quarter against the next."""
    count = round((y1 - y0) / (long - 3.2 * thick))
    step = (y1 - y0) / count
    for k in range(count):
        c = y0 + step * (k + 0.5)
        pts = [(wide * math.cos(a), math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)) * (long / 2 - thick)) for n in (6 if k < 9 else 4,) for a in (math.tau * (j + 0.5 * (n == 4)) / n + math.pi / 2 * (n == 6) for j in range(n))]   # simpler ones high up
        rod(iron, [(x + p, c + q, z) if k % 2 else (x, c + q, z + p) for p, q in pts], thick, 3, True)


def wall_lever():
    """The plate is 0.9 high from y = 0; the chains go on up to y = 3.4."""
    right = [(0.060, 0.012), (0.105, 0.040), (0.112, 0.085), (0.140, 0.120), (0.140, 0.250), (0.170, 0.310), (0.178, 0.440), (0.170, 0.570), (0.140, 0.630), (0.140, 0.760), (0.112, 0.800), (0.095, 0.855), (0.045, 0.885)]
    pts = [(0, 0.0)] + right + [(0, 0.900)] + [(-x, y) for x, y in reversed(right)]
    plate(iron, pts, [(0, 0), (0, 0.016), (0.005, 0.023), (0.014, 0.023), (0.020, 0.017), (0.026, 0.017)])
    front = 0.017
    for y in (0.075, 0.822):   # screws
        for s in (-1, 1):
            spun(iron, [(0.015, 0), (0.011, 0.009), (0, 0.011)], s * 0.066, y, front, 8, True)
    crown(brass, 0.082, (0, 0.735, 0), front - 0.002, front + 0.010, 0.004)
    relief(brass, oval(0.120, 0.040, 14), [(0, 0), (0.003, 0.006), (0.009, 0.007), (0.013, 0.004)], 0, 0.130, front)
    x0, y0, z0 = LEVER
    for s in (-1, 1):   # two cheeks with a brass quadrant between; notches at both ends of the travel
        fan = [(0.018, y0 + 0.150), (0.060, y0 + 0.165)] + [(z0 + 0.075 * math.sin(a), y0 + 0.165 * math.cos(a)) for a in (math.radians(22 + 136 * k / 6) for k in range(7))] + [(0.060, y0 - 0.165), (0.018, y0 - 0.150)]
        loft(iron, [[(s * (0.047 + q), y, z) for z, y in fan] for q in (-0.008, 0.008)], angle=40)
        band = [(math.radians(18 + 144 * k / 8)) for k in range(9)]
        rod(brass, [(s * 0.047, y0 + 0.170 * math.cos(a), z0 + 0.080 * math.sin(a)) for a in band], 0.0095, 5)
        spun(brass, [(0.040, 0), (0.040, 0.006), (0.030, 0.011), (0.014, 0.012), (0.014, 0.020), (0, 0.021)], 0, 0, 0, 12, True)
        carry(parts[-1:], Matrix.Translation(V(s * 0.055, y0, z0 - 0.012)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
        for k in range(4):   # rivets along the cheek
            a = math.radians(42 + 32 * k)
            dome(brass, 0, 0, 0, 0.0065, 5)
            carry(parts[-1:], Matrix.Translation(V(s * 0.055, y0 + 0.125 * math.cos(a), z0 - 0.015 + 0.058 * math.sin(a))) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
        # Pulley and chain, from the lever's drum up into the dark.
        spun(iron, [(0.030, -0.014), (0.030, -0.009), (0.020, 0), (0.030, 0.009), (0.030, 0.014)], 0, 0, 0, 11)
        carry(parts[-1:], Matrix.Translation(V(s * 0.098, 0.640, 0.062)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
        block(iron, 0.012, 0.080, 0.060, s * 0.118, 0.640, 0.045, 0)
        spun(brass, [(0.012, 0), (0.012, 0.010), (0, 0.013)], 0, 0, 0, 8, True)
        carry(parts[-1:], Matrix.Translation(V(s * 0.124, 0.640, 0.062)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
    root = pivot('wall_lever', (0, 0, 0), [settle(take(), 0.10, 0.26, 0.0015, False, rusty, 9.0, (0.94, 1.06))])
    for s in (-1, 1):
        links(s * 0.098, 0.092, 0.560, 3.400)
    pivot('chains', B((0, 0.560, 0.092)), [settle(take(), 0.05, 0.40, 0.001, False, rusty, 9.0, (0.85, 1.10))], root)
    first = len(parts)
    rows = [(0.0, 0.021, 0.017), (0.10, 0.018, 0.015), (0.20, 0.014, 0.012), (0.285, 0.013, 0.011)]
    loft(iron, [[(x, y, z) for x, z in roundrect(2 * a, 2 * b, 0.005, 1)] for y, a, b in rows], angle=40)
    spun(iron, [(0.034, -0.030), (0.034, 0.030)], 0, 0, 0, 14)
    parts[-1].data.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    for s in (-1, 1):
        spun(iron, [(0.034, 0), (0, 0.004)], 0, 0, 0, 14, True)
        carry(parts[-1:], Matrix.Translation(V(s * 0.030, 0, 0)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
    spun(brass, [(0.018, 0.272), (0.022, 0.276), (0.022, 0.286), (0.016, 0.292), (0.020, 0.300), (0.0245, 0.325), (0.0250, 0.350), (0.0215, 0.385), (0.0185, 0.400), (0.0230, 0.408), (0.0150, 0.418), (0.0225, 0.438), (0.0170, 0.455), (0, 0.460)], 0, 0, 0, 12, angle=50)
    for y in (0.330, 0.345, 0.360):
        keep(torus('part', brass_dark, 0.0252 - 0.0010 * abs(y - 0.345) / 0.015, 0.0016, B((0, y, 0)), (0, 0, 0), 12, 3))
    carry(parts[first:], Matrix.Translation(V(*LEVER)) @ Matrix.Rotation(math.radians(50), 4, 'X'))
    pivot('handle', B(LEVER), [settle(take(), 0.06, 0.38, 0.001, False, rusty, 14.0, (0.96, 1.05))], root)


# ---------------------------------------------------------------- iron gate
def spear(x, y, z, down=True, size=1.0):
    s = -1 if down else 1
    rows = [(0.013, 0), (0.033, 0.058), (0.0, 0.190)]
    loft(iron, [[(x + a * r * size, y + s * t * size, z + b * r * size * 0.6) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))] for r, t in [(max(r, 0.0006), t) for r, t in rows]], angle=30)


def iron_gate():
    """3.0 x 3.6, from z = -0.06 to 0.06, standing on its spikes at y = 0."""
    for s in (-1, 1):
        block(iron, 0.080, 3.100, 0.090, s * 1.460, 1.850, 0, 0)
        turned(iron, [(0.052, 0), (0.052, 0.020), (0.030, 0.034), (0.050, 0.062), (0.054, 0.090), (0.036, 0.122), (0, 0.140)], s * 1.446, 3.440, 0, 7)
        spear(s * 1.460, 0.300, 0, True, 1.58)
    for y, tall in ((0.400, 0.070), (1.120, 0.050), (2.560, 0.050), (3.300, 0.080)):
        block(iron, 2.860, tall, 0.056, 0, y, 0, 0.008 if tall > 0.06 else 0)
    xs = [-1.460 + 2.920 * k / 12 for k in range(1, 12)]
    for k, x in enumerate(xs):
        inside = abs(x) < 0.5
        spear(x, 0.366, 0, True, 1.90)
        for a, b in [(0.42, 1.10)] + ([(1.14, 2.54)] if not inside else []) + [(2.58, 3.27)]:
            if k % 2:   # square bars, twisted in the middle, between round ones
                n = 5 if b - a > 1 else 1
                turns = [0, 0.02, 0.35, 0.65, 0.98, 1.0] if n == 5 else [0, 1]
                loft(iron, [[(x + 0.023 * math.cos(q + 2.6 * t * (n == 5)), a + (b - a) * (t if n == 1 else (t, 0.36, 0.45, 0.55, 0.64, 1.0)[j]), 0.023 * math.sin(q + 2.6 * t * (n == 5))) for q in (0, math.pi / 2, math.pi, 1.5 * math.pi)] for j, t in enumerate(turns)], (False, False), 60)
            else:
                keep(tube('part', iron, [B((x, a, 0)), B((x, b, 0))], 0.0175, 5, cap=False))
        loft(iron, [[(x + a * q, y, b * q * 0.7) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))] for q, y in ((0.036, 3.330), (0.0006, 3.330 + (0.20 if k % 2 else 0.13)))], (False, False), 30)
    # The middle: an oval with the hotel's crown over a keyhole, held by scrolls.
    ring = lambda a, b, n: [(a * math.cos(math.tau * k / n), 1.840 + b * math.sin(math.tau * k / n), 0) for k in range(n)]
    rod(iron, ring(0.450, 0.640, 26), 0.030, 5, True)
    rod(brass, ring(0.395, 0.580, 26), 0.012, 3, True)
    for side, turn in ((1, 0), (-1, 180)):
        relief(brass, oval(0.460, 0.700, 20), [(0, -0.004), (0.004, 0.024), (0.030, 0.026), (0.040, 0.014)], 0, 1.840, 0, turn)
        plate(iron, [(a * 0.200, b * 0.200) for a, b in CROWN], [(0, 0.014), (0.005, 0.034)], (0, 2.010, 0), back=False)
        hole = [(0.034, -0.150), (0.016, 0.0)] + [(0.046 * math.cos(a), 0.035 + 0.046 * math.sin(a)) for a in (math.radians(-40 + 260 * k / 9) for k in range(10))] + [(-0.016, 0.0), (-0.034, -0.150)]
        plate(iron, hole, [(0, 0.014), (0.004, 0.030)], (0, 1.730, 0), back=False)
        if side < 0:
            carry(parts[-2:], Matrix.Rotation(math.pi, 4, 'Y'))
    for a in (45, 135, 225, 315):   # struts from the oval to the inner ring and to the rails
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        rod(iron, [(0.225 * c, 1.840 + 0.340 * s, 0), (0.440 * c, 1.840 + 0.625 * s, 0)], 0.013, 5)
        sx, sy = math.copysign(1, c), math.copysign(1, s)
        scroll(iron, sx * 0.360, 1.840 + sy * 0.590, 0, 0.085, 0.020, sx, (0.10, 0.02), 1.15, 11, -sy)
    for s in (-1, 1):
        rod(iron, [(s * 0.225, 1.840, 0), (s * 0.440, 1.840, 0)], 0.013, 4)
        cx = s * 0.965   # two C-scrolls back to back, tied by a brass collar
        for f in (-1, 1):
            curl = []
            for j in range(15):
                t = j / 14
                q, rr = math.radians(180 - 470 * (1 - t)), 0.040 + 0.150 * t ** 0.85
                curl.append((0.225 + rr * math.cos(q), 0.400 + rr * math.sin(q)))
            path = curl + [(0.022, 0.200), (0.018, 0.0), (0.022, -0.200)] + [(a, -b) for a, b in reversed(curl)]
            rod(iron, [(cx + f * a, 1.840 + b, 0) for a, b in path], lambda t: 0.015 + 0.013 * math.sin(math.pi * t) ** 0.7, 3)
            for e in (-1, 1):
                bead(brass, (cx + f * 0.225, 1.840 + e * 0.400, 0), (0.034, 0.034, 0.030), 6, 3)
        keep(lathe('part', brass, [(0.040, -0.050), (0.054, -0.030), (0.046, 0.0), (0.054, 0.030), (0.040, 0.050)], 7, B((cx, 1.840, 0))))
        for e in (-1, 1):   # a leaf in the fork of the scrolls
            plate(iron, [(cx, 1.840 + e * 0.300), (cx + 0.042, 1.840 + e * 0.430), (cx, 1.840 + e * 0.600), (cx - 0.042, 1.840 + e * 0.430)][::e], [(0, -0.012), (0.004, 0.012)])
        for x in (0.243, 0.730, 1.216):   # rings between the top rails and the bottom rails
            for y in (2.930,):
                keep(torus('part', iron, 0.098, 0.013, B((s * x, y, 0)), (90, 0, 0), 11, 3))
                bead(brass, (s * x, y, 0), (0.040, 0.040, 0.026), 5, 3)
    objs = take()
    top = max(v.co.z for o in objs for v in o.data.vertices)
    low = min(v.co.z for o in objs for v in o.data.vertices)
    for o in objs:   # exactly 3.6 high and standing on the floor
        for v in o.data.vertices:
            v.co.z = (v.co.z - low) * 3.6 / (top - low)
            v.co.y = max(-0.06, min(0.06, v.co.y))
            v.co.x = max(-1.5, min(1.5, v.co.x))
    pivot('iron_gate', (0, 0, 0), [settle(objs, 0.14, 0.34, 0.002, False, rusty, 5.0, (0.90, 1.08))])


# ---------------------------------------------------------------- the picture that is a door
def corridor(cx, cy, half_w, half_h, z):
    """The painting: a corridor in perspective with one open door, lit from behind, at its end."""
    focus, eye, far = 0.80, 1.50, 5.2
    lamps = [(-1.2, 2.05, 2.7), (1.2, 2.05, 3.9)]

    def see(x, y, d):
        return max(-half_w, min(half_w, x * focus / d)), max(-half_h, min(half_h, (y - eye) * focus / d))

    def lit(x, y, d):
        v = 0.10 + 0.05 * (far - d) / far
        for a, b, c in lamps:
            v += 0.75 * math.exp(-((x - a) ** 2 * 0.8 + (y - b) ** 2 + (d - c) ** 2) * 1.5)
        v += 2.6 * math.exp(-(x * 1.35) ** 2 - y * 1.6) * max(0, (d - 1.5) / (far - 1.5)) ** 1.6   # the open door throws its light along the floor
        return v

    def paint_patch(mat, corners, nu, nv, up, tone=lambda x, y, d: 1.0):
        def at(u, v):
            a, b, c, e = (Vector(p) for p in corners)
            return (a * (1 - u) + b * u) * (1 - v) + (e * (1 - u) + c * u) * v

        def colour(u, v):
            p = at(u, v)
            brush = 1 + 0.22 * noise.noise(Vector((p.x * 7, p.y * 7, p.z * 9)))
            l = lit(*p) * tone(*p) * brush
            return (l * 1.12, l, l * 0.84)
        obj = patch(mat, lambda u, v: (cx + see(*at(u, v))[0], cy + see(*at(u, v))[1], z + up), nu, nv, colour)
        obj.data.update()
        if sum(p.normal.y * p.area for p in obj.data.polygons) > 0:
            obj.data.flip_normals()
        return obj
    W, H = 1.2, 3.1
    near, near_floor, near_top = W * focus / half_w, eye * focus / half_h, (H - eye) * focus / half_h   # where each surface leaves the canvas
    tint(mesh([(cx + a * half_w, cy + b * half_h, z - 0.0006) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], oil_floor, angle=None), [0.10] * 4)
    paint_patch(oil_floor, [(-W, 0, near_floor), (W, 0, near_floor), (W, 0, far), (-W, 0, far)], 6, 10, 0)
    paint_patch(oil_red, [(-0.62, 0, near_floor), (0.62, 0, near_floor), (0.62, 0, far), (-0.62, 0, far)], 4, 14, 0.0006)
    for s in (-1, 1):
        paint_patch(oil_gold, [(s * 0.62, 0, near_floor), (s * 0.55, 0, near_floor), (s * 0.55, 0, far), (s * 0.62, 0, far)], 1, 10, 0.0010)
        paint_patch(oil_green, [(s * W, 0.95, near), (s * W, 0.95, far), (s * W, H, far), (s * W, H, near)], 14, 7, 0, lambda x, y, d: 1.0 if int(d * 7) % 2 else 0.86)
        paint_patch(oil_wood, [(s * W, 0, near), (s * W, 0, far), (s * W, 0.95, far), (s * W, 0.95, near)], 12, 3, 0)
        paint_patch(oil_gold, [(s * W, 0.95, near), (s * W, 0.95, far), (s * W, 1.02, far), (s * W, 1.02, near)], 8, 1, 0.0006)
        for d in (1.62, 2.95, 4.15) if s < 0 else (2.15, 3.10, 4.55):   # closed doors along the walls
            paint_patch(oil_wood, [(s * W, 0, d), (s * W, 0, d + 0.75), (s * W, 2.25, d + 0.75), (s * W, 2.25, d)], 2, 5, 0.0010, lambda x, y, q: 1.35)
            paint_patch(oil_dark, [(s * W, 0.0, d + 0.09), (s * W, 0.0, d + 0.66), (s * W, 2.14, d + 0.66), (s * W, 2.14, d + 0.09)], 2, 4, 0.0014, lambda x, y, q: 2.4)
    paint_patch(oil_plaster, [(-W, H, far), (W, H, far), (W, H, near_top), (-W, H, near_top)], 5, 9, 0, lambda x, y, d: 0.55 + 0.25 * (int(d * 2.5) % 2))
    paint_patch(oil_green, [(-W, 0, far), (W, 0, far), (W, H, far), (-W, H, far)], 6, 6, 0.0004, lambda x, y, d: 0.8)
    # The door at the end: a warm frame, light in the opening, the leaf standing open to the left.
    d = far
    flat_at = lambda pts, up, mat, tones: tint(mesh([(cx + see(x, y, q)[0], cy + see(x, y, q)[1], z + up) for x, y, q in pts], [tuple(range(len(pts)))], mat, angle=None), tones)
    flat_at([(-0.62, 0, d), (0.62, 0, d), (0.62, 2.45, d), (-0.62, 2.45, d)], 0.0012, oil_gold, [0.55, 0.55, 0.40, 0.40])
    flat_at([(-0.50, 0, d), (0.50, 0, d), (0.50, 2.32, d), (-0.50, 2.32, d)], 0.0018, oil_light, [(1.0, 0.86, 0.55), (1.0, 0.86, 0.55), (0.72, 0.42, 0.16), (0.72, 0.42, 0.16)])
    flat_at([(-0.80, 0, d - 0.78), (-0.50, 0, d), (-0.50, 2.32, d), (-0.80, 2.32, d - 0.78)], 0.0024, oil_wood, [0.30, 0.95, 0.60, 0.22])
    for x, y, q in lamps:
        px, py = see(x * 0.93, y, q)
        r = 0.085 * focus / q
        halo = [(cx + px + r * k * math.cos(a), cy + py + r * k * 1.35 * math.sin(a), z + 0.0020 + 0.0002 * (2 - k)) for k in (1.0,) for a in (math.tau * j / 10 for j in range(10))]
        tint(mesh(halo, [tuple(range(10))], oil_light, angle=None), [(0.95, 0.62, 0.24)] * 10)
        tint(mesh([(cx + px + 0.55 * r * math.cos(a), cy + py + 0.8 * r * math.sin(a), z + 0.0026) for a in (math.tau * j / 8 for j in range(8))], [tuple(range(8))], oil_light, angle=None), [(1.0, 0.92, 0.70)] * 8)
        flat(oil_gold, [(cx + px - 0.2 * r, cy + py - 2.6 * r), (cx + px + 0.2 * r, cy + py - 2.6 * r), (cx + px + 0.35 * r, cy + py - r), (cx + px - 0.35 * r, cy + py - r)], z + 0.0022)
        tint(parts[-1], [0.5] * 4)


def secret_picture():
    w, h = 1.50, 2.20
    # What stays on the wall: a dark casing round the hole (x -0.6..0.6, y 0..1.9) with three hinges.
    def casing(mat, up, over):
        o, i, top = 0.600 + over, 0.600, 1.900
        outer, inner = [(-o, 0), (-o, top + over), (o, top + over), (o, 0)], [(-i, 0), (-i, top), (i, top), (i, 0)]
        verts = [(x, y, z) for z in (up, 0) for x, y in outer + inner]
        faces = [f for k in range(3) for f in ((k + 4, k + 5, k + 1, k), (k, k + 1, k + 9, k + 8), (k + 12, k + 13, k + 5, k + 4))]
        return mesh(verts, faces, mat)
    casing(darkwood, 0.014, 0.120)
    casing(wood, 0.018, 0.026)
    hinge = (-w / 2 + 0.010, 0.022)
    for y in (0.42, 1.10, 1.78):
        block(brass, 0.045, 0.110, 0.004, hinge[0] + 0.030, y, 0.016, 0)
    root = pivot('secret_picture', (0, 0, 0), [settle(take(), 0.12, 0.30, 0.002, False, None, 6.0, (0.92, 1.06))])
    # The leaf: gilt frame with mitred mouldings, scrolls on the corners, shells in the middles, a crown on top.
    z = 0.020
    profile = [(0.000, 0.000), (0.000, 0.030), (0.010, 0.044), (0.030, 0.050), (0.046, 0.040), (0.058, 0.026), (0.086, 0.022), (0.100, 0.030), (0.112, 0.028), (0.122, 0.014), (0.134, 0.010), (0.142, 0.012)]
    frame = [(sx * w / 2, h / 2 + sy * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mitre = lambda c, i: (c[0] - math.copysign(i, c[0]), c[1] - math.copysign(i, c[1] - h / 2))
    for a, b in zip(frame, frame[1:] + frame[:1]):
        rows, steps = [], 3
        for i, up in profile:
            p, q = mitre(a, i), mitre(b, i)
            rows += [(p[0] + (q[0] - p[0]) * t / steps, p[1] + (q[1] - p[1]) * t / steps, z + up) for t in range(steps + 1)]
        mesh(rows, [(r * (steps + 1) + t, r * (steps + 1) + t + 1, (r + 1) * (steps + 1) + t + 1, (r + 1) * (steps + 1) + t) for r in range(len(profile) - 1) for t in range(steps)], gilt, angle=30)
    mesh([(x, y, z) for x, y in frame], [(3, 2, 1, 0)], darkwood)
    up = z + 0.036
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (w / 2 - 0.075), h / 2 + sy * (h / 2 - 0.075)
            flower(gilt, 0.062, cx, cy, up - 0.008, 0, 5, 0.018)
            scroll(gilt, sx * (w / 2 - 0.190), h / 2 + sy * (h / 2 - 0.066), up, 0.036, 0.0125, -sx, (0.170, 0.0), 1.1, 8, -sy)
            scroll(gilt, sx * (w / 2 - 0.066), h / 2 + sy * (h / 2 - 0.200), up, 0.034, 0.0125, sx, (0.004, 0.0), 1.1, 8, sy)
            rod(gilt, [(sx * (w / 2 - 0.066 + 0.0), h / 2 + sy * (h / 2 - 0.235 - 0.16 * t), up + 0.002) for t in (0, 0.35, 0.7, 1.0)], lambda t: 0.012 * (1 - 0.85 * t), 4)
    first = len(parts)
    for y, flip in ((h - 0.068, 0), (0.068, 180)):
        part = len(parts)
        shell(gilt, 0, 0, 0, 0.078, 7, 0.0125, 82)
        for o in parts[part:]:
            place(o, scale=(1, 0.55, 1))
        carry(parts[part:], Matrix.Translation(V(0, y - (0.026 if not flip else -0.026), up)) @ Matrix.Rotation(math.radians(flip), 4, 'Z'))
    relief(brass, outline(0.260, 0.046, 0.0), [(0, 0), (0.003, 0.006), (0.008, 0.007)], 0, 0.196, z + 0.014)   # a name plate without a name
    corridor(0, h / 2, w / 2 - 0.136, h / 2 - 0.136, z + 0.0115)
    for y in (0.42, 1.10, 1.78):
        rod(brass, [(hinge[0], y - 0.05, hinge[1]), (hinge[0], y + 0.05, hinge[1])], 0.007, 6)
    objs = take()
    for o in objs:
        for v in o.data.vertices:   # nothing nearer than 0.1
            v.co.y = max(-0.0999, v.co.y)
    leaf = settle(objs, 0.08, 0.34, 0.0022, False, lambda p, n, name: 0.86 + 0.42 * max(0, 0.4 + noise.noise(Vector((p[0] * 9, p[1] * 9, p[2] * 30)))) if name == 'gilt' else 1.0, 4.0, (0.97, 1.03))
    pivot('leaf', B((hinge[0], 0, hinge[1])), [leaf], root)


def secret_niche():
    """Reaches INTO the wall behind the picture: open at z = 0 (facing +z), back at z = -0.55, x -0.6..0.6, y 0..1.9.
    Lined on all five sides; the top of the shelf is at y = 0.6. Nothing stands in front of z = 0."""
    x, tall, deep = 0.600, 1.900, 0.550

    def dim(p, n, name):
        return 0.20 + 0.80 * ease((p[2] + 0.56) / 0.60) ** 1.3
    move(planks(oldwood, 2 * x, 0, tall, 7, 3), (0, 0, -deep + 0.008))
    for s in (-1, 1):
        move(planks(oldwood, deep, 0, tall, 3, 3), (s * (x - 0.0035), 0, -deep / 2), -90 * s)
    move(planks(floorwood, 2 * x, -deep / 2, deep / 2, 6, 3), (0, 0.0080, -deep / 2), 0, 90)
    move(planks(oldwood, 2 * x, -deep / 2, deep / 2, 5, 2), (0, tall - 0.0035, -deep / 2), 0, -90)
    block(darkwood, 2 * x, 0.0120, 0.0300, 0, 0.0060, -0.0155, 0)   # threshold
    for s in (-1, 1):   # posts in the back corners, battens under the shelf with a carved end
        block(darkwood, 0.050, tall - 0.012, 0.045, s * (x - 0.030), tall / 2, -deep + 0.030, 0)
        block(darkwood, 0.024, 0.045, 0.400, s * (x - 0.016), 0.551, -deep + 0.250, 0)
        for k in range(2):
            dome(brass, s * (x - 0.030), 0.640 + 0.900 * k, -deep + 0.052, 0.007, 6)
    block(oldwood, 2 * x - 0.012, 0.026, 0.440, 0, 0.587, -deep + 0.232, 0.005)
    rod(darkwood, [(-x + 0.008, 0.586, -deep + 0.456), (x - 0.008, 0.586, -deep + 0.456)], 0.0135, 6)
    block(oldwood, 2 * x - 0.11, 0.060, 0.028, 0, 1.560, -deep + 0.022, 0.006)
    for s in (-1, 1):   # two empty hooks on the rail
        rod(brass, [(s * 0.26, 1.575, -deep + 0.034), (s * 0.26, 1.572, -deep + 0.066), (s * 0.26, 1.540, -deep + 0.078), (s * 0.26, 1.527, -deep + 0.096), (s * 0.26, 1.548, -deep + 0.110)], 0.0050, 5)
        dome(brass, s * 0.26, 1.575, -deep + 0.036, 0.013, 8)
    objs = take()
    for o in objs:
        for v in o.data.vertices:   # exactly inside the hole
            v.co = Vector((max(-x, min(x, v.co.x)), max(0.0, min(deep, v.co.y)), max(0.0, min(tall, v.co.z))))
    pivot('secret_niche', (0, 0, 0), [settle(objs, 0.45, 0.24, 0.004, False, dim, 5.0, (0.85, 1.10))])


# ---------------------------------------------------------------- checking the exported file
WANT = {'held_lighter': (3500, ['lid', 'flame']), 'held_flashlight': (3500, ['lens', 'beam']), 'held_key': (3500, ['tag']), 'held_lockpick': (3500, []), 'held_vitamins': (3500, []), 'held_crucifix': (3500, []),
        'padlock': (4000, ['shackle'] + [f'wheel{k}' for k in range(1, 6)] + [f'disc{k}' for k in range(1, 6)]), 'codepaper': (4000, []), 'fuse': (4000, []),
        'fusebox': (4000, ['door', 'switch'] + [f'socket{k}' for k in range(1, 6)] + [f'lamp{k}' for k in range(1, 6)]), 'wall_lever': (4000, ['handle', 'chains']), 'iron_gate': (4000, []), 'secret_picture': (4000, ['leaf']), 'secret_niche': (4000, [])}
STANDS = ('codepaper', 'fuse', 'fusebox', 'wall_lever', 'iron_gate', 'secret_picture', 'secret_niche')


def pack():
    """Rewrites the vertex colours with 8 bits a channel (plain glTF): a tenth of the file, and nothing to see."""
    data = open(GLB, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]
    colours = {p['attributes']['COLOR_0'] for m in doc['meshes'] for p in m['primitives'] if 'COLOR_0' in p['attributes']}
    shared = [bytearray(), bytearray(), bytearray()]   # floats, colours, indices
    faces = {p['indices'] for m in doc['meshes'] for p in m['primitives']}
    for i, a in enumerate(doc['accessors']):
        first = doc['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
        width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        kind = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        values = np.frombuffer(blob, kind, a['count'] * width, first)
        if i in colours and kind != 'u1':
            assert width == 4
            values = np.round(np.clip(values / (65535 if kind == '<u2' else 1), 0, 1) * 255).astype('u1')
            a['componentType'], a['normalized'] = 5121, True
        elif i in faces and kind == 'u1':   # one kind of index only
            values, a['componentType'] = values.astype('<u2'), 5123
        a['bufferView'] = 2 if i in faces else 1 if i in colours else 0
        a['byteOffset'] = len(shared[a['bufferView']])
        raw = values.tobytes()
        shared[a['bufferView']] += raw + bytes(-len(raw) % 4)
        for key in ('min', 'max'):
            if key in a:
                a[key] = [round(v, 7) for v in a[key]]
    out, doc['bufferViews'] = bytearray(), []
    for part, target in zip(shared, (34962, 34962, 34963)):
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(part), 'target': target})
        out += part
    doc['buffers'] = [{'byteLength': len(out)}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(GLB, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(out)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(out), 0x004E4942) + bytes(out))


def front_digit(points, turn):
    """Which digit looks at the player after a turn about x? Told by the number of ridge points in each tenth of the wheel."""
    a = math.radians(turn)
    y, z = points[:, 1] * math.cos(a) - points[:, 2] * math.sin(a), points[:, 1] * math.sin(a) + points[:, 2] * math.cos(a)
    r = np.hypot(y, z)
    ridge = r > WHEEL_R + 0.0005
    tenth = np.round(np.degrees(np.arctan2(y, z)) / 36).astype(int) % 10
    seen = [len({tuple(p) for p in np.round(points[ridge & (tenth == k)], 5).tolist()}) for k in range(10)]
    want = [len({(round(q[0], 3), round(q[1], 3)) for line in lines for q in line}) for lines in DIGITS]
    fits = [d for d in range(10) if all(abs(seen[k] - want[(d + k) % 10]) <= 1 for k in range(10))]
    return fits or [seen, want]


def check():
    from mathutils import Quaternion
    size, doc, array = read_glb()
    nodes, info, problems = doc['nodes'], {}, []
    top = [nodes[i]['name'] for i in doc['scenes'][0]['nodes']]
    print(f'CHECK {size / 1e6:.3f} MB; {len(top)} pieces; animations {len(doc.get("animations", []))}, textures {len(doc.get("textures", []))}, lights {"KHR_lights_punctual" in doc.get("extensionsUsed", [])}, cameras {len(doc.get("cameras", []))}, extensions {doc.get("extensionsUsed", [])}')
    print('  materials', [(m['name'], m.get('alphaMode', '')) for m in doc['materials']])

    def walk(i, world, owner, root):
        node = nodes[i]
        name = node['name']
        q = node.get('rotation', (0, 0, 0, 1))
        world = world @ Matrix.Translation(Vector(node.get('translation', (0, 0, 0)))) @ Quaternion((q[3], *q[:3])).to_matrix().to_4x4()
        if root is None:
            root = name
            if any(k in node for k in ('rotation', 'scale', 'matrix')) or any(abs(v) > 1e-6 for v in node.get('translation', (0,))):
                problems.append(name + ' has a transform')
        if 'scale' in node or 'matrix' in node:
            problems.append(name + ' is scaled')
        if not name.endswith('_mesh'):
            owner = name
            info[name] = {'root': root, 'world': world, 'v': [], 'tris': 0, 'mats': set(), 'spin': 'rotation' in node}
        if 'mesh' in node:
            for p in doc['meshes'][node['mesh']]['primitives']:
                pos = array(p['attributes']['POSITION'])
                info[owner]['v'].append(np.array([world @ Vector(v.tolist()) for v in pos]))
                info[owner]['tris'] += doc['accessors'][p['indices']]['count'] // 3
                info[owner]['mats'].add(doc['materials'][p['material']]['name'] if 'material' in p else 'NONE')
                if 'material' not in p:
                    problems.append(f'{name}: a part without material, {doc["accessors"][p["indices"]]["count"] // 3} triangles')
                if 'COLOR_0' not in p['attributes'] or 'NORMAL' not in p['attributes']:
                    problems.append(name + ' lacks colours or normals')
        for c in node.get('children', []):
            walk(c, world, owner, root)
    for i in doc['scenes'][0]['nodes']:
        walk(i, Matrix.Identity(4), None, None)
    total = 0
    for name, (limit, children) in WANT.items():
        if name not in top:
            problems.append('missing ' + name)
            continue
        family = [k for k, me in info.items() if me['root'] == name]
        every = np.concatenate([v for k in family for v in info[k]['v']])
        tris = sum(info[k]['tris'] for k in family)
        total += tris
        lo, hi = every.min(0), every.max(0)
        print('  %-15s x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  tris %d  %s' % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], tris, sorted(set().union(*(info[k]['mats'] for k in family)))))
        if tris > limit:
            problems.append(f'{name}: {tris} of {limit} triangles')
        if name in STANDS and lo[1] < -1e-4:
            problems.append(f'{name} goes below the floor: {lo[1]:.4f}')
        for c in children:
            if c not in info or info[c]['root'] != name:
                problems.append(f'{name} lacks {c}')
        for k in family[1:]:
            print('      %-9s at (%.4f, %.4f, %.4f)%s tris %d' % (k, *info[k]['world'].translation, ' turned' if info[k]['spin'] else '', info[k]['tris']))
        info[name]['points'] = sum(len(v) for k in family for v in info[k]['v'])
        print('      points', info[name]['points'])
    for extra in set(top) - set(WANT):
        problems.append('extra ' + extra)
    for k in range(1, 6):
        me = info[f'wheel{k}']
        local = np.concatenate(me['v']) - np.array(me['world'].translation)
        got = [front_digit(local, 36 * d) for d in range(10)]
        if got != [[d] for d in range(10)]:
            problems.append(f'wheel{k} shows {got}')
    print('  wheels: rotation.x = +36 degrees x n shows n:', not any('shows' in p for p in problems))
    print('  TOTAL', total, 'triangles')
    print('PROBLEMS', len(problems))
    for p in problems:
        print('   -', p)


# ---------------------------------------------------------------- build
start(61)
wood = real('wood', '#86532f', 0.62)
brass = real('brass', '#d9a548', 0.38, 0.75)
steel = real('steel', '#c4c6cb', 0.36, 0.70)
iron = real('iron', '#4d4b4e', 0.58, 0.45)
cloth = real('cloth', '#ffffff', 0.94)
paper = real('paper', '#ffffff', 0.88)
leather_real = real('leather', '#ffffff', 0.55)
gloss = real('gloss', '#ffffff', 0.28)       # glass, enamel, porcelain, lacquer
ivory = real('bone', '#ffffff', 0.58)
clear_glass = real('glass', '#bcd0cc', 0.12)
glow_flame = real('glow-flame', '#ffb347', 0.6, 0.0, '#ffa63d')
glow_lens = real('glow-lens', '#fff3cf', 0.3, 0.0, '#ffe9b0')
glow_cross = real('glow-crucifix', '#d9a24e', 0.5, 0.0, '#c98a35')
glow_fuse = real('glow-fuse', '#ffb35c', 0.5, 0.0, '#ff9a3a')
glow_lamp = real('glow-lamp-off', '#5a4334', 0.25, 0.0, '#1d0d06')
clear_glass.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.24
clear_glass.surface_render_method = 'BLENDED'

darkwood, oldwood, floorwood, ebony = look('darkwood', '#512f1f', wood), look('oldwood', '#6b4529', wood), look('floorwood', '#6a4a30', wood), look('ebony', '#3a2016', wood)
gold_light, gold_pale, brass_dark, tag_face, gilt = look('gold_light', '#f3c56c', brass), look('gold_pale', '#ffe2a0', brass), look('brass_dark', '#6b4c1c', brass), look('tag_face', '#eec878', brass), look('gilt', '#d29c42', brass)
slate, marble, porcelain = look('slate', '#2a2b2f', gloss), look('marble', '#a9a297', gloss), look('porcelain', '#e6dfcd', gloss)
glass, handle_red, drum_brass, digit_ink = look('glass_brown', '#6e3512', gloss), look('handle_red', '#7c1f1a', gloss), look('drum_brass', '#dfc17c', gloss), look('digit_ink', '#17110d', gloss)
coat_dark, coat_cuff, coat_deep = look('coat_dark', '#3f3631', cloth), look('coat_cuff', '#574639', cloth), look('coat_deep', '#120e0c', cloth)
shirt, shirt_white = look('shirt', '#cbbd9f', cloth), look('shirt_white', '#ded3ba', cloth)
cloth_red, cloth_black = look('cloth_red', '#6e2320', cloth), look('cloth_black', '#2b2724', cloth)
paper_letter, paper_cream, paper_red, cross_red = look('paper_letter', '#e2d3ae', paper), look('paper_cream', '#e4d5ae', paper), look('paper_red', '#93402f', paper), look('cross_red', '#a8261f', paper)
paper_grey, enamel, ink, ink_blue = look('paper_grey', '#a59c88', paper), look('enamel', '#efe6cf', paper), look('ink', '#231c19', paper), look('ink_blue', '#2c2f45', paper)
oil_floor, oil_red, oil_gold, oil_green = look('oil_floor', '#7a5232', paper), look('oil_red', '#a5302a', paper), look('oil_gold', '#d8a24a', paper), look('oil_green', '#5f7a58', paper)
oil_wood, oil_dark, oil_plaster, oil_light = look('oil_wood', '#8a5230', paper), look('oil_dark', '#4a2a1a', paper), look('oil_plaster', '#a08a68', paper), look('oil_light', '#ffffff', paper)
leather, leather_light, leather_black = look('leather_brown', '#7a4a2a', leather_real), look('leather_light', '#96623a', leather_real), look('leather_black', '#2a2422', leather_real)
thread_pale = look('thread_pale', '#d8c49a', leather_real)
bone, bone_nail = look('bone_pale', '#d9c4a0', ivory), look('bone_nail', '#ead9ba', ivory)

BUILD = {'held_lighter': held_lighter, 'held_flashlight': held_flashlight, 'held_key': held_key, 'held_lockpick': held_lockpick, 'held_vitamins': held_vitamins, 'held_crucifix': held_crucifix,
         'padlock': padlock, 'codepaper': codepaper, 'fuse': fuse_piece, 'fusebox': fusebox, 'wall_lever': wall_lever, 'iron_gate': iron_gate, 'secret_picture': secret_picture, 'secret_niche': secret_niche}


def export():
    for o in bpy.data.objects:
        if 'hinge' in o:
            del o['hinge']
        if o.type == 'MESH':
            paint(o)
    for mat in [m for m in bpy.data.materials if not m.users or m.name.startswith('~')]:
        bpy.data.materials.remove(mat)
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE',
                              export_normals=True, export_texcoords=True, export_tangents=False, export_skins=False, export_morph=False,
                              export_extras=False, export_cameras=False, export_lights=False)


if __name__ == '__main__' and not os.environ.get('ITEMS_ONLY_DEFINE'):
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for piece, build in BUILD.items():
        if not words or piece in words:
            build()
            print('BUILT', piece, sum(len(p.vertices) - 2 for o in [bpy.data.objects[piece], *bpy.data.objects[piece].children_recursive] if o.type == 'MESH' for p in o.data.polygons))
    if not words:
        export()
        pack()
        check()
