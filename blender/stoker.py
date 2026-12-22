"""The Stoker (file and node key: stoker). An original creature: the hotel's stoker, who has grown together with his furnace.
His ribcage is a cast-iron stove, his neck a stovepipe, his head the cowl of a chimney that turns to listen. He is blind.

    blender --background --factory-startup --python blender/stoker.py -- [pictures]

`pictures` is any of: views close scare prowl charge listen grab banish all none quick (default: all).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler
import moves

NAME = 'stoker'
start(41)
rnd = random.Random(41)

BASE = {'cloth': '#e6d8c0', 'leather': '#d8a878', 'metal': '#e8d2ac'}
CLOTH = material('cloth', BASE['cloth'], 0.95)          # shirt, trousers, skin, neckerchief: painted on one material
LEATHER = material('leather', BASE['leather'], 0.55)    # apron, gauntlet, boots, belt
METAL = material('metal', BASE['metal'], 0.42, 0.5)     # cast iron, stovepipe, shovel, brass
FIRE = material('glow-fire', '#7a1c05', 0.6, emit='#a32504')
FLAME = material('glow-flame', '#c06a18', 0.5, emit='#f58a1e')


# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x, low=0.0, high=1.0):
    t = clamp((x - low) / (high - low))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(lerp(x, y, clamp(t)) for x, y in zip(a, b))


def hue(color, mat):
    """What to multiply the material's colour by to get `color`."""
    return tuple(min(1, c / b) for c, b in zip(srgb(color), srgb(BASE[mat.name])))


def table(rows, x):
    if x <= rows[0][0]:
        return rows[0][1:]
    for low, high in zip(rows, rows[1:]):
        if x <= high[0]:
            t = (x - low[0]) / (high[0] - low[0])
            t = lerp(t, t * t * (3 - 2 * t), 0.5)
            return tuple(lerp(a, b, t) for a, b in zip(low[1:], high[1:]))
    return rows[-1][1:]


def frames(pts, ref=(1, 0, 0)):
    """(centre, along, side, up) at every point; `side` stays close to `ref`."""
    out = []
    for i, p in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector(ref)
        side = (side - along * side.dot(along)).normalized()
        out.append((p, along, side, along.cross(side)))
    return out


def sweep(name, mat, pts, radius, color, sides=12, ref=(1, 0, 0), caps=(True, True)):
    """Cloth, leather or iron round a path. radius(t, a) gives (width, depth), color(t, a, co) a tint; a = 0 is `ref`."""
    bm = bmesh.new()
    rings, colors = [], []
    pts = [Vector(p) for p in pts]
    for i, (c, along, side, up) in enumerate(frames(pts, ref)):
        t = i / (len(pts) - 1)
        ring = []
        for k in range(sides):
            a = k / sides * math.tau
            rx, ry = radius(t, a)
            p = c + side * math.cos(a) * rx + up * math.sin(a) * ry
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
    obj = add(name, bm, mat)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def even(points, count, steps=10):
    """`count` points at even distances along a smooth curve."""
    pts = curve(points, steps)
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    out, i = [], 0
    for k in range(count):
        d = walk[-1] * k / (count - 1)
        while i < len(walk) - 2 and walk[i + 1] < d:
            i += 1
        out.append(pts[i].lerp(pts[i + 1], clamp((d - walk[i]) / max(1e-9, walk[i + 1] - walk[i]))))
    return out


def strand(points, radii, mat=CLOTH, steps=4, sides=8):
    last = len(radii) - 1

    def size(t):
        i = min(int(t * last), last - 1)
        return lerp(radii[i], radii[i + 1], t * last - i)
    return tube('strand', mat, curve(points, steps), size, sides)


