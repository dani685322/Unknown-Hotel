"""Mister Lost (file and node key: keeper). An original character and a friend: he runs the Lost Property office at Door 52
and is made of nothing but lost property. Four coats buttoned wrongly, four arms with four different gloves, seven hats
for a head, and in the dark under the lowest brim a pair of round spectacles with lamplight behind them.

    blender --background --factory-startup --threads 4 --python blender/keeper.py -- [pictures]

`pictures` is any of: views face stills moves quick (plain grey movement pictures), the name of a clip, or none (default: views face stills moves).
He stands at the origin and faces -Y, behind a counter 1.05 m high whose near edge is at y = -0.40.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler, Quaternion
import moves

NAME = 'keeper'
start(52)
rnd = random.Random(52)
TAU = math.tau
sin, cos = math.sin, math.cos
HINGE = {}
COUNTER, EDGE = 1.05, -0.40  # height of the counter, and where it begins in front of him

CLOTH = material('cloth', '#ffffff', 0.92)       # white: all colour comes from the vertices
SATIN = material('satin', '#ffffff', 0.42)       # leather, silk
BRASS = material('brass', '#ffffff', 0.32, 0.45)
LAMP = material('glow-lamp', '#ff9a30', 0.4, emit='#cf761d')
SOFT = material('glow-soft', '#8a430c', 0.5, emit='#96490c')


# ================================================================ tools
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x, low=0.0, high=1.0):
    t = clamp((x - low) / (high - low))
    return t * t * (3 - 2 * t)


def bell(d, wide):
    return math.exp(-(d / wide) ** 2)


def mix(a, b, t):
    t = clamp(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def dim(c, k):
    return tuple(x * k for x in c)


def table(rows, x):
    """Smooth-ish look-up in [(x, a, b, ...)]."""
    if x <= rows[0][0]:
        return rows[0][1:]
    for low, high in zip(rows, rows[1:]):
        if x <= high[0]:
            t = (x - low[0]) / (high[0] - low[0])
            t = lerp(t, t * t * (3 - 2 * t), 0.4)
            return tuple(lerp(a, b, t) for a, b in zip(low[1:], high[1:]))
    return rows[-1][1:]


def even(points, count_, steps=8):
    """`count_` points at even distances along a smooth curve."""
    pts = curve(points, steps)
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    out, i = [], 0
    for k in range(count_):
        d = walk[-1] * k / (count_ - 1)
        while i < len(walk) - 2 and walk[i + 1] < d:
            i += 1
        out.append(pts[i].lerp(pts[i + 1], clamp((d - walk[i]) / max(1e-9, walk[i + 1] - walk[i]))))
    return out


def colored(name, bm, mat, colors, smooth=True):
    obj = add(name, bm, mat, smooth)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def limb(name, mat, pts, radius, color, sides=8, ref=(1, 0, 0), caps=(False, False)):
    """A skin round a path. radius(t, a) is a number or (width, depth); color(t, a, co) an (r, g, b); a = 0 lies along `ref`."""
    bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    rings, colors, side = [], [], None
    for i, c in enumerate(pts):
        t = i / (len(pts) - 1)
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector(ref) if side is None else side
        side = side - along * side.dot(along)
        side = side.normalized() if side.length > 1e-4 else along.orthogonal().normalized()
        up = along.cross(side)
        ring = []
        for k in range(sides):
            a = k / sides * TAU
            r = radius(t, a)
            rx, ry = r if isinstance(r, tuple) else (r, r)
            p = c + side * (cos(a) * rx) + up * (sin(a) * ry)
            ring.append(bm.verts.new(p))
            colors.append(color(t, a, p))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((low[k], low[j], high[j], high[k]))
    if caps[0]:
        bm.faces.new(list(reversed(rings[0])))
    if caps[1]:
        bm.faces.new(rings[-1])
    return colored(name, bm, mat, colors)


def sheet(name, mat, rows, color, out, wrap=False, thick=0.0, back=None):
    """Cloth through rows of points; its front looks towards `out` (a direction, or a function of the place). `thick` gives it a back and an edge."""
    away = out if callable(out) else (lambda p: Vector(out))
    bm = bmesh.new()
    n, m = len(rows[0]), len(rows)
    grid = [[Vector(p) for p in row] for row in rows]
    colors = []

    def quads(verts, flip):
        for a, b in zip(verts, verts[1:]):
            for j in range(n if wrap else n - 1):
                k = (j + 1) % n
                q = (a[j], a[k], b[k], b[j])
                bm.faces.new(q[::-1] if flip else q)
    test = 0.0
    for i in range(m - 1):
        for j in range(n - 1):
            a, b, c = grid[i][j], grid[i][j + 1], grid[i + 1][j]
            test += (b - a).cross(c - b).dot(away(a))
    flip = test < 0
    if not thick:
        verts = [[bm.verts.new(p) for p in row] for row in grid]
        colors = [color(i, j, p) for i, row in enumerate(grid) for j, p in enumerate(row)]
        quads(verts, flip)
        return colored(name, bm, mat, colors)
    normals = []
    for i in range(m):
        row = []
        for j in range(n):
            u = grid[i][(j + 1) % n if wrap else min(j + 1, n - 1)] - grid[i][j - 1 if wrap else max(j - 1, 0)]
            v = grid[min(i + 1, m - 1)][j] - grid[max(i - 1, 0)][j]
            w = u.cross(v)
            w = w.normalized() if w.length > 1e-12 else away(grid[i][j]).normalized()
            row.append(-w if flip else w)
        normals.append(row)
    front = [[bm.verts.new(p + w * thick / 2) for p, w in zip(r, q)] for r, q in zip(grid, normals)]
    colors += [color(i, j, p) for i, row in enumerate(grid) for j, p in enumerate(row)]
    rear = [[bm.verts.new(p - w * thick / 2) for p, w in zip(r, q)] for r, q in zip(grid, normals)]
    colors += [(back or color)(i, j, p) for i, row in enumerate(grid) for j, p in enumerate(row)]
    quads(front, flip)
    quads(rear, not flip)
    rim = []
    if wrap:
        rim = [[(0, j) for j in range(n)] + [(0, 0)], [(m - 1, j) for j in range(n)][::-1] + [(m - 1, n - 1)]]
    else:
        rim = [[(0, j) for j in range(n)] + [(i, n - 1) for i in range(1, m)] + [(m - 1, j) for j in range(n - 2, -1, -1)] + [(i, 0) for i in range(m - 2, -1, -1)]]
    for line in rim:
        for (a, b), (c, d) in zip(line, line[1:]):
            q = (front[c][d], front[a][b], rear[a][b], rear[c][d])
            bm.faces.new(q[::-1] if flip else q)
    return colored(name, bm, mat, colors)


def spun(name, mat, profile, sides, color, warp=None):
    """A hat: rings of (radius, height), from the inner edge underneath, round the brim, up to the crown. color(i, a, p), warp(p, r, a)."""
    bm = bmesh.new()
    rings, colors = [], []
    for i, (r, z) in enumerate(profile):
        ring = []
        for k in range(1 if r == 0 else sides):
            a = k / sides * TAU
            p = Vector((r * cos(a), r * sin(a), z))
            p = warp(p, r, a) if warp else p
            ring.append(bm.verts.new(p))
            colors.append(color(i, a, p))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            if len(high) == 1:
                bm.faces.new((low[k], low[j], high[0]))
            elif len(low) == 1:
                bm.faces.new((low[0], high[j], high[k]))
            else:
                bm.faces.new((low[k], low[j], high[j], high[k]))
    return colored(name, bm, mat, colors)


def dye(obj, color, vary=0.0, scale=14):
    return paint(obj, lambda co, n: tuple(x * (1 - vary * (0.5 + noise.noise(co * scale))) for x in color))


def move(objs, matrix):
    for o in objs:
        o.data.transform(matrix)
        if matrix.determinant() < 0:
            o.data.flip_normals()
        o.data.update()
    return objs


def node(name, at, objs, parent=None):
    HINGE[name] = (Vector(at), parent)
    return pivot(name, at, objs, bpy.data.objects[parent] if parent else None)


def count(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def wool(color, dark, k=0.32, vary=0.9, scale=10):
    """Cloth: darker in its folds, never quite one colour."""
    return lambda p: mix(color, dark, k + vary * noise.fractal(Vector((p.x * scale, p.y * scale, p.z * scale * 0.5)), 1, 2, 3))


def letters(text, size, mat, color, bold=0.0):
    """Flat lettering in the XZ plane, read from -Y."""
    data = bpy.data.curves.new('letters', 'FONT')
    data.body, data.size, data.resolution_u, data.align_x, data.align_y, data.offset = text, size, 1, 'CENTER', 'CENTER', bold
    source = bpy.data.objects.new('letters', data)
    bpy.context.scene.collection.objects.link(source)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(source)
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new('letters', mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    return dye(obj, color)


# ---------------------------------------------------------------- colours
GREY, GREY2 = srgb('#8d8a8c'), srgb('#4d4b52')
PLUM, PLUM2 = srgb('#8a3a58'), srgb('#4a1a30')
MUSTARD, MUSTARD2 = srgb('#c18a3a'), srgb('#6e4a1e')
MOSS, MOSS2 = srgb('#5f7f55'), srgb('#2f4430')
RED, CREAM, BLUE, TEAL = srgb('#b8382f'), srgb('#eadcbc'), srgb('#4a6f96'), srgb('#3f8583')
BROWN, BROWN2 = srgb('#8a5a34'), srgb('#452914')
GOLD, OLD, SILVER = srgb('#e8b455'), srgb('#7d5424'), srgb('#c9c6bd')
PAPER, INK, DARK = srgb('#efdfb6'), srgb('#3a2418'), srgb('#0d0809')
grey, plum, mustard, moss = wool(GREY, GREY2), wool(PLUM, PLUM2), wool(MUSTARD, MUSTARD2), wool(MOSS, MOSS2)


# ================================================================ the four coats
#        z     width  front  back   middle
TORSO = [(0.80, 0.232, 0.195, 0.185, 0.055), (0.92, 0.284, 0.238, 0.225, 0.055), (1.06, 0.312, 0.264, 0.245, 0.050), (1.20, 0.304, 0.250, 0.246, 0.040),
         (1.33, 0.276, 0.210, 0.236, 0.022), (1.44, 0.240, 0.176, 0.208, -0.004), (1.52, 0.196, 0.148, 0.172, -0.036), (1.575, 0.146, 0.122, 0.132, -0.064), (1.62, 0.105, 0.100, 0.100, -0.085)]


def skin(z, f, out=0.0):
    """The surface of the overcoat; f is the angle from the middle of the front, positive towards +X."""
    rx, front, back, mid = table(TORSO, z)
    s, c = sin(f), cos(f)
    lump = 1 + 0.050 * noise.noise(Vector((s * 1.9, c * 1.9, z * 6.5))) + 0.016 * sin(5 * f + z * 11)
    return Vector((s * (rx * lump + out), mid - c * ((front if c > 0 else back) * lump + out), z))


def outward(p):
    return Vector((p.x, p.y - 0.03, 0))


def stick(z, f, out=0.004, roll=0.0):
    """Where a flat thing, made upright and facing -Y, sits on the coat."""
    p = skin(z, f, out)
    n = (skin(z, f + 0.05, out) - skin(z, f - 0.05, out)).normalized().cross(Vector((0, 0, 1)))
    slope = (skin(z + 0.03, f, out) - skin(z - 0.03, f, out)).normalized()
    y = -(n - slope * n.dot(slope)).normalized()
    turn = Matrix((y.cross(slope), y, slope)).transposed().to_4x4()
    return Matrix.Translation(p) @ turn @ Matrix.Rotation(math.radians(roll), 4, 'Y')


def vee(z, s=1):
    """Half the opening of the overcoat at the neck. One side sits higher: he began with the wrong button."""
    return table([(1.285, 0.02), (1.36, 0.17), (1.45, 0.40), (1.53, 0.74), (1.60, 1.25)], z - 0.020 * s)[0]


FLAP = 0.17


def edge(z):
    """The edge of the coat front, pulled open between the buttons by what is stuffed inside."""
    return FLAP - 0.24 * bell(z - 1.085, 0.036) - 0.16 * bell(z - 0.955, 0.030)


body, metal = [], []
zs = [0.80, 0.85, 0.90, 0.95, 1.00, 1.05, 1.10, 1.15, 1.20, 1.25, 1.30, 1.35, 1.40, 1.45, 1.49, 1.53, 1.57, 1.62]
COLS = 26


def overcoat(i, j, p):
    f = (j / COLS * TAU + math.pi) % TAU - math.pi
    c = grey(p)
    if abs(f) < vee(p.z):
        c = mix(srgb('#5a3a34'), DARK, 0.4)
    return mix(c, dim(GREY2, 0.5), 0.6 * bell(abs(f) - math.pi / 2 - 0.12, 0.05))  # side seams


body.append(sheet('overcoat', CLOTH, [[skin(z, j / COLS * TAU) for j in range(COLS)] for z in zs], overcoat, outward, wrap=True))

# the three coats under it: their fronts show inside the neck of the overcoat, one within the other
for k, cloth in ((3, moss), (2, mustard), (1, plum)):
    for s in (-1, 1):
        rows = []
        for z in (1.300 + 0.018 * k, 1.36, 1.42, 1.48, 1.535, 1.585):
            v = vee(z, s)
            inner = v * (1 - 0.25 * k) + 0.035 * (3 - k) * 0
            rows.append([skin(z, s * lerp(inner, v * 1.08 + 0.04, q), 0.0165 - 0.0042 * k + 0.003 * (q < 0.1)) for q in (0, 0.18, 0.6, 1)])
        body.append(sheet('coat', CLOTH, rows, lambda i, j, p: mix(cloth(p), CREAM, 0.30 * (j == 0)), outward, thick=0.006))
for k, (z, f) in enumerate(((1.345, 0.045), (1.39, 0.085), (1.44, 0.12))):  # their small buttons
    metal.append(dye(move([spun('button', BRASS, [(0.0085, 0), (0.0085, 0.003), (0, 0.0045)], 6, lambda i, a, p: (1, 1, 1))], stick(z, f, 0.012) @ Matrix.Rotation(math.radians(90), 4, 'X'))[0], (CREAM, GOLD, RED)[k]))

# the front that laps over, and the lapels, not level
rows = [[skin(z, lerp(-0.34, edge(z), q), 0.001 + 0.013 * q ** 0.7) for q in (0, 0.35, 0.72, 0.93, 1)] for z in (0.80, 0.88, 0.925, 0.955, 0.985, 1.02, 1.05, 1.085, 1.12, 1.15, 1.20, 1.25, 1.30)]
body.append(sheet('front', CLOTH, rows, lambda i, j, p: mix(grey(p), dim(GREY2, 0.55), 0.55 * (j == 3)), outward, thick=0.009))
for s in (-1, 1):
    rows = []
    for z, w in ((1.292, 0.03), (1.33, 0.18), (1.375, 0.33), (1.42, 0.46), (1.452, 0.56), (1.462, 0.36), (1.51, 0.42), (1.555, 0.40), (1.60, 0.30)):
        z += 0.022 * s
        v = vee(z, s)
        rows.append([skin(z, s * (v + w * q), 0.018 + 0.014 * sin(math.pi * min(1, q * 1.5)) - 0.010 * q) for q in (0, 0.30, 0.65, 1)])
    body.append(sheet('lapel', CLOTH, rows, lambda i, j, p: mix(mix(grey(p), GREY, 0.35), dim(GREY2, 0.6), 0.6 * (i == 5 and j > 1)), outward, thick=0.009))


# ---- scarves
def scarf(pts, colors, wide, thick, stripes, ref=(0, 0, 1), sides=8, fringe=0, taper=0.0):
    """A knitted scarf along a path: crisp stripes, a rib in the wool, and a fringe at its far end."""
    line = even(pts, stripes * 2 + 1, 6)
    path = []
    for i in range(stripes):
        a, b = line[2 * i], line[2 * i + 2]
        path += [a.lerp(b, 0.04), a.lerp(b, 0.96)]
    n = len(path) - 1

    def color(t, a, p):
        return tuple(x * (0.80 + 0.35 * noise.noise(p * 45)) for x in colors[(round(t * n) // 2) % len(colors)])

    def size(t, a):
        k = (1 + 0.04 * sin(round(t * n) * 1.3)) * (1 - taper * bell(t, 0.25))
        return wide * k * (1 + 0.10 * cos(4 * a)), thick * k
    out = [limb('scarf', CLOTH, path, size, color, sides, ref=ref, caps=(True, True))]
    if fringe:
        end, way = path[-1], (path[-1] - path[-3]).normalized()
        side = Vector(ref) - way * Vector(ref).dot(way)
        side.normalize()
        for k in range(fringe):
            q = end + side * lerp(-0.86, 0.86, k / (fringe - 1)) * wide
            tip = q + way * rnd.uniform(0.032, 0.046) + side * rnd.uniform(-0.006, 0.006) + Vector((0, 0, -0.006))
            out.append(limb('fringe', CLOTH, [q - way * 0.004, tip], lambda t, a: 0.0040 - 0.0014 * t, lambda t, a, p: colors[k % len(colors)], 3))
    return out


NECK = Vector((0, -0.085, 1.60))


def round_neck(rx, ry, z, start_, turn, steps, dip=0.02, wave=0.006):
    pts = []
    for k in range(steps + 1):
        a = start_ + turn * k / steps
        pts.append(NECK + Vector((sin(a) * rx, -cos(a) * ry, z - 1.60 - dip * cos(a) + wave * sin(3 * a))))
    return pts


# (behind the collar nobody can see that they do not go all the way round)
scarves = scarf(round_neck(0.176, 0.158, 1.585, -2.35, 4.7, 11), [MUSTARD, MUSTARD, srgb('#7a4a2a')], 0.040, 0.024, 17, sides=7)
scarves += scarf(round_neck(0.158, 0.150, 1.642, -2.45, 4.9, 11, 0.026), [RED, CREAM], 0.040, 0.026, 19, sides=7)
scarves += scarf([(-0.062, -0.200, 1.642), (-0.082, -0.268, 1.600), skin(1.52, -0.42, 0.056), skin(1.44, -0.36, 0.042), skin(1.35, -0.28, 0.034), skin(1.27, -0.24, 0.030), skin(1.215, -0.25, 0.028)], [RED, CREAM], 0.040, 0.0125, 13, (1, 0.2, 0), 7, 7, 0.35)
scarves += scarf([(0.080, -0.190, 1.60), (0.100, -0.232, 1.565), skin(1.50, 0.55, 0.040), skin(1.43, 0.47, 0.036), skin(1.375, 0.44, 0.032)], [MUSTARD, MUSTARD, srgb('#7a4a2a')], 0.036, 0.0125, 8, (1, 0.3, 0), 7, 6, 0.35)
# what is stuffed inside pushes out between the buttons
for z, f0, f1, c in ((1.088, -0.10, 0.20, [BLUE, CREAM, BLUE]), (0.955, -0.02, 0.20, [TEAL, MUSTARD])):
    dark_ = [[skin(z + h, lerp(f0 - 0.02, f1 + 0.02, q), 0.006) for q in (0, 0.5, 1)] for h in (-0.036, 0, 0.036)]
    body.append(sheet('gap', CLOTH, dark_, lambda i, j, p: DARK, outward))
    scarves += scarf([skin(z - 0.020, f0, 0.004), skin(z - 0.004, lerp(f0, f1, 0.25), 0.018), skin(z + 0.012, lerp(f0, f1, 0.6), 0.024), skin(z + 0.004, f1, 0.004)], c, 0.021, 0.018, 6, (0, 0, 1), 6)
scarves += scarf([skin(1.075, 0.10, 0.016), skin(1.045, 0.125, 0.034), skin(1.00, 0.13, 0.024), skin(0.94, 0.16, 0.020), skin(0.89, 0.17, 0.020)], [BLUE, CREAM, BLUE], 0.024, 0.010, 7, (1, 0.1, 0), 6, 4)
body += scarves


# ---- buttons: no two alike, each one hole too high
def button(r, color, sides=10, rim=None):
    b = spun('button', BRASS, [(r, -0.004), (r, 0.0035), (r * 0.86, 0.0062), (r * 0.70, 0.0038), (0, 0.0034)], sides, lambda i, a, p: (rim or color) if i < 3 else color)
    holes = [spun('hole', BRASS, [(r * 0.13, 0.0044), (0, 0.0046)], 5, lambda i, a, p: DARK) for _ in range(2)]
    for h, x in zip(holes, (-0.28, 0.28)):
        move([h], Matrix.Translation((x * r, 0, 0)))
    return move([b, *holes], Matrix.Rotation(math.radians(90), 4, 'X'))


for z, r, c, rim in ((1.238, 0.0215, srgb('#a8322c'), None), (1.150, 0.0180, GOLD, OLD), (1.022, 0.0230, srgb('#3f6b8f'), srgb('#7fa3bd')), (0.890, 0.0175, srgb('#e2d3ae'), None)):
    metal += move(button(r, c, rim=rim), stick(z, edge(z) - 0.075, 0.018, rnd.uniform(-40, 40)))
metal += move(button(0.0190, srgb('#4b3a2c'), rim=srgb('#7a624a')), stick(1.312, 0.30, 0.020, 20))  # one left over at the top


# ---- things on strings
def ticket(size=0.050, text=None, stripe=RED):
    """A claim ticket hanging from the origin."""
    w, h = size * 0.52, size * 1.45
    pts = [(-w * 0.45, -0.012), (-w, -0.026), (-w, -0.012 - h), (w, -0.012 - h), (w, -0.026), (w * 0.45, -0.012)]
    bm = bmesh.new()
    front, back = [[bm.verts.new((x, y, z)) for x, z in pts] for y in (-0.0013, 0.0013)]
    bm.faces.new(front)
    bm.faces.new(back[::-1])
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = [dye(add('ticket', bm, CLOTH, False), PAPER, 0.25, 40)]
    lines = [(-0.030 - h * 0.62, 0.0016, INK), (-0.030 - h * 0.76, 0.0016, INK)] if text else [(-0.030 - h * k, 0.0017, INK) for k in (0.22, 0.42, 0.60)]
    for z, t, c in lines + [(-0.0265, 0.0030, stripe)]:
        out.append(sheet('line', CLOTH, [[(-w * 0.78, -0.0022, z + q * t) for w in (w, -w)] for q in (-1, 1)], lambda i, j, p: c, (0, -1, 0)))
    if text:
        out.append(move([letters(text, size * 0.62, CLOTH, RED, 0.0006)], Matrix.Translation((0, -0.0023, -0.030 - h * 0.30)))[0])
    out.append(limb('string', CLOTH, [(0, 0, 0.004), (0.002, -0.003, -0.008), (0, -0.001, -0.020)], lambda t, a: 0.0013, lambda t, a, p: CREAM, 3))
    return out


def key(long, color, bits=2):
    """An old key hanging by its bow."""
    s = long / 0.09
    out = [torus('bow', BRASS, 0.0115 * s, 0.0030 * s, (0, 0, -0.0125 * s), (90, 0, 0), sides=8, tube_sides=3), limb('shaft', BRASS, [(0, 0, -0.024 * s), (0, 0, -long)], lambda t, a: 0.0032 * s, lambda t, a, p: (1, 1, 1), 5, caps=(True, True))]
    for k in range(bits):
        out.append(box('bit', BRASS, (0.013 * s, 0.0036 * s, 0.0065 * s), (0.0075 * s, 0, -long + (0.006 + 0.012 * k) * s)))
    return [dye(o, color, 0.35, 60) for o in out]


for z, f, roll, size, text in ((1.246, 0.66, 5, 0.047, None), (1.132, -0.02, -6, 0.056, '52'), (1.395, 0.80, -9, 0.040, None)):
    body += move(ticket(size, text), stick(z, f, 0.024, roll))
ring = stick(1.020, 0.40, 0.024)
metal += move([dye(torus('ring', BRASS, 0.019, 0.0022, (0, 0, -0.018), (90, 0, 0), sides=12, tube_sides=3), SILVER)], ring)
for k, (long, c) in enumerate(((0.085, GOLD), (0.070, SILVER), (0.098, OLD))):
    metal += move(key(long, c, 1 + k % 2), ring @ Matrix.Translation((0.010 * (k - 1), -0.004 * k, -0.034 + 0.003 * abs(k - 1))) @ Matrix.Rotation(math.radians(-17 * (k - 1)), 4, 'Y'))


def pocket_watch(r, case, hand_=(0.4, 2.6)):
    """Hangs from the origin on `r` * 0.6 of stem and ring; the face looks to -Y."""
    c = -r - 0.016
    out = [spun('case', BRASS, [(0, -0.0075), (r * 0.80, -0.0065), (r, -0.002), (r, 0.003), (r * 0.90, 0.0068), (r * 0.84, 0.0062)], 16, lambda i, a, p: case),
           spun('face', BRASS, [(r * 0.85, 0.0058), (0, 0.0060)], 16, lambda i, a, p: srgb('#fff6dc'))]
    for k in range(12):
        a = k / 12 * TAU
        out.append(sheet('tick', BRASS, [[(sin(a + d) * r * q, cos(a + d) * r * q, 0.0066) for d in (-0.05, 0.05)] for q in ((0.60 if k % 3 == 0 else 0.68), 0.78)], lambda i, j, p: INK, (0, 0, 1)))
    for a, long, w in ((hand_[0], 0.46, 0.055), (hand_[1], 0.68, 0.040)):
        d, e = Vector((sin(a), cos(a), 0)) * r, Vector((cos(a), -sin(a), 0)) * r * w
        out.append(sheet('hand', BRASS, [[-d * 0.12 - e + Vector((0, 0, 0.0070)), -d * 0.12 + e + Vector((0, 0, 0.0070))], [d * long - e * 0.4 + Vector((0, 0, 0.0070)), d * long + e * 0.4 + Vector((0, 0, 0.0070))]], lambda i, j, p: INK, (0, 0, 1)))
    move(out, Matrix.Translation((0, 0, c)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    out.append(dye(cone('stem', BRASS, 0.0045, 0.0055, 0.010, (0, 0, c + r + 0.004), sides=6), case))
    out.append(dye(torus('ring', BRASS, 0.0075, 0.0017, (0, 0, -0.004), (90, 0, 0), sides=9, tube_sides=3), case))
    return out


def chain(pts, color, step=0.013):
    """Little flat links, turned by quarters."""
    pts = [Vector(p) for p in pts]
    total = sum((b - a).length for a, b in zip(pts, pts[1:]))
    line = even(pts, max(3, round(total / step)), 6)
    out = []
    for k, (a, b) in enumerate(zip(line, line[1:])):
        way = (b - a).normalized()
        o = box('link', BRASS, (0.0052, 0.0024, (b - a).length * 1.12)) if k % 2 else box('link', BRASS, (0.0024, 0.0052, (b - a).length * 1.12))
        o.data.transform(Matrix.Translation((a + b) / 2) @ way.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        out.append(dye(o, color, 0.3, 90))
    return out


# a second, silver one that hangs still from the breast of the coat, on a chain that goes into the fourth buttonhole
metal += move(pocket_watch(0.0235, SILVER, (1.2, 4.4)), stick(1.118, 0.78, 0.018, 4)) + chain([skin(1.114, 0.78, 0.020), skin(1.150, 0.74, 0.018), skin(1.200, 0.62, 0.018), skin(1.205, 0.48, 0.018), skin(1.170, 0.32, 0.020)], SILVER)
# the one that swings
WATCH = skin(1.236, 0.33, 0.026)
watch = move(pocket_watch(0.0330, GOLD, (-0.9, 0.9)), Matrix.Translation((0, 0, -0.085)))
watch += chain([(0, 0, 0.002), (0, 0, -0.084)], GOLD)
move(watch, Matrix.Translation(WATCH))
metal.append(move([dye(cone('pin', BRASS, 0.0055, 0.0055, 0.018, sides=6), GOLD)], stick(1.236, 0.33, 0.020) @ Matrix.Rotation(math.radians(90), 4, 'X'))[0])

# ---- a breast pocket with somebody's bear in it
POCKET = stick(1.265, -0.70, 0.010, 4)
patch = [[(x, -0.004 - 0.016 * (1 - (x / 0.055) ** 2) * k, z) for x in (-0.055, -0.028, 0, 0.028, 0.055)] for z, k in ((-0.055, 0.4), (-0.020, 1), (0.020, 1.1), (0.030, 1.1))]
body += move([sheet('pocket', CLOTH, patch, lambda i, j, p: mix(mix(GREY, GREY2, 0.35 + noise.noise(p * 30)), dim(GREY2, 0.6), 0.7 * (i == 3)), (0, -1, 0), thick=0.006)], POCKET)
FUR, FUR2 = srgb('#c98f4e'), srgb('#7e4f24')
bear = [ball('bear', CLOTH, (0, -0.012, 0.062), (0.036, 0.032, 0.034), 2), ball('ear', CLOTH, (-0.029, -0.010, 0.089), (0.0135, 0.008, 0.0135), 1), ball('ear', CLOTH, (0.029, -0.010, 0.089), (0.0135, 0.008, 0.0135), 1),
        ball('paw', CLOTH, (-0.034, -0.026, 0.026), (0.013, 0.012, 0.017), 1), ball('paw', CLOTH, (0.036, -0.026, 0.028), (0.013, 0.012, 0.017), 1)]
for b in bear:
    paint(b, lambda co, n: mix(FUR, FUR2, 0.25 + 0.9 * noise.noise(co * 60)))
bear.append(dye(ball('muzzle', CLOTH, (0, -0.040, 0.053), (0.0165, 0.012, 0.0125), 1), srgb('#e8cc98')))
bear.append(dye(ball('nose', CLOTH, (0, -0.0515, 0.0585), (0.0055, 0.004, 0.004), 1), DARK))
for x in (-0.0135, 0.0135):
    bear.append(dye(ball('eye', CLOTH, (x, -0.0415, 0.069), 0.0042, 1), DARK))
body += move(bear, POCKET @ Matrix.Rotation(math.radians(11), 4, 'Y'))
# the handle of an umbrella out of the other side pocket
hook = [skin(0.94, 0.98, 0.010), skin(1.03, 1.00, 0.026), skin(1.115, 1.02, 0.030)]
hook += [hook[-1] + Vector((0.006, -0.012, 0.030)), hook[-1] + Vector((0.004, -0.046, 0.042)), hook[-1] + Vector((0.000, -0.074, 0.018)), hook[-1] + Vector((0.0, -0.078, -0.012))]
metal.append(limb('umbrella', BRASS, even(hook, 12), lambda t, a: 0.0088, lambda t, a, p: mix(BROWN, GOLD, t > 0.93), 6, caps=(False, True)))
# his name, on the lapel
badge = [box('badge', BRASS, (0.094, 0.006, 0.031), bevel=0.002, segments=1)]
dye(badge[0], srgb('#2f5a4a'))
badge.append(move([letters('MR. LOST', 0.0190, BRASS, srgb('#fff0c8'), 0.0004)], Matrix.Translation((0, -0.0036, 0)))[0])
metal += move(badge, stick(1.432, 0.80, 0.030, 5))
# a belt of three neckties knotted together
ties = [MOSS, srgb('#9a3040'), BLUE]
belt = [skin(0.845 + 0.006 * sin(3 * k / 20 * TAU), k / 20 * TAU, 0.010) for k in range(21)]
body.append(limb('belt', CLOTH, belt, lambda t, a: (0.022, 0.009), lambda t, a, p: mix(ties[int(t * 2.99)], CREAM, 0.6 * (round(t * 20) % 3 == 0)), 4, ref=(0, 0, 1)))
for f in (0.0, 2.2, -2.0):
    body.append(dye(ball('knot', CLOTH, skin(0.845, f, 0.022), (0.024, 0.018, 0.024), 1), ties[1], 0.3))
body.append(sheet('neck', CLOTH, [[NECK + Vector((sin(a) * r, -cos(a) * r, 0.012)) for a in (k / 10 * TAU for k in range(10))] for r in (0.150, 0.004)], lambda i, j, p: DARK, (0, 0, 1), wrap=True))

# ---- the collar of the overcoat, turned up: he can disappear behind it
rows = []
for h, r in ((0.0, 0.0), (0.30, 0.212), (0.62, 0.216), (0.88, 0.232), (1.0, 0.246)):
    row = []
    for k in range(17):
        f = lerp(0.60, TAU - 0.60, k / 16)
        from_front = min(f, TAU - f)
        tall = lerp(0.085, 0.215, ease(from_front, 0.60, 1.70)) + 0.012 * sin(f)   # low where it meets the lapels, high behind
        z = 1.488 + tall * h
        low_ = skin(z, f, 0.022 + 0.020 * h)
        wide = NECK + Vector((sin(f) * r * 1.02, -cos(f) * r * 0.95, z - 1.60))
        p = low_ if h == 0 else low_.lerp(wide, ease(h, 0.0, 0.45) * ease(from_front, 0.50, 1.10))
        if h == 1.0 and k in (0, 16):  # its corners stand off a little
            p += Vector((math.copysign(0.022, p.x), -0.016, 0.022))
        row.append(p)
    rows.append(row)
collar = [sheet('collar', CLOTH, rows, lambda i, j, p: mix(mix(grey(p), GREY, 0.35), dim(GREY2, 0.7), 0.6 * (i == 3)), lambda p: p - NECK, thick=0.012, back=lambda i, j, p: mix(PLUM2, GREY2, 0.35 + noise.noise(p * 14)))]

# ---------------------------------------------------------------- the skirts of the coats
HEM = [(0.90, 0.232, 0.190), (0.78, 0.250, 0.212), (0.62, 0.278, 0.236), (0.45, 0.302, 0.256), (0.30, 0.322, 0.272)]


def skirt(z, f, in_=0.0, low=0.0):
    rx, ry = table([(q[0], *q[1:]) for q in HEM[::-1]], z)
    k = ease(0.86 - z, 0, 0.5)
    fold = 1 + k * (0.045 * sin(8 * f + 1) + 0.025 * sin(13 * f))
    return Vector((sin(f) * (rx * fold - in_), 0.055 - cos(f) * (ry * fold - in_), z + low * k))


tails = []
SK = 32
rows = [[skirt(z, j / SK * TAU + 0.10, 0.0, 0.035 * sin(j / SK * TAU + 0.6) + 0.05 * bell((j + 0.5) % SK - 0.5, 1.2)) for j in range(SK)] for z in (0.90, 0.80, 0.68, 0.55, 0.42, 0.285)]
tails.append(sheet('skirt', CLOTH, rows, lambda i, j, p: mix(grey(p), DARK, 0.75 * (j in (0, 16)) + 0.25 * (i == 5)), lambda p: Vector((p.x, p.y - 0.055, 0)), wrap=True))
for cloth, hem, in_, q in ((plum, 0.235, 0.014, 0.4), (mustard, 0.190, 0.030, 2.6), (moss, 0.150, 0.050, 4.4)):
    rows = [[skirt(z, j / 24 * TAU, in_, (0.030 * sin(j / 24 * TAU + q)) * (z < 0.3)) for j in range(24)] for z in (0.40, hem + 0.02, hem)]
    tails.append(sheet('hem', CLOTH, rows, lambda i, j, p: mix(cloth(p), CREAM, 0.35 * (i == 2)), lambda p: Vector((p.x, p.y - 0.055, 0)), wrap=True))

# ---------------------------------------------------------------- trousers and shoes that never belonged together
legs = []
for s, tone, r in ((-1, wool(srgb('#4a3f3a'), srgb('#1e1815')), 0.062), (1, wool(srgb('#6a5a48'), srgb('#2c241c')), 0.052)):
    top, low_ = Vector((0.085 * s, 0.07, 0.62)), Vector((0.105 * s, 0.050, 0.125 if s < 0 else 0.185))
    legs.append(limb('trouser', SATIN, [top.lerp(low_, k) for k in (0, 0.45, 0.8, 0.93, 1)], lambda t, a: r * (1 + 0.07 * sin(3 * a + t * 9) + 0.10 * (t > 0.9)), lambda t, a, p: tone(p), 9))


def shoe(length, width, color, dark, faces, high=0.0):
    k = length / 0.34
    parts = [ball('heel', SATIN, (0, 0.045 * k, 0.045 * k), (width * 0.82, 0.052 * k, 0.050 * k), 2), ball('waist', SATIN, (0, -0.030 * k, 0.050 * k), (width * 0.82, 0.090 * k, 0.052 * k), 2),
             ball('toe', SATIN, (0, -0.150 * k, 0.040 * k), (width * 1.08, 0.100 * k, 0.046 * k), 2), tube('top', SATIN, [(0, 0.022 * k, 0.05 * k), (0, 0.018 * k, 0.115 * k), (0, 0.020 * k, 0.12 * k + high)], width * 0.88, 9)]
    obj = fuse(parts, 'shoe', 0.0110 * k, 2, faces)
    for v in obj.data.vertices:
        v.co.z = max(v.co.z, 0.0)
    return paint(obj, lambda co, n: mix(dim(dark, 0.4), mix(color, dark, 0.25 + 0.9 * noise.fractal(co * 16, 1, 2, 3)), ease(co.z, 0.012 * k, 0.018 * k)))


brogue = [shoe(0.33, 0.052, BROWN, BROWN2, 300)]
for k in range(4):  # laces
    z = 0.098 + 0.012 * k
    brogue.append(dye(tube('lace', SATIN, [(-0.024, -0.052 + 0.014 * k, z - 0.004), (0, -0.058 + 0.014 * k, z + 0.004), (0.024, -0.050 + 0.014 * k, z - 0.004)], 0.0035, 4), CREAM))
legs += move(brogue, Matrix.Translation((-0.108, 0.030, 0)) @ Matrix.Rotation(math.radians(-14), 4, 'Z'))
boot = [shoe(0.185, 0.038, RED, srgb('#5c1512'), 260, 0.060)]
boot.append(dye(torus('cuff', SATIN, 0.033, 0.0075, (0, 0.011, 0.126), sides=12, tube_sides=5), CREAM))
for k in range(3):
    boot.append(dye(ball('stud', SATIN, (0.031, -0.004, 0.062 + 0.020 * k), 0.0055, 1), GOLD))
boot.append(limb('sock', SATIN, [(0, 0.012, z) for z in (0.120, 0.139, 0.141, 0.159, 0.161, 0.179, 0.181, 0.205)], lambda t, a: 0.030, lambda t, a, p: (TEAL, CREAM)[(round(t * 7) + 1) // 2 % 2], 9))
legs += move(boot, Matrix.Translation((0.112, 0.032, 0)) @ Matrix.Rotation(math.radians(16), 4, 'Z'))


# ================================================================ where a head would be
HEAD = Vector((0, -0.080, 1.600))   # he nods here
LENS = {s: Vector((0.0535 * s, -0.262, 1.748)) for s in (-1, 1)}
R = 0.0440
void = ball('dark', CLOTH, (0, -0.140, 1.738), (0.116, 0.112, 0.112), 3)
paint(void, lambda co, n: mix(DARK, srgb('#8a4a16'), 0.85 * sum(bell((co - LENS[s]).length, 0.052) for s in (-1, 1))))
head = [void]
frame = []
lights = []
for s in (-1, 1):
    aim_ = Matrix.Translation(LENS[s]) @ Matrix.Rotation(math.radians(5 * s), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X')
    frame += move([torus('rim', BRASS, R + 0.002, 0.0044, sides=20, tube_sides=4)], aim_)
    look = Vector((-0.0035 * s, -0.0030, 0))   # the light sits a little low and inwards: he is looking at you
    bright = spun('lamp', LAMP, [(R * 0.62, -0.001), (R * 0.36, 0.0022), (0, 0.0034)], 16, lambda i, a, p: (1, 1, 1), lambda p, r, a: p + look)
    soft = spun('soft', SOFT, [(R * 1.00, -0.0055), (R * 0.62, -0.0011)], 16, lambda i, a, p: (1, 1, 1), lambda p, r, a: p + look * (r < R * 0.7))
    lights += move([bright, soft], aim_)
    frame.append(tube('temple', BRASS, curve([LENS[s] + Vector((0.046 * s, 0.004, 0.006)), Vector((0.112 * s, -0.215, 1.758)), Vector((0.120 * s, -0.12, 1.770))], 3), 0.0026, 4))
frame.append(tube('bridge', BRASS, curve([LENS[-1] + Vector((R, 0, 0.010)), Vector((0, -0.270, 1.768)), LENS[1] + Vector((-R, 0, 0.010))], 3), 0.0032, 4))
for f in frame:
    dye(f, GOLD, 0.3, 40)
# one hinge has been mended with red thread
frame.append(dye(torus('mend', BRASS, 0.0045, 0.0026, LENS[1] + Vector((0.049, 0.006, 0.006)), (0, 90, 20), 7, 4), RED))
head += frame


# ================================================================ seven hats
def noisy(color, dark, k=0.25, vary=0.8, scale=16):
    return lambda p: mix(color, dark, k + vary * noise.fractal(p * scale, 1, 2, 3))


hats = {}
# 1: a broad, tired felt hat; the lamplight reaches the underside of its brim
felt = noisy(srgb('#8a6248'), srgb('#4a2f22'))


def droop(p, r, a):
    d = max(0.0, r - 0.150)
    p.z -= d * (0.20 + 0.24 * cos(2 * a)) + d * 0.11 * sin(3 * a - 0.9)
    p.z -= 0.020 * bell(p.y + 0.0, 0.035) * ease(p.z, 0.10, 0.13)
    return p


hats[1] = [spun('felt', CLOTH, [(0, 0.020), (0.112, -0.004), (0.165, -0.004), (0.235, -0.005), (0.304, -0.004), (0.306, 0.006), (0.235, 0.006), (0.165, 0.006), (0.1485, 0.016), (0.1470, 0.017), (0.1450, 0.044), (0.1430, 0.045), (0.138, 0.085), (0.122, 0.118), (0.070, 0.128), (0, 0.122)], 30,
                lambda i, a, p: mix(dim(felt(p), 0.45), srgb('#c07a34'), 0.75 * bell(math.hypot(p.x, p.y + 0.15), 0.12)) if 0 < i < 5 else DARK if i == 0 else mix(PLUM2, PLUM, 0.4 + noise.noise(p * 25)) if i in (9, 10) else felt(p), droop)]
hats[1] += move(ticket(0.044), Matrix.Translation((0.088, -0.126, 0.024)) @ Matrix.Rotation(math.radians(34), 4, 'Z') @ Matrix.Rotation(math.radians(180 - 17), 4, 'Y'))
# 2: a bowler
bowl = noisy(srgb('#3f6a55'), srgb('#1c3328'))


def curl(p, r, a):
    d = max(0.0, r - 0.140)
    p.z += 0.42 * d * cos(a) ** 2
    return p


hats[2] = [spun('bowler', CLOTH, [(0.126, 0), (0.172, 0.001), (0.193, 0.012), (0.195, 0.022), (0.180, 0.013), (0.150, 0.008), (0.1405, 0.010), (0.1400, 0.032), (0.1385, 0.0335), (0.1390, 0.060), (0.131, 0.090), (0.105, 0.118), (0, 0.137)], 26,
                lambda i, a, p: srgb('#211a1c') if i in (3, 6, 7) else bowl(p), curl)]
bow = [ball('bow', CLOTH, (0.0, 0.012 * q, 0), (0.007, 0.015, 0.010), 1) for q in (-1, 1)]
hats[2] += [dye(o, srgb('#2a2224')) for o in move(bow, Matrix.Translation((-0.143, 0.0, 0.020)))]
# 3: a straw boater
straw, straw2 = srgb('#e6c476'), srgb('#b08a42')
hats[3] = [spun('boater', CLOTH, [(0.105, 0), (0.234, 0), (0.236, 0.007), (0.202, 0.0075), (0.165, 0.0085), (0.1285, 0.0100), (0.1285, 0.0240), (0.1285, 0.0245), (0.1285, 0.0340), (0.1285, 0.0345), (0.1280, 0.0480), (0.1260, 0.0482), (0.1255, 0.068), (0.119, 0.072), (0, 0.073)], 28,
                lambda i, a, p: RED if i in (5, 6, 9, 10) else srgb('#f2e4c4') if i in (7, 8) else mix(straw if i % 2 else straw2, straw2, 0.25 + 0.6 * noise.noise(p * 50)), lambda p, r, a: p + Vector((0, 0, 0.006 * sin(2 * a + 0.5) * ease(r, 0.13, 0.23))))]
for q in (-1, 1):  # the ends of its ribbon
    hats[3].append(sheet('ribbon', CLOTH, [[(0.131 + 0.006 * k + e * 0.002, -0.012 * q + 0.004 * k * -q + e * 0.013, 0.030 - 0.017 * k * (1 if q > 0 else 0.8)) for e in (-1, 1)] for k in range(4)], lambda i, j, p: RED, (1, 0, 0), thick=0.003))
# 4: a child's knitted hat; the bobble has been squeezed out sideways
knit = {0: TEAL, 1: CREAM, 2: srgb('#d9823a')}


def ribs(p, r, a):
    k = 1 + 0.030 * cos(12 * a) * (r > 0.03)
    return Vector((p.x * k, p.y * k, p.z))


hats[4] = [spun('knit', CLOTH, [(0.095, 0), (0.122, 0.002), (0.129, 0.013), (0.124, 0.025), (0.114, 0.028), (0.120, 0.044), (0.120, 0.060), (0.1195, 0.061), (0.1165, 0.077), (0.1160, 0.078), (0.108, 0.096), (0.080, 0.122), (0, 0.132)], 24,
                lambda i, a, p: tuple(x * (0.82 + 0.3 * noise.noise(p * 60)) for x in (knit[2] if i < 4 else knit[1] if i in (7, 8) else knit[0])), ribs)]
pom = ball('bobble', CLOTH, (0, 0, 0), 0.043, 2)
for v in pom.data.vertices:
    v.co *= 1 + 0.16 * noise.noise(v.co * 90)
hats[4] += [paint(place(pom, (0.118, -0.055, 0.092)), lambda co, n: mix(CREAM, knit[2], 0.25 + 0.9 * noise.noise(co * 70)))]
# 5: a flat cap
tweed, tweed2 = noisy(srgb('#a08c6c'), srgb('#5a4a38')), noisy(srgb('#8a7454'), srgb('#4a3b2a'))
hats[5] = [spun('cap', CLOTH, [(0.094, 0), (0.118, 0.002), (0.121, 0.012), (0.152, 0.026), (0.161, 0.038), (0.150, 0.053), (0.105, 0.064), (0.045, 0.068), (0, 0.068)], 24,
                lambda i, a, p: mix((tweed if int(a / TAU * 8 + 0.01) % 2 else tweed2)(p), dim(srgb('#4a3b2a'), 0.6), 0.6 * (i == 2)), lambda p, r, a: Vector((p.x, p.y * 1.08 - 0.010 * ease(p.z, 0, 0.05), p.z + 0.10 * p.y * ease(r, 0.12, 0.16))))]
rows = [[(sin(f) * r_, -cos(f) * r_ * 1.08, 0.008 - (r_ - 0.112) * 0.42 - 0.016 * f * f * (r_ - 0.112) / 0.06) for f in (k * 0.25 for k in range(-4, 5)) for r_ in (0.112 + d * cos(f * 1.35) ** 0.7,)] for d in (0, 0.030, 0.064)]
hats[5].append(sheet('peak', CLOTH, rows, lambda i, j, p: tweed2(p), (0, -0.4, 1), thick=0.007))
# 6: a lady's little hat with a rose and a long feather
silk = noisy(srgb('#9a5a9a'), srgb('#4e2450'))
hats[6] = [spun('toque', CLOTH, [(0.080, 0), (0.091, 0.002), (0.0925, 0.010), (0.0925, 0.026), (0.0890, 0.027), (0.0890, 0.055), (0.084, 0.064), (0.045, 0.067), (0, 0.066)], 18, lambda i, a, p: srgb('#d9b0c8') if i in (2, 3) else silk(p))]
ROSE = Vector((0.074, -0.062, 0.030))
for k in range(5):
    a = k * 2.4
    r_ = 0.006 + 0.0032 * k
    hats[6].append(paint(ball('petal', CLOTH, ROSE + Vector((0.72, -0.62, 0)) * (0.012 - 0.0018 * k) + Vector((cos(a) * 0.62, cos(a) * 0.72, sin(a))) * r_, 0.0120 + 0.0006 * k, 1), lambda co, n: mix(srgb('#e0788a'), srgb('#a02c44'), 0.2 + 0.18 * k)))
quill = even([ROSE + Vector((0, 0.01, 0)), (0.112, -0.050, 0.120), (0.160, -0.020, 0.210), (0.250, 0.010, 0.252), (0.330, 0.020, 0.205)], 15)
rows = []
for k, p in enumerate(quill):
    t = k / 14
    way = (quill[min(k + 1, 14)] - quill[max(k - 1, 0)]).normalized()
    side = way.cross(Vector((0.25, 1, 0))).normalized()
    w = 0.040 * ease(t, 0.06, 0.34) * (1 - ease(t, 0.72, 1.02)) ** 0.6 + 0.0025
    w *= 1 - 0.20 * (k in (5, 9))   # a few barbs are missing
    rows.append([p - side * w * 0.80 - way * w * 0.7, p - side * w * 0.10 + Vector((0, -0.003, 0)), p + side * w * 0.10 + Vector((0, -0.003, 0)), p + side * w - way * w * 0.7])
bars = (srgb('#4a2a18'), srgb('#4a2a18'), srgb('#d99a50'), srgb('#d99a50'))
hats[6].append(sheet('feather', CLOTH, rows, lambda i, j, p: mix(bars[i % 4], CREAM, 0.5 * (j in (1, 2))) if i < 11 else mix(srgb('#2f7a6a'), srgb('#1f3f4a'), (i - 10) / 4), (0, -1, 0), thick=0.003))
# 7: the top hat, which he takes off to everybody
silk7 = noisy(srgb('#3a3440'), srgb('#17141c'), 0.2, 0.7, 12)


def dent(p, r, a):
    p.x += 0.010 * bell(p.z - 0.11, 0.04) * bell(a - 2.6, 0.7) * (r > 0)
    p.z += 0.30 * max(0.0, r - 0.086) * cos(a) ** 2
    return p


hats[7] = [spun('topper', SATIN, [(0, 0.004), (0.078, 0.002), (0.114, 0.001), (0.128, 0.006), (0.124, 0.013), (0.094, 0.009), (0.0855, 0.012), (0.0850, 0.036), (0.0825, 0.037), (0.0800, 0.075), (0.0810, 0.115), (0.0900, 0.164), (0.0850, 0.173), (0, 0.170)], 24,
                lambda i, a, p: DARK if i < 2 else mix(RED, srgb('#5c1512'), 0.3) if i in (6, 7) else silk7(p), dent)]
card = ticket(0.036, '52')
for o in card:
    o.data.materials.clear()
    o.data.materials.append(SATIN)
bpy.data.objects.remove(card.pop())  # no string: it is tucked in
hats[7] += move(card, Matrix.Translation((-0.040, -0.0785, 0.088)) @ Matrix.Rotation(math.radians(-24), 4, 'Z') @ Matrix.Rotation(math.radians(-10), 4, 'Y'))

#        how far down on the one below, where, how it leans
STACK = {1: ((0, -0.130, 1.829), (1, 0, 0)), 2: ((0.004, 0.004, 0.104), (-1, 4, 10)), 3: ((-0.010, 0.0, 0.105), (2, -9, -25)), 4: ((0.004, -0.004, 0.073), (-1, 5, 0)),
         5: ((-0.006, 0.0, 0.110), (3, 7, 24)), 6: ((0.004, 0.004, 0.060), (-3, -8, -22)), 7: ((-0.004, 0.0, 0.060), (0, 9, 0))}


def turned(r):
    return Euler([math.radians(a) for a in r]).to_matrix()


TOWER, place_ = {}, Matrix.Identity(4)
for i, (at, lean) in STACK.items():
    place_ = place_ @ Matrix.Translation(at) @ turned(lean).to_4x4()
    TOWER[i] = place_.copy()
    move(hats[i], place_)


# ================================================================ four arms, four gloves
def hand_frame(way, palm):
    """A hand is made with its fingers along -Y and its palm down."""
    d = Vector(way).normalized()
    n = Vector(palm)
    n = (n - d * n.dot(d)).normalized()
    return Matrix(((-d).cross(-n), -d, -n)).transposed()


def bend(S, W, l1, l2, pole):
    way = W - S
    d = min(way.length, (l1 + l2) * 0.999)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    k = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    return S + way * l1 * k + pole * l1 * math.sqrt(max(0, 1 - k * k))


#       side, shoulder, upper, lower, wrist, fingers, palm, elbow goes towards
ARM = {1: (-1, (-0.222, -0.012, 1.452), 0.42, 0.42, (-0.222, -0.350, 1.505), (0.36, 0.02, 1), (0.75, 0.6, 0), (-0.8, 0.10, -1)),
       2: (1, (0.222, -0.012, 1.452), 0.42, 0.42, (0.470, -0.500, 1.107), (-0.22, -1, -0.12), (0, 0, -1), (0.8, 0.8, -0.1)),
       3: (-1, (-0.268, -0.030, 1.205), 0.37, 0.37, (-0.215, -0.480, 1.108), (0.10, -1, -0.16), (0, 0, -1), (-0.75, 0.8, 0.35)),
       4: (1, (0.268, -0.030, 1.205), 0.37, 0.37, (0.268, -0.330, 1.205), (-0.90, -0.10, 0.42), (0.1, 1, 0.1), (0.7, 0.8, -0.5))}
LIMB = {}


def finger(x, y, z, bends, spread, sizes, r, mat):
    p, pts = Vector((x, y, z)), [Vector((x, y, z))]
    for angle, size in zip(bends, sizes):
        a = math.radians(angle)
        p = p + Vector((sin(spread) * cos(a), -cos(spread) * cos(a), -sin(a))) * size
        pts.append(p)
    line = curve(pts, 3)
    return [tube('finger', mat, line, lambda t: r * (1.06 - 0.20 * t) * math.sqrt(max(0.05, 1 - max(0, (t - 0.86) / 0.15) ** 2)), 8), ball('knuckle', mat, pts[0], r * 1.12, 1)]


def glove(s, mat, w, r, long, faces, back=0.055, curls=1.0, wrist=0.027):
    """Palm, four fingers a little bent, a thumb on the inside."""
    parts = [tube('wrist', mat, [(0, back, 0), (0, 0.0, 0), (0, -0.03, 0)], lambda t: wrist * (1 + 0.10 * t), 10), ball('palm', mat, (0, -0.062, 0), (w * 1.04, 0.058, 0.0215 + r * 0.25), 3), ball('heel', mat, (0, -0.028, -0.003), (w * 0.86, 0.036, 0.0245), 2)]
    for i, q in enumerate((-1.0, -0.34, 0.34, 1.0)):
        k = i if s < 0 else 3 - i  # counted from the little finger
        size = (0.80, 0.96, 1.04, 0.94)[k] * long
        c = (24, 17, 11, 6)[k] * curls
        parts += finger(q * w * 0.76, -0.102 + 0.010 * abs(q) ** 2, 0.002, (c * 0.5, c * 1.5, c * 2.4), q * 0.15, (size * 0.46, size * 0.32, size * 0.22), r, mat)
    t = -s
    parts += [tube('thumb', mat, curve([(w * 0.50 * t, -0.022, -0.006), (w * 1.18 * t, -0.052, -0.014), (w * 1.55 * t, -0.088, -0.020), (w * 1.58 * t, -0.112, -0.022)], 3), lambda q: r * (1.30 - 0.28 * q) * math.sqrt(max(0.05, 1 - max(0, (q - 0.88) / 0.13) ** 2)), 8)]
    obj = fuse(parts, 'glove', 0.0058, 2, faces)
    return obj


def lace_glove(s):
    ivory, shade_ = srgb('#f3e8d2'), srgb('#a08b72')
    g = glove(s, CLOTH, 0.0350, 0.0092, 0.096, 520, wrist=0.0235)
    paint(g, lambda co, n: mix(ivory, shade_, 0.10 + 0.75 * noise.fractal(co * 22, 1, 2, 2) + 0.35 * (sin(co.y * 330 + 1.5 * sin(co.x * 200)) > 0.5)))
    out = [g]
    tree = BVHTree.FromPolygons([v.co.copy() for v in g.data.vertices], [list(p.vertices) for p in g.data.polygons])
    for i in range(4):  # the holes in the lace, in a flower on the back of the hand
        for k in range((1, 6, 9, 5)[i]):
            a = k / (1, 6, 9, 5)[i] * TAU + i * 0.3
            x, y = (cos(a) * 0.0095 * i, -0.062 + sin(a) * 0.0100 * i) if i < 3 else (lerp(-0.024, 0.024, k / 4), -0.012)
            hit, normal, _, _ = tree.ray_cast(Vector((x, y, 0.1)), Vector((0, 0, -1)))
            if hit:
                m = Matrix.Translation(hit + normal * 0.0007) @ normal.to_track_quat('Z', 'Y').to_matrix().to_4x4()
                out += move([spun('eyelet', CLOTH, [(0.0027, 0), (0, 0.0002)], 5, lambda i, a, p: srgb('#4a3830'))], m)
    # a frill round the wrist
    rows = [[(cos(a) * r_, y, sin(a) * r_) for a in (k / 26 * TAU for k in range(26)) for r_ in (q * (1 + e * (-1) ** round(a / TAU * 26)),)] for q, y, e in ((0.0245, 0.000, 0), (0.034, 0.010, 0.08), (0.044, 0.016, 0.13))]
    out.append(sheet('frill', CLOTH, rows, lambda i, j, p: mix(ivory, shade_, 0.55 * (i == 1 and j % 2 == 0) + 0.10), lambda p: Vector((p.x, -0.1, p.z)), wrap=True, thick=0.0025))
    return out


def leather_glove(s):
    tan, dark_ = srgb('#a5642f'), srgb('#4c2810')
    g = glove(s, SATIN, 0.0430, 0.0136, 0.106, 540, wrist=0.031)
    paint(g, lambda co, n: mix(tan, dark_, 0.18 + 0.9 * noise.fractal(co * 18, 1, 2, 3) + 0.35 * bell(co.y + 0.104, 0.006)))
    out = [g]
    rows = [[(cos(a) * r_, y, sin(a) * r_) for a in (k / 14 * TAU for k in range(14))] for r_, y in ((0.034, -0.012), (0.038, 0.010), (0.046, 0.045))]
    out.append(sheet('gauntlet', SATIN, rows, lambda i, j, p: mix(tan, dark_, 0.3 + 0.35 * (i == 2)), lambda p: Vector((p.x, 0, p.z)), wrap=True, thick=0.005))
    out.append(dye(place(torus('strap', SATIN, 0.0365, 0.0052, sides=14, tube_sides=4), (0, 0.000, 0), (90, 0, 0)), dark_))
    out.append(dye(box('buckle', SATIN, (0.020, 0.015, 0.005), (0.004, 0.000, 0.0405)), GOLD))
    for x in (-0.019, 0.0, 0.019):
        out.append(dye(tube('dart', SATIN, [(x * 0.8, -0.034, 0.0262), (x, -0.062, 0.0262), (x * 1.1, -0.090, 0.0215)], 0.0021, 3), srgb('#e0b070')))
    return out


def mitten(s):
    wool_, pale = srgb('#c2453a'), srgb('#f2e4c6')
    t = -s
    parts = [tube('wrist', CLOTH, [(0, 0.055, 0), (0, 0, 0)], 0.030, 10), ball('palm', CLOTH, (0, -0.066, 0), (0.0530, 0.062, 0.0320), 3), ball('tips', CLOTH, (0, -0.118, -0.006), (0.0500, 0.056, 0.0300), 3),
             tube('thumb', CLOTH, curve([(0.026 * t, -0.028, 0), (0.062 * t, -0.054, -0.004), (0.074 * t, -0.090, -0.008)], 3), lambda q: 0.0205 * math.sqrt(max(0.08, 1 - max(0, (q - 0.72) / 0.29) ** 2)), 9)]
    g = fuse(parts, 'mitten', 0.0066, 3, 460)

    paint(g, lambda co, n: tuple(x * (0.80 + 0.32 * noise.noise(co * 70) + 0.12 * (sin(co.y * 520) > 0)) for x in wool_))
    out = [g]
    rows = [[(cos(a) * r_ * k, y, sin(a) * r_ * k) for a in (j / 20 * TAU for j in range(20)) for k in (1 + 0.035 * (-1) ** round(a / TAU * 20),)] for r_, y in ((0.034, -0.016), (0.0405, -0.004), (0.0405, 0.024), (0.036, 0.040))]
    out.append(sheet('cuff', CLOTH, rows, lambda i, j, p: dim(pale, 0.72 if j % 2 else 0.95), lambda p: Vector((p.x, 0, p.z)), wrap=True))
    tree = BVHTree.FromPolygons([v.co.copy() for v in g.data.vertices], [list(p.vertices) for p in g.data.polygons])
    for k in range(6):  # a knitted star near the tip
        a = k / 6 * TAU
        for q in (0.0, 0.008, 0.016):
            x, y = cos(a) * q, -0.120 + sin(a) * q
            hit, normal, _, _ = tree.ray_cast(Vector((x, y, 0.1)), Vector((0, 0, -1)))
            if hit and (q or k == 0):
                out += move([spun('stitch', CLOTH, [(0.0038, 0.0004), (0, 0.0010)], 4, lambda i, a, p: pale)], Matrix.Translation(hit + normal * 0.0006) @ normal.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return out


def cotton_glove(s):
    white_, shade_ = srgb('#f7f3ea'), srgb('#b3aba0')
    g = glove(s, CLOTH, 0.0420, 0.0133, 0.102, 540, wrist=0.029)
    paint(g, lambda co, n: mix(white_, shade_, 0.10 + 0.7 * noise.fractal(co * 18, 1, 2, 2)))
    out = [g]
    for x in (-0.018, 0.0, 0.018):
        out.append(dye(tube('dart', CLOTH, [(x * 0.8, -0.034, 0.0258), (x, -0.062, 0.0258), (x * 1.1, -0.090, 0.0212)], 0.0024, 3), srgb('#6f665c')))
    rows = [[(cos(a) * r_, y, sin(a) * r_) for a in (k / 14 * TAU for k in range(14))] for r_, y in ((0.0335, -0.010), (0.0375, 0.000), (0.0375, 0.012), (0.034, 0.022))]
    out.append(sheet('roll', CLOTH, rows, lambda i, j, p: white_, lambda p: Vector((p.x, 0, p.z)), wrap=True))
    out.append(dye(ball('button', CLOTH, (0, 0.006, 0.0385), (0.0065, 0.0065, 0.004), 1), srgb('#c9b48c')))
    return out


def cuff(at, way, r, long, cloth, trim=None, sides=12):
    """The end of a sleeve, open towards the hand."""
    side = way.orthogonal().normalized()
    up = way.cross(side)
    rows = [[at + way * d + (side * cos(a) + up * sin(a)) * r * k for a in (j / sides * TAU for j in range(sides))] for d, k in ((-0.030, 0.90), (0, 1.0), (long, 1.04))]
    return sheet('cuff', CLOTH, rows, lambda i, j, p: mix(cloth(p), trim, 0.6 * (i == 2)) if trim else cloth(p), lambda p: (p - at) - way * (p - at).dot(way), wrap=True, thick=0.0050, back=lambda i, j, p: DARK)


arms = {}
GLOVES = {1: lace_glove, 2: leather_glove, 3: mitten, 4: cotton_glove}
SHADOW = {1: GREY2, 2: GREY2, 3: PLUM2, 4: MUSTARD2}
SLEEVE = {1: (grey, 0.078, 0.060, (plum, mustard)), 2: (grey, 0.078, 0.060, (moss, plum)), 3: (plum, 0.066, 0.053, (mustard,)), 4: (mustard, 0.066, 0.053, (moss,))}
for i, (s, S, l1, l2, W, way, palm, pole) in ARM.items():
    S, W = Vector(S), Vector(W)
    E = bend(S, W, l1, l2, pole)
    LIMB[i] = S, E, W, Matrix.Translation(W) @ hand_frame(way, palm).to_4x4()
    cloth, r1, r2, inner = SLEEVE[i]
    u, d = (E - S).normalized(), (W - E).normalized()

    def fold(t, a, n, knee):
        """Sleeves crease across, most of all at the elbow, and hang in long folds elsewhere."""
        near_ = bell(t - knee, 0.20)
        return (0.35 + 0.9 * near_) * cos(math.pi * t * n + 1.3 * sin(a + i)) + 0.55 * (1 - near_) * sin(3 * a + 5 * t + i)

    def sleeve(path, rows_, knee, caps):
        n = len(path) - 1

        def tone(t, a, p):
            w = fold(t, a, n, knee)
            return mix(cloth(p), dim(SHADOW[i], 0.55), clamp(-0.45 * w)) if w < 0 else mix(cloth(p), CREAM, 0.07 * w)
        return limb('sleeve', CLOTH, path, lambda t, a: table(rows_, t)[0] * (1 + 0.060 * fold(t, a, n, knee) * (0.03 < t < 0.97)), tone, 12, ref=(0, 1, 0), caps=caps)
    path = [S - u * 0.035] + [S + u * l1 * k / 9 for k in range(10)] + [E + u * 0.026, E + u * 0.044]
    upper = [sleeve(path, [(0, r1 * 0.55), (0.10, r1 * 0.98), (0.3, r1 * 1.0), (0.72, r2 * 0.98), (0.86, r2 * 1.02), (0.93, r2 * 0.88), (1, r2 * 0.40)], 0.84, (True, True))]
    path = [E - d * 0.044, E - d * 0.026] + [E + d * (l2 - 0.055) * k / 9 for k in range(10)]
    fore = [sleeve(path, [(0, r2 * 0.40), (0.08, r2 * 0.88), (0.17, r2 * 1.03), (0.45, r2 * 0.94), (0.8, r2 * 0.84), (1, r2 * 0.92)], 0.16, (True, False))]
    if i == 4:  # an elbow that has been patched with leather
        out_ = (E - (S + W) / 2).normalized()
        dome = spun('patch', CLOTH, [(0.050, -0.030), (0.045, -0.012), (0.030, 0.003), (0, 0.009)], 10, lambda i, a, p: mix(BROWN, BROWN2, 0.75 * (i == 0) + 0.2 * (int(a / TAU * 10) % 2)))
        dome.data.transform(Matrix.Translation(E + out_ * r2 * 0.98) @ out_.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        fore.append(dome)
    end = E + d * (l2 - 0.055)
    fore.append(cuff(end - d * 0.030, d, r2 * 1.04, 0.026, cloth, dim(GREY2, 0.8) if i < 3 else CREAM))
    for k, c in enumerate(inner):
        fore.append(cuff(end - d * 0.002, d, r2 * (0.86 - 0.12 * k), 0.012 + 0.012 * k, c, None, 10))
    if i in (1, 2):  # buttons at the cuff, two on one, one on the other
        side = d.cross(Vector((0, 0, 1))).normalized() * s
        for k in range(3 - i):
            fore.append(dye(ball('button', CLOTH, end - d * (0.022 + 0.024 * k) + side * r2 * 1.06, 0.0085, 1), GOLD if i == 1 else srgb('#3f6b8f')))
    hand = move(GLOVES[i](s), LIMB[i][3])
    if i == 3:  # the string that keeps a child's mittens together goes up his sleeve
        fore.append(limb('string', CLOTH, even([W + Vector((-0.036, 0.020, 0.010)), W + Vector((-0.052, 0.060, -0.010)), end + Vector((-0.040, 0.0, -0.010))], 6), lambda t, a: 0.0028, lambda t, a, p: RED, 4))
    arms[i] = upper, fore, hand
    if i > 2:  # the slit in the overcoat where a lower arm comes out
        way_ = Vector((s, 0.0, -0.05)).normalized()
        o = torus('slit', CLOTH, 0.074, 0.013, sides=13, tube_sides=4)
        o.data.transform(Matrix.Translation(S + Vector((0.020 * s, 0, -0.004))) @ way_.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1.0, 1.15, 1, 1)))
        body.append(paint(o, lambda co, n: mix(grey(co), GREY2, 0.4)))

# ---------------------------------------------------------------- light and shadow, then the nodes
groups = {'body': body + metal, 'collar': collar, 'tails': tails, 'legs': legs, 'head': head, 'lamps': lights, 'watch': watch, **{f'hat_{i}': h for i, h in hats.items()}}
near = body + metal + collar + head + tails + legs + [o for h in hats.values() for o in h]
bake_ao(near, rays=18, reach=0.20, floor=0.30, power=1.05)
bake_ao(watch, rays=12, reach=0.05, floor=0.5)
for i, parts in arms.items():
    bake_ao([o for p in parts for o in p], rays=14, reach=0.10, floor=0.35, power=1.0)
paint(void, lambda co, n: 1.0)
print('TRIANGLES', {k: count(v) for k, v in groups.items()}, {f'arm{i}': [count(p) for p in parts] for i, parts in arms.items()})

HIPS = Vector((0, 0.055, 0.820))
node('legs', (0, 0, 0), legs)
node('body', HIPS, body + metal)
node('tails', (0, 0.055, 0.870), tails, 'body')
node('watch', WATCH, watch, 'body')
node('collar', NECK, collar, 'body')
node('head', HEAD, head, 'body')
node('lamps', (LENS[-1] + LENS[1]) / 2, lights, 'head')
for i in range(1, 8):
    node(f'hat_{i}', TOWER[i].translation, hats[i], f'hat_{i - 1}' if i > 1 else 'head')
for i in ARM:
    S, E, W, _ = LIMB[i]
    node(f'arm{i}', S, arms[i][0], 'body')
    node(f'arm{i}_forearm', E, arms[i][1], f'arm{i}')
    node(f'arm{i}_hand', W, arms[i][2], f'arm{i}_forearm')


# ================================================================ movement
"""
Every picture is worked out from plain settings: how the body and head lean, and where each hand is, which way its
fingers point and its palm looks. Hands on the counter stay on the counter whatever the rest of him does. Hats, watch and
coat tails are small weights on springs: they follow by themselves, one after the other.
"""
REST = {'body.l': (0, 0, 0), 'body.r': (0, 0, 0), 'head.l': (0, 0, 0), 'head.r': (0, 0, 0), 'collar.l': (0, 0, 0), 'collar.r': (0, 0, 0), 'collar.s': (1, 1, 1), 'lamps.s': (1, 1, 1), 'tails.r': (0, 0, 0), 'watch.r': (0, 0, 0),
        'lift': (0,), 'cap.at': (0.40, -0.30, 2.30), 'cap.r': (0, 0, 0), 'grip': (0,)}
for i in range(1, 8):
    REST.update({f'hat_{i}.l': (0, 0, 0), f'hat_{i}.r': (0, 0, 0)})
for i, (s, S, l1, l2, W, way, palm, pole) in ARM.items():
    # `body` and `head`: how much the hand is carried along by them, instead of staying where it is in the room
    REST.update({f'a{i}.at': W, f'a{i}.way': tuple(Vector(way).normalized()), f'a{i}.palm': tuple(Vector(palm).normalized()), f'a{i}.pole': tuple(Vector(pole).normalized()), f'a{i}.sh': (0, 0, 0), f'a{i}.body': (0,), f'a{i}.head': (0,)})
REST['a1.head'], REST['a4.body'] = (1,), (1,)
# the hand under the brim of the top hat, seen from the hat
GRIP_WAY, GRIP_PALM = Vector((-1, -0.25, 0.30)), Vector((0.25, 0, 1))
GRIP = Matrix.Translation(TOWER[7].to_3x3() @ Vector((0.112, -0.030, 0.0)) - GRIP_WAY.normalized() * 0.130 - GRIP_PALM.normalized() * 0.022) @ hand_frame(GRIP_WAY, GRIP_PALM).to_4x4()
missed = {}


class Angles:
    """Keeps angles running on from picture to picture, so nothing flips."""

    def __init__(self):
        self.before = {}

    def __call__(self, name, matrix):
        angles = matrix.to_euler('XYZ', self.before[name]) if name in self.before else matrix.to_euler('XYZ')
        self.before[name] = angles
        return tuple(math.degrees(x) for x in angles)


def axes(along, normal):
    x = along.normalized()
    z = (normal - x * normal.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def blend(a, b, t):
    """Between two placings."""
    if t <= 0:
        return a
    if t >= 1:
        return b
    return Matrix.Translation(a.translation.lerp(b.translation, t)) @ a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix().to_4x4()


def solve(v, angles):
    pose, world = {}, {None: Matrix.Identity(4)}

    def put(name, l=(0, 0, 0), r=(0, 0, 0), s=None):
        at, up = HINGE[name]
        base = HINGE[up][0] if up else Vector()
        world[name] = world[up] @ Matrix.Translation(at - base + Vector(l)) @ turned(r).to_4x4()
        pose[name] = {'l': tuple(l), 'r': tuple(r), **({'s': tuple(s)} if s else {})}
    put('body', v['body.l'], v['body.r'])
    put('tails', r=v['tails.r'])
    put('watch', r=v['watch.r'])
    put('collar', v['collar.l'], v['collar.r'], v['collar.s'])
    put('head', v['head.l'], v['head.r'])
    put('lamps', s=v['lamps.s'])
    for i in range(1, 8):
        put(f'hat_{i}', v[f'hat_{i}.l'], v[f'hat_{i}.r'])
    lift = clamp(v['lift'][0])
    if lift > 0:
        free = Matrix.Translation(v['cap.at']) @ turned(v['cap.r']).to_4x4()
        now = blend(world['hat_7'], free, lift)
        world['hat_7'] = now
        local = world['hat_6'].inverted() @ now
        pose['hat_7'] = {'l': tuple(local.translation - (HINGE['hat_7'][0] - HINGE['hat_6'][0])), 'r': angles('hat_7', local.to_3x3())}
    carried = {k: world[k] @ Matrix.Translation(-HINGE[k][0]) for k in ('body', 'head')}
    for i, (s, _, l1, l2, *_) in ARM.items():
        S, E, W, H = LIMB[i]
        want = Matrix.Translation(v[f'a{i}.at']) @ hand_frame(v[f'a{i}.way'], v[f'a{i}.palm']).to_4x4()
        for k in ('body', 'head'):
            want = blend(want, carried[k] @ want, clamp(v[f'a{i}.{k}'][0]))
        if i == 2:
            want = blend(want, world['hat_7'] @ GRIP, clamp(v['grip'][0]))
        shoulder = world['body'] @ (S - HINGE['body'][0] + Vector(v[f'a{i}.sh']))
        way = want.translation - shoulder
        if way.length > (l1 + l2) * 0.999:
            missed[i] = max(missed.get(i, 0), way.length - (l1 + l2) * 0.999)
        d = clamp(way.length, 0.05, (l1 + l2) * 0.999)
        way.normalize()
        pole = Vector(v[f'a{i}.pole'])
        pole = (pole - way * pole.dot(way)).normalized()
        k = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
        bone1 = way * l1 * k + pole * l1 * math.sqrt(1 - k * k)
        bone2 = way * d - bone1
        normal, rest = bone1.cross(bone2), (E - S).cross(W - E)
        r1, r2 = axes(bone1, normal) @ axes(E - S, rest).transposed(), axes(bone2, normal) @ axes(W - E, rest).transposed()
        pose[f'arm{i}'] = {'l': v[f'a{i}.sh'], 'r': angles(f'arm{i}', world['body'].to_3x3().transposed() @ r1)}
        pose[f'arm{i}_forearm'] = {'r': angles(f'arm{i}_forearm', r1.transposed() @ r2)}
        pose[f'arm{i}_hand'] = {'r': angles(f'arm{i}_hand', r2.transposed() @ want.to_3x3() @ H.to_3x3().transposed())}
    return pose


def between(keys):
    """Smooth settings between key pictures [(seconds, settings)], without overshooting them. What a key does not name is as in IDLE."""
    keys = [(t, {**IDLE, **spec}) for t, spec in keys]
    times = [t for t, _ in keys]
    lines = {}
    for k in IDLE:
        rows = [spec[k] for _, spec in keys]
        slopes = []
        for i in range(len(rows)):
            if i in (0, len(rows) - 1):
                slopes.append((0,) * len(rows[0]))
                continue
            left = [(b - a) / (times[i] - times[i - 1]) for a, b in zip(rows[i - 1], rows[i])]
            right = [(b - a) / (times[i + 1] - times[i]) for a, b in zip(rows[i], rows[i + 1])]
            slopes.append(tuple(2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(left, right)))
        lines[k] = rows, slopes

    def at(t):
        i = max(0, min(len(times) - 2, sum(1 for x in times if x <= t + 1e-9) - 1))
        h = times[i + 1] - times[i]
        x = clamp((t - times[i]) / h)
        a, b, c, d = 2 * x ** 3 - 3 * x * x + 1, x ** 3 - 2 * x * x + x, -2 * x ** 3 + 3 * x * x, x ** 3 - x * x
        return {k: tuple(a * p + b * h * m + c * q + d * h * n for p, m, q, n in zip(rows[i], slopes[i], rows[i + 1], slopes[i + 1])) for k, (rows, slopes) in lines.items()}
    return at


def plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def follow(specs):
    """Hats, watch and tails, moved by what the rest does. Returns the specs with them added; everything is at rest again at the end."""
    dt, sub = 1 / moves.FPS, 8
    n = len(specs)
    total = (n - 1) * dt
    lean = [[s['body.r'][k] + s['head.r'][k] for s in specs] for k in (0, 1)]
    high = [s['body.l'][2] + s['head.l'][2] for s in specs]
    belly = [[s['body.l'][0] + math.radians(s['body.r'][1]) * 0.40 for s in specs], [s['body.l'][1] - math.radians(s['body.r'][0]) * 0.40 for s in specs]]

    def pull(line):
        q = [line[0]] * 2 + list(line) + [line[-1]] * 2
        raw = [(q[i + 1] - 2 * q[i] + q[i - 1]) / dt ** 2 for i in range(1, len(q) - 1)]
        return [(raw[i] + 2 * raw[i + 1] + raw[i + 2]) / 4 for i in range(n)]
    ax, ay, az, bx, by = pull(lean[0]), pull(lean[1]), pull(high), pull(belly[0]), pull(belly[1])
    hat = {i: [[0.0, 0.0], [0.0, 0.0]] for i in range(1, 8)}
    hop, hop_speed, hops = 0.0, 0.0, []
    swing = [[0.0, 0.0], [0.0, 0.0]]
    tail = [[0.0, 0.0], [0.0, 0.0]]
    out = []
    for f, spec in enumerate(specs):
        t = f * dt
        if f:
            for _ in range(sub):
                h = dt / sub
                for i, axis in hat.items():
                    w = TAU * (4.4 - 0.28 * i)
                    for k, a in enumerate((ax[f], ay[f])):
                        acc = -w * w * axis[k][0] - 2 * 0.20 * w * axis[k][1] - (0.10 + 0.022 * i) * a
                        axis[k][1] += acc * h
                        axis[k][0] = clamp(axis[k][0] + axis[k][1] * h, -7, 7)
                hop_speed += (-26 - az[f]) * h
                hop += hop_speed * h
                if hop < 0:
                    hop, hop_speed = 0.0, max(0.0, -hop_speed * 0.28)
                if hop > 0.10:
                    hop, hop_speed = 0.10, min(hop_speed, 0.0)
                w = 8.8
                for k, a in enumerate((-by[f] / 0.13, bx[f] / 0.13)):
                    swing[k][1] += (-w * w * swing[k][0] - 2 * 0.10 * w * swing[k][1] + a) * h
                    swing[k][0] = clamp(swing[k][0] + swing[k][1] * h, -0.6, 0.6)
                w = 9.0
                for k, a in enumerate((-by[f] / 0.5, bx[f] / 0.5)):
                    tail[k][1] += (-w * w * tail[k][0] - 2 * 0.30 * w * tail[k][1] + a) * h
                    tail[k][0] += tail[k][1] * h
        hops.append(hop)
        k = ease(t, 0, 0.06) * (1 - ease(t, total - 0.24, total))
        spec = dict(spec)
        for i, axis in hat.items():
            up = hops[f] if i == 1 else 0.6 * hops[max(0, f - 3)] if i == 7 else 0.0
            spec[f'hat_{i}.r'] = plus(spec[f'hat_{i}.r'], (axis[0][0] * k, axis[1][0] * k, 0))
            spec[f'hat_{i}.l'] = plus(spec[f'hat_{i}.l'], (0, 0, up * k))
        x, y, _ = spec['body.r']
        rest = IDLE['body.r']
        spec['watch.r'] = plus(spec['watch.r'], (min(1.5, math.degrees(swing[0][0]) * k - (x - rest[0])), math.degrees(swing[1][0]) * k - (y - rest[1]), 0))
        spec['tails.r'] = plus(spec['tails.r'], (math.degrees(tail[0][0]) * k - 0.85 * (x - rest[0]), math.degrees(tail[1][0]) * k - 0.85 * (y - rest[1]), 0))
        out.append(spec)
    return out


def ring_out(t, at, fast=2.6, fade=0.24):
    """A knock at time `at` that dies away."""
    q = t - at
    return sin(TAU * fast * q) * math.exp(-q / fade) if q > 0 else 0.0


def idle(u):
    """Four seconds of polishing the counter. Half-way he looks up at you, and the hats settle again one after the other."""
    a, t = u * TAU, u * 4.0
    v = dict(REST)
    breath = sin(2 * a)
    up = ease(t, 1.55, 1.95) * (1 - ease(t, 3.15, 3.75))   # looking at you; the rest of the time he looks at his work
    v['body.l'] = (0.010 * sin(a), 0, 0.005 * breath)
    v['body.r'] = (4.0 + 0.9 * sin(2 * a - 0.5) + 1.2 * (up - 0), -1.2 + 1.5 * sin(a), -2.0 * sin(a))
    v['collar.l'] = (0, 0, 0.004 * sin(2 * a - 0.6))
    v['head.l'] = (0, 0, 0.004 * sin(2 * a - 0.9))
    v['head.r'] = (5.5 - 4.0 * up + 0.8 * sin(2 * a - 1.0) - 1.0 * ring_out(t, 1.85, 1.7, 0.35), -6.0 - 3.0 * up + 1.0 * sin(a), -8.0 + 9.0 * up)
    for i in range(1, 8):
        late = 1.80 + 0.085 * i
        k = 1 - ease(t, 3.5, 3.95)
        v[f'hat_{i}.r'] = ((1.5 + 0.12 * i) * ring_out(t, late) * k + 0.5 * sin(2 * a - 0.3 * i) - 0.5 * sin(-0.3 * i), (1.1 + 0.25 * i) * (-1) ** i * ring_out(t, late + 0.03, 2.3, 0.28) * k + 0.45 * (sin(a - 0.35 * i) - sin(-0.35 * i)), 0)
        if i in (1, 7):
            v[f'hat_{i}.l'] = (0, 0, 0.010 * abs(ring_out(t, late - 0.02, 2.4, 0.10)) * k)
    # the mitten goes round and round on the wood, slower and wider, then a last little rub
    turn = a * 3
    wide = 1 - 0.35 * up
    v['a3.at'] = plus(REST['a3.at'], (0.055 * wide * (cos(turn) - 1), 0.045 * wide * sin(turn) - 0.012, 0))
    v['a3.way'] = (0.10 + 0.12 * sin(turn), -1, -0.04)
    v['a2.at'] = plus(REST['a2.at'], (0, 0, 0.012 * bell(t - 2.45, 0.07) + 0.010 * bell(t - 2.68, 0.07)))
    v['a2.way'] = (-0.22, -1, -0.10 + 0.14 * bell(t - 2.45, 0.09) + 0.12 * bell(t - 2.68, 0.09))  # he pats the counter: come in, come in
    v['a1.at'] = plus(REST['a1.at'], (0.004 * sin(a), 0, 0.004 * sin(2 * a)))
    v['a4.at'] = plus(REST['a4.at'], (0, -0.004 * breath, 0.003 * breath))
    blink = max(bell(t - 1.62, 0.055), bell(t - 3.02, 0.05), bell(t - 3.22, 0.05))
    v['lamps.s'] = (1, 1, 1 - 0.93 * blink)
    v['watch.r'] = (-4.0 - v['body.r'][0] + 4.0 + 1.2 * sin(5 * a) * 0, 7.5 * sin(5 * a) - v['body.r'][1] - 1.2, 0)
    v['watch.r'] = (min(0.0, -v['body.r'][0] + 1.0), v['watch.r'][1], 3 * sin(5 * a - 0.6) - 3 * sin(-0.6))
    v['tails.r'] = (-3.4 - 0.8 * sin(2 * a - 0.8), 1.0 - 1.4 * sin(a - 0.4), 0)
    return v


IDLE = idle(0.0)


def play(stage, name, seconds, spec_at, loose=True):
    n = round(seconds * moves.FPS)
    missed.clear()
    specs = [spec_at(i / n) for i in range(n + 1)]
    if loose:
        specs = follow(specs)
    angles = Angles()
    poses = [(i / moves.FPS, solve(s, angles)) for i, s in enumerate(specs)]
    stage.clip(name, poses)
    print('CLIP', name, n, 'frames;', 'out of reach: ' + ', '.join(f'arm{i} {d * 100:.1f} cm' for i, d in missed.items()) if missed else 'all in reach')


def hand(i, at=None, way=None, palm=None, pole=None, body_=None, head_=None, sh=None):
    out = {}
    for k, x in (('at', at), ('way', way), ('palm', palm), ('pole', pole), ('sh', sh)):
        if x is not None:
            out[f'a{i}.{k}'] = tuple(Vector(x).normalized()) if k in ('way', 'palm', 'pole') else tuple(x)
    if body_ is not None:
        out[f'a{i}.body'] = (body_,)
    if head_ is not None:
        out[f'a{i}.head'] = (head_,)
    return out


def both(i, j, at, way=None, palm=None, pole=None, **more):
    """The same for a left hand i and, mirrored, a right hand j; `at` is given for the right one."""
    def flip(x):
        return None if x is None else (-x[0], *x[1:])
    if 'sh' in more:
        sh = more.pop('sh')
        return {**hand(i, flip(at), flip(way), flip(palm), flip(pole), sh=flip(sh), **more), **hand(j, at, way, palm, pole, sh=sh, **more)}
    return {**hand(i, flip(at), flip(way), flip(palm), flip(pole), **more), **hand(j, at, way, palm, pole, **more)}


def keeper(stage):
    play(stage, 'idle', 4.0, idle, loose=False)

    # ---- greet: he sees you, up go the lamps; off comes the hat, and the lace glove waves
    wave = dict(at=(-0.56, -0.26, 1.80), way=(-0.18, -0.10, 1), palm=(0.1, -1, 0.05), pole=(-0.9, 0.2, -0.9), head_=0, body_=0.3)
    reach_ = {'body.r': (1, 5, 3), 'head.r': (2, 15, 6), 'a2.sh': (0.0, -0.01, 0.045)}
    bow_ = {'body.r': (17, 1, 0), 'body.l': (0, 0.03, -0.015), 'head.r': (15, -7, 2), 'lift': (1,), 'grip': (1,), 'cap.at': (0.50, -0.46, 1.86), 'cap.r': (26, 24, 0), 'a2.sh': (0, 0, 0.01), 'a2.pole': (0.9, 0.3, -0.6), **hand(1, **wave), **hand(4, (0.245, -0.440, 1.215), pole=(0.8, 0.8, 0.45), body_=0)}
    greet = between([
        (0.00, {}),
        (0.13, {'body.r': (0, -2, 0), 'body.l': (0, 0.01, 0.018), 'head.r': (-5, -9, 4), 'head.l': (0, 0, 0.012), 'lamps.s': (1.10, 1, 1.16), **hand(1, (-0.40, -0.36, 1.50), (-0.05, -0.2, 1), (0.6, -0.6, 0), head_=0), **hand(2, (0.46, -0.44, 1.30), (0, -0.5, 1), (-1, 0, 0), (0.9, 0.2, -0.5))}),
        (0.33, {**reach_, 'lamps.s': (1.06, 1, 1.08), **hand(1, **wave), 'grip': (0.90,), 'a2.pole': (1, -0.1, -0.35)}),
        (0.40, {**reach_, 'head.r': (2, 15, 6), **hand(1, **wave), 'grip': (1,), 'a2.pole': (1, -0.1, -0.35)}),
        (0.60, {'body.r': (0, 2, 2), 'head.r': (0, 3, 4), 'lift': (1,), 'grip': (1,), 'cap.at': (0.44, -0.30, 2.22), 'cap.r': (6, 16, 0), 'a2.sh': (0, -0.01, 0.045), 'a2.pole': (1, -0.1, -0.4), **hand(1, **wave)}),
        (0.86, bow_),
        (1.04, {**bow_, 'body.r': (18, 1, 0), 'head.r': (17, -9, 2), 'cap.at': (0.505, -0.47, 1.85)}),
        (1.24, {'body.r': (2, 3, 3), 'head.r': (2, 9, 5), 'lift': (1,), 'grip': (1,), 'cap.at': (0.40, -0.28, 2.24), 'cap.r': (4, 16, 0), 'a2.sh': (0, -0.01, 0.045), 'a2.pole': (1, -0.1, -0.4), **hand(1, (-0.50, -0.34, 1.66), (-0.08, -0.1, 1), (0.3, -1, 0), (-0.9, 0.2, -0.9), head_=0, body_=0.3)}),
        (1.40, {**reach_, 'lift': (0,), 'grip': (1,), 'cap.at': (0.25, -0.26, 2.32), 'a2.pole': (1, -0.1, -0.35), **hand(1, (-0.34, -0.38, 1.55), (0.1, -0.1, 1), (0.6, -0.4, 0), head_=0.5)}),
        (1.50, {'body.r': (3, 2, 1), 'head.r': (4, 4, -1), 'grip': (0.25,), 'a2.sh': (0, 0, 0.02), 'cap.at': (0.25, -0.26, 2.32), **hand(2, (0.50, -0.42, 1.42), (0, -0.6, 0.8), (-0.6, 0, -0.6), (1, 0.1, -0.3))}),
        (1.66, {'body.r': (4.6, -1.5, 0), 'head.r': (10, -7, -8), 'cap.at': (0.25, -0.26, 2.32), **hand(2, (0.472, -0.495, 1.135), (-0.20, -1, 0.05))}),
        (1.80, {})])

    def greeting(u):
        t = u * 1.8
        v = greet(t)
        k = ease(t, 0.26, 0.42) * (1 - ease(t, 1.12, 1.30))
        q = sin(TAU * 2.9 * (t - 0.30)) * k
        v['a1.way'] = plus(v['a1.way'], (0.46 * q, 0, 0))
        v['a1.at'] = plus(v['a1.at'], (0.050 * q, 0, -0.012 * q * q))
        return v
    play(stage, 'greet', 1.8, greeting)

    # ---- offer: two hands meet over the counter and open like a curtain
    near_ = both(1, 2, (0.085, -0.455, 1.235), (-0.35, -1, -0.05), (-0.35, 0.1, -1), (1, 0.3, 0.25), head_=0)
    open_ = both(1, 2, (0.520, -0.560, 1.225), (0.62, -1, 0.12), (-0.25, -0.18, 1), (0.9, 0.5, 0.0), head_=0)
    aside = {**hand(3, (-0.215, -0.360, 1.165), (0.95, -0.15, 0.10), (0, 1, 0.1), (-1, 0.5, 0.35), body_=1)}
    offer = between([
        (0.00, {}),
        (0.20, {'body.r': (6, 0, 0), 'head.r': (7, -3, 0), **near_, **aside}),
        (0.28, {'body.r': (6.5, 0, 0), 'head.r': (7, -1, 0), **near_, **aside}),
        (0.56, {'body.r': (8, 1, 0), 'head.r': (0, 14, 5), **open_, **aside, 'a1.sh': (0, 0, 0.012), 'a2.sh': (0, 0, 0.012), 'lamps.s': (1.05, 1, 1.08)}),
        (0.70, {'body.r': (7, 1, 0), 'head.r': (-2, 17, 6), **open_, **aside, **both(1, 2, (0.535, -0.570, 1.215), (0.66, -1, 0.05), head_=0)}),
        (1.02, {'body.r': (7, 0.5, 0), 'head.r': (0, 16, 4), **open_, **aside}),
        (1.24, {'body.r': (5, -1, 0), 'head.r': (8, 0, -5), **hand(1, (-0.31, -0.42, 1.40), (0.1, -0.35, 1), (0.8, 0.2, 0.3), head_=0.6), **hand(2, (0.485, -0.515, 1.150), (-0.05, -1, 0.02), (-0.2, 0, -1)), **hand(3, (-0.235, -0.440, 1.125), (0.35, -1, 0.02), (0, 0.2, -1))}),
        (1.40, {})])
    play(stage, 'offer', 1.4, lambda u: offer(u * 1.4))

    # ---- sell: the leather glove fetches it, the two lower ones carry it across as if it might break
    cup = both(3, 4, (0.082, -0.415, 1.165), (-0.12, -1, 0.10), (-0.40, 0, 1), (1, 0.4, -0.1), head_=0, body_=0)
    give = both(3, 4, (0.074, -0.735, 1.205), (-0.10, -1, 0.10), (-0.38, 0, 1), (1, 0.3, 0.30), head_=0, body_=0)
    sell = between([
        (0.00, {}),
        (0.20, {'body.r': (6, 3, 9), 'head.r': (9, 3, 16), **hand(2, (0.520, -0.520, 1.150), (0.05, -1, -0.30), (-0.2, 0, -1)), **hand(1, (-0.30, -0.36, 1.46), (0.10, -0.1, 1), head_=0.4), **both(3, 4, (0.13, -0.385, 1.165), (-0.25, -1, 0.1), (-0.5, 0, 1), (1, 0.4, 0), head_=0, body_=0)}),
        (0.28, {'body.r': (6.5, 3.5, 10), 'head.r': (10, 3, 17), **hand(2, (0.515, -0.525, 1.118), (0.02, -1, -0.12), (-0.2, 0, -1)), **hand(1, (-0.30, -0.36, 1.46), (0.10, -0.1, 1), head_=0.4), **cup}),
        (0.52, {'body.r': (6, 0, 1), 'head.r': (9, -2, 0), **hand(2, (0.150, -0.430, 1.310), (-0.70, -0.75, -0.35), (-0.1, 0.1, -1), (1, 0.1, 0.35)), **hand(1, (-0.31, -0.36, 1.45), (0.10, -0.1, 1), head_=0.4), **cup}),
        (0.60, {'body.r': (6, 0, 0), 'head.r': (8, -2, 0), **hand(2, (0.230, -0.420, 1.330), (-0.55, -0.85, 0.10), (-0.2, 0, -1), (1, 0.1, 0.3)), **hand(1, (-0.31, -0.36, 1.45), (0.10, -0.1, 1), head_=0.4), **cup}),
        (0.80, {'body.l': (0, 0.045, 0), 'body.r': (16, 0, 0), 'head.r': (-3, 6, 0), 'lamps.s': (1.05, 1, 1.08), **hand(2, (0.44, -0.475, 1.16), (-0.15, -1, 0.05)), **hand(1, (-0.33, -0.44, 1.38), (0.12, -0.2, 1), head_=0.2), **give}),
        (0.92, {'body.l': (0, 0.050, 0), 'body.r': (17, 0, 0), 'head.r': (17, 7, 0), **hand(1, (-0.33, -0.44, 1.37), (0.12, -0.2, 1), head_=0.2), **give}),
        (1.02, {'body.l': (0, 0.045, 0), 'body.r': (15, 0, 0), 'head.r': (0, 5, 0), **hand(1, (-0.32, -0.43, 1.39), (0.12, -0.2, 1), head_=0.3), **give}),
        (1.30, {})])
    play(stage, 'sell', 1.3, lambda u: sell(u * 1.3))

    # ---- sorry: four hands turn up empty, and the hats come down over his spectacles
    shrug = {**both(1, 2, (0.500, -0.330, 1.500), (0.85, -0.65, 0.10), (-0.10, -0.25, 1), (0.6, 0.3, -1), head_=0, sh=(0.004, 0, 0.062)), **both(3, 4, (0.430, -0.440, 1.195), (0.62, -0.85, 0.05), (-0.10, -0.15, 1), (1, 0.4, -0.2), head_=0, body_=0, sh=(0, 0, 0.030))}
    sunk = {'body.r': (5, 0, 0), 'body.l': (0, 0, -0.018), 'head.l': (0, 0.012, -0.048), 'head.r': (11, -13, 0), 'collar.l': (0, 0, 0.026), 'hat_1.l': (0, -0.012, -0.076), 'hat_1.r': (14, 2, 0), 'hat_2.l': (0, 0, -0.006), 'hat_3.r': (3, 0, 0)}
    sorry = between([
        (0.00, {}),
        (0.16, {'body.r': (3, 0, 0), 'body.l': (0, 0, -0.016), 'head.r': (4, -4, 0), **both(1, 2, (0.330, -0.400, 1.300), (0.35, -1, 0.10), (-0.6, 0, 0.8), (0.8, 0.3, -0.6), head_=0), **both(3, 4, (0.260, -0.410, 1.165), (0.25, -1, 0.02), (-0.7, 0, 0.7), (1, 0.4, -0.1), head_=0, body_=0)}),
        (0.40, {**sunk, 'body.l': (0, 0, 0.010), 'hat_1.l': (0, -0.006, -0.020), 'hat_1.r': (5, 1, 0), **shrug}),
        (0.52, {**sunk, **shrug}),
        (0.66, {**sunk, 'head.r': (11, -13, -9), **shrug}),
        (0.80, {**sunk, 'head.r': (11, -13, 8), **shrug}),
        (0.94, {**sunk, 'head.r': (11, -12, -3), **shrug}),
        (1.16, {'body.r': (4, -1, 0), 'head.r': (4, -8, -4), 'head.l': (0, 0.004, -0.010), 'hat_1.l': (0, -0.003, -0.012), 'hat_1.r': (3, 0, 0), **hand(1, (-0.360, -0.390, 1.480), (0.00, -0.35, 1), (0.8, 0, 0.5), head_=0.5), **hand(2, (0.490, -0.470, 1.190), (0.10, -1, 0.02), (-0.6, 0, -0.5)), **hand(3, (-0.280, -0.450, 1.140), (0.05, -1, 0), (0.6, 0, -0.6)), **hand(4, (0.320, -0.380, 1.200), (-0.35, -0.8, 0.25), (-0.7, 0.5, 0.2), body_=0.5)}),
        (1.40, {})])
    play(stage, 'sorry', 1.4, lambda u: sorry(u * 1.4))

    # ---- shy: down behind the collar; the hats stay a moment in the air, then sit on it. One look, and up again
    hold = {**both(1, 2, (0.350, -0.215, 1.535), (-0.72, -0.10, 0.62), (-0.62, 0, -0.72), (0.9, 0.1, -0.5), head_=0, body_=0), **both(3, 4, (0.205, -0.352, 1.225), (-0.55, 0.10, 0.90), (-0.25, 1, 0.1), (1, 0.2, -0.4), head_=0, body_=0)}
    down = {'body.l': (0, 0.045, -0.105), 'body.r': (2, 0, 0), 'head.l': (0, 0.092, -0.166), 'head.r': (1, 0, 0), 'collar.l': (0, -0.006, 0.004), 'collar.s': (1.03, 1.05, 1.03), 'hat_1.l': (0, -0.062, 0.068), 'hat_1.r': (1, 0, 0)}
    shy = between([
        (0.00, {}),
        (0.10, {'body.l': (0, 0.020, 0.022), 'body.r': (-3, 0, 0), 'head.r': (-7, -3, 0), 'head.l': (0, 0.01, 0.014), 'lamps.s': (1.14, 1, 1.22), **both(1, 2, (0.340, -0.380, 1.440), (0.12, -0.35, 1), (-0.1, -1, 0), (0.9, 0.2, -0.6), head_=0), **both(3, 4, (0.300, -0.390, 1.240), (0.15, -0.55, 0.9), (-0.1, -1, 0), (1, 0.4, -0.3), head_=0, body_=0)}),
        (0.27, {**down, **hold}),
        (0.80, {**down, **hold, 'head.r': (2, 2, 3)}),
        (1.00, {**down, **hold, 'body.l': (0, 0.030, -0.070), 'head.l': (0, 0.035, -0.085), 'head.r': (-1, 7, 14), 'hat_1.l': (0, -0.020, 0.014), 'hat_1.r': (0, 0, 0), 'collar.l': (0, -0.003, 0.002), 'collar.s': (1.02, 1.03, 1.02)}),
        (1.12, {**down, **hold, 'body.l': (0, 0.026, -0.060), 'head.l': (0, 0.030, -0.075), 'head.r': (-1, -7, -12), 'hat_1.l': (0, -0.018, 0.010), 'hat_1.r': (0, 0, 0), 'collar.l': (0, -0.003, 0.002), 'collar.s': (1.02, 1.03, 1.02)}),
        (1.32, {'body.l': (0, 0.006, 0.006), 'body.r': (3, -1, 0), 'head.r': (3, -7, -5), **hand(1, (-0.300, -0.375, 1.500), (0.10, -0.1, 1), (0.8, 0.3, 0), head_=0.6), **hand(2, (0.450, -0.460, 1.170), (-0.1, -1, 0.05), (-0.3, 0, -1)), **hand(3, (-0.250, -0.430, 1.140), (0.15, -1, 0.05), (0.3, 0, -1))}),
        (1.50, {})])

    def ducking(u):
        t = u * 1.5
        v = shy(t)
        k = ease(t, 0.26, 0.34) * (1 - ease(t, 0.82, 0.98))
        v['body.l'] = plus(v['body.l'], (0.0022 * k * sin(t * 84), 0, 0.0014 * k * sin(t * 71)))
        v['hat_1.r'] = plus(v['hat_1.r'], (0.9 * k * sin(t * 78), 0.9 * k * sin(t * 66 + 1), 0))
        v['hat_4.r'] = plus(v['hat_4.r'], (0, 1.0 * k * sin(t * 81), 0))
        return v
    play(stage, 'shy', 1.5, ducking)

    # ---- idle_2: the tower of hats slowly goes over while he polishes. He only notices when the top one is nearly gone;
    # the leather glove goes up by itself, pushes it straight in two shoves and pats it. Nothing has happened.
    tower = lambda k: {f'hat_{i}.r': (0.25 * k, (0.7 + 0.42 * i) * k, 0) for i in range(1, 8)}
    helped = {'a2.sh': (0.0, -0.01, 0.045), 'a2.pole': (1, -0.1, -0.35)}
    straighten = between([
        (0.00, {}),
        (0.70, {'body.r': (5.4, -0.5, 2.0), 'head.r': (8.5, -5.0, -11.0), **tower(0.35)}),
        (1.35, {'body.r': (5.6, 0.2, 3.0), 'head.r': (9.0, -2.0, -13.0), **tower(1.0), **hand(1, (-0.31, -0.36, 1.45), (0.10, -0.1, 1), head_=0.7)}),
        (1.62, {'body.r': (5.0, 0.6, 2.4), 'head.r': (6.0, 0.0, -8.0), 'lamps.s': (1.04, 1, 1.06), **tower(1.45)}),
        (1.74, {'body.r': (3.4, 0.6, 1.5), 'head.r': (-3.0, 3.0, -1.0), 'lamps.s': (1.12, 1, 1.18), **tower(1.62), **hand(1, (-0.33, -0.38, 1.50), (-0.05, -0.2, 1), (0.6, -0.6, 0), head_=0.4)}),
        (1.98, {'body.r': (2.0, 2.6, 2.0), 'head.r': (-2.0, 7.0, 3.0), 'lamps.s': (1.10, 1, 1.15), **tower(1.70), **hand(2, (0.56, -0.36, 1.62), (-0.05, -0.35, 1), (-0.9, 0, 0.2), (1, 0.0, -0.4)), 'a2.sh': (0, -0.01, 0.03), **hand(1, (-0.33, -0.38, 1.50), (-0.05, -0.2, 1), (0.6, -0.6, 0), head_=0.4)}),
        (2.22, {'body.r': (1.4, 4.4, 2.6), 'head.r': (0.0, 11.0, 5.0), **tower(1.72), **helped, 'grip': (0.94,)}),
        (2.32, {'body.r': (1.4, 4.2, 2.6), 'head.r': (0.0, 11.0, 5.0), **tower(1.66), **helped, 'grip': (1,)}),
        (2.44, {'body.r': (1.8, 3.6, 2.2), 'head.r': (1.0, 9.0, 4.0), **tower(0.75), **helped, 'grip': (1,)}),
        (2.58, {'body.r': (1.8, 3.8, 2.2), 'head.r': (1.0, 9.5, 4.0), **tower(0.82), **helped, 'grip': (1,)}),
        (2.70, {'body.r': (2.4, 2.4, 1.8), 'head.r': (2.0, 7.0, 3.0), **tower(-0.16), **helped, 'grip': (1,)}),
        (2.84, {'body.r': (2.4, 2.8, 1.8), 'head.r': (1.5, 8.0, 3.0), **tower(0.04), **helped, 'grip': (0.90,)}),
        (2.94, {'body.r': (2.6, 2.6, 1.6), 'head.r': (3.0, 7.0, 3.0), **tower(0.0), **helped, 'grip': (1,)}),
        (3.10, {'body.r': (2.8, 1.6, 1.2), 'head.r': (0.0, 5.0, 4.0), 'grip': (0.35,), 'a2.sh': (0, 0, 0.028), **hand(2, (0.52, -0.40, 1.50), (0, -0.6, 0.8), (-0.6, 0, -0.6), (1, 0.1, -0.3))}),
        (3.40, {'body.r': (4.0, -0.8, 0.4), 'head.r': (2.0, 1.0, 5.0), **hand(2, (0.474, -0.492, 1.140), (-0.20, -1, 0.05))}),
        (3.66, {'body.r': (4.4, -1.2, 0.2), 'head.r': (3.5, -3.0, 2.0)}),
        (4.00, {})])

    def tower_going(u):
        t = u * 4.0
        v = straighten(t)
        breath = sin(2 * u * TAU)
        v['body.l'] = plus(v['body.l'], (0, 0, 0.005 * breath))
        v['a4.at'] = plus(v['a4.at'], (0, -0.004 * breath, 0.003 * breath))
        turn = TAU * (ease(t, 0.0, 1.55) + ease(t, 3.25, 3.95))          # the mitten stops when he notices, and goes on afterwards
        v['a3.at'] = plus(v['a3.at'], (0.055 * (cos(turn) - 1), 0.045 * sin(turn), 0))
        v['a3.way'] = plus(v['a3.way'], (0.12 * sin(turn), 0, 0))
        blink = max(bell(t - 1.68, 0.045), bell(t - 3.18, 0.05), bell(t - 3.36, 0.05))
        v['lamps.s'] = (v['lamps.s'][0], 1, v['lamps.s'][2] * (1 - 0.93 * blink))
        v['watch.r'] = plus(v['watch.r'], (0, 7.5 * sin(5 * u * TAU), 3 * sin(5 * u * TAU)))
        return v
    play(stage, 'idle_2', 4.0, tower_going)


CLIPS = {'idle': 120, 'greet': 54, 'offer': 42, 'sell': 39, 'sorry': 42, 'shy': 45, 'idle_2': 120}


# ================================================================ out of the door
def export():
    """The same GLB settings as hotel_kit.finish."""
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            paint(obj)
        if 'hinge' in obj:
            del obj['hinge']
    moves.CREATURES[NAME] = (keeper, 'float')
    made = moves.animate(NAME)
    for obj in bpy.data.objects:
        if obj.type == 'EMPTY':
            print('NODE', obj.name, '<', obj.parent.name if obj.parent else '-', [round(x, 3) for x in HINGE.get(obj.name, (Vector(), 0))[0]], [(count([c]), [m.name for m in c.data.materials]) for c in obj.children if c.type == 'MESH'])
    bpy.context.scene.frame_set(0)
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, f'{NAME}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK',
                              export_anim_slide_to_zero=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False,
                              export_morph=False, export_extras=False, export_cameras=False, export_lights=False,
                              export_optimize_animation_keep_anim_object=True)  # or a part that keeps still away from its resting place would jump back to it
    slim(path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    print(f'MODEL {NAME}: {count(meshes)} triangles, about {sum(len(o.data.materials) for o in meshes)} draw calls, {len({m.name for o in meshes for m in o.data.materials})} materials, {os.path.getsize(path) / 1024:.0f} KB, clips: {", ".join(made)}')


def slim(path):
    """Leaves out of the GLB every movement that never moves (a scale of 1 all through every clip) and data stored twice."""
    import json
    import struct
    raw = open(path, 'rb').read()
    n = struct.unpack_from('<I', raw, 12)[0]
    doc, data = json.loads(raw[20:20 + n]), raw[28 + n:]
    acc, views = doc['accessors'], doc['bufferViews']

    def chunk(i):
        v = views[acc[i]['bufferView']]
        at = v.get('byteOffset', 0) + acc[i].get('byteOffset', 0)
        if 'raw' in acc[i]:
            return acc[i]['raw']
        return data[at:at + v['byteLength'] - acc[i].get('byteOffset', 0)]

    def still(i, rest):
        k = {'VEC3': 3, 'VEC4': 4}[acc[i]['type']]
        values = np.frombuffer(chunk(i), dtype=np.float32)[:acc[i]['count'] * k].reshape(-1, k)
        return bool(np.abs(values - np.array(rest, dtype=np.float32)).max() < 2e-5)
    alive = set()
    default = {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}
    for clip in doc['animations']:
        for c in clip['channels']:
            t = c['target']
            if not still(clip['samplers'][c['sampler']]['output'], doc['nodes'][t['node']].get(t['path'], default[t['path']])):
                alive.add((t['node'], t['path']))
    before = sum(len(c['channels']) for c in doc['animations'])
    dropped = 0

    def fresh(like, values):
        """New data in the manner of accessor `like`."""
        k = values.shape[1]
        acc.append({**{q: w for q, w in acc[like].items() if q not in ('byteOffset', 'min', 'max')}, 'count': len(values), 'raw': values.astype(np.float32).tobytes(), **({'min': [float(values.min())], 'max': [float(values.max())]} if k == 1 else {})})
        return len(acc) - 1

    def thin(sampler, path_):
        """Leaves out pictures that lie on the straight line between their neighbours (within 0.045 degrees or 0.2 mm), where that saves room."""
        nonlocal dropped
        k = 4 if path_ == 'rotation' else 3
        times = np.frombuffer(chunk(sampler['input']), dtype=np.float32)[:acc[sampler['input']]['count']].astype(float)
        v = np.frombuffer(chunk(sampler['output']), dtype=np.float32)[:len(times) * k].reshape(-1, k).astype(float)
        if k == 4:
            v = v / np.linalg.norm(v, axis=1, keepdims=True)

        def straight(i, j):
            q = ((times[i + 1:j] - times[i]) / (times[j] - times[i]))[:, None]
            a, b, m = v[i], v[j], v[i + 1:j]
            if k == 3:
                return np.abs(a + (b - a) * q - m).max() < 0.0002
            guess = a + ((b if a.dot(b) >= 0 else -b) - a) * q
            guess /= np.linalg.norm(guess, axis=1, keepdims=True)
            return 2 * np.degrees(np.minimum(np.linalg.norm(guess - m, axis=1), np.linalg.norm(guess + m, axis=1))).max() < 0.045
        kept, i, last = [0], 0, len(times) - 1
        while i < last:
            j = i + 1
            while j < last and straight(i, j + 1):
                j += 1
            kept.append(j)
            i = j
        if len(kept) * (k * 4 + 4) + 150 < len(times) * k * 4:
            dropped += len(times) - len(kept)
            raw_ = np.frombuffer(chunk(sampler['output']), dtype=np.float32)[:len(times) * k].reshape(-1, k)
            sampler['output'] = fresh(sampler['output'], raw_[kept])
            sampler['input'] = fresh(sampler['input'], np.frombuffer(chunk(sampler['input']), dtype=np.float32)[:len(times), None][kept])
    for clip in doc['animations']:
        keep = [c for c in clip['channels'] if (c['target']['node'], c['target']['path']) in alive]
        clip['samplers'] = [clip['samplers'][c['sampler']] for c in keep]
        for k, c in enumerate(keep):
            c['sampler'] = k
            q = clip['samplers'][k] = dict(clip['samplers'][k])
            thin(q, c['target']['path'])
        clip['channels'] = keep
    known, new_acc, new_views, out, moving = {}, [], [], bytearray(), bytearray()

    def carry(i):
        a = {k: v for k, v in acc[i].items() if k not in ('bufferView', 'byteOffset', 'raw')}
        body_ = chunk(i)
        mark = json.dumps(a, sort_keys=True), body_
        if mark not in known:
            while len(out) % 4:
                out.append(0)
            view = {k: v for k, v in views[acc[i]['bufferView']].items() if k not in ('byteOffset', 'byteLength')}
            new_views.append({**view, 'buffer': 0, 'byteOffset': len(out), 'byteLength': len(body_)})
            out.extend(body_)
            new_acc.append({**a, 'bufferView': len(new_views) - 1})
            known[mark] = len(new_acc) - 1
        return known[mark]
    for m in doc['meshes']:
        for q in m['primitives']:
            q['attributes'] = {k: carry(i) for k, i in q['attributes'].items()}
            q['indices'] = carry(q['indices'])
    while len(out) % 4:
        out.append(0)
    new_views.append({'buffer': 0, 'byteOffset': len(out)})

    def carry_move(i):
        a, body_ = {k: v for k, v in acc[i].items() if k not in ('bufferView', 'byteOffset', 'raw')}, chunk(i)
        mark = json.dumps(a, sort_keys=True), body_
        if mark not in known:
            new_acc.append({**a, 'bufferView': len(new_views) - 1, 'byteOffset': len(moving)})
            moving.extend(body_)
            known[mark] = len(new_acc) - 1
        return known[mark]
    for clip in doc['animations']:
        for q in clip['samplers']:
            q['input'], q['output'] = carry_move(q['input']), carry_move(q['output'])
            q.pop('interpolation') if q.get('interpolation') == 'LINEAR' else None
    new_views[-1]['byteLength'] = len(moving)
    out.extend(moving)
    doc['accessors'], doc['bufferViews'], doc['buffers'] = new_acc, new_views, [{'byteLength': len(out)}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(out)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
    print(f'SLIM {len(raw) / 1024:.0f} KB to {os.path.getsize(path) / 1024:.0f} KB, channels {before} to {sum(len(c["channels"]) for c in doc["animations"])}, movement {len(moving) / 1024:.0f} KB, pictures left out {dropped}')


def measure():
    """Every picture of every clip: does anything go through the floor or the counter, how high, how far?"""
    scene = bpy.context.scene
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    points = {}
    for o in meshes:
        p = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get('co', p)
        points[o] = p.reshape(-1, 3)
    marks = {m.name: m.frame for m in scene.timeline_markers}
    for clip, n in CLIPS.items():
        low, top, wood, far, eyes = 9, 0, {}, {}, []
        for f in range(n + 1):
            scene.frame_set(marks[clip] + f)
            for o in meshes:
                m = np.array(o.matrix_world)
                w = points[o] @ m[:3, :3].T + m[:3, 3]
                part = o.parent.name
                low, top = min(low, w[:, 2].min()), max(top, w[:, 2].max())
                over = w[w[:, 1] < EDGE]
                if len(over) and over[:, 2].min() < COUNTER - 0.0005:
                    d = (COUNTER - over[:, 2].min()) * 1000
                    if d > wood.get(part, (0, 0))[0]:
                        wood[part] = (round(float(d), 1), f)
                if part.endswith('_hand'):
                    far[part] = max(far.get(part, 0), -float(w[:, 1].min()))
            lamp_ = bpy.data.objects['lamps'].matrix_world.translation
            eyes.append((lamp_.z, -lamp_.y))
        print(f'CHECK {clip}: lowest {low:.3f}, highest {top:.3f}, spectacles {min(e[0] for e in eyes):.3f}..{max(e[0] for e in eyes):.3f} (first {eyes[0][0]:.3f}, {eyes[0][1]:.3f} forward), fingertips forward {({k[:4]: round(v, 2) for k, v in far.items()})}, into the counter (mm, frame) {wood or "never"}')
    scene.frame_set(marks['idle'])
    corners = np.concatenate([points[o] @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3] for o in meshes])
    top_hat = bpy.data.objects['hat_7'].children[0]
    print('TOP HAT', round(float((points[top_hat] @ np.array(top_hat.matrix_world)[:3, :3].T + np.array(top_hat.matrix_world)[:3, 3])[:, 2].max()), 3))
    print('BOUNDS first picture of idle', corners.min(0).round(3), corners.max(0).round(3))


# ================================================================ pictures
def pictures(wanted):
    scene = bpy.context.scene
    folder = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
    for mat in list(bpy.data.materials):  # show the vertex colours, which the exporter handles by itself
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        mixer, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        mixer.data_type, mixer.blend_type = 'RGBA', 'MULTIPLY'
        mixer.inputs['Factor'].default_value = 1
        mixer.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], mixer.inputs[7])
        links.new(mixer.outputs[2], shader.inputs['Base Color'])
        if mat.name.startswith('glow'):
            shader.inputs['Emission Strength'].default_value = 2.4  # as in the game
    lamps = []

    def lamp(loc, color, energy, radius):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = loc
        scene.collection.objects.link(obj)
        lamps.append(obj)
    lamp((1.5, -2.3, 2.5), '#ffbf85', 190, 0.12)
    lamp((-1.8, -1.5, 2.3), '#ffb878', 120, 0.12)
    lamp((1.0, 1.6, 2.7), '#ffc08a', 60, 0.2)
    lamp((-1.6, 2.2, 2.0), '#7f98ff', 60, 0.3)

    def plain(name, color):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(color), 1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
        return m
    set_ = [box('floor', plain('floor', '#3a2a26'), (14, 14, 0.02), (0, 0, -0.0105))]
    counter = [box('counter', plain('counter', '#5a3420'), (3.0, 0.60, 0.045), (0, EDGE - 0.30, COUNTER - 0.0225)), box('counter', plain('counter', '#5a3420'), (2.9, 0.50, COUNTER - 0.045), (0, EDGE - 0.32, (COUNTER - 0.045) / 2))]
    for o in set_ + counter:
        paint(o)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.clip_start = 0.02
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX'
    shot = os.path.join(folder, f'_{NAME}.png')

    def picture(eye, look, lens, wide, high, samples=12):
        camera.location, camera.data.lens = eye, lens
        camera.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.eevee.taa_render_samples = samples
        scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(shot, check_existing=False)
        pixels = np.empty(wide * high * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(shot)
        return pixels.reshape(high, wide, 4)

    def save(tiles, name, across=None):
        across = across or len(tiles)
        rows = [np.concatenate(tiles[i:i + across], axis=1) for i in range(0, len(tiles), across)]
        image = np.concatenate(rows[::-1], axis=0)
        out = bpy.data.images.new(name, image.shape[1], image.shape[0])
        out.pixels.foreach_set(image.ravel())
        out.filepath_raw = os.path.join(folder, f'{NAME}-{name}.png')
        out.file_format = 'PNG'
        out.save()
        print('PICTURE', out.filepath_raw)

    def show(objs, yes):
        for o in objs:
            o.hide_render = not yes
    marks = {m.name: m.frame for m in scene.timeline_markers}
    if 'views' in wanted:
        show(counter, False)
        scene.frame_set(marks['idle'])
        tiles = [picture(eye, (0, -0.10, 1.27), 58, 460, 680, 10) for eye in ((0.2, -4.9, 1.6), (3.1, -3.7, 1.7), (4.8, 0.2, 1.6), (-2.2, 4.3, 1.8))]
        power = [l.data.energy for l in lamps]
        for l in lamps:
            l.data.energy *= 0.004
        sky.inputs[0].default_value = (0.0016, 0.0016, 0.0022, 1)
        tiles.append(picture((0.2, -4.9, 1.6), (0, -0.10, 1.27), 58, 460, 680, 10))
        for l, e in zip(lamps, power):
            l.data.energy = e
        sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
        save(tiles, 'views')
        show(counter, True)
    if 'face' in wanted:
        scene.frame_set(marks['idle'] + 70)
        save([picture((0.10, -1.95, 1.62), (0, -0.2, 1.66), 30, 620, 620, 12), picture((-0.10, -1.05, 1.60), (0, -0.2, 1.72), 34, 620, 620, 12), picture((0.75, -1.15, 1.62), (0.05, -0.2, 1.28), 34, 620, 620, 12), picture((0.15, -1.6, 2.15), (0, -0.1, 2.12), 40, 620, 620, 12)], 'face', 2)
    if 'stills' in wanted:
        tiles = []
        for clip, f, eye, look, lens in (('greet', 18, (0.35, -1.55, 1.75), (0.12, -0.2, 1.85), 27), ('sorry', 21, (0.1, -1.60, 1.70), (0, -0.2, 1.62), 27), ('sell', 28, (0.55, -1.75, 1.66), (0.02, -0.45, 1.45), 32), ('shy', 15, (0.2, -1.45, 1.66), (0, -0.2, 1.52), 30)):
            scene.frame_set(marks[clip] + f)
            tiles.append(picture(eye, look, lens, 560, 560, 12))
        save(tiles, 'stills', 2)
    quick = 'quick' in wanted
    if quick:
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.view_settings.view_transform = 'Standard'
        scene.display.shading.light, scene.display.shading.color_type, scene.display.shading.show_shadows = 'STUDIO', 'VERTEX', False
    looks = {'idle': (0.25, -2.25, 1.66), 'idle_2': (0.25, -2.6, 1.80), 'sell': (0.95, -2.05, 1.72)}
    for clip, n in CLIPS.items():
        if quick or 'moves' in wanted or clip in wanted:
            tiles = []
            for i in range(8):
                scene.frame_set(marks[clip] + round(n * (7 / 8 if clip == 'idle' else 1) * i / 7))
                tiles.append(picture(looks.get(clip, (0.25, -2.25, 1.66)), (0, -0.25, 1.66), 31, 300, 330, 4))
            save(tiles, f'quick-{clip}' if quick else clip, 4)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX'
    scene.frame_set(1)


if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    export()
    measure()
    if 'none' not in asked:
        pictures(asked or ['views', 'face', 'stills', 'moves'])
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{NAME}.blend'), compress=True)