def grid_mesh(name, mat, rows, color, thick=0.0, skip=(), wrap=False):
    """A sheet through rows of points; `skip` holds (row, column) of missing faces; `thick` gives it a body."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    count = len(rows[0])
    for r in range(len(rows) - 1):
        for c in range(count if wrap else count - 1):
            if (r, c) not in skip:
                j = (c + 1) % count
                bm.faces.new((verts[r][c], verts[r][j], verts[r + 1][j], verts[r + 1][c]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    obj = add(name, bm, mat)
    if thick:
        solid = obj.modifiers.new('solid', 'SOLIDIFY')
        solid.thickness, solid.offset = thick, 0
        apply_modifiers(obj)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
    return paint(obj, color)


def outward(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def bolt(at, normal, size=0.012, color=None):
    """A rivet head: five sides, seen from its flat top."""
    o = cone('bolt', METAL, size, size * 0.55, size * 0.9, sides=5)
    o.data.transform(Matrix.Translation(Vector(at) + Vector(normal) * size * 0.35) @ Vector(normal).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return paint(o, lambda co, n: color or IRON_PALE)


# ---------------------------------------------------------------- colours
IRON, IRON_DARK, IRON_PALE = hue('#46464a', METAL), hue('#151416', METAL), hue('#9a9088', METAL)
RUST, BLUED, BRASS, BRASS_DARK = hue('#8a4422', METAL), hue('#3d4a63', METAL), hue('#e0a844', METAL), hue('#7a5426', METAL)
HOT_IRON = hue('#a83c14', METAL)
LINEN, SOOT, SCORCH, STRIPE = hue('#d2c4a8', CLOTH), hue('#3a312e', CLOTH), hue('#7d4822', CLOTH), hue('#6f747c', CLOTH)
CHAR = hue('#120d0c', CLOTH)
SKIN, SKIN_DARK = hue('#a0674a', CLOTH), hue('#3c231c', CLOTH)
KERCHIEF, KERCHIEF_DARK = hue('#9c2a1e', CLOTH), hue('#46120f', CLOTH)
WOOL, WOOL_DARK = hue('#4a4e58', CLOTH), hue('#1b1b20', CLOTH)
HIDE, HIDE_DARK, HIDE_PALE = hue('#8a5230', LEATHER), hue('#2e1a12', LEATHER), hue('#c08a58', LEATHER)
BOOT, BOOT_DARK = hue('#4a3022', LEATHER), hue('#17100d', LEATHER)
CHAR_L = hue('#120c0a', LEATHER)


def iron(co, rust=0.35, pale=0.0):
    v = noise.fractal(co * 7, 1, 2, 3)
    c = mix(IRON, IRON_DARK, 0.35 + 0.9 * v)
    c = mix(c, RUST, rust * ease(noise.noise(co * 9 + Vector((3, 1, 7))), 0.05, 0.5))
    return mix(c, IRON_PALE, pale)


def hide(co, dark=0.4, char=0.0):
    v = noise.fractal(co * 6, 1, 2, 3)
    c = mix(HIDE, HIDE_DARK, dark + 0.9 * v)
    c = mix(c, HIDE_PALE, 0.5 * ease(noise.noise(co * 15), 0.25, 0.55))
    return mix(c, CHAR_L, char)


def wool(co, dark=0.35):
    return mix(WOOL, WOOL_DARK, dark + 0.9 * noise.fractal(Vector((co.x * 8, co.y * 8, co.z * 3)), 1, 2, 3))


# ================================================================ the stove (modelled upright, then leaned forward)
MIDDLE = Vector((0, 0.16, 1.46))                 # where the back bends
LEAN = Matrix.Translation(MIDDLE) @ Matrix.Rotation(math.radians(20), 4, 'X') @ Matrix.Translation(-MIDDLE)
RX, RY, CY = 0.385, 0.345, 0.0
PROFILE = [(1.62, 0.80), (1.66, 0.94), (1.70, 0.97), (1.80, 1.0), (2.02, 1.04), (2.24, 0.99), (2.31, 0.90), (2.36, 0.74), (2.40, 0.50), (2.425, 0.30)]
DOOR_A, SILL, LINTEL = 0.45, 1.80, 2.24


def lean(*objs):
    for o in objs:
        o.data.transform(LEAN)
    return list(objs)


def shell(a, z, out=0.0):
    """A point on the stove. a = 0 is the front, positive toward +X. Ribs sag like ribs; the door has an arched top."""
    k = table(PROFILE, z)[0]
    s = abs(a)
    mid = ease(z, 1.74, 1.84) * (1 - ease(z, 2.26, 2.36))
    dz = mid * (-0.045 * ease(s, 0.6, 1.1) + 0.10 * ease(s, 1.1, 2.1))
    if s < DOOR_A:
        dz += 0.055 * math.cos(s / DOOR_A * math.pi / 2) * ease(z, 2.06, 2.24) * (1 - ease(z, 2.24, 2.38))
    return Vector((math.sin(a) * (RX * k + out), CY - math.cos(a) * (RY * k + out), z + dz))


half = [0.0, 0.15, 0.30, DOOR_A, 0.56, 0.68, 0.82, 1.02, 1.22, 1.42, 1.62, 1.82, 2.02, 2.40, 2.78]
angles = [-a for a in reversed(half[1:])] + half + [math.pi]
levels, kinds = [1.62, 1.66, 1.70, 1.755], ['', '', '', '']
RIBS = 5
STEP = (LINTEL - SILL) / RIBS
for i in range(RIBS):
    levels += [SILL + STEP * i, SILL + STEP * (i + 0.33), SILL + STEP * (i + 0.66)]
    kinds += ['rib', 'rib', 'slit']
levels += [LINTEL, 2.275, 2.31, 2.36, 2.40, 2.425]
rows, gaps = [], set()
for r, z in enumerate(levels):
    row = []
    for a in angles:
        s = abs(a)
        crest = SILL < z < LINTEL and (r - 4) % 3 == 1
        bulge = 0.026 * ease(s, 0.62, 0.90) * (1 - ease(s, 1.95, 2.2)) if crest else 0.0
        row.append(shell(a, z, bulge))
    rows.append(row)
    if r < len(levels) - 1:
        for c, a in enumerate(angles):
            b = angles[(c + 1) % len(angles)]
            m = (a + b) / 2 if c < len(angles) - 1 else math.pi
            if SILL - 0.001 <= z < LINTEL - 0.001 and abs(m) < DOOR_A:
                gaps.add((r, c))
            if r < len(kinds) and kinds[r] == 'slit' and 0.82 < abs(m) < 2.02:
                gaps.add((r, c))


def stove_paint(co, n):
    inside = Vector((co.x / RX, (co.y - CY) / RY, 0)).dot(Vector((n.x, n.y, 0))) < -0.2 and 1.7 < co.z < 2.35
    if inside:
        return mix(HOT_IRON, IRON_DARK, 0.45 + 0.8 * noise.noise(co * 9))
    c = iron(co, 0.28)
    a = abs(math.atan2(co.x, -(co.y - CY)))
    near = (1 - ease(a, 0.5, 0.95)) * ease(co.z, 1.72, 1.9)  # years of fire have burnt the front red and blue
    c = mix(c, RUST, 0.45 * near)
    return mix(c, BLUED, 0.5 * ease(co.z, 2.26, 2.36))


stove = grid_mesh('stove', METAL, rows, stove_paint, 0.024, gaps, wrap=True)
fittings = [stove]


def along_shell(z, a0, a1, out, count):
    return [shell(lerp(a0, a1, i / (count - 1)), z, out) for i in range(count)]


edge = [shell(-DOOR_A - 0.03, lerp(SILL - 0.01, LINTEL + 0.005, i / 5), 0.014) for i in range(6)]
arch = [shell(lerp(-DOOR_A, DOOR_A, i / 8), LINTEL + 0.012, 0.016) for i in range(1, 8)]
rim = edge + arch + [Vector((-p.x, p.y, p.z)) for p in reversed(edge)] + [shell(lerp(DOOR_A, -DOOR_A, i / 5), SILL - 0.016, 0.016) for i in range(1, 5)]
fittings.append(paint(tube('rim', METAL, rim, 0.0175, 6, closed=True), lambda co, n: iron(co, 0.6, 0.18)))
for z, thick, reach_ in ((1.722, 0.017, 2.3), (2.292, 0.020, 2.2)):
    fittings.append(paint(tube('band', METAL, along_shell(z, -reach_, reach_, 0.008, 23), thick, 6), lambda co, n: iron(co, 0.3, 0.12)))
for a in (-1.5, -0.98, -0.62, 0.62, 0.98, 1.5):
    for z in (1.722, 2.292):
        p = shell(a, z, 0.026)
        fittings.append(bolt(p, (math.sin(a), -math.cos(a), 0), 0.013))
# ash drawer under the door, with the oval brass number plate of a hotel room on it (its number worn away)
drawer = box('drawer', METAL, (0.27, 0.05, 0.084), shell(0, 1.672, 0.0), bevel=0.008, segments=1)
fittings.append(paint(drawer, lambda co, n: iron(co, 0.6)))
plate = lathe('plate', METAL, [(0.0, 0.012), (0.040, 0.011), (0.046, 0.016), (0.054, 0.010), (0.056, 0.0)], 14)
plate.data.transform(Matrix.Translation(shell(0, 1.672, 0.026)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((1.30, 0.62, 0.9, 1)))
outward(plate)
if sum(p.normal.y * p.area for p in plate.data.polygons) > 0:
    plate.data.flip_normals()
fittings.append(paint(plate, lambda co, n: mix(BRASS, BRASS_DARK, 0.3 + noise.noise(co * 30))))
collar = lathe('collar', METAL, [(0.150, -0.02), (0.146, 0.012), (0.120, 0.022), (0.112, 0.055), (0.098, 0.060), (0.094, 0.03)], 14, (0, 0.05, 2.405), (-8, 0, 0))
fittings.append(paint(collar, lambda co, n: iron(co, 0.5, 0.1)))

# grate bars and coals inside
for i in range(5):
    x = (-0.13, -0.065, 0, 0.065, 0.13)[i]
    fittings.append(paint(tube('bar', METAL, [(x, CY - 0.30, 1.835), (x * 1.05, CY - 0.315, 1.90), (x * 1.05, CY - 0.300, 1.945)], 0.009, 4), lambda co, n: mix(HOT_IRON, IRON_DARK, 0.4)))
for i in range(30):
    x, y = rnd.uniform(-0.22, 0.22), rnd.uniform(-0.29, 0.02)
    if (x / 0.26) ** 2 + ((y + 0.02) / 0.29) ** 2 > 1:
        continue
    lump = ball('coal', METAL, (x, CY + y, 1.885 + rnd.uniform(-0.015, 0.035)), [rnd.uniform(0.020, 0.040) for _ in range(3)], 0, [rnd.uniform(0, 180) for _ in range(3)])
    lump.data.polygons.foreach_set('use_smooth', [False] * len(lump.data.polygons))
    fittings.append(paint(lump, lambda co, n: mix(IRON_DARK, HOT_IRON, 0.25 if n.z < 0.1 else 0.0)))

# ---------------------------------------------------------------- the fire: embers and tongues of flame, a part of its own
FIRE_AT = Vector((0, CY - 0.02, 1.80))
embers = ball('embers', FIRE, (0, CY - 0.03, 1.835), (0.27, 0.245, 0.085), 1)
rough_up(embers, 0.04, 9)
fire = [embers]
for s in (-1, 1):  # what is seen between the ribs
    fire.append(grid_mesh('side', FIRE, [[shell(s * a, z, -0.045) for a in (0.74, 1.0, 1.25, 1.5, 1.75, 2.0)] for z in (1.80, 1.95, 2.10, 2.22)], None, 0.004))


def tongue(mat, x, y, height, wide, bend_, z=1.87):
    path = [(x, y, z), (x + bend_ * 0.3, y - 0.01, z + height * 0.3), (x - bend_ * 0.4, y - 0.015, z + height * 0.65), (x + bend_ * 0.7, y, z + height)]
    o = tube('tongue', mat, curve(path, 3), lambda t: wide * (0.45 + 2.6 * t) * (1 - t) ** 1.35 * 1.25 + 0.0008, 5, cap=False)
    for v in o.data.vertices:
        v.co.y = y + (v.co.y - y) * 0.55
    return o


for x, y, h, w, b in ((-0.165, 0.02, 0.30, 0.050, 0.055), (-0.07, 0.05, 0.40, 0.055, -0.06), (0.045, 0.05, 0.36, 0.055, 0.065), (0.15, 0.03, 0.29, 0.050, -0.05), (-0.12, -0.10, 0.18, 0.036, -0.04), (0.10, -0.10, 0.21, 0.036, 0.045)):
    fire.append(tongue(FIRE, x, CY + y, h, w, b))
for x, y, h, w, b in ((-0.085, -0.04, 0.25, 0.026, 0.045), (0.02, -0.02, 0.31, 0.030, -0.05), (0.115, -0.05, 0.20, 0.025, 0.04), (-0.03, -0.14, 0.15, 0.021, 0.03), (0.065, -0.15, 0.11, 0.018, -0.02), (-0.135, -0.14, 0.09, 0.016, 0.02)):
    fire.append(tongue(FLAME, x, CY + y, h, w, b))

# ---------------------------------------------------------------- the fire door
HINGE_A = 0.50
DOOR_AT = shell(HINGE_A, 2.02, 0.030)
bars = [-0.485, -0.35, -0.245, -0.150, -0.045, 0.045, 0.150, 0.245, 0.35, 0.485]
heights = [SILL - 0.022, 1.865, 1.985, 2.045, 2.165, LINTEL + 0.012]
rows = [[shell(a, z, 0.036 + (0.010 if 0 < i < 5 and 0 < j < 9 else 0)) for j, a in enumerate(bars)] for i, z in enumerate(heights)]
slots = {(r, c) for r in (1, 3) for c in (1, 3, 5, 7)}
door = [grid_mesh('door', METAL, rows, lambda co, n: mix(iron(co, 0.75), RUST, 0.25), 0.020, slots)]
for z in (1.90, 2.13):
    door.append(paint(tube('strap', METAL, [shell(a, z, 0.056) for a in (0.50, 0.36, 0.2, 0.02)], 0.011, 5), lambda co, n: iron(co, 0.3, 0.15)))
    p = shell(HINGE_A, z, 0.032)
    door.append(paint(tube('hinge', METAL, [p + Vector((0, 0, -0.035)), p + Vector((0, 0, 0.035))], 0.017, 6), lambda co, n: iron(co, 0.3, 0.2)))
coil = []
for i in range(25):
    t = i / 24
    a = t * 5 * math.tau
    p = shell(-0.40, lerp(1.955, 2.075, t), 0.095)
    coil.append(p + Vector((math.cos(a), math.sin(a), 0)) * 0.016)
coil = [shell(-0.40, 1.945, 0.04)] + coil + [shell(-0.40, 2.085, 0.04)]
door.append(paint(tube('handle', METAL, coil, 0.0055, 4), lambda co, n: mix(BRASS, BRASS_DARK, 0.4 + noise.noise(co * 40))))

# ================================================================ the man round the stove
SH_L, SH_R = Vector((-0.49, 0.13, 2.27)), Vector((0.49, 0.13, 2.31))
flesh = [
    ball('hump', CLOTH, (0, 0.27, 2.30), (0.36, 0.23, 0.24), 3), ball('back', CLOTH, (0, 0.23, 2.02), (0.33, 0.20, 0.38), 3),
    ball('waist', CLOTH, (0, 0.13, 1.66), (0.31, 0.24, 0.20), 3), ball('hips', CLOTH, (0, 0.15, 1.47), (0.30, 0.225, 0.19), 3)]
for s, sh in ((-1, SH_L), (1, SH_R)):
    flesh += [
        ball('cap', CLOTH, sh, (0.165, 0.170, 0.165), 3),
        strand([(0.06 * s, 0.26, 2.47), (0.24 * s, 0.24, 2.44), sh + Vector((0, 0.02, 0.05))], [0.13, 0.14, 0.13]),
        strand([sh + Vector((-0.05 * s, 0.02, -0.04)), (0.41 * s, 0.17, 2.06), (0.35 * s, 0.19, 1.82), (0.27 * s, 0.15, 1.62)], [0.14, 0.105, 0.095, 0.12]),
        strand([sh + Vector((-0.02 * s, -0.05, 0.02)), (0.40 * s, -0.09, 2.335), (0.315 * s, -0.135, 2.355)], [0.12, 0.062, 0.018]),
        strand([(0.27 * s, 0.05, 1.64), (0.27 * s, -0.12, 1.59), (0.12 * s, -0.20, 1.57)], [0.10, 0.09, 0.08])]
shirt = fuse(flesh, 'shirt', 0.021, 3, 1960)
for v in shirt.data.vertices:  # cloth hangs in folds
    co = v.co
    f = math.sin(co.z * 34 + co.x * 9 + 3 * noise.noise(co * 4)) * ease(co.z, 1.56, 1.7) + math.sin(co.x * 30 + 2 * noise.noise(co * 5)) * 0.6
    v.co += v.normal * 0.0105 * f
FOLD = {}
stove_tree = BVHTree.FromPolygons([v.co.copy() for v in stove.data.vertices], [list(p.vertices) for p in stove.data.polygons])


def shirt_paint(co, n):
    v = noise.fractal(co * 6, 1, 2, 3)
    if co.z < 1.575 + 0.01 * math.sin(co.x * 20):
        return wool(co)
    c = mix(LINEN, SOOT, 0.34 + 1.2 * v + 0.9 * ease(noise.noise(co * 3.1 + Vector((4, 4, 0))), 0.02, 0.45))
    c = mix(c, STRIPE, 0.55 * ease(math.sin(co.x * 62), 0.2, 0.8))
    c = mix(c, SOOT, 0.75 * ease(co.z, 2.30, 2.52))
    crease = math.sin(co.z * 34 + co.x * 9 + 3 * noise.noise(co * 4))
    c = tuple(x * (0.84 + 0.16 * crease) for x in c)
    d = (stove_tree.find_nearest(co)[3] or 1) + 0.07 * noise.fractal(co * 13, 1, 2, 2)
    burnt = ease(0.475 - abs(co.x) + 0.10 * v, 0.0, 0.10) * ease(-co.y, -0.05, 0.03) * ease(co.z, 1.72, 1.80)  # torn open and burnt away in front
    c = mix(SCORCH, c, min(ease(d, 0.07, 0.15), 1 - 0.9 * burnt))
    return mix(CHAR, c, min(ease(d, 0.035, 0.085), 1 - ease(burnt, 0.35, 0.95)))


paint(shirt, shirt_paint)
SHIRT = BVHTree.FromPolygons([v.co.copy() for v in shirt.data.vertices], [list(p.vertices) for p in shirt.data.polygons])


def strap(points, width, color, mat=LEATHER, count=14, lift=0.010, thick=0.012):
    """A band that lies on the shirt."""
    rows = [[], [], [], []]
    pts = even(points, count)
    held = []
    for p in pts:
        at, normal, _, _ = SHIRT.find_nearest(p)
        held.append((at, normal))
    for i, (at, normal) in enumerate(held):
        ahead = (held[min(i + 1, count - 1)][0] - held[max(i - 1, 0)][0]).normalized()
        side = ahead.cross(normal).normalized()
        for row, (w, h) in zip(rows, ((-1, -0.4), (-0.8, 1), (0.8, 1), (1, -0.4))):
            row.append(at + side * w * width / 2 + normal * (lift * 0.4 + thick * max(0, h) - (0.012 if h < 0 else 0)))
    o = grid_mesh('strap', mat, rows, color)
    if sum(p.normal.dot(p.center - Vector((0, 0.12, p.center.z))) for p in o.data.polygons) < 0:
        o.data.flip_normals()
    return o


body = [shirt]
for s in (-1, 1):  # braces: crossed at the back, burnt through in front
    body.append(strap([(-0.20 * s, 0.36, 1.60), (-0.06 * s, 0.46, 1.90), (0.14 * s, 0.52, 2.24), (0.27 * s, 0.38, 2.52), (0.32 * s, 0.10, 2.50), (0.33 * s, -0.10, 2.40)], 0.058,
                      lambda co, n: mix(hue('#7c2a1c', CLOTH), hue('#2a100d', CLOTH), 0.35 + noise.noise(co * 12) + (0.8 if co.y < -0.08 else 0)), CLOTH, 16))
    body.append(paint(box('clip', METAL, (0.062, 0.016, 0.03), SHIRT.find_nearest(Vector((-0.20 * s, 0.40, 1.63)))[0] + Vector((0, 0.022, 0)), bevel=0.005, segments=1), lambda co, n: BRASS))
    loose = [(0.24 * s, -0.20, 1.60), (0.31 * s, -0.215, 1.50), (0.375 * s, -0.10, 1.38), (0.385 * s, 0.10, 1.35), (0.33 * s, 0.28, 1.45), (0.24 * s, 0.35, 1.58)]
    pts = even(loose, 9)  # the front ends hang in loops at his hips
    body.append(grid_mesh('loop', CLOTH, [[p + Vector((0, 0, h)) + Vector((0.004 * s, 0, 0)) for p in pts] for h in (-0.027, 0.027)], lambda co, n: mix(hue('#7c2a1c', CLOTH), hue('#2a100d', CLOTH), 0.35 + noise.noise(co * 12)), 0.007))

belt_rows = []
for z, out in ((1.525, 0.004), (1.53, 0.020), (1.585, 0.020), (1.59, 0.004)):
    row = []
    for i in range(26):
        a = i / 26 * math.tau
        way = Vector((math.sin(a), -math.cos(a), 0))
        hit = SHIRT.ray_cast(Vector((0, 0.12, z)) + way * 0.8, -way)[0] or Vector((0, 0.12, z)) + way * 0.3
        row.append(hit + way * out)
    belt_rows.append(row)
belt = grid_mesh('belt', LEATHER, belt_rows, None, wrap=True)
if sum(p.normal.dot(p.center - Vector((0, 0.12, p.center.z))) for p in belt.data.polygons) < 0:
    belt.data.flip_normals()
paint(belt, lambda co, n: tuple(x * 0.8 for x in hue('#5a3420', CLOTH)))
belt.data.materials.clear()
belt.data.materials.append(CLOTH)
body.append(belt)
front = belt_rows[1][0]
buckle = [front + Vector((x, -0.012, z)) for x, z in ((-0.05, -0.012), (0.05, -0.012), (0.05, 0.068), (-0.05, 0.068))]
body.append(paint(tube('buckle', METAL, buckle, 0.010, 5, closed=True), lambda co, n: BRASS))

# a red sweat rag, tied round the pipe as if there were still a neck
rows = [[] for _ in range(6)]
for i in range(22):
    a = i / 22 * math.tau
    a = a if a <= math.pi else a - math.tau
    ahead_ = max(0, 1 - abs(a) / 1.05) ** 1.15
    ruck = 0.016 * math.sin(a * 8 + 1) + 0.008 * math.sin(a * 13)
    top = Vector((math.sin(a) * 0.128, 0.060 - math.cos(a) * 0.128, 2.515 - 0.045 * math.cos(a) + ruck))
    low = shell(a, lerp(2.385, 2.245, ahead_), 0.034 + 0.7 * ruck)
    if abs(a) > 1.2:
        low = Vector((math.sin(a) * 0.20, 0.060 - math.cos(a) * 0.19, 2.44 + ruck))
    for r, row in enumerate(rows):
        v = r / 5
        p = top.lerp(low, v)
        p += (p - Vector((0, 0.05, 2.30))).normalized() * (0.055 * math.sin(math.pi * min(1, v * 1.15)) + 0.012 * math.sin(v * 14 + a * 3) * v)
        row.append(p)
body.append(grid_mesh('kerchief', CLOTH, rows, lambda co, n: mix(mix(KERCHIEF, KERCHIEF_DARK, 0.42 - 0.38 * math.sin(math.atan2(co.x, 0.05 - co.y) * 8 + 1) + 1.2 * noise.fractal(co * 11, 1, 2, 2)), CHAR, ease(-co.z - 0.05 * noise.noise(co * 20), -2.35, -2.275)), 0.010, wrap=True))
torso = lean(*fittings, *body)
lean(*fire, *door)

# ================================================================ neck and cowl
NECK = Vector((0, 0.05, 2.45))
PIPE = [(0, 0.045, 2.38), (0, 0.075, 2.53), (0, 0.045, 2.66), (0, -0.09, 2.745), (0, -0.215, 2.80), (0, -0.250, 2.90)]
COWL = Vector((0, -0.250, 2.915))
SEAMS = 13


def pipe_paint(co, n):
    c = iron(co, 0.75)
    return mix(c, BLUED, 0.55 * ease(noise.noise(co * 5 + Vector((9, 2, 4))), 0.0, 0.35))


pts = even(PIPE, SEAMS * 2 + 1)
pipe = sweep('pipe', METAL, pts, lambda t, a: ((0.098 if round(t * SEAMS * 2) % 2 else 0.083),) * 2, lambda t, a, co: pipe_paint(co, None), 14, caps=(False, False))
thin = sweep('thin', METAL, even([(0.10, 0.12, 2.38), (0.150, 0.13, 2.52), (0.135, 0.09, 2.68), (0.115, -0.07, 2.775), (0.075, -0.16, 2.80)], 12), lambda t, a: (0.032, 0.032), lambda t, a, co: mix(pipe_paint(co, None), RUST, 0.5), 8, caps=(False, True))
joint = lathe('joint', METAL, [(0.085, -0.075), (0.116, -0.055), (0.120, -0.030), (0.108, -0.012), (0.112, 0.020), (0.100, 0.055), (0.060, 0.085), (0.0, 0.095)], 14, COWL)
if sum(p.normal.dot(p.center - COWL) for p in joint.data.polygons) < 0:
    joint.data.flip_normals()
neck = [pipe, thin, paint(joint, lambda co, n: mix(iron(co, 0.4, 0.15), BRASS_DARK, 0.25))]
for i in (5, 14, 21):
    c, along, side, up = frames(pts)[i]
    ring = [c + (side * math.cos(a) + up * math.sin(a)) * 0.099 for a in (k / 14 * math.tau for k in range(14))]
    neck.append(paint(tube('clamp', METAL, ring, 0.012, 5, closed=True), lambda co, n: mix(iron(co, 0.2, 0.25), BRASS_DARK, 0.3)))
for t in (0.32, 0.72):
    c, along, side, up = frames(even([(0.10, 0.12, 2.38), (0.150, 0.13, 2.52), (0.135, 0.09, 2.68), (0.115, -0.07, 2.775), (0.075, -0.16, 2.80)], 12))[round(t * 11)]
    neck.append(paint(tube('clamp', METAL, [c + (side * math.cos(a) + up * math.sin(a)) * 0.033 for a in (k / 8 * math.tau for k in range(8))], 0.009, 4, closed=True), lambda co, n: BRASS_DARK))

THROAT = COWL + Vector((0, -0.128, 0))
SIDES, TURN = 20, math.radians(97)


def cowl_ring(t, out=0.0, wave=0.0):
    """t = 0: the collar on the pipe; t = 1: the open mouth."""
    th = TURN * t
    d, r = lerp(0.128, 0.222, ease(t, 0, 0.9)), lerp(0.108, 0.200, ease(t, 0, 0.85)) + out
    radial = Vector((0, math.cos(th), math.sin(th)))
    ahead = Vector((0, -math.sin(th), math.cos(th)))
    ring = []
    for k in range(SIDES):
        a = k / SIDES * math.tau
        p = THROAT + radial * d + Vector((1, 0, 0)) * math.cos(a) * r * lerp(1, 1.10, t) + radial * math.sin(a) * r
        p += (p - THROAT - radial * d).normalized() * 0.020 * noise.noise(p * 7) * ease(t, 0.1, 0.5)
        p += ahead * 0.055 * max(0, math.sin(a)) ** 1.5 * ease(t, 0.75, 1.0)  # a brow
        if wave:
            p += ahead * wave * (noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 4))) + (0.8 if k in (3, 4) else 0) - (0.9 if k == 13 else 0))
        ring.append(p)
    return ring


SHELLS = 6
rows = []
for i in range(SHELLS):  # like the tail of a lobster: every plate laps over the next
    rows += [cowl_ring(i / SHELLS + 0.004, 0.026 if i else 0.014), cowl_ring((i + 1) / SHELLS, 0.004)]
rows[-1] = cowl_ring(0.985, 0.006, 0.02)
rows += [cowl_ring(0.99, 0.020, 0.02), cowl_ring(1.012, 0.020, 0.03), cowl_ring(1.018, 0.004, 0.03), cowl_ring(1.0, -0.008, 0.02)]
OUT_ROWS = len(rows)
rows += [cowl_ring(t, -0.010) for t in (0.82, 0.62, 0.42, 0.22, 0.02)]


def cowl_paint(co, n):
    return pipe_paint(co, n)


hood = grid_mesh('hood', METAL, rows, None, wrap=True)
if sum(p.normal.dot(p.center - (THROAT + Vector((0, 0, 0.12)))) for p in list(hood.data.polygons)[:SIDES * 8]) < 0:
    hood.data.flip_normals()
row_of = [r for r in range(len(rows)) for _ in range(SIDES)]
tints = []
for r, v in zip(row_of, hood.data.vertices):
    if r >= OUT_ROWS:
        tints.append(mix(HOT_IRON, IRON_DARK, 0.45 + 0.13 * (r - OUT_ROWS) * 0 + 0.5 * ease(r, OUT_ROWS + 1, OUT_ROWS - 1)))
    elif r >= OUT_ROWS - 4:
        tints.append(mix(IRON_PALE, RUST, 0.4 + 0.8 * noise.noise(v.co * 14)))
    else:
        soot = 0.6 * ease(v.co.z, COWL.z + 0.20, COWL.z + 0.42)
        tints.append(mix(mix(cowl_paint(v.co, None), IRON_PALE, 0.30 if r % 2 == 0 else 0), IRON_DARK, soot))
it = iter(tints)
paint(hood, lambda co, n: next(it))
cowl = [hood]
for s in (-1, 1):  # the pins the plates turn on: like the joints of a jaw
    pin = lathe('pin', METAL, [(0.034, 0), (0.034, 0.012), (0.020, 0.020), (0.018, 0.034), (0.0, 0.036)], 9)
    pin.data.transform(Matrix.Translation(THROAT + Vector((0.128 * s, 0.045, 0.035))) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
    cowl.append(paint(pin, lambda co, n: mix(BRASS, BRASS_DARK, 0.3 + noise.noise(co * 25))))
# the vane that once turned it into the wind: now a crest
VANE = [(0.120, 0.075), (0.165, 0.150), (0.150, 0.235), (0.020, 0.375), (0.06, 0.470), (0.125, 0.415), (0.215, 0.488), (0.235, 0.385), (0.345, 0.405), (0.315, 0.290), (0.405, 0.235), (0.305, 0.165), (0.320, 0.085), (0.205, 0.090)]
bm = bmesh.new()
sides_ = [[bm.verts.new(THROAT + Vector((x + 0.012 * math.sin(z * 25), y - 0.01, z))) for y, z in VANE] for x in (-0.005, 0.005)]
bm.faces.new(sides_[0])
bm.faces.new(list(reversed(sides_[1])))
for i in range(len(VANE)):
    j = (i + 1) % len(VANE)
    bm.faces.new((sides_[0][j], sides_[0][i], sides_[1][i], sides_[1][j]))
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
vane = add('vane', bm, METAL, smooth=False)
cowl.append(paint(vane, lambda co, n: mix(iron(co, 0.9), RUST, 0.35)))
# a bird guard across the mouth, bent and broken: teeth
mouth = cowl_ring(0.965, -0.004)
centre = sum(mouth, Vector()) / SIDES
up_ = (mouth[SIDES // 4] - centre).normalized()
ahead_ = Vector((0, -math.sin(TURN), math.cos(TURN)))
for i, x in enumerate((-0.80, -0.54, -0.28, -0.01, 0.27, 0.53, 0.79)):
    h = math.sqrt(1 - x * x) * 0.198
    c = centre + Vector((x * 0.215, 0, 0))
    top, low = c + up_ * h, c - up_ * h
    push = ahead_ * (0.050 + 0.018 * math.cos(x * 2))
    if i in (1, 4):  # snapped: two fangs, one from above, one from below
        path = [top, top.lerp(low, 0.22) + push * 0.8, top.lerp(low, 0.50) + push * 1.1]
        cowl.append(paint(tube('fang', METAL, curve(path, 3), lambda t: 0.0125 * (1 - t) ** 0.6 + 0.0015, 5), lambda co, n: mix(IRON_PALE, RUST, 0.35)))
        path = [low, low.lerp(top, 0.16) + push * 0.7, low.lerp(top, 0.27) + push * 0.9]
        cowl.append(paint(tube('fang', METAL, curve(path, 2), lambda t: 0.0125 * (1 - t) ** 0.6 + 0.0015, 5), lambda co, n: mix(IRON_PALE, RUST, 0.35)))
        continue
    path = [top, top.lerp(low, 0.25) + push + Vector((rnd.uniform(-0.012, 0.012), 0, 0)), top.lerp(low, 0.72) + push + Vector((rnd.uniform(-0.016, 0.016), 0, 0)), low]
    cowl.append(paint(tube('tooth', METAL, curve(path, 3), lambda t: 0.0085 + 0.004 * abs(t - 0.5), 5), lambda co, n: mix(IRON_PALE, RUST, 0.35 + noise.noise(co * 20))))
for k in range(0, SIDES, 2):
    p, q = cowl_ring(1 / SHELLS * 3 - 0.03, 0.016)[k], cowl_ring(0.93, 0.012)[k]
    for at, t in ((q, 0.93),):
        mid = sum(cowl_ring(t), Vector()) / SIDES
        cowl.append(bolt(at, (at - mid).normalized(), 0.0095))
# the fire has climbed up the pipe: a small flame where a face should be, behind bars
SPARK = COWL + Vector((0, -0.078, 0.070))
glowing = ball('spark', FIRE, SPARK + Vector((0, 0.0, -0.012)), (0.080, 0.042, 0.022), 0)
spark, wick = [glowing], []
for x, y, h, w, b in ((-0.072, 0.005, 0.105, 0.017, -0.035), (-0.036, 0.020, 0.165, 0.021, 0.045), (0.006, 0.030, 0.135, 0.019, -0.045), (0.040, 0.015, 0.190, 0.020, -0.050), (0.076, 0.005, 0.085, 0.015, 0.035)):
    spark.append(tongue(FIRE, SPARK.x + x, SPARK.y + y, h, w, b, SPARK.z - 0.010))
for x, y, h, w, b in ((-0.045, -0.018, 0.105, 0.0095, 0.034), (0.004, -0.020, 0.130, 0.0105, -0.036), (0.050, -0.016, 0.080, 0.009, 0.026)):
    wick.append(tongue(FLAME, SPARK.x + x, SPARK.y + y, h, w, b, SPARK.z - 0.006))
lean(*neck, *cowl, *spark, *wick)

# ================================================================ arms
SHOULDER = {-1: LEAN @ SH_L, 1: LEAN @ SH_R}
ELBOW = {-1: Vector((-0.655, 0.06, 1.665)), 1: Vector((0.665, 0.04, 1.73))}
WRIST = {-1: Vector((-0.60, -0.11, 1.085)), 1: Vector((0.60, -0.13, 1.14))}


def sleeve(s):
    sh, el = SHOULDER[s], ELBOW[s]
    path = [sh.lerp(el, t) + Vector((0.02 * s * math.sin(t * math.pi), 0, 0)) for t in (-0.10, 0.0, 0.12, 0.26, 0.40, 0.54, 0.68, 0.82, 0.95, 1.04)]

    def radius(t, a):
        r = table([(0, 0.075), (0.09, 0.145), (0.25, 0.150), (0.6, 0.122), (0.85, 0.112), (1.0, 0.098)], t)[0]
        return (r + 0.010 * math.sin(a * 3 + 9 * t + s) + 0.009 * math.sin(t * 30 + a),) * 2

    def color(t, a, co):
        v = noise.fractal(co * 7, 1, 2, 3)
        c = mix(mix(LINEN, SOOT, 0.34 + 1.2 * v + 0.8 * ease(noise.noise(co * 3.7), 0.05, 0.45)), STRIPE, 0.45 * (math.sin(a * 6) > 0.4))
        return mix(c, CHAR, ease(t + 0.35 * v, 0.80, 1.02))
    out = [sweep('sleeve', CLOTH, path, radius, color, 12)]
    roll = [sh.lerp(el, 0.93) + (Vector((1, 0, 0)) * math.cos(a) + Vector((0, 1, -0.2 * math.sin(a))) * math.sin(a)) * 0.098 for a in (k / 12 * math.tau for k in range(12))]
    out.append(paint(tube('roll', CLOTH, roll, 0.028, 6, closed=True), lambda co, n: mix(mix(LINEN, SOOT, 0.5 + noise.noise(co * 9)), SCORCH, 0.4)))
    return out


def fore_skin(co, char):
    v = noise.fractal(co * 9, 1, 2, 3)
    return mix(mix(SKIN, SKIN_DARK, 0.42 + 0.9 * v), CHAR, char)


upper = {s: sleeve(s) for s in (-1, 1)}
# left: a bare, burnt forearm that turns into the neck of a shovel
el, wr = ELBOW[-1], WRIST[-1]
way = (wr - el).normalized()
muscle = [strand([el + Vector((0, 0, 0.02)), el.lerp(wr, 0.5), wr], [0.075, 0.060, 0.046]), strand([el + Vector((-0.02, -0.02, 0)), el.lerp(wr, 0.28) + Vector((-0.036, -0.03, 0)), el.lerp(wr, 0.75), wr], [0.04, 0.062, 0.036, 0.02]),
          strand([el, el.lerp(wr, 0.3) + Vector((0.034, 0.02, 0)), el.lerp(wr, 0.8) + Vector((0.01, 0.01, 0)), wr], [0.05, 0.056, 0.030, 0.02]), ball('elbow', CLOTH, el + Vector((0, 0.03, 0)), (0.06, 0.06, 0.065), 2)]
fore = fuse(muscle, 'fore', 0.015, 1, 620)
paint(fore, lambda co, n: fore_skin(co, ease((co - el).dot(way) / (wr - el).length + 0.25 * noise.noise(co * 12), 0.45, 0.95)))
binding = []
for i, t in enumerate((0.70, 0.79, 0.88)):  # bound with strips of rag
    c = el.lerp(wr, t)
    binding.append(paint(tube('bind', CLOTH, [c + (Vector((1, 0, 0)) * math.cos(a) + Vector((0, 0.95, 0.30 * (-1) ** i)) * math.sin(a)) * lerp(0.064, 0.056, i / 2) for a in (k / 10 * math.tau for k in range(10))], 0.019, 5, closed=True),
                         lambda co, n: mix(LINEN, SOOT, 0.55 + noise.noise(co * 14))))
low_left = [fore, *binding]

# the shovel, modelled hanging straight down from the wrist with its hollow side to the front
BLADE_TOP, BLADE_END = -0.23, -0.82
HALF = 9


def blade(u, v):
    wide = lerp(0.172, 0.208, v) * (1 - 0.55 * ease(0.16 - v, 0.0, 0.16))
    lift = 0.105 * abs(u) ** 2.6 * lerp(1.0, 0.45, v) + 0.075 * (1 - ease(v, 0.0, 0.22))
    x = u * wide
    z = lerp(BLADE_TOP, BLADE_END, v)
    if v > 0.9:
        z += (0.022 * noise.noise(Vector((u * 3.1, 0, 7))) + 0.045 * ease(abs(u), 0.72, 1.0) + (0.030 if abs(u - 0.35) < 0.13 else 0)) * (v - 0.9) * 10
    y = 0.045 - lift - 0.05 * v + 0.008 * noise.noise(Vector((u * 2, v * 3, 1)))
    return wr + Vector((x, y, z))


def blade_paint(co, n):
    v = (co.z - wr.z - BLADE_TOP) / (BLADE_END - BLADE_TOP)
    c = mix(iron(co, 0.9), IRON_DARK, 0.25)
    streak = noise.noise(Vector((co.x * 40, 0, co.z * 3)))
    c = mix(c, IRON_PALE, clamp(ease(v, 0.55, 1.0) * (0.75 + 0.9 * streak)))
    return mix(c, HOT_IRON, 0.35 * ease(v, 0.0, 0.3) * (1 - ease(v, 0.3, 0.7)))


shovel = [grid_mesh('blade', METAL, [[blade(-1 + 2 * c / (HALF - 1), v) for c in range(HALF)] for v in (0, 0.07, 0.16, 0.32, 0.5, 0.68, 0.84, 0.94, 1.0)], blade_paint, 0.011)]
shovel.append(sweep('socket', METAL, [wr + Vector((0, y, z)) for y, z in ((0, 0.055), (0, 0.0), (0, -0.08), (0.006, -0.17), (0.018, -0.25), (0.030, -0.34), (0.026, -0.46), (0.012, -0.56))],
                    lambda t, a: ((table([(0, 0.055), (0.15, 0.062), (0.32, 0.046), (0.6, 0.036), (0.8, 0.026), (1, 0.006)], t)[0]),) * 2, lambda t, a, co: iron(co, 0.7, 0.10), 9))
for z in (-0.03, -0.10):
    for a in (-0.7, 0.7):
        shovel.append(bolt(wr + Vector((math.sin(a) * 0.052, -math.cos(a) * 0.052, z)), (math.sin(a), -math.cos(a), 0), 0.012))

# right: a leather gauntlet, far too long
el, wr = ELBOW[1], WRIST[1]
way = (wr - el).normalized()
arm_path = even([el - way * 0.03, el.lerp(wr, 0.4), el.lerp(wr, 0.8), wr + Vector((0, -0.004, -0.03))], 9)


def gauntlet(co, dark=0.35):
    c = hide(co, dark)
    return c


low_right = [sweep('fore', LEATHER, arm_path, lambda t, a: (lerp(0.082, 0.060, ease(t)) + 0.007 * math.sin(t * 26 + 1.2 * math.sin(a)),) * 2, lambda t, a, co: gauntlet(co, 0.45), 12)]
cuff = []
for t, r in ((0.02, 0.150), (0.10, 0.140), (0.28, 0.112), (0.46, 0.092), (0.55, 0.080)):
    c = el.lerp(wr, t)
    cuff.append([c + (Vector((1, 0, 0)) * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * r * (1 + 0.05 * math.sin(3 * a)) + Vector((0, 0, 0.022 * math.sin(2 * a + 1) if t < 0.05 else 0)) for a in (k / 14 * math.tau for k in range(14))])
low_right.append(grid_mesh('cuff', LEATHER, cuff, lambda co, n: mix(hide(co, 0.25), CHAR_L, 0.75 * ease(co.z + 0.03 * noise.noise(co * 14), el.z - 0.055, el.z - 0.005)), 0.012, wrap=True))
low_right.append(paint(tube('strap', LEATHER, [el.lerp(wr, 0.86) + (Vector((1, 0, 0)) * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * 0.068 for a in (k / 12 * math.tau for k in range(12))], 0.014, 5, closed=True), lambda co, n: HIDE_DARK))
KNUCKLE = wr + Vector((0, -0.020, -0.175))
hand, fingers = [ball('palm', LEATHER, wr + Vector((0, -0.012, -0.10)), (0.080, 0.045, 0.100), 2)], []
for i in range(4):
    across = -1.5 + i
    k = wr + Vector((across * 0.044, -0.022 + 0.008 * abs(across), -0.175 + 0.014 * abs(across - 0.2)))
    long = (0.36, 0.41, 0.385, 0.31)[i]
    sway_ = across * 0.030
    j1 = k + Vector((sway_, -0.040, -0.40 * long))
    j2 = k + Vector((sway_ * 1.6, -0.030, -0.72 * long))
    tip = k + Vector((sway_ * 1.7, 0.012, -1.0 * long))
    hand.append(strand([wr + Vector((across * 0.02, 0, -0.03)), k + Vector((0, 0.004, 0.02)), k], [0.035, 0.034, 0.033], LEATHER, 4, 7))
    for a, b, r1, r2 in ((k, j1, 0.0315, 0.0270), (j1, j2, 0.0285, 0.0245), (j2, tip, 0.0265, 0.0215)):
        fingers.append(strand([a, a.lerp(b, 0.5), b], [r1, r1 * 0.84, r2], LEATHER, 3, 7))
    fingers += [ball('k', LEATHER, k, 0.0330, 1), ball('k', LEATHER, j1, 0.0310, 1), ball('k', LEATHER, j2, 0.0285, 1), ball('tip', LEATHER, tip, (0.0235, 0.021, 0.027), 1)]
thumb = [wr + Vector((-0.050, -0.005, -0.05)), wr + Vector((-0.120, -0.050, -0.135)), wr + Vector((-0.150, -0.070, -0.235)), wr + Vector((-0.142, -0.060, -0.320))]
for a, b, r1, r2 in ((thumb[0], thumb[1], 0.040, 0.034), (thumb[1], thumb[2], 0.032, 0.027), (thumb[2], thumb[3], 0.028, 0.022)):
    hand.append(strand([a, a.lerp(b, 0.5), b], [r1, r1 * 0.88, r2], LEATHER, 3, 7))
hand.append(ball('tip', LEATHER, thumb[3], (0.024, 0.022, 0.027), 1))
hand = fuse(hand, 'hand', 0.0115, 1, 700)
fingers = fuse(fingers, 'fingers', 0.0105, 1, 960)
paint(hand, lambda co, n: mix(gauntlet(co, 0.3), CHAR_L, 0.7 * ease(wr.z - co.z, 0.22, 0.34)))
paint(fingers, lambda co, n: mix(gauntlet(co, 0.32), CHAR_L, 0.9 * ease(KNUCKLE.z - co.z + 0.05 * noise.noise(co * 14), 0.20, 0.36)))
low_right.append(hand)

# ================================================================ legs, apron, bell
HIP = {s: Vector((0.165 * s, 0.17, 1.44)) for s in (-1, 1)}
KNEE = {s: Vector((0.235 * s, -0.035, 0.80)) for s in (-1, 1)}
ANKLE = {s: Vector((0.225 * s, 0.16, 0.150)) for s in (-1, 1)}
SOLE = 0.150


def leg(s):
    hip, knee, ankle = HIP[s], KNEE[s], ANKLE[s]

    def thigh_size(t, a):
        r = table([(0, 0.09), (0.10, 0.165), (0.25, 0.172), (0.6, 0.142), (0.88, 0.122), (1, 0.085)], t)[0]
        return (r + 0.010 * math.sin(a * 3 + 8 * t) + 0.007 * math.sin(t * 24 + a * 2),) * 2

    def thigh_color(t, a, co):
        c = wool(co)
        patch = math.sin(a) < -0.35 if s < 0 else math.sin(a) > 5
        return mix(c, SCORCH, 0.45) if patch and 0.62 < t < 0.92 else c
    thigh = sweep('thigh', CLOTH, [hip.lerp(knee, t) for t in (-0.12, -0.05, 0.08, 0.22, 0.38, 0.54, 0.70, 0.84, 0.98, 1.08)], thigh_size, thigh_color, 12)
    turn_ = [thigh]

    def shin_size(t, a):  # trousers bulge over the boot, then the shaft of the boot in creases
        r = table([(0, 0.080), (0.07, 0.112), (0.20, 0.122), (0.36, 0.128), (0.42, 0.104), (0.46, 0.108), (0.60, 0.098), (0.82, 0.080), (1, 0.082)], t)[0]
        return (r + (0.009 * math.sin(a * 3 + 9 * t) if t < 0.4 else 0.005 * math.sin(t * 60)), (r + (0.009 * math.sin(a * 3 + 9 * t) if t < 0.4 else 0.005 * math.sin(t * 60))) * 1.05)

    def shin_color(t, a, co):
        if t < 0.41:
            return mix(hue('#4a4e58', LEATHER), hue('#1b1b20', LEATHER), 0.35 + 0.9 * noise.fractal(co * 7, 1, 2, 3))
        return mix(BOOT, BOOT_DARK, 0.35 + 0.9 * noise.fractal(co * 8, 1, 2, 3) + (0.6 if t < 0.47 else 0))
    shin = sweep('shin', LEATHER, [knee.lerp(ankle, t) for t in (-0.07, -0.01, 0.08, 0.20, 0.31, 0.385, 0.42, 0.47, 0.60, 0.74, 0.88, 1.0)], shin_size, shin_color, 12)
    parts = [ball('heel', LEATHER, ankle + Vector((0, 0.03, -0.045)), (0.082, 0.100, 0.100), 2), ball('ankle', LEATHER, ankle + Vector((0, 0, 0.01)), (0.080, 0.085, 0.075), 2),
             strand([ankle + Vector((0, 0.03, -0.01)), ankle + Vector((0.004 * s, -0.10, -0.045)), ankle + Vector((0.012 * s, -0.20, -0.075))], [0.085, 0.080, 0.076], LEATHER),
             ball('toe', LEATHER, ankle + Vector((0.014 * s, -0.235, -0.080)), (0.098, 0.105, 0.075), 2)]
    boot = fuse(parts, 'boot', 0.018, 2, 430)
    for v in boot.data.vertices:
        v.co.z = max(v.co.z, 0.034)
    paint(boot, lambda co, n: mix(mix(BOOT, BOOT_DARK, 0.35 + 0.9 * noise.fractal(co * 8, 1, 2, 3)), hue('#8a7a6c', LEATHER), 0.75 * ease(-(co.y - ankle.y), 0.235, 0.265)))
    outline = [(0.070, 0.115), (0.088, 0.02), (0.074, -0.08), (0.100, -0.20), (0.092, -0.29), (0.045, -0.342), (-0.045, -0.342), (-0.092, -0.29), (-0.100, -0.20), (-0.074, -0.08), (-0.088, 0.02), (-0.070, 0.115), (0, 0.140)]
    bm = bmesh.new()
    rings = [[bm.verts.new((ankle.x + x * k + 0.012 * s * (y < -0.1), ankle.y + y * k, z + (0.022 * ease(-y, 0.24, 0.36)))) for x, y in outline] for z, k in ((0.0, 0.97), (0.045, 1.0))]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sole = paint(add('sole', bm, LEATHER, smooth=False), lambda co, n: BOOT_DARK)
    return turn_, [shin], [boot, sole]


legs = {s: leg(s) for s in (-1, 1)}

# a farrier's apron, split down the middle: each half is pushed by its own knee
APRON = {}
aprons = {}
belt_front = LEAN @ Vector((0, front.y, 1.53))
for s in (-1, 1):
    top_y, top_z = belt_front.y - 0.012, belt_front.z + 0.01
    APRON[s] = Vector((0.15 * s, top_y + 0.03, top_z))
    rows = []
    LONG = 0.86
    for r in range(11):
        v = r / 10
        row = []
        for c in range(8):
            u = c / 7  # 0 at the split, 1 at his side
            x = s * (0.010 + 0.025 * v + u * lerp(0.275, 0.300, v))
            y = top_y - 0.010 + 0.34 * (u ** 2.4) * lerp(0.60, 0.42, v) - 0.055 * math.sin(v * math.pi * 0.8) - 0.012 * math.sin(u * 9 + v * 3) * v + 0.13 * v ** 2.2
            z = top_z - v * LONG
            if r == 10:
                z += 0.05 * noise.noise(Vector((x * 9, 2, s))) + 0.075 * u + (0.10 if (s, c) in ((1, 2), (-1, 5)) else 0)
            row.append(Vector((x, y, z)))
        rows.append(row)
    holes = {(6, 4), (6, 5)} if s > 0 else {(7, 2)}

    def apron_paint(co, n):
        v = (top_z - co.z) / LONG
        c = hide(co, 0.30)
        c = mix(c, SOOT_L, 0.45 * ease(noise.noise(co * 4 + Vector((2, 2, 2))), 0.0, 0.4))
        return mix(c, CHAR_L, ease(v + 0.10 * noise.noise(co * 10), 0.80, 0.97))
    SOOT_L = hue('#2a1d18', LEATHER)
    flap = [grid_mesh('apron', LEATHER, rows, apron_paint, 0.010, holes)]
    hem = [p + Vector((0, -0.003, 0)) for p in [row[0] for row in rows[:10]]]
    flap.append(paint(tube('hem', LEATHER, hem, 0.010, 4), lambda co, n: HIDE_DARK))
    if s > 0:  # a pocket with a poker's ring looking out
        pocket = [[rows[r][c] + Vector((0, -0.020 if 2 < r < 6 and 1 < c < 6 else -0.008, 0)) for c in range(1, 7)] for r in range(2, 6)]
        flap.append(grid_mesh('pocket', LEATHER, pocket, lambda co, n: hide(co, 0.55), 0.010))
    aprons[s] = flap

# the bell of a hotel room, on its spring, with its clapper tied up so that he hears nothing but you
BELL = LEAN @ Vector((0.335, -0.020, 1.545))
bell = []
spring = [BELL + Vector((0.016 * math.cos(t * 5 * math.tau) * (1 if 0 < t < 1 else 0), 0.016 * math.sin(t * 5 * math.tau) * (1 if 0 < t < 1 else 0), -0.085 * t)) for t in (i / 18 for i in range(19))]
bell.append(paint(tube('spring', METAL, spring, 0.006, 3), lambda co, n: IRON_PALE))
dome = lathe('dome', METAL, [(0.0, 0.0), (0.030, -0.004), (0.048, -0.022), (0.056, -0.060), (0.066, -0.095), (0.092, -0.122), (0.095, -0.132), (0.084, -0.128), (0.050, -0.070), (0.0, -0.030)], 16, BELL + Vector((0, 0, -0.080)))
if sum(p.normal.dot(p.center - (BELL + Vector((0, 0, -0.14)))) * p.area for p in list(dome.data.polygons)[:16 * 5]) < 0:
    dome.data.flip_normals()
bell.append(paint(dome, lambda co, n: mix(BRASS, BRASS_DARK, 0.15 + 1.2 * noise.fractal(co * 14, 1, 2, 2))))
bell.append(paint(ball('clapper', METAL, BELL + Vector((0, 0, -0.222)), (0.030, 0.030, 0.034), 1), lambda co, n: IRON_PALE))
for i in range(3):  # the cord
    r = (0.031, 0.036, 0.024)[i]
    bell.append(paint(tube('cord', METAL, [BELL + Vector((r * math.cos(a), r * math.sin(a), -0.204 - 0.016 * i + 0.012 * math.sin(a + i * 2))) for a in (k / 8 * math.tau for k in range(8))], 0.009, 4, closed=True), lambda co, n: hue('#c9b48c', METAL)))
bell.append(paint(tube('cord', METAL, [BELL + Vector((0.030, 0, -0.20)), BELL + Vector((0.095, 0.01, -0.205)), BELL + Vector((0.100, 0.0, -0.150)), BELL + Vector((0.055, 0, -0.085)), BELL + Vector((0.01, 0, -0.06))], 0.0075, 4), lambda co, n: hue('#c9b48c', METAL)))

# ---------------------------------------------------------------- shadows in the creases, then the nodes
solid_parts = [*torso, *door, *neck, *cowl, *upper[-1], *upper[1], *low_left, *shovel, *low_right, fingers, *aprons[-1], *aprons[1], *bell]
for s in (-1, 1):
    solid_parts += [o for part in legs[s] for o in part]
for o in fire + spark + wick:
    paint(o)
bake_ao(solid_parts, rays=18, reach=0.30, floor=0.22, power=1.15)

HINGE = {}


def node(name, at, objs, parent=None):
    HINGE[name] = (Vector(at), parent)
    return pivot(name, at, objs, bpy.data.objects[parent] if parent else None)


PELVIS = Vector((0, 0.17, 1.44))
node('pelvis', PELVIS, [])
node('spine', MIDDLE, torso, 'pelvis')
node('door', LEAN @ DOOR_AT, door, 'spine')
node('fire', LEAN @ FIRE_AT, fire, 'spine')
node('head', LEAN @ NECK, neck, 'spine')
node('cowl', LEAN @ COWL, cowl, 'head')
node('spark', LEAN @ SPARK, spark + wick, 'cowl')
node('bell', BELL, bell, 'spine')
for s, side in ((-1, 'left'), (1, 'right')):
    node(f'{side}Arm', SHOULDER[s], upper[s], 'spine')
    node(f'{side}Forearm', ELBOW[s], low_left if s < 0 else low_right, f'{side}Arm')
    node(f'{side}Apron', APRON[s], aprons[s], 'spine')
    node(f'{side}Leg', HIP[s], legs[s][0], 'pelvis')
    node(f'{side}Shin', KNEE[s], legs[s][1], f'{side}Leg')
    node(f'{side}Foot', ANKLE[s], legs[s][2], f'{side}Shin')
node('shovel', WRIST[-1], shovel, 'leftForearm')
node('fingers', KNUCKLE, [fingers], 'rightForearm')

# ================================================================ clips
"""
Every picture is worked out from a few plain settings: where the hips are, how the back bends, where hands and feet
must be. Arms and legs are then bent to reach those places, so boots stay on the floor and the shovel scrapes along it.
The shovel, the bell and the apron are turned in the world, not on the arm: iron and leather hang.
"""
TAU = math.tau
sin, cos = math.sin, math.cos
SIDE = {'left': -1, 'right': 1}
SHOVEL = 0.82
REST = {
    'root.l': (0, 0, 0), 'root.r': (0, 0, 0), 'pelvis.l': (0, 0, 0), 'pelvis.r': (0, 0, 0), 'spine.r': (0, 0, 0), 'head.r': (0, 0, 0), 'cowl.r': (0, 0, 0),
    'fire.s': (1, 1, 1), 'spark.s': (1, 1, 1), 'door': (0,), 'shovel': (0, 0, 0), 'fingers.r': (0, 0, 0), 'bell': (0, 0, 0),
}
for side, s in SIDE.items():
    REST.update({f'{side}.hand': tuple(WRIST[s]), f'{side}.elbow': (0.8 * s, 0.8, -0.2), f'{side}.twist': (0,), f'{side}.foot': tuple(ANKLE[s]), f'{side}.sole': (0, 0, 0), f'{side}.knee': (0.16 * s, -1, 0), f'{side}.apron': (0, 0, 0)})
stretch = {}
LEAN3 = LEAN.to_3x3()


def turned(r):
    return Euler([math.radians(a) for a in r]).to_matrix()


def frame_of(name, above, l=(0, 0, 0), r=(0, 0, 0)):
    at, parent = HINGE[name]
    return above @ Matrix.Translation(at - (HINGE[parent][0] if parent else Vector()) + Vector(l)) @ turned(r).to_4x4()


def axes(along, normal):
    x = along.normalized()
    z = (normal - x * normal.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def reach(above, top, a, b, c, target, pole, twist, label):
    """Two-bone reach: returns the world turns of both bones, given their resting joints a, b, c."""
    begin = above @ (a - HINGE[HINGE[top][1]][0])
    l1, l2 = (b - a).length, (c - b).length
    way = Vector(target) - begin
    far = way.length
    if far > (l1 + l2) * 0.9995:
        stretch[label] = max(stretch.get(label, 0), far - l1 - l2)
    d = min(far, (l1 + l2) * 0.9995)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    k = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    mid = begin + way * l1 * k + pole * l1 * math.sqrt(1 - k * k)
    end = begin + way * d
    bone1, bone2 = mid - begin, end - mid
    normal, rest = bone1.cross(bone2), (b - a).cross(c - b)
    r1 = axes(bone1, normal) @ axes(b - a, rest).transposed()
    r2 = Matrix.Rotation(math.radians(twist), 3, bone2) @ axes(bone2, normal) @ axes(c - b, rest).transposed()
    return r1, r2, bone1


def solve(spec, before):
    """Settings to node poses for moves.Stage. `before` keeps the angles running on from picture to picture."""
    v = {**REST, **spec}
    x, y, z = v['fire.s']
    v['fire.s'] = (min(x, 1.04), min(y, 1.04), min(z, 1.16))  # the fire stays inside the iron
    pose = {}

    def put(name, matrix):
        angles = matrix.to_euler('XYZ', before[name]) if name in before else matrix.to_euler('XYZ')
        before[name] = angles
        pose[name] = {'r': tuple(math.degrees(x) for x in angles)}
    for key in REST:
        name, _, channel = key.partition('.')
        if channel in ('l', 'r', 's'):
            pose.setdefault(name, {})[channel] = v[key]
    root = frame_of('pelvis', Matrix.Identity(4), v['pelvis.l'], v['pelvis.r'])
    spine = frame_of('spine', root, r=v['spine.r'])
    back = spine.to_3x3().transposed()
    put('door', LEAN3 @ turned((0, 0, v['door'][0])) @ LEAN3.transposed())
    put('bell', back @ turned(v['bell']))
    for side, s in SIDE.items():
        hand_ = Vector(v[f'{side}.hand'])
        if s < 0:
            hand_.z += max(0, 0.012 - min((hand_ + turned(v['shovel']) @ Vector((x, y, -SHOVEL))).z for x in (-0.2, 0, 0.2) for y in (-0.10, 0.03)))
        r1, r2, _ = reach(spine, f'{side}Arm', SHOULDER[s], ELBOW[s], WRIST[s], hand_, v[f'{side}.elbow'], v[f'{side}.twist'][0], f'{side} hand')
        put(f'{side}Arm', back @ r1)
        put(f'{side}Forearm', r1.transposed() @ r2)
        if s < 0:
            put('shovel', r2.transposed() @ turned(v['shovel']))
        foot = Vector(v[f'{side}.foot'])
        foot.z += max(0, -min((foot + turned(v[f'{side}.sole']) @ e).z for e in (HEEL, TOE, TIP)))  # never into the floor
        r1, r2, bone = reach(root, f'{side}Leg', HIP[s], KNEE[s], ANKLE[s], foot, v[f'{side}.knee'], 0, f'{side} foot')
        put(f'{side}Leg', root.to_3x3().transposed() @ r1)
        put(f'{side}Shin', r1.transposed() @ r2)
        put(f'{side}Foot', r2.transposed() @ turned(v[f'{side}.sole']))
        ahead = math.degrees(math.atan2(-bone.y, max(0.02, -bone.z)))  # how far the thigh lifts its half of the apron
        lift = 7 * math.log(1 + math.exp(clamp((ahead - 3) / 7, -8, 8)))
        x, y, z = v[f'{side}.apron']
        put(f'{side}Apron', back @ turned((-min(lift, 84) + x, y, z)))
    return pose


def play(stage, name, seconds, spec_at):
    """Works out every picture of a clip and hands it to the stage."""
    before, count = {}, round(seconds * moves.FPS)
    stretch.clear()
    stage.clip(name, [(i / moves.FPS, solve(spec_at(i / count), before)) for i in range(count + 1)])
    print('CLIP', name, count, 'frames', 'out of reach: ' + ', '.join(f'{k} {d * 100:.1f} cm' for k, d in stretch.items()) if stretch else 'all in reach')


def between(keys):
    """Smooth settings between key pictures [(seconds, settings)], without overshooting them."""
    names = {k for _, spec in keys for k in spec}
    times = [t for t, _ in keys]
    lines = {}
    for k in names:
        rows = [spec.get(k, REST[k]) for _, spec in keys]
        slopes = []
        for i in range(len(rows)):
            if i in (0, len(rows) - 1):
                slopes.append((0,) * len(rows[0]))
                continue
            left = [(b - a) / (times[i] - times[i - 1]) for a, b in zip(rows[i - 1], rows[i])]
            right = [(b - a) / (times[i + 1] - times[i]) for a, b in zip(rows[i], rows[i + 1])]
            slopes.append(tuple(2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(left, right)))
        lines[k] = rows, slopes

    def spec_at(u):
        t = u * times[-1]
        i = max(0, min(len(times) - 2, sum(1 for x in times if x <= t + 1e-9) - 1))
        h = times[i + 1] - times[i]
        x = clamp((t - times[i]) / h)
        a, b, c, d = 2 * x ** 3 - 3 * x * x + 1, x ** 3 - 2 * x * x + x, -2 * x ** 3 + 3 * x * x, x ** 3 - x * x
        return {k: tuple(a * p + b * h * m + c * q + d * h * n for p, m, q, n in zip(rows[i], slopes[i], rows[i + 1], slopes[i + 1])) for k, (rows, slopes) in lines.items()}
    return spec_at


# ---------------------------------------------------------------- feet
HEEL, TOE, TIP = Vector((0, 0.115, -SOLE)), Vector((0, -0.205, -SOLE)), Vector((0, -0.342, -SOLE + 0.020))
ROLL = math.degrees(math.atan2(0.020, 0.342 - 0.205))


def on_floor(x, y, pitch):
    """Ankle position of a boot that stands at y, rolled back on its heel (pitch < 0) or forward on its toe (pitch > 0)."""
    edge = HEEL if pitch < 0 else TOE
    at = Vector((x, y, SOLE)) + edge - turned((min(pitch, ROLL), 0, 0)) @ edge
    return at if pitch <= ROLL else at + turned((ROLL, 0, 0)) @ TIP - turned((pitch, 0, 0)) @ TIP


def step(side, phase, speed, seconds, stand, first, lift, strike, push, wide=0.0):
    """One foot of a gait. During `stand` (part of the loop) the floor carries it backwards at exactly `speed`."""
    s = SIDE[side]
    x = ANKLE[s].x + wide * s
    phase %= 1.0

    def standing(u):
        pitch = -strike * (1 - u / 0.2) if u < 0.2 else push * ((u - 0.45) / 0.55) ** 1.5 if u > 0.45 else 0.0
        return on_floor(x, first + speed * seconds * stand * u, pitch), pitch
    if phase <= stand:
        at, pitch = standing(phase / stand)
    else:
        k = (phase - stand) / (1 - stand)
        (p, a), (q, b) = standing(1.0), standing(0.0)
        drift = speed * seconds * (1 - stand) * 0.70  # leaves and meets the floor already moving with it
        y = (2 * k ** 3 - 3 * k * k + 1) * p.y + (k ** 3 - 2 * k * k + k) * drift + (3 * k * k - 2 * k ** 3) * q.y + (k ** 3 - k * k) * drift
        z = lerp(p.z, q.z, ease(k)) + lift * sin(math.pi * k ** 0.85) ** 1.3
        at = Vector((x + 0.02 * s * sin(math.pi * k), y, z))
        pitch = lerp(a, b, ease(k, 0.05, 0.92)) + 14 * sin(math.pi * k) * (1 - k)
        lowest = min((at + turned((pitch, 0, 0)) @ edge).z for edge in (HEEL, TOE, TIP))
        at.z += max(0, 0.04 * sin(math.pi * k) ** 0.5 - lowest)
    return {f'{side}.foot': tuple(at), f'{side}.sole': (pitch, 0, 0)}


def flat(side, y, x=None, pitch=0.0):
    s = SIDE[side]
    return {f'{side}.foot': tuple(on_floor(ANKLE[s].x if x is None else x, y, pitch)), f'{side}.sole': (pitch, 0, 0)}


def scrape(x, y, back, roll=0.0, up=0.0):
    """The wrist that lets the edge of the shovel touch the floor `back` degrees behind it."""
    tip = turned((back, roll, 0)) @ Vector((0, 0, -SHOVEL))
    return {'left.hand': (x, y, -tip.z + 0.012 + up), 'shovel': (back, roll, 0)}


def bump(p, at, wide):
    d = (p - at + 0.5) % 1.0 - 0.5
    return math.exp(-(d / wide) ** 2)


def flicker(p, size=0.06):
    a = p * TAU
    return (1 + size * 0.4 * sin(3 * a), 1, 1 + size * (sin(4 * a) + 0.6 * sin(7 * a + 1)))


PROWL, CHARGE = 4.6, 4.0  # metres in one cycle


def prowl(p):
    a = p * TAU
    dip = cos(2 * (a - TAU * 0.16))      # lowest when a foot carries him
    hop = bump(p, 0.70, 0.09)            # once in every cycle the shovel catches on the floor and jumps
    return {
        **step('left', p, PROWL, 1.0, 0.315, -0.60, 0.13, 13, 44), **step('right', p + 0.5, PROWL, 1.0, 0.315, -0.60, 0.13, 13, 44),
        'pelvis.l': (-0.040 * sin(a + 0.5), -0.02, -0.165 - 0.036 * dip), 'pelvis.r': (0, 4.5 * sin(a + 0.4), 13 * cos(a)),
        'spine.r': (13 + 3.0 * cos(2 * a - 2.6), -5 * sin(a + 0.1) - 3, -17 * cos(a - 0.25)),
        'head.r': (-15 - 3.5 * cos(2 * a - 3.4), 3 * sin(a - 0.4), 8 * cos(a - 0.5) + 7 * sin(a)),
        'cowl.r': (-9 + 4 * cos(2 * a - 4.2), 9 * sin(a - 0.8), 21 * sin(a + 0.3)),
        'door': (74 + 13 * sin(2 * a - 1.6) + 4 * sin(5 * a),), 'fire.s': flicker(p), 'spark.s': (1 + 0.10 * sin(2 * a),) * 3,
        **scrape(-0.54 - 0.03 * sin(a), -0.32 + 0.20 * cos(a), 17 - 8 * cos(a), 3, 0.085 * hop), 'left.elbow': (-0.25, 0.9, 0),
        'right.hand': (0.40 + 0.13 * sin(a + 0.5), -0.88 + 0.10 * cos(a), 1.23 + 0.07 * sin(2 * a)), 'right.elbow': (0.30, 0.55, -0.80), 'right.twist': (-14 + 12 * sin(a + 0.5),),
        'fingers.r': (-14 + 16 * sin(2 * a + 0.8), 0, 5 * sin(a)),
        'left.apron': (4 * sin(2 * a - 0.8) - 3, 2 * sin(a), 0), 'right.apron': (4 * sin(2 * a - 0.8) - 3, 2 * sin(a), 0),
        'bell': (16 * sin(2 * a - 0.9), -9 + 10 * sin(a - 0.6), 0),
    }


def charge(p):
    a = p * TAU
    dip = cos(2 * (a - TAU * 0.145))
    return {
        **step('left', p, CHARGE, 1.0, 0.29, -0.52, 0.20, 9, 50, 0.02), **step('right', p + 0.5, CHARGE, 1.0, 0.29, -0.52, 0.20, 9, 50, 0.02),
        'pelvis.l': (-0.045 * sin(a + 0.4), -0.05, -0.150 - 0.055 * dip), 'pelvis.r': (4, 6 * sin(a + 0.3), 15 * cos(a)),
        'spine.r': (21 + 5 * cos(2 * a - 2.4), -8 * sin(a), -21 * cos(a - 0.2)),
        'head.r': (-27 - 6 * cos(2 * a - 3.2), 5 * sin(a - 0.4), 14 * cos(a - 0.4)),
        'cowl.r': (-14 + 8 * cos(2 * a - 4.0), 12 * sin(a - 0.7), 9 * sin(a)),
        'door': (128 + 17 * sin(2 * a - 1.2) + 6 * sin(6 * a),), 'fire.s': tuple(x * 1.10 for x in flicker(p, 0.12)), 'spark.s': (1.18 + 0.12 * sin(4 * a),) * 3,
        'left.hand': (-0.60 - 0.02 * sin(a), -0.34 + 0.10 * cos(a), 1.86 + 0.05 * sin(2 * a - 0.6)), 'shovel': (-158 + 9 * sin(2 * a - 0.9), 0, 180 + 8 * sin(a)), 'left.elbow': (-0.35, 0.9, -0.35),
        'right.hand': (0.40 + 0.06 * sin(a), -1.00 - 0.16 * cos(a), 1.52 + 0.10 * sin(2 * a)), 'right.elbow': (0.45, 0.4, -0.75), 'right.twist': (-26 + 14 * sin(a),),
        'fingers.r': (18 + 22 * sin(2 * a + 0.8), 0, 8 * sin(a)),
        'left.apron': (9 * sin(2 * a - 0.8) - 2, 4 * sin(a), 0), 'right.apron': (9 * sin(2 * a - 0.8) - 2, 4 * sin(a), 0),
        'bell': (32 * sin(2 * a - 0.9) + 14, -14 + 16 * sin(a - 0.6), 0),
    }


def stoker(stage):
    play(stage, 'prowl', 1.0, prowl)
    play(stage, 'charge', 0.6, charge)

    # ---- listen: he plants himself, shuts his own fire away to hear better, and the cowl feels its way through the dark
    first = prowl(0.0)
    planted = {**flat('left', -0.30), **flat('right', 0.42), 'pelvis.l': (0, -0.03, -0.140), 'pelvis.r': (0, 0, 5), **scrape(-0.60, -0.36, 6, 3), 'left.elbow': (-0.55, 0.9, 0)}
    hush = {'fire.s': (0.80, 0.80, 0.42), 'spark.s': (0.50, 0.50, 0.50), 'door': (3,)}

    def ear(head, cowl_, spine_=(11, 0, -6), hand=(0.46, -0.62, 1.40), **more):
        return {**planted, **hush, 'head.r': head, 'cowl.r': cowl_, 'spine.r': spine_, 'right.hand': hand, 'right.elbow': (0.40, 0.45, -0.75), 'right.twist': (-22,), 'fingers.r': (-24, 0, 0), **more}
    play(stage, 'listen', 2.4, between([
        (0.00, first),
        (0.20, {**ear((-6, 0, 0), (6, 0, 0), (19, 0, -2)), 'door': (88,), 'fire.s': (1, 1, 1.06), 'spark.s': (1, 1, 1), 'bell': (-22, -6, 0), 'left.apron': (6, 0, 0), 'right.apron': (6, 0, 0)}),
        (0.36, {**ear((-13, 0, 0), (-8, 0, 0), (9, 0, -4)), 'door': (34,), 'fire.s': (0.94, 0.94, 0.80), 'spark.s': (0.8,) * 3, 'bell': (12, -4, 0)}),
        (0.46, {**ear((-12, 0, 0), (-3, 0, 0)), 'door': (0,), 'bell': (-6, 0, 0)}),
        (0.52, {**ear((-12, 0, 0), (-3, 0, 0)), 'door': (6,)}),
        (0.58, ear((-12, 0, 3), (-3, 0, 4), door=(1.5,))),
        (1.12, ear((-15, 9, -26), (-10, 20, -58), (10, 2, -13))),
        (1.34, ear((-15, 10, -28), (-12, 25, -63), (10, 2, -14))),
        (1.45, ear((-13, -7, 14), (4, -20, 34), (12, -2, 3), (0.48, -0.70, 1.52))),   # a sound: it whips round
        (1.55, ear((-13, -9, 17), (0, -26, 42), (12, -2, 5), (0.48, -0.72, 1.56))),
        (1.86, ear((-10, -10, 20), (-5, -30, 47), (15, -3, 8), (0.46, -0.80, 1.58), door=(9,), **{'fire.s': (0.86, 0.86, 0.60)})),
        (2.12, {**ear((-13, -4, 10), (-7, -8, 20), (14, -2, 0), (0.46, -0.80, 1.40)), 'door': (62,), 'fire.s': (1, 1, 1.05), 'spark.s': (1.05,) * 3, 'pelvis.l': (0, -0.06, -0.18), **flat('right', 0.42, pitch=22)}),
        (2.40, first),
    ]))

    # ---- grab: the door bangs open, the shovel comes up from below, the gauntlet closes behind you: into the fire
    brace = {**flat('left', -0.42, -0.30), **flat('right', 0.52, 0.27, 24)}

    def scoop(hand, blade_, twist=0, elbow=(-0.8, 0.5, -0.3)):
        return {'left.hand': hand, 'shovel': blade_, 'left.twist': (twist,), 'left.elbow': elbow}

    def claw(hand, curl, twist=-40, elbow=(0.95, 0.3, -0.25)):
        return {'right.hand': hand, 'fingers.r': (curl, 0, 0), 'right.twist': (twist,), 'right.elbow': elbow}
    play(stage, 'grab', 0.9, between([
        (0.00, {**flat('left', -0.20), **flat('right', 0.45), 'pelvis.l': (0, -0.02, -0.12), 'spine.r': (12, 0, 0), 'head.r': (-14, 0, 0), 'cowl.r': (-8, 0, 0), 'door': (70,), **scrape(-0.60, -0.30, 10), **claw((0.47, -0.70, 1.35), -10)}),
        (0.14, {**brace, 'pelvis.l': (0, 0.10, -0.27), 'spine.r': (-3, 6, 12), 'head.r': (-10, -6, 0), 'cowl.r': (-22, 0, 0), 'door': (138,), 'fire.s': (1.10, 1.10, 1.25), 'spark.s': (1.12,) * 3,
                **scoop((-0.66, 0.30, 1.02), (38, 0, 0)), **claw((0.70, -0.55, 2.12), 34, -20), 'bell': (-34, 0, 0), 'left.apron': (12, 0, 0)}),
        (0.29, {**brace, 'pelvis.l': (0, -0.16, -0.26), 'spine.r': (15, -4, -10), 'head.r': (-22, 4, 0), 'cowl.r': (-12, 0, 0), 'door': (118,), 'fire.s': (1.08, 1.08, 1.35), 'spark.s': (1.15,) * 3,
                **scoop((-0.46, -0.84, 1.36), (-72, 0, -16)), **claw((0.56, -1.04, 2.06), 20, -30), 'bell': (40, 0, 0)}),
        (0.42, {**brace, 'pelvis.l': (0, -0.20, -0.18), 'spine.r': (9, 3, -4), 'head.r': (-9, -7, 0), 'cowl.r': (4, -6, 0), 'door': (131,), 'fire.s': (1.12, 1.12, 1.45), 'spark.s': (1.18,) * 3,
                **scoop((-0.47, -0.80, 1.80), (-112, 0, -20)), **claw((0.47, -1.00, 2.14), -34, -42), 'bell': (-14, 0, 0)}),
        (0.58, {**brace, 'pelvis.l': (0, -0.18, -0.15), 'spine.r': (12, -3, 2), 'head.r': (-6, 7, 3), 'cowl.r': (7, 9, 0), 'door': (122,), 'fire.s': (1.12, 1.12, 1.30), 'spark.s': (1.22,) * 3,
                **scoop((-0.46, -0.74, 1.87), (-118, 0, -22)), **claw((0.45, -0.96, 2.17), -46, -46), 'bell': (8, 0, 0)}),
        (0.74, {**brace, 'pelvis.l': (0, -0.20, -0.16), 'spine.r': (14, 2, -2), 'head.r': (-5, -6, -3), 'cowl.r': (9, -9, 0), 'door': (128,), 'fire.s': (1.14, 1.14, 1.48), 'spark.s': (1.25,) * 3,
                **scoop((-0.46, -0.70, 1.89), (-120, 0, -23)), **claw((0.44, -0.93, 2.18), -52, -46)}),
        (0.90, {**brace, 'pelvis.l': (0, -0.21, -0.16), 'spine.r': (16, 0, 0), 'head.r': (-4, 3, 0), 'cowl.r': (12, 5, 0), 'door': (124,), 'fire.s': (1.15, 1.15, 1.50), 'spark.s': (1.3,) * 3,
                **scoop((-0.45, -0.66, 1.91), (-122, 0, -24)), **claw((0.43, -0.90, 2.19), -57, -46)}),
    ]))

    # ---- banish: the door slams, the fire goes out, and he settles like a cold stove, tick by tick; then the pilot light
    out = {'fire.s': (0.02, 0.02, 0.02), 'spark.s': (0.02, 0.02, 0.02)}
    knees = {**flat('left', -0.20, -0.27), **flat('right', 0.34, 0.26, 30), 'left.knee': (-0.45, -1, 0), 'right.knee': (0.40, -1, 0)}

    def cold(down, back, head, cowl_, **more):
        return {**knees, **out, 'pelvis.l': (0, 0.02, down), 'spine.r': (back, 0, 0), 'head.r': head, 'cowl.r': cowl_, 'door': (0,),
                'left.hand': (-0.62, -0.34, 0.40), 'shovel': (64, 6, 0), 'left.elbow': (-0.7, 0.9, 0.1), 'right.hand': (0.56, -0.72, 0.36), 'right.elbow': (0.9, 0.6, 0.2), 'right.twist': (-20,), 'fingers.r': (-68, 0, 0), **more}
    play(stage, 'banish', 2.4, between([
        (0.00, {**flat('left', -0.20), **flat('right', 0.45), 'pelvis.l': (0, -0.02, -0.12), 'spine.r': (12, 0, 0), 'head.r': (-14, 0, 0), 'cowl.r': (-8, 0, 0), 'door': (70,), **scrape(-0.60, -0.30, 10), **claw((0.47, -0.70, 1.35), -10)}),
        (0.12, {**flat('left', -0.20), **flat('right', 0.45), 'pelvis.l': (0, 0.10, -0.22), 'spine.r': (-4, 6, 10), 'head.r': (-6, 12, 0), 'cowl.r': (-26, 18, 30), 'door': (120,), 'fire.s': (1.2, 1.2, 1.55), 'spark.s': (1.22,) * 3,
                **scoop((-0.78, 0.10, 1.36), (30, 24, 0)), **claw((0.74, -0.30, 1.86), 30), 'bell': (-40, 0, 0), 'left.apron': (-14, 0, 0), 'right.apron': (-14, 0, 0)}),
        (0.26, {**flat('left', -0.20), **flat('right', 0.45), 'pelvis.l': (0, 0.06, -0.14), 'spine.r': (2, -6, -12), 'head.r': (-10, -14, 0), 'cowl.r': (8, -24, -34), 'door': (0,), 'fire.s': (0.9, 0.9, 0.55), 'spark.s': (0.9,) * 3,
                **scoop((-0.70, -0.20, 1.18), (14, 12, 0)), **claw((0.62, -0.34, 1.66), -30), 'bell': (30, 0, 0)}),
        (0.33, {**flat('left', -0.20), **flat('right', 0.45), 'pelvis.l': (0, 0.05, -0.16), 'spine.r': (5, -3, -6), 'head.r': (-8, -8, 0), 'cowl.r': (10, 10, 16), 'door': (15,), 'fire.s': (0.75, 0.75, 0.40), 'spark.s': (0.6,) * 3,
                **scoop((-0.68, -0.24, 1.10), (12, 10, 0)), **claw((0.60, -0.40, 1.50), -40)}),
        (0.42, {**flat('left', -0.20), **flat('right', 0.45), 'pelvis.l': (0, 0.04, -0.20), 'spine.r': (8, 0, 0), 'head.r': (-4, 0, 0), 'cowl.r': (14, 0, 0), 'door': (0,), 'fire.s': (0.5, 0.5, 0.25), 'spark.s': (0.35,) * 3,
                **scoop((-0.66, -0.28, 0.98), (14, 8, 0)), **claw((0.58, -0.46, 1.30), -50)}),
        (0.72, cold(-0.60, 22, (8, 0, 0), (26, 6, 6), door=(2,))),
        (0.80, cold(-0.57, 18, (4, 0, 0), (20, 4, 6))),
        (0.90, cold(-0.635, 24, (12, 3, 3), (32, 8, 8))),
        (1.12, cold(-0.635, 24, (13, 3, 3), (33, 8, 8))),
        (1.17, cold(-0.660, 25, (15, 4, 4), (39, 11, 9))),
        (1.42, cold(-0.660, 25, (15, 4, 4), (39, 11, 9))),
        (1.47, cold(-0.675, 26, (17, 5, 4), (42, 13, 9))),
        (1.60, cold(-0.675, 26, (17, 5, 4), (42, 13, 9), **{'fire.s': (0.10, 0.10, 0.14)})),   # the pilot light
        (1.66, cold(-0.675, 26, (17, 5, 4), (42, 13, 9), **{'fire.s': (0.05, 0.05, 0.05)})),
        (1.76, cold(-0.670, 26, (17, 5, 4), (40, 12, 8), **{'fire.s': (0.42, 0.42, 0.50), 'spark.s': (0.15,) * 3})),
        (1.90, cold(-0.60, 22, (6, 2, 0), (12, 4, 0), door=(16,), **{'fire.s': (0.80, 0.80, 1.05), 'spark.s': (0.9,) * 3})),
        (2.12, {**flat('left', -0.34), **flat('right', 0.40, pitch=30), 'pelvis.l': (0, -0.04, -0.30), 'spine.r': (19, 0, 4), 'head.r': (-16, 0, 0), 'cowl.r': (-14, 0, -8), 'door': (92,), 'fire.s': (1.08, 1.08, 1.25), 'spark.s': (1.2,) * 3,
                **scrape(-0.62, -0.34, 14, 3), 'left.elbow': (-0.55, 0.9, 0), **claw((0.50, -0.80, 1.00), -20)}),
        (2.40, first),
    ]))


moves.CREATURES[NAME] = (stoker, 'float')
for o in bpy.data.objects:
    if o.type == 'EMPTY':
        meshes = [c for c in o.children if c.type == 'MESH']
        print('NODE', o.name, '<', o.parent.name if o.parent else '-', [round(x, 3) for x in HINGE[o.name][0]], [(sum(len(p.vertices) - 2 for p in m.data.polygons), [x.name for x in m.data.materials]) for m in meshes])
finish(NAME, previews=())


# ================================================================ checks
LENGTHS = {'prowl': 30, 'charge': 18, 'listen': 72, 'grab': 27, 'banish': 72}


def check():
    """Bounds and floor of every picture of every clip, and how far a boot slides while it carries him."""
    scene = bpy.context.scene
    marks = {m.name: m.frame for m in scene.timeline_markers}
    points = {}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
            o.data.vertices.foreach_get('co', co)
            points[o.name] = np.c_[co.reshape(-1, 3), np.ones(len(o.data.vertices))]
    for clip, count in LENGTHS.items():
        low, high, deepest, slide, ends = np.full(3, 9.0), np.full(3, -9.0), (9, '', 0), 0.0, []
        last, slides = {}, []
        for i in range(count + 1):
            scene.frame_set(marks[clip] + i)
            state = []
            for name, p in points.items():
                m = np.array(bpy.data.objects[name].matrix_world)
                state.append(m)
                q = (p @ m.T)[:, :3]
                low, high = np.minimum(low, q.min(0)), np.maximum(high, q.max(0))
                if q[:, 2].min() < deepest[0]:
                    deepest = (float(q[:, 2].min()), name, i)
                if name.endswith('Foot_mesh') and clip in ('prowl', 'charge'):
                    on = q[:, 2] < 0.005
                    if name in last:
                        both = on & last[name][0]
                        if both.any():
                            moved = q[both, 1] - last[name][1][both, 1]
                            off = float(np.abs(moved - (PROWL if clip == 'prowl' else CHARGE) / count).max())
                            slides.append((round(off * 100, 1), name[:5], i))
                            slide = max(slide, off)
                    last[name] = (on, q)
            ends.append(state)
        seam = max(float(np.abs(a - b).max()) for a, b in zip(ends[0], ends[-1])) if clip in ('prowl', 'charge') else -1
        back = max(float(np.abs(a - b).max()) for a, b in zip(PROWL_0, ends[-1])) if clip in ('listen', 'banish') else -1
        if clip == 'prowl':
            PROWL_0 = ends[0]
        print(f'CHECK {clip}: x {low[0]:.2f}..{high[0]:.2f} y {low[1]:.2f}..{high[1]:.2f} z {low[2]:.3f}..{high[2]:.2f} deepest {deepest} slide per picture {slide * 100:.1f} cm, seam {seam:.5f}, ends as prowl {back:.5f}', [x for x in slides if x[0] > 0.5])


check()


# ================================================================ pictures
def pictures(wanted):
    scene = bpy.context.scene
    folder = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
    for mat in list(bpy.data.materials):  # show the vertex colours, which the exporter handles by itself
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        blend, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        blend.data_type, blend.blend_type = 'RGBA', 'MULTIPLY'
        blend.inputs['Factor'].default_value = 1
        blend.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], blend.inputs[7])
        links.new(blend.outputs[2], shader.inputs['Base Color'])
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
    lamp((1.9, -2.9, 2.3), '#ffb878', 260, 0.12)
    lamp((-1.9, -1.3, 2.5), '#ffb878', 170, 0.12)
    lamp((1.2, 2.6, 3.0), '#ffc08a', 150, 0.2)
    lamp((-1.8, 3.2, 2.0), '#7f98ff', 100, 0.3)
    plain = bpy.data.materials.new('floor')
    plain.use_nodes = True
    plain.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb('#4a4038'), 1)
    plain.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    box('floor', plain, (14, 14, 0.02), (0, 0, -0.0105))
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs[0].default_value = (0.014, 0.011, 0.011, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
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

    def dark(on):
        for l, e in zip(lamps, power):
            l.data.energy = 0 if on else e
        sky.inputs[0].default_value = (0.0022, 0.0022, 0.0030, 1) if on else (0.014, 0.011, 0.011, 1)
    power = [l.data.energy for l in lamps]
    marks = {m.name: m.frame for m in scene.timeline_markers}
    every = 'all' in wanted
    if every or 'views' in wanted:
        scene.frame_set(marks['prowl'] + 4)
        tiles = [picture(eye, (0, -0.25, 1.42), 52, 560, 700) for eye in ((0.25, -5.4, 1.6), (3.3, -4.2, 1.6), (5.3, -0.4, 1.5))]
        dark(True)
        tiles.append(picture((0.9, -5.3, 1.6), (0, -0.25, 1.42), 52, 560, 700))
        dark(False)
        save(tiles, 'views')
    if every or 'close' in wanted:
        scene.frame_set(marks['prowl'] + 4)
        save([picture((0.5, -2.7, 2.35), (0, -0.70, 2.35), 45, 620, 560, 16), picture((-0.7, -2.7, 1.7), (0, -0.3, 1.75), 48, 620, 560, 16), picture((2.6, -1.3, 2.4), (0, -0.75, 2.45), 52, 620, 560, 16),
              picture((-1.9, 3.1, 2.3), (0, 0.0, 1.75), 48, 620, 560, 16)], 'close', 2)
    if every or 'scare' in wanted:  # as the game shows it: two metres in front of him, at 2.45 m
        tiles = []
        for at in (5, 9, 14, 24):
            scene.frame_set(marks['grab'] + at)
            tiles.append(picture((0.0, -2.0, 2.45), (0, 0, 2.45), 25, 560, 420))
        save(tiles, 'scare', 2)
    looks = {'prowl': ((4.4, -3.6, 1.6), (0, -0.25, 1.35), 50), 'charge': ((4.8, -2.6, 1.6), (0, -0.25, 1.35), 50), 'listen': ((2.0, -4.9, 1.7), (0, -0.25, 1.45), 50), 'grab': ((1.6, -4.6, 1.8), (0, -0.4, 1.5), 46), 'banish': ((3.0, -4.3, 1.8), (0, -0.2, 1.35), 48)}
    for name, (eye, look, lens) in looks.items():
        if every or name in wanted:
            last = LENGTHS[name] * (7 / 8 if name in ('prowl', 'charge') else 1)
            tiles = []
            for i in range(8):
                scene.frame_set(marks[name] + round(last * i / 7))
                tiles.append(picture(eye, look, lens, 330, 370, 5))
            save(tiles, name, 4)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{NAME}.blend'), compress=True)


chosen = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
if 'none' not in chosen:
    pictures(chosen)
