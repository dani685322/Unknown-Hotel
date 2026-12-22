"""The Porter (file and node key: porter). An original creature: a hotel porter who collects unclaimed luggage.
Whoever stands still, or hides in a wardrobe, counts as luggage. His face is a leather luggage label with one glowing eyelet.

    blender --background --factory-startup --python blender/porter.py -- [pictures]

`pictures` is any of: views walk notice rush grab banish close all none (default: all).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler
import moves

NAME = 'porter'
start(23)
rnd = random.Random(23)

BASE = {'cloth': '#efe4d2', 'leather': '#e8c898', 'brass': '#e8b862'}
CLOTH = material('cloth', BASE['cloth'], 0.92)          # uniform, gloves, the guest's coat: everything woven is painted on this
LEATHER = material('leather', BASE['leather'], 0.50)    # head, label, cap, shoes, trunks, hatbox, carpet
BRASS = material('brass', BASE['brass'], 0.32, 0.45)
GLOW = material('glow-eyelet', '#8a4a10', 0.4, emit='#f08a1e')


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


def frames(pts, ref=(1, 0, 0)):
    """(centre, along, side, up) at every point; `side` stays close to `ref`."""
    out = []
    for i, p in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector(ref)
        side = (side - along * side.dot(along)).normalized()
        out.append((p, along, side, along.cross(side)))
    return out


def sweep(name, mat, pts, radius, color, sides=12, ref=(1, 0, 0), caps=(True, True), holes=(), jag=0.0):
    """Cloth or leather round a path. radius(t, a) gives (width, depth), color(t, a, co) a tint; a = 0 is `ref`."""
    bm = bmesh.new()
    rings, colors = [], []
    frame = frames(pts, ref)
    for i, (c, along, side, up) in enumerate(frame):
        t = i / (len(pts) - 1)
        ring = []
        for k in range(sides):
            a = k / sides * math.tau
            rx, ry = radius(t, a)
            p = c + side * math.cos(a) * rx + up * math.sin(a) * ry
            if jag and i == len(pts) - 1:
                p += along * rnd.uniform(-jag, jag)
            ring.append(bm.verts.new(p))
            colors.append(color(t, a, p))
        rings.append(ring)
    for i, (low, high) in enumerate(zip(rings, rings[1:])):
        for k in range(sides):
            if (i, k) not in holes:
                j = (k + 1) % sides
                bm.faces.new((low[k], low[j], high[j], high[k]))
    if caps[0]:
        bm.faces.new(list(reversed(rings[0])))
    if caps[1]:
        bm.faces.new(rings[-1])
    obj = add(name, bm, mat)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def dye(obj, color, mat=None, vary=0.0, scale=14):
    """One colour, a little uneven."""
    c = hue(color, mat or obj.data.materials[0])
    return paint(obj, lambda co, n: tuple(x * (1 - vary * (0.5 + noise.noise(co * scale))) for x in c))


def crate(name, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.012, cuts=3, mat=LEATHER):
    """A box with rounded edges and enough points on its sides to take paint and shadow."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > bevel * 3], cuts=cuts, use_grid_fill=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(add(name, bm, mat), loc, rot)


def spin(name, mat, profile, sides=24, loc=(0, 0, 0), rot=(0, 0, 0)):
    """`lathe` with its outside always outside."""
    obj = lathe(name, mat, profile, sides)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if sum((f.calc_center_median() - Vector((0, 0, sum(z for _, z in profile) / len(profile)))).dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return place(obj, loc, rot)


def ribbon(name, mat, pairs, color):
    """A flat band through pairs of points."""
    bm = bmesh.new()
    rows_ = [[bm.verts.new(p) for p in pair] for pair in pairs]
    for a, b in zip(rows_, rows_[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    return paint(add(name, bm, mat), color)


def moth_holes(target, spots, mat=None):
    """Frayed holes in finished cloth: a pale torn edge round darkness. spots = [(point outside the cloth, middle of the body, size)]."""
    mat = mat or CLOTH
    tree = BVHTree.FromPolygons([v.co.copy() for v in target.data.vertices], [list(p.vertices) for p in target.data.polygons])
    out = []
    for outside, middle, size in spots:
        outside, middle = Vector(outside), Vector(middle)
        way = (middle - outside).normalized()
        at, normal, _, _ = tree.ray_cast(outside, way)
        if at is None:
            continue
        if normal.dot(way) > 0:
            normal = -normal
        side = normal.orthogonal().normalized()
        up = normal.cross(side)
        bm = bmesh.new()
        count, start_ = 8, rnd.uniform(0, 6)
        rings, colors = [], []
        for ring, (k, out_) in enumerate(((1.0, 0.0010), (0.80, 0.0050), (0.66, 0.0016))):
            row = []
            for i in range(count):
                a = i / count * math.tau
                r = size * k * (1 + 0.30 * math.sin(a * 2 + start_) + 0.20 * math.sin(a * 3 + start_ * 2) + (rnd.uniform(-0.16, 0.16) if ring else 0))
                q = at + (side * math.cos(a) * 0.8 + up * math.sin(a) * 1.15) * r
                hit = tree.ray_cast(q + normal * 0.05, -normal, 0.12)[0] or q
                row.append(bm.verts.new(hit + normal * out_))
                colors.append((mix(WINE, WINE_DARK, 0.4), mix(WINE_PALE, WINE, 0.25), VOID)[ring])
            rings.append(row)
        for a, b in zip(rings, rings[1:]):
            for i in range(count):
                bm.faces.new((a[i], a[(i + 1) % count], b[(i + 1) % count], b[i]))
        inner = [bm.verts.new(v.co - normal * 0.0002) for v in rings[2]]
        colors += [VOID] * count
        bm.faces.new(inner)
        bm.normal_update()
        for f in list(bm.faces):
            if f.normal.dot(normal) < 0:
                f.normal_flip()
        patch = add('moth', bm, mat)
        it = iter(colors)
        out.append(paint(patch, lambda co, n: next(it)))
    return out


def sheet(name, grid, lengths, color, thick=0.007, holes=()):
    """Moth-eaten cloth from columns of points; column u keeps lengths[u] rows and ends in a torn point."""
    bm = bmesh.new()
    verts = {}

    def at(u, v):
        if (u, v) not in verts:
            verts[u, v] = bm.verts.new(grid[u][v])
        return verts[u, v]
    for u in range(len(grid) - 1):
        n = min(lengths[u], len(grid[0]) - 1)
        for v in range(n):
            if (u, v) in holes:
                continue
            if v == n - 1:
                tip = bm.verts.new(Vector(grid[u][v + 1]).lerp(Vector(grid[u + 1][v + 1]), rnd.uniform(0.15, 0.85)) + Vector((0, 0, rnd.uniform(-0.03, 0.03))))
                bm.faces.new((at(u, v), tip, at(u + 1, v)))
            else:
                bm.faces.new((at(u, v), at(u, v + 1), at(u + 1, v + 1), at(u + 1, v)))
    obj = add(name, bm, CLOTH)
    solid = obj.modifiers.new('solid', 'SOLIDIFY')
    solid.thickness, solid.offset = thick, 0
    apply_modifiers(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return paint(obj, color)


def strand(points, radii, mat=CLOTH, steps=4, sides=7):
    last = len(radii) - 1

    def size(t):
        i = min(int(t * last), last - 1)
        return lerp(radii[i], radii[i + 1], t * last - i)
    return tube('strand', mat, curve(points, steps), size, sides)


WINE, WINE_DARK, WINE_PALE = hue('#96243a', CLOTH), hue('#4a0f1c', CLOTH), hue('#b8707a', CLOTH)
SLATE, SLATE_DARK = hue('#4a2028', CLOTH), hue('#22101a', CLOTH)
GOLD, GOLD_DARK = hue('#d9a13c', CLOTH), hue('#7d5420', CLOTH)
VOID = hue('#0b0708', CLOTH)
IVORY, GRIME = hue('#ece2cd', CLOTH), hue('#7d6d5c', CLOTH)


def wine(co, dark=0.35, moth=0.5):
    """Burgundy cloth: bleached on the ridges, darker in the folds, with pale worn spots."""
    v = noise.fractal(Vector((co.x * 9, co.y * 9, co.z * 4)), 1, 2, 3)
    c = mix(WINE, WINE_DARK, dark + 0.9 * v)
    return mix(c, WINE_PALE, moth * ease(noise.noise(co * 19), 0.22, 0.5))


def trouser(co):
    v = noise.fractal(Vector((co.x * 9, co.y * 9, co.z * 3)), 1, 2, 3)
    return mix(SLATE, SLATE_DARK, 0.4 + 0.9 * v)


def glove_paint(obj, tips=()):
    """Ivory cotton gone grey where it has touched things."""
    spots = [(Vector(p), r) for p, r in tips]

    def shade(co, n):
        c = mix(IVORY, GRIME, 0.18 + 0.9 * noise.fractal(co * 16, 1, 2, 3))
        for p, r in spots:
            c = mix(c, GRIME, 0.8 * (1 - ease((co - p).length, r * 0.3, r)))
        return c
    return paint(obj, shade)


# ================================================================ the trolley
DX, YR, YF = 0.28, -0.04, -0.98
MID = (YR + YF) / 2
RAIL, APEX = 1.22, 1.86
R_WHEEL = 0.0882


def dome(x, y, z):
    """A point on the rib that rises from (x, y) on the rail to the top of the cage, at height z."""
    k = 1 - math.sqrt(max(0, 1 - ((z - RAIL) / (APEX - RAIL)) ** 2))
    return Vector((lerp(x, 0, k), lerp(y, MID, k), z))


def rib(x, y, foot=None):
    pts = [Vector((x, y, foot)), Vector((x, y, (foot + RAIL) / 2))] if foot else []
    return pts + [dome(x, y, RAIL + (APEX - RAIL) * math.sin(k / 8 * math.pi / 2)) for k in range(9)]


def loop_at(z, out=0.0, corner=0.07, n=5):
    """A rounded rectangle round the deck."""
    pts = []
    for cx, cy, a0 in ((DX, YR, 0), (-DX, YR, 90), (-DX, YF, 180), (DX, YF, 270)):
        ox, oy = cx - math.copysign(corner, cx), cy - (corner if cy == YR else -corner)
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            pts.append((ox + math.cos(a) * (corner + out), oy + math.sin(a) * (corner + out), z))
    return pts


frame = []
for x in (-DX, DX):
    for y in (YR, YF):
        frame.append(tube('post', BRASS, rib(x * 0.985, y - math.copysign(0.008, y - MID), 0.26), 0.0135, 6))
        frame.append(spin('foot', BRASS, [(0.030, 0), (0.030, 0.012), (0.018, 0.024), (0.018, 0.05), (0.012, 0.052)], 6, (x * 0.985, y - math.copysign(0.008, y - MID), 0.272)))
for x, y in ((DX, MID), (-DX, MID), (0, YR), (0, YF), (DX, lerp(MID, YF, 0.52)), (-DX, lerp(MID, YF, 0.52)), (DX, lerp(MID, YR, 0.52)), (-DX, lerp(MID, YR, 0.52))):
    frame.append(tube('rib', BRASS, rib(x, y), 0.0065, 4, cap=False))
frame.append(tube('rail', BRASS, loop_at(RAIL, n=4), 0.0105, 5, closed=True))
frame.append(tube('guard', BRASS, loop_at(0.40, n=4), 0.0080, 4, closed=True))
frame.append(tube('rim', BRASS, loop_at(0.245, 0.015, n=4), 0.020, 6, closed=True))
frame.append(lathe('finial', BRASS, [(0.001, -0.035), (0.030, -0.030), (0.046, -0.012), (0.040, 0.006), (0.016, 0.018), (0.013, 0.032), (0.028, 0.050), (0.030, 0.068), (0.016, 0.088), (0.001, 0.118)], 9, (0, MID, APEX)))
hang = 1.62
frame.append(tube('hanging rail', BRASS, [dome(0, YF, hang), (0, MID, hang + 0.004), dome(0, YR, hang)], 0.0085, 6))
# the push bar, worn bright where he holds it
BAR_Y, BAR_Z = 0.14, 1.44
bar = curve([(-DX + 0.004, YR - 0.01, 1.27), (-DX - 0.012, 0.03, 1.345), (-DX - 0.004, 0.115, 1.425), (-DX + 0.045, BAR_Y, BAR_Z), (-0.1, BAR_Y, BAR_Z), (0.1, BAR_Y, BAR_Z), (DX - 0.045, BAR_Y, BAR_Z), (DX + 0.004, 0.115, 1.425), (DX + 0.012, 0.03, 1.345), (DX - 0.004, YR - 0.01, 1.27)], 2)
frame.append(tube('bar', BRASS, bar, 0.0135, 6))
for f in frame:
    old, bright = hue('#6b451c', BRASS), hue('#f4c878', BRASS)
    paint(f, lambda co, n: mix(bright, old, 0.35 + 0.95 * noise.fractal(co * 7, 1, 2, 3) - 0.5 * (co.z > 1.40 and co.y > 0.1)))
FORKS = [(-0.235, YF + 0.10), (0.235, YF + 0.10), (-0.235, YR - 0.10), (0.235, YR - 0.10)]
for x, y in FORKS:
    parts = [cone('stem', BRASS, 0.018, 0.018, 0.05, (x, y, 0.212), sides=6)]
    parts.append(box('crown', BRASS, (0.066, 0.040, 0.010), (x, y, 0.186)))
    for s in (-1, 1):
        parts.append(box('fork', BRASS, (0.006, 0.026, 0.112), (x + s * 0.030, y, 0.134)))
    parts.append(cone('axle', BRASS, 0.008, 0.008, 0.074, (x, y, R_WHEEL), (0, 90, 0), 5))
    for p in parts:
        dye(p, '#8a6430', vary=0.5)
    frame += parts

cargo = []
# the carpet deck: burgundy with a paler border
deck = crate('deck', (2 * DX + 0.01, YR - YF + 0.01, 0.036), (0, MID, 0.254), cuts=3, bevel=0.008)


def carpet(co, n):
    edge = min(DX - abs(co.x), co.y - YF, YR - co.y)
    c = mix(hue('#8e2034', LEATHER), hue('#3d0c18', LEATHER), 0.4 + 0.9 * noise.fractal(co * 11, 1, 2, 3))
    return mix(hue('#b98a45', LEATHER), c, ease(abs(edge - 0.045), 0.0, 0.03))


cargo.append(paint(deck, carpet))


def leathery(obj, color, dark, scuff='#d8b48a', scale=7):
    a, b, c = hue(color, LEATHER), hue(dark, LEATHER), hue(scuff, LEATHER)

    def shade(co, n):
        v = noise.fractal(co * scale, 1, 2, 3)
        return mix(mix(a, b, 0.35 + v), c, 0.55 * ease(noise.noise(co * 21 + Vector((3, 1, 0))), 0.25, 0.6))
    return paint(obj, shade)


def tag(at, size=0.05, rot=(0, 0, 0), string=None):
    """A small luggage tag on a thread."""
    w, h = size * 0.55, size
    bm = bmesh.new()
    outline = [(-w * 0.45, 0), (-w, -h * 0.28), (-w, -h * 1.5), (w, -h * 1.5), (w, -h * 0.28), (w * 0.45, 0)]
    front = [bm.verts.new((x, -0.002, z)) for x, z in outline]
    back = [bm.verts.new((x, 0.002, z)) for x, z in outline]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = [dye(place(add('tag', bm, LEATHER, False), at, rot), '#e2c794', vary=0.4)]
    if string:
        out.append(dye(tube('thread', LEATHER, [string, Vector(string).lerp(Vector(at), 0.5) + Vector((0, 0, -0.008)), at], 0.0018, 3), '#cdb58c'))
    return out


def trunk(size, loc, colors, straps=(), gape=0.0, lid=0.075, turn=0.0, cuts=3):
    """A travelling trunk: body, lid (open by `gape` degrees at the front), straps, lock and brass corners."""
    w, d, h = size
    low = h - lid
    body = leathery(crate('trunk', (w, d, low), (0, 0, low / 2), cuts=cuts), *colors)
    top = leathery(crate('lid', (w + 0.012, d + 0.012, lid), (0, 0, lid / 2 + 0.003), cuts=cuts), *colors)
    pieces, metal = [body], []
    lids, lid_metal = [top], []
    for x in straps:
        pieces.append(leathery(crate('strap', (0.034, d + 0.012, low + 0.004), (x, 0, low / 2), cuts=0, bevel=0.003), '#5d3820', '#2c180c'))
        lids.append(leathery(crate('strap', (0.034, d + 0.024, lid + 0.010), (x, 0, lid / 2 + 0.002), cuts=0, bevel=0.003), '#5d3820', '#2c180c'))
        metal.append(box('buckle', BRASS, (0.044, 0.010, 0.030), (x, -d / 2 - 0.008, low * 0.72)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            metal.append(box('corner', BRASS, (0.046, 0.046, 0.046), (sx * (w / 2 - 0.019), sy * (d / 2 - 0.019), 0.020), ))
            lid_metal.append(box('corner', BRASS, (0.048, 0.048, 0.040), (sx * (w / 2 - 0.014), sy * (d / 2 - 0.014), lid - 0.016), ))
    metal.append(box('lock', BRASS, (0.060, 0.008, 0.060), (0, -d / 2 - 0.003, low - 0.040)))
    lid_metal.append(box('hasp', BRASS, (0.030, 0.008, 0.045), (0, -d / 2 - 0.010, 0.018)))
    # the gap under a lid that does not quite close
    pieces.append(dye(box('dark', LEATHER, (w - 0.03, d - 0.03, 0.01), (0, 0, low - 0.002)), '#0a0605'))
    hinge = Matrix.Translation((0, d / 2, low)) @ Matrix.Rotation(math.radians(-gape), 4, 'X') @ Matrix.Translation((0, -d / 2, 0))
    for o in lids + lid_metal:
        o.data.transform(hinge)
    where = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    for o in pieces + metal + lids + lid_metal:
        o.data.transform(where)
    for o in metal + lid_metal:
        dye(o, '#b98a48', vary=0.6)
    for o in pieces + lids:
        sharpen(o, 40)
    return pieces + lids, metal + lid_metal, where, where @ hinge


def shoe(length, width, color, dark, spats=False, faces=300):
    """A pointed shoe with its ankle joint above the origin, toe towards -Y, sole at z = 0, toe lifted a little."""
    k = length / 0.34
    parts = [ball('heel', LEATHER, (0, 0.035 * k, 0.045 * k), (width * 0.80, 0.050 * k, 0.048 * k), 2),
             ball('waist', LEATHER, (0, -0.030 * k, 0.050 * k), (width * 0.78, 0.085 * k, 0.050 * k), 2),
             ball('ball', LEATHER, (0, -0.125 * k, 0.034 * k), (width, 0.085 * k, 0.036 * k), 2),
             tube('toe', LEATHER, [(0, -0.11 * k, 0.032 * k), (0, -0.18 * k, 0.029 * k), (0, -0.235 * k, 0.034 * k), (0, -0.272 * k, 0.047 * k)], lambda t: lerp(width * 0.86, 0.012 * k, t ** 1.3), 8),
             tube('top', LEATHER, [(0, 0.012 * k, 0.05 * k), (0, 0.010 * k, 0.115 * k)], width * 0.82, 8)]
    for v in parts[3].data.vertices:
        v.co.z = lerp(v.co.z, 0.034 * k, 0.35)
    obj = fuse(parts, 'shoe', 0.0105 * k, 2, faces)
    a, b, white, grey = hue(color, LEATHER), hue(dark, LEATHER), hue('#e8dcc4', LEATHER), hue('#7f705c', LEATHER)
    for v in obj.data.vertices:
        spring = max(0, -v.co.y / k - 0.19) ** 1.4 * 1.1 * k
        v.co.z = max(v.co.z, spring)

    def shade(co, n):
        y, z = co.y / k, co.z / k
        c = mix(a, b, 0.3 + noise.fractal(co * 18, 1, 2, 3))
        if z < 0.014 + max(0, -y - 0.19) * 0.4:
            return b
        if spats:
            c = mix(c, mix(white, grey, 0.35 + 0.9 * noise.fractal(co * 13, 1, 2, 3)), ease(z - 0.042 - max(0, -y - 0.01) * 0.42, 0.0, 0.010))
        return c
    return paint(obj, shade)


# the trunk in front, with somebody still in it
front_trunk, metal, where, where_lid = trunk((0.47, 0.42, 0.355), (0, -0.735, 0.272), ('#6d3a22', '#2f170d'), straps=(-0.155, 0.155), gape=7.0)
cargo += front_trunk
frame += metal
tips = []
for i, x in enumerate((-0.072, -0.040, -0.006, 0.024)):  # four fingertips of a glove, holding the lid from inside
    long = (0.020, 0.030, 0.027, 0.014)[i]
    y = -0.21
    tips.append(tube('fingertip', LEATHER, curve([(x, y + 0.055, 0.268), (x, y + 0.004, 0.300), (x + 0.002, y - 0.020, 0.290), (x + 0.004, y - 0.023, 0.274 - long)], 2), lambda t: 0.0130 * (1 - 0.35 * t ** 4), 6))
for t in tips:
    dye(t, '#efe4cc', vary=0.35)
    t.data.transform(where)
cargo += tips

# a pair of shoes on its lid, side by side, under a coat with nobody in it
for s in (-1, 1):
    pair = shoe(0.245, 0.034, '#a8713f', '#3c2212', faces=230)
    pair.data.transform(where_lid @ Matrix.Translation((0.052 * s, 0.03, 0.078)) @ Matrix.Rotation(math.radians(4 * s), 4, 'Z'))
    cargo.append(pair)

rear_trunk, metal, _, _ = trunk((0.46, 0.36, 0.34), (0.0, -0.29, 0.272), ('#3f4a38', '#171c15', '#a8a888'), straps=(0.0,), cuts=2)
cargo += rear_trunk
frame += metal

# hatbox: faded stripes, a lid, a bow of string
HB = Vector((-0.085, -0.29, 0.615))
hat = spin('hatbox', LEATHER, [(0.132, 0), (0.135, 0.06), (0.134, 0.125), (0.142, 0.126), (0.143, 0.165), (0.134, 0.171), (0.001, 0.178)], 20, HB)


def stripes(co, n):
    a = math.atan2(co.y - HB.y, co.x - HB.x)
    c = hue('#d9c6a4', LEATHER) if int((a + 9) / math.tau * 10) % 2 else hue('#7a2434', LEATHER)
    if co.z > HB.z + 0.1255:
        c = hue('#8a2c3c', LEATHER)
    return mix(c, hue('#4a3626', LEATHER), 0.25 + 0.9 * noise.fractal(co * 12, 1, 2, 3))


cargo.append(sharpen(paint(hat, stripes), 50))
cargo.append(dye(tube('string', LEATHER, [HB + Vector((0.147 * math.cos(a), 0, 0.085 + 0.096 * math.sin(a))) for a in (k / 10 * math.pi - 0.2 for k in range(11))], 0.004, 4), '#d8c49a'))
# a small case standing on its edge, and an umbrella nobody will need
case = leathery(crate('case', (0.105, 0.30, 0.215), (0.158, -0.29, 0.722), (0, -4, 0), cuts=2), '#a56a35', '#4a2a14')
cargo += [sharpen(case, 40)]
for y in (-0.36, -0.22):
    cargo.append(leathery(crate('strap', (0.112, 0.022, 0.222), (0.158, y, 0.722), (0, -4, 0), cuts=0, bevel=0.003), '#4a2a18', '#1d0f08'))
cargo.append(leathery(tube('handle', LEATHER, curve([(0.151, -0.335, 0.826), (0.149, -0.32, 0.862), (0.149, -0.26, 0.862), (0.151, -0.245, 0.826)], 2), 0.007, 4), '#4a2a18', '#1d0f08'))
stick = [Vector((-0.235, -0.10, 0.28)), Vector((-0.238, -0.075, 0.70)), Vector((-0.243, -0.05, 1.12))]
cargo.append(dye(tube('umbrella', LEATHER, even(stick, 7), lambda t: 0.005 + 0.019 * math.sin(math.pi * clamp(t * 1.08) ** 0.8) ** 0.7 * (t < 0.93), 7), '#2a2b33', vary=0.4))
cargo.append(dye(tube('crook', LEATHER, curve([stick[2], (-0.244, -0.045, 1.175), (-0.244, -0.078, 1.215), (-0.244, -0.112, 1.185), (-0.244, -0.112, 1.155)], 2), 0.0085, 5), '#8a5a30', vary=0.3))
cargo += tag((0.10, -0.957, 0.505), 0.042, (0, 14, 0), (0.0, -0.962, 0.555)) + tag((HB.x + 0.05, HB.y - 0.147, HB.z + 0.095), 0.038, (0, -10, 0), (HB.x, HB.y - 0.144, HB.z + 0.14))


# ---------------------------------------------------------------- the guest's coat: buttoned, standing, empty
COAT = Vector((0, -0.735, hang))
BLUE, BLUE_DARK, BLUE_PALE = hue('#6a8290', CLOTH), hue('#26323c', CLOTH), hue('#a9b6b8', CLOTH)


def tweed(co, dark=0.3):
    c = mix(BLUE, BLUE_DARK, dark + 0.9 * noise.fractal(Vector((co.x * 10, co.y * 10, co.z * 4)), 1, 2, 3))
    return mix(c, BLUE_PALE, 0.35 * ease(noise.noise(co * 40), 0.1, 0.5))


COAT_CUT = [(0, 0.062, 0.054), (0.045, 0.072, 0.060), (0.085, 0.120, 0.070), (0.125, 0.168, 0.078), (0.19, 0.176, 0.090), (0.40, 0.162, 0.106), (0.56, 0.136, 0.094), (0.75, 0.165, 0.112), (1, 0.205, 0.135)]


def coat_fold(t, a):
    rx, ry = table(COAT_CUT, t)
    f = 1 + 0.10 * ease(t, 0.5, 1) * math.sin(a * 6 + 1) + 0.02 * math.sin(a * 4 + t * 22)
    return rx * f, ry * f


coat_path = [Vector((0, -0.735, lerp(1.485, 0.80, t))) for t in (0, 0.045, 0.085, 0.125, 0.19, 0.27, 0.36, 0.45, 0.54, 0.63, 0.73, 0.82, 0.91, 1)]
guest = [sweep('coat', CLOTH, coat_path, lambda t, a: coat_fold((1.485 - coat_path[round(t * 13)].z) / 0.685, a), lambda t, a, co: tweed(co), 18, caps=(True, False), jag=0.012)]
paint(guest[0], lambda co, n: VOID if co.z > 1.483 else 1.0)
# the collar still stands up round a neck that is not there
standing_ = [Vector((0, -0.738, 1.452)), Vector((0, -0.732, 1.500)), Vector((0, -0.722, 1.545))]
VELVET = hue('#3a2732', CLOTH)
guest.append(sweep('collar', CLOTH, standing_, lambda t, a: ((0.074, 0.066), (0.082, 0.074), (0.094, 0.086))[round(t * 2)], lambda t, a, co: mix(VELVET, BLUE_PALE, 0.35 * (t > 0.9)), 14, caps=(False, False), holes={(1, 3), (0, 3)}))
guest.append(sweep('collar inside', CLOTH, standing_[::-1], lambda t, a: ((0.090, 0.082), (0.078, 0.070), (0.02, 0.02))[round(t * 2)], lambda t, a, co: mix(VOID, VELVET, 0.6 * (t < 0.1)), 14, caps=(False, False)))
guest[-1].data.flip_normals()
guest.append(sweep('hem', CLOTH, [coat_path[-1] + Vector((0, 0, 0.012)), coat_path[-1] + Vector((0, 0, 0.016))], lambda t, a: (0.196, 0.126), lambda t, a, co: VOID, 14))


def coat_front(t, f, out):
    rx, ry = coat_fold(t, 1.5 * math.pi)
    # path runs downwards, so its `up` side is the front
    return Vector((math.sin(f) * (rx + out), -0.735 - math.cos(f) * (ry + out), lerp(1.485, 0.80, t)))


for s in (-1, 1):
    # sleeves that keep the shape of arms
    arm_path = even([(0.120 * s, -0.735, 1.398), (0.190 * s, -0.735, 1.335), (0.222 * s, -0.745, 1.17), (0.208 * s, -0.80, 0.985)], 9)
    guest.append(sweep('sleeve', CLOTH, arm_path, lambda t, a: (table([(0, 0.030), (0.12, 0.054), (0.3, 0.058), (1, 0.047)], t)[0] * (1 + 0.06 * math.sin(a * 3 + t * 20)),) * 2, lambda t, a, co: mix(tweed(co), VOID, 0.0 if t < 0.99 else 0.4), 9, ref=(0, 1, 0), caps=(True, False)))
    guest.append(sweep('dark', CLOTH, [arm_path[-1] + Vector((0, 0, 0.012)), arm_path[-1] + Vector((0, 0, 0.010))], lambda t, a: (0.043, 0.043), lambda t, a, co: VOID, 8, ref=(0, 1, 0)))
    grid = [[coat_front(t, s * lerp(0.10, wide, k), 0.012 + 0.006 * k) for t, wide in ((0.045, 1.5), (0.10, 1.25), (0.17, 0.95), (0.25, 0.72), (0.33, 0.45), (0.42, 0.12))] for k in (0, 0.5, 1)]
    guest.append(sheet('lapel', grid, [9, 9], lambda co, n: mix(tweed(co, 0.2), BLUE_PALE, 0.22), 0.007))
for t in (0.44, 0.56, 0.68):
    for f in (-0.30, 0.30):
        guest.append(dye(place(spin('button', CLOTH, [(0.015, -0.003), (0.015, 0.003), (0.001, 0.005)], 8), coat_front(t, f, 0.008), (90, 0, math.degrees(f))), '#c9a070'))
guest.append(dye(tube('edge', CLOTH, [coat_front(t, 0.52, 0.002) for t in (0.42, 0.55, 0.7, 0.85, 0.985)], 0.005, 4), '#22303a'))
guest.append(dye(tube('hook', CLOTH, curve([(0, -0.735, 1.44), (0, -0.735, 1.55), (0, -0.722, 1.585), (0, -0.722, 1.615), (0, -0.735, 1.632), (0, -0.752, 1.618), (0, -0.752, 1.60)], 1), 0.0050, 4), '#c79a4c'))
for o in tag((0.040, -0.862, 1.165), 0.044, (6, -8, 0), coat_front(0.44, 0.30, 0.014)):
    o.data.materials.clear()
    o.data.materials.append(CLOTH)
    guest.append(o)


# ---------------------------------------------------------------- wheels
def wheel():
    parts = [torus('tyre', BRASS, 0.0732, 0.0150, sides=16, tube_sides=6), cone('hub', BRASS, 0.018, 0.018, 0.040, sides=6)]
    for k in range(5):
        a = k / 5 * math.tau
        parts.append(tube('spoke', BRASS, [(math.cos(a) * 0.012, math.sin(a) * 0.012, 0), (math.cos(a) * 0.062, math.sin(a) * 0.062, 0)], 0.0058, 4))
    paint(parts[0], lambda co, n: hue('#1c1613', BRASS) if math.hypot(co.x, co.y) > 0.071 else hue('#b98440', BRASS))
    for p in parts[1:]:
        dye(p, '#d09a4a', vary=0.5, scale=30)
    obj = join(parts, 'wheel')
    return place(obj, rot=(0, 90, 0))


# ================================================================ the porter
# ---------------------------------------------------------------- jacket
SPINE = even([(0, 0.695, 1.375), (0, 0.745, 1.62), (0, 0.715, 1.90), (0, 0.560, 2.14), (0, 0.345, 2.285)], 27)
SPINE_F = frames(SPINE)
CUT = [(0, 0.128, 0.098), (0.06, 0.112, 0.086), (0.13, 0.098, 0.074), (0.30, 0.118, 0.094), (0.52, 0.158, 0.124), (0.70, 0.186, 0.130), (0.83, 0.172, 0.116), (0.93, 0.108, 0.088), (1, 0.070, 0.070)]


def jacket(t, a):
    rx, ry = table(CUT, t)
    crease = 0.045 * math.sin(a * 3 + t * 34) * (1 - ease(t, 0.15, 0.55)) + 0.034 * math.sin(a * 5 - t * 17 + 1.8 * math.sin(t * 9)) + 0.020 * math.sin(a * 2 + t * 52)
    return rx * (1 + crease), ry * (1 + crease)


def on_jacket(t, f, out=0.0):
    """f = angle from the middle of the front, positive to +X."""
    i = min(int(t * (len(SPINE) - 1)), len(SPINE) - 2)
    k = t * (len(SPINE) - 1) - i
    c, along, side, up = (x.lerp(y, k) for x, y in zip(SPINE_F[i], SPINE_F[i + 1]))
    rx, ry = jacket(t, 1.5 * math.pi + f)
    return c + side * math.sin(f) * (rx + out) - up * math.cos(f) * (ry + out)


COLS = 22
body = [sweep('jacket', CLOTH, SPINE, jacket, lambda t, a, co: mix(wine(co), hue('#1d1012', CLOTH), 1.0 if 0.125 < t < 0.165 else 0.55 * ease(0.10 - t, 0, 0.1)), COLS, caps=(True, False))]
eaten = [(0.44, 0.62, 0.019), (0.66, -0.55, 0.026), (0.62, -0.78, 0.012), (0.33, -0.50, 0.015), (0.80, 0.75, 0.017), (0.52, 1.5, 0.028), (0.30, 1.9, 0.022), (0.74, 2.5, 0.030), (0.50, -2.4, 0.026), (0.38, -1.6, 0.024)]
body += moth_holes(body[0], [(on_jacket(t, f, 0.12), on_jacket(t, f, -0.05), size) for t, f, size in eaten])
trim = []
rows = (0.27, 0.38, 0.49, 0.60, 0.71)
for i, t in enumerate(rows):
    f = lerp(0.42, 0.92, i / 4)
    trim.append(tube('braid', BRASS, [on_jacket(t + 0.012 * math.cos(x / f * math.pi), x, 0.004) for x in (lerp(-f, f, k / 8) for k in range(9))], 0.0050, 4))
    for s in (-1, 1):
        if (i, s) == (1, -1):
            continue  # one is gone
        p, q = on_jacket(t - 0.012, s * f, 0.004), on_jacket(t - 0.012, s * f, 0.05)
        b = spin('button', BRASS, [(0.0185, 0), (0.0185, 0.006), (0.011, 0.014), (0.001, 0.0165)], 8)
        b.data.transform(Matrix.Translation(p) @ (q - p).to_track_quat('Z', 'Y').to_matrix().to_4x4())
        trim.append(b)
trim.append(tube('piping', BRASS, [on_jacket(lerp(0.18, 0.965, k / 11), 0.0, 0.004) for k in range(12)], 0.0042, 4))
buckle = box('buckle', BRASS, (0.062, 0.012, 0.050), on_jacket(0.145, 0, 0.008), bevel=0.004, segments=1)
trim.append(buckle)
# stand collar with a gold edge
collar_path = even([(0, 0.400, 2.262), (0, 0.330, 2.300), (0, 0.262, 2.352)], 5)
body.append(sweep('collar', CLOTH, collar_path, lambda t, a: (lerp(0.080, 0.076, t), lerp(0.078, 0.074, t)), lambda t, a, co: mix(wine(co, 0.5), VOID, 0.0), 16, caps=(False, False)))
body.append(sweep('collar inside', CLOTH, [collar_path[4] - Vector((0, -0.02, 0.012)), collar_path[4] - Vector((0, -0.03, 0.020))], lambda t, a: (0.071, 0.069), lambda t, a, co: VOID, 12))
c, along, side, up = frames(collar_path)[-1]
trim.append(tube('collar edge', BRASS, [c + side * math.cos(a) * 0.0765 + up * math.sin(a) * 0.0745 for a in (k / 18 * math.tau for k in range(16))], 0.0055, 4, closed=True))

SHOULDER = {s: Vector((0.200 * s, 0.500, 2.150)) for s in (-1, 1)}
for s in (-1, 1):  # epaulettes with a fringe that has lost half its threads
    c = SHOULDER[s] + Vector((-0.012 * s, -0.035, 0.066))
    turn = Matrix.Translation(c) @ Matrix.Rotation(math.radians(14 * s), 4, 'Y') @ Matrix.Rotation(math.radians(24), 4, 'X')
    plate = spin('epaulette', BRASS, [(0.040, -0.010), (0.061, -0.006), (0.061, 0.004), (0.045, 0.011), (0.001, 0.013)], 12)
    place(plate, scale=(1.15, 0.86, 1))
    fringe = []
    for k in range(11):
        if rnd.random() < 0.22:
            continue
        a = lerp(-1.5, 1.5, k / 10) + (0 if s > 0 else math.pi)
        p = Vector((math.cos(a) * 0.068, math.sin(a) * 0.050, 0))
        fringe.append(tube('fringe', BRASS, [p, p + Vector((math.cos(a) * 0.012, math.sin(a) * 0.012, -0.022)), p + Vector((math.cos(a) * 0.014, math.sin(a) * 0.014, -rnd.uniform(0.045, 0.068)))], lambda t: 0.0074 * (1 - 0.35 * t), 3))
    for o in [plate, *fringe]:
        o.data.transform(turn)
        trim.append(o)
for t in trim:
    paint(t, lambda co, n: mix(hue('#f0c070', BRASS), hue('#7a5222', BRASS), 0.4 + 0.9 * noise.fractal(co * 13, 1, 2, 2)))

# ---------------------------------------------------------------- tails and hips (hang from the pelvis)
WAIST = Vector((0, 0.72, 1.485))
grid = []
TU, TV = 17, 10
for u in range(TU + 1):
    f = u / TU * 2 - 1
    a = f * 1.55  # from the middle of the back
    column = []
    for v in range(TV + 1):
        fall = v / TV
        z = lerp(1.500, 0.64, fall ** 1.08)
        rx, ry = 0.112 + 0.02 * ease(fall, 0, 0.2), 0.094 + 0.02 * ease(fall, 0, 0.2)
        p = Vector((math.sin(a) * rx * (1 + 0.95 * fall), 0.722 + math.cos(a) * ry * (1 + 0.7 * fall) + 0.17 * fall + 0.05 * math.sin(fall * 5) * fall, z))
        p.y += 0.030 * math.sin(f * 17) * ease(fall, 0, 0.7)
        p.x += math.copysign(0.05 * fall, f) if f else 0
        column.append(p + Vector([rnd.uniform(-0.004, 0.004) for _ in range(3)]))
    grid.append(column)
lengths = []
for u in range(TU):
    d = abs(u + 0.5 - TU / 2)
    lengths.append(max(3, round(lerp(10.6, 4.6, (d / 8.5) ** 2.2)) - rnd.choice((0, 0, 1, 1, 2))))
gaps = {(8, v) for v in range(3, 12)}


def tail_paint(co, n):
    if n.y < -0.25:
        return mix(hue('#5a4326', CLOTH), VOID, 0.45 + noise.noise(co * 9))
    return mix(wine(co, 0.42), hue('#2a1512', CLOTH), 0.75 * ease(1.05 - co.z, 0.0, 0.45))


tails = [sheet('tails', grid, lengths, tail_paint, 0.007, gaps)]
tails += moth_holes(tails[0], [((x, 1.6, z), (x * 0.6, 0.72, z + 0.10), size) for x, z, size in ((0.07, 1.30, 0.020), (-0.10, 1.16, 0.028), (-0.075, 1.09, 0.014), (0.11, 1.02, 0.030), (0.055, 0.93, 0.018), (-0.05, 0.92, 0.022), (-0.03, 1.36, 0.013))])
tails.append(paint(ball('hips', CLOTH, (0, 0.70, 1.405), (0.118, 0.092, 0.085), 1), lambda co, n: trouser(co)))

# ---------------------------------------------------------------- the ring of brass tags on his belt
TAGS = Vector((0.108, 0.655, 1.475))
RING = TAGS + Vector((0.014, -0.012, -0.040))
tags = [torus('ring', BRASS, 0.036, 0.0042, RING, (90, 0, 58), sides=12, tube_sides=3)]
for k in range(7):
    a = lerp(-0.95, 0.95, k / 6)
    w, h = (0.021, 0.070) if k % 3 else (0.026, 0.052)
    if k % 3:
        t = box('tag', BRASS, (2 * w, 0.0035, h), (0, 0, -h / 2 - 0.004))
    else:
        t = spin('disc', BRASS, [(0.001, -0.002), (w, -0.002), (w, 0.002), (0.001, 0.002)], 12, (0, 0, -w), (90, 0, 0))
    t.data.transform(Matrix.Translation(RING) @ Matrix.Rotation(math.radians(58), 4, 'Z') @ Matrix.Rotation(-a, 4, 'Y') @ Matrix.Translation((0, (k - 3) * 0.0062, -0.034)) @ Matrix.Rotation(rnd.uniform(-0.35, 0.35), 4, 'X'))
    tags.append(dye(t, ('#f2c471', '#c98f3f', '#e0ab55')[k % 3], vary=0.5, scale=30))
dye(tags[0], '#e8b862', vary=0.3)

# ---------------------------------------------------------------- head
NECK = Vector((0, 0.285, 2.318))
HEAD = Matrix.Translation((0, 0.030, 2.462)) @ Matrix.Rotation(math.radians(9), 4, 'X')
SKIN, SKIN_DARK, SKIN_PALE = hue('#8f5a35', LEATHER), hue('#3a1e10', LEATHER), hue('#c08a58', LEATHER)


def skull(z, a, out=0.0):
    """Surface of the head in its own space: a = 0 is the face (-Y)."""
    k = clamp((z + 0.195) / 0.375)
    r = math.sqrt(max(0, 1 - (2 * k - 1) ** 2)) ** 0.82
    wide, deep = lerp(0.080, 0.106, ease(k, 0.0, 0.62)), lerp(0.098, 0.130, ease(k, 0, 0.7))
    y = -math.cos(a) * (deep * r + out)
    return Vector((math.sin(a) * (wide * r + out), y + 0.018 * (1 - k), z))


bm = bmesh.new()
rings = []
for i in range(1, 13):
    z = -0.195 + 0.375 * (0.5 - 0.5 * math.cos(math.pi * i / 13))
    rings.append([bm.verts.new(skull(z, k / 20 * math.tau)) for k in range(20)])
low, high = bm.verts.new((0, 0.018, -0.195)), bm.verts.new((0, 0, 0.18))
for a, b in zip(rings, rings[1:]):
    for k in range(20):
        bm.faces.new((a[k], a[(k + 1) % 20], b[(k + 1) % 20], b[k]))
for k in range(20):
    bm.faces.new((low, rings[0][(k + 1) % 20], rings[0][k]))
    bm.faces.new((high, rings[-1][k], rings[-1][(k + 1) % 20]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
face = add('head', bm, LEATHER)


def hide(co, n):
    v = noise.fractal(co * 9, 1, 2, 3)
    c = mix(SKIN, SKIN_DARK, 0.30 + 0.8 * v)
    c = mix(c, SKIN_PALE, 0.5 * ease(noise.noise(co * 17), 0.15, 0.5))
    return mix(SKIN_DARK, c, ease(min(abs(abs(math.atan2(co.x, -co.y)) - 1.45), abs(co.x) * 9), 0.0, 0.14))


head = [paint(face, hide)]


def stitches(points, normals, size, color, every=1):
    out = []
    for i in range(0, len(points) - 1, every):
        p, q, n = points[i], points[i + 1], normals[i]
        along = (q - p).normalized()
        across = along.cross(n).normalized()
        o = box('stitch', LEATHER, (size, size * 0.24, size * 0.24))
        o.data.transform(Matrix.Translation(p) @ Matrix((across, along, n)).transposed().to_4x4())
        out.append(dye(o, color))
    return out


for s in (-1, 1):  # side seams, from the cap down past the jaw
    line = [skull(lerp(0.115, -0.165, k / 12), 1.45 * s, 0.002) for k in range(13)]
    head += stitches(line, [Vector((s, 0, 0))] * 13, 0.020, '#e2cfa4')
# the neck: two stitched tubes of leather, too thin
neck_world = even([(0, 0.415, 2.245), (0, 0.330, 2.298), (0, 0.205, 2.345), (0, 0.120, 2.352), (0, 0.062, 2.40)], 8)
neck = sweep('neck', LEATHER, neck_world, lambda t, a: (lerp(0.044, 0.050, ease(t, 0.6, 1)) * (1 + 0.05 * math.sin(t * 34)),) * 2, lambda t, a, co: hide(co * 1.3, None), 10)
neck.data.transform(HEAD.inverted())
head.append(neck)

# pillbox cap, a little crushed and worn at an angle
CAP = Matrix.Translation((0, 0.012, 0.088)) @ Matrix.Rotation(math.radians(-7), 4, 'Y') @ Matrix.Rotation(math.radians(-5), 4, 'X')
cap = spin('cap', LEATHER, [(0.100, -0.004), (0.1165, 0.0), (0.1175, 0.022), (0.1165, 0.060), (0.1205, 0.112), (0.1165, 0.121), (0.075, 0.127), (0.001, 0.122)], 22)
capred, capdark, cappale = hue('#9a2238', LEATHER), hue('#470d1a', LEATHER), hue('#b8707a', LEATHER)
for v in cap.data.vertices:
    v.co.y *= 1.12
    v.co += Vector((0, 0, -0.022)) * ease(noise.noise(v.co * 9 + Vector((2, 0, 0))), 0.05, 0.4) * ease(v.co.z, 0.05, 0.12)
paint(cap, lambda co, n: mix(mix(capred, capdark, 0.3 + 0.9 * noise.fractal(co * 11, 1, 2, 3)), cappale, 0.6 * ease(noise.noise(co * 24), 0.2, 0.45)))
capparts = [cap]
for z, r in ((0.016, 0.1185), (0.110, 0.1215)):
    capparts.append(dye(torus('braid', LEATHER, r, 0.0062, (0, 0, z), sides=20, tube_sides=3, scale=(1, 1.12, 1)), '#e9b650', vary=0.6))
capparts.append(dye(spin('button', LEATHER, [(0.018, 0), (0.014, 0.008), (0.001, 0.012)], 8, (0, 0, 0.122)), '#f0c060'))
badge = [spin('badge', LEATHER, [(0.027, 0), (0.025, 0.005), (0.018, 0.003), (0.011, 0.008), (0.001, 0.009)], 10, (0, -0.133, 0.066), (90, 0, 0))]
capparts += [dye(b, '#f4c869', vary=0.3) for b in badge]
for c in capparts:
    c.data.transform(CAP)
head += capparts

# chin strap: from the cap down the cheeks and under the chin, too tight
strap = []
for k in range(17):
    b = lerp(-1, 1, k / 16)
    z = lerp(-0.196, 0.105, abs(b) ** 1.5)
    strap.append(skull(max(z, -0.190), (1.02 if abs(b) > 0.02 else 0) * (1 if b >= 0 else -1), 0.0035))
strap[8] = Vector((0, -0.036, -0.199))
strap[7], strap[9] = Vector((-0.032, -0.038, -0.193)), Vector((0.032, -0.038, -0.193))
head.append(leathery(sweep('strap', LEATHER, strap, lambda t, a: (0.0125, 0.0042), lambda t, a, co: (1, 1, 1), 5, ref=(0, 1, 0)), '#2b1810', '#120906'))
head.append(dye(box('buckle', LEATHER, (0.007, 0.032, 0.026), skull(-0.085, 1.02, 0.007), (0, 0, 32)), '#f0c060'))
# string: from the eyelet up round the head, under the cap
HANG = Vector((0, -0.150, 0.066))
for s in (-1, 1):
    pts = [HANG + Vector((0.006 * s, 0.002, 0.006))] + [skull(z, a * s, 0.004) for z, a in ((0.080, 0.42), (0.088, 0.85), (0.092, 1.3), (0.094, 1.8), (0.095, 2.4), (0.095, 3.1))]
    head.append(dye(tube('string', LEATHER, curve(pts, 2), 0.0046, 3), '#dcc79a', vary=0.3))

# ---------------------------------------------------------------- the seam behind the label: closed now, but it opens
def lens(k):
    return math.sin(math.pi * k) ** 0.75


SEAM_TOP, SEAM_LOW = 0.045, -0.165
SEAM = HEAD @ Vector((0, -0.10, -0.06))
seam = []
bm = bmesh.new()
rows_ = []
for i in range(15):
    k = i / 14
    p = skull(lerp(SEAM_TOP, SEAM_LOW, k), 0, 0.0035)
    w = 0.0075 * lens(k) + 0.0004
    rows_.append([bm.verts.new(p + Vector((x * w, 0.0, 0))) for x in (-1, 0, 1)])
for a, b in zip(rows_, rows_[1:]):
    for j in range(2):
        bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
hole = add('hole', bm, LEATHER)
seam.append(dye(hole, '#050202'))
for s in (-1, 1):  # lips of thick cut leather
    pts = [skull(lerp(SEAM_TOP + 0.012, SEAM_LOW - 0.010, k / 11), 0, 0.001) + Vector((s * (0.0095 * lens(k / 11) + 0.0012), 0, 0)) for k in range(12)]
    lip = sweep('lip', LEATHER, pts, lambda t, a: (0.0034 + 0.001 * lens(t), 0.0095), lambda t, a, co: (1, 1, 1), 5)
    seam.append(leathery(lip, '#b27a4c', '#6b3a20', '#d9ab7a', 24))
for i in range(9):  # threads across it: they stretch when it opens; two have already given way
    k = lerp(0.08, 0.92, i / 8) + rnd.uniform(-0.02, 0.02)
    c = skull(lerp(SEAM_TOP, SEAM_LOW, k), 0, 0.012)
    w = 0.0135 * (0.5 + 0.5 * lens(k))
    tilt = rnd.uniform(-0.011, 0.011)
    pts = [c + Vector((-w, 0.008, -tilt)), c + Vector((-w * 0.5, 0, -tilt * 0.5)), c + Vector((w * 0.5, 0, tilt * 0.5)), c + Vector((w, 0.008, tilt))]
    if i in (3, 6):
        pts = pts[:2] + [c + Vector((-w * 0.15, -0.004, -0.022))]
        pts = [Vector((p.x * (1 if i == 3 else -1), p.y, p.z)) for p in pts]
    seam.append(dye(tube('thread', LEATHER, pts, 0.0026 + 0.0008 * rnd.random(), 3), '#e8d8b0', vary=0.3))

# ---------------------------------------------------------------- the label
LW, LTOP, LLOW = 0.116, 0.052, -0.290


def label_y(x, z):
    """How the old leather has curled: hollow over the face, the lower edge lifting."""
    k = clamp((0.05 - z) / 0.34)
    return -0.015 + 0.034 * k - 0.026 * k ** 4 + 2.1 * x * x - 0.005 * math.sin(x * 26 + z * 17) * k


def label_half(z):
    return lerp(LW, 0.056, ease(z, 0.000, LTOP) ** 1.0) if z > 0 else LW * (1 + 0.02 * math.sin(z * 60))


label = []
bm = bmesh.new()
NX, NZ = 8, 11
faces_ = []
for side, thick in ((0, 0.0), (1, 0.008)):
    rows_ = []
    for i in range(NZ + 1):
        z = lerp(LTOP, LLOW, i / NZ)
        half = label_half(z)
        row = []
        for j in range(NX + 1):
            x = lerp(-half, half, j / NX)
            zz = z + (0.006 * math.sin(x * 41 + 1) if i == NZ else 0)
            if i == NZ and j == NX:
                x, zz = x - 0.014, zz + 0.026  # a corner that has been bitten off
            row.append(bm.verts.new((x, label_y(x, zz) + thick, zz)))
        rows_.append(row)
    faces_.append(rows_)
    for a, b in zip(rows_, rows_[1:]):
        for j in range(NX):
            quad = (a[j], b[j], b[j + 1], a[j + 1])
            bm.faces.new(quad if not side else tuple(reversed(quad)))
F_, B_ = faces_
rim = [(F_[0][j], B_[0][j]) for j in range(NX + 1)] + [(F_[i][NX], B_[i][NX]) for i in range(1, NZ + 1)] + [(F_[NZ][j], B_[NZ][j]) for j in range(NX - 1, -1, -1)] + [(F_[i][0], B_[i][0]) for i in range(NZ - 1, 0, -1)]
for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]):
    bm.faces.new((a, c, d, b))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
plate = add('label', bm, LEATHER)


def parchment(co, n):
    half = label_half(co.z)
    edge = min(half - abs(co.x), co.z - LLOW, (LTOP - co.z) * 1.0)
    v = noise.fractal(co * 11, 1, 2, 3)
    c = mix(hue('#e6c793', LEATHER), hue('#a87a46', LEATHER), 0.28 + 0.9 * v)
    c = mix(c, hue('#5c3518', LEATHER), 0.85 * (1 - ease(edge, 0.0, 0.024)))
    c = mix(c, hue('#6b3d1e', LEATHER), 0.8 * (1 - ease((co - Vector((0, -0.016, 0))).length, 0.030, 0.062)))
    return mix(c, hue('#4a2814', LEATHER), 0.55 * ease(noise.noise(co * 14 + Vector((7, 0, 2))), 0.25, 0.5))


label.append(sharpen(paint(plate, parchment), 55))


def ink(obj, color):
    """Lays flat letters and lines on the curled surface."""
    for v in obj.data.vertices:
        v.co.y = label_y(v.co.x, v.co.z) - 0.0032
    return dye(obj, color, LEATHER, vary=0.5, scale=60)


def letters(text, size, x, z, color, tilt=0.0, bold=0.0):
    data = bpy.data.curves.new('letters', 'FONT')
    data.body, data.size, data.resolution_u, data.align_x, data.offset = text, size, 1, 'CENTER', bold
    source = bpy.data.objects.new('letters', data)
    bpy.context.scene.collection.objects.link(source)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(source)
    mesh.materials.clear()
    mesh.materials.append(LEATHER)
    obj = bpy.data.objects.new('letters', mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.transform(Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(-tilt), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'X'))
    return ink(obj, color)


def rule(x1, x2, z, thick, color, n=6):
    bm = bmesh.new()
    top = [bm.verts.new((lerp(x1, x2, k / n), 0, z + thick / 2)) for k in range(n + 1)]
    low = [bm.verts.new((lerp(x1, x2, k / n), 0, z - thick / 2)) for k in range(n + 1)]
    for k in range(n):
        bm.faces.new((low[k], low[k + 1], top[k + 1], top[k]))
    obj = add('rule', bm, LEATHER)
    return ink(obj, color)


label.append(letters('LEFT BEHIND BY', 0.0165, 0.0, -0.108, '#4a2a18'))
label += [rule(-0.088, 0.088, -0.143, 0.0024, '#4a2a18'), rule(-0.088, 0.088, -0.262, 0.0024, '#4a2a18')]
for dx, dz in ((-0.0010, 0), (0.0010, 0.0008)):  # stamped twice, not quite in the same place
    label.append(letters('UNCLAIMED', 0.0345, 0.001 + dx, -0.206 + dz, '#97101f', tilt=9))
stamp = Matrix.Translation((0.001, 0, -0.195)) @ Matrix.Rotation(math.radians(-9), 4, 'Y')
for x1, x2, z1, z2 in ((-0.093, 0.093, 0.0205, 0.0235), (-0.093, 0.093, -0.0225, -0.0195), (-0.0945, -0.0915, -0.0225, 0.0235), (0.0915, 0.0945, -0.0225, 0.0235)):
    bm = bmesh.new()
    n = 5 if x2 - x1 > 0.1 else 1
    low, top = [[bm.verts.new(stamp @ Vector((lerp(x1, x2, k / n), 0, z))) for k in range(n + 1)] for z in (z1, z2)]
    for k in range(n):
        bm.faces.new((low[k], low[k + 1], top[k + 1], top[k]))
    label.append(ink(add('stamp', bm, LEATHER), '#97101f'))
dash = []  # the stitched edge
for s in (-1, 1):
    for k in range(11):
        z = lerp(-0.012, LLOW + 0.030, k / 10)
        dash.append(rule(s * (LW - 0.012) - 0.0013, s * (LW - 0.012) + 0.0013, z, 0.014, '#f0e2c0', 1))
label += dash
# eyelet: the one thing about him that looks at you
eyelet = lathe('eyelet', GLOW, [(0.0310, 0.000), (0.0300, 0.006), (0.0235, 0.0095), (0.0165, 0.0080), (0.0125, 0.000)], 16)
eyelet.data.transform(Matrix.Translation((0, -0.019, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
behind = lathe('eyelet back', GLOW, [(0.0270, 0.000), (0.0225, 0.0060), (0.0130, 0.0000)], 14)
behind.data.transform(Matrix.Translation((0, 0.0005, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
eyelet = join([eyelet, behind], 'eyelet')
label.append(dye(spin('pupil', LEATHER, [(0.0135, 0.0005), (0.001, 0.0012)], 8, (0, 0.0030, 0), (-90, 0, 0)), '#060302'))
label.append(dye(spin('pupil', LEATHER, [(0.0145, 0.0005), (0.001, 0.0015)], 10, (0, -0.017, 0), (90, 0, 0)), '#060302'))
knot = [tube('knot', LEATHER, curve([(0, -0.012, 0.002), (0.002, -0.031, 0.010), (0.001, -0.030, 0.030), (0.0, -0.012, 0.050), (0, 0.004, 0.030)], 2), 0.0044, 4)]
for s, l in ((-1, 0.060), (1, 0.085)):
    knot.append(tube('end', LEATHER, curve([(0.001, -0.031, 0.020), (0.018 * s, -0.036, 0.012), (0.036 * s, -0.036, -l * 0.55), (0.032 * s, -0.036, -l)], 2), 0.0036, 3))
label += [dye(k, '#dcc79a', vary=0.3) for k in knot]
place_label = HEAD @ Matrix.Translation(HANG)
LABEL = place_label @ Vector((0, -0.016, 0.0))
for o in [*label, eyelet]:
    o.data.transform(place_label)
for o in head + seam:
    o.data.transform(HEAD)

# ---------------------------------------------------------------- arms
ELBOW = {s: Vector((0.385 * s, 0.845, 1.715)) for s in (-1, 1)}
GRIP = {s: Vector((0.205 * s, BAR_Y, BAR_Z)) for s in (-1, 1)}
WRIST, HAND = {}, {}
for s in (-1, 1):
    wrist = GRIP[s] + Vector((0, 0.1, 0.05))
    for _ in range(12):
        ahead = (wrist - ELBOW[s]).normalized()
        side = (Vector((1, 0, 0)) - ahead * ahead.x).normalized()
        turn = Matrix((side, -ahead, side.cross(-ahead))).transposed()
        wrist = GRIP[s] - turn @ Vector((0, -0.112, -0.034))
    WRIST[s], HAND[s] = wrist, Matrix.Translation(wrist) @ turn.to_4x4()

FINGER_X = (-0.036, -0.0125, 0.0115, 0.034)
KNUCKLE = Vector((0, -0.118, 0.002))


def finger(x, bend, spread, long=1.0, r=0.0125):
    """One glove finger in the hand's own space; `bend` are the three angles below straight ahead."""
    p = Vector((x, KNUCKLE.y - 0.006 * (1 - abs(x) / 0.04), KNUCKLE.z))
    pts, side = [p], spread
    for angle, size in zip(bend, (0.098, 0.074, 0.056)):
        a = math.radians(angle)
        p = p + Vector((math.sin(side) * math.cos(a), -math.cos(side) * math.cos(a), -math.sin(a))) * size * long
        pts.append(p)
    parts = [strand([a, a.lerp(b, 0.5), b], [r1, r1 * 0.80, r2], steps=2) for a, b, r1, r2 in zip(pts, pts[1:], (r, r * 0.92, r * 0.80), (r * 0.94, r * 0.82, r * 0.52))]
    return parts + [ball('k', CLOTH, q, r * k, 1) for q, k in zip(pts, (1.20, 1.10, 0.98))], pts


def arm(s):
    sh, el, wr = SHOULDER[s], ELBOW[s], WRIST[s]
    path = [sh + Vector((0, 0, 0.050)), sh + Vector((0.030 * s, 0.01, 0.040)), sh.lerp(el, 0.12) + Vector((0.020 * s, 0, 0.018)), sh.lerp(el, 0.35), sh.lerp(el, 0.7), el]

    def puff(t, a):
        r = table([(0, 0.018), (0.07, 0.052), (0.18, 0.070), (0.34, 0.060), (0.55, 0.044), (0.85, 0.040), (1, 0.043)], t)[0]
        r *= 1 + 0.09 * math.sin(a * 3 + t * 17 + s) * (1 - 0.3 * t) + 0.05 * math.sin(t * 46 + a)
        return r, r
    upper = [sweep('sleeve', CLOTH, even(path, 16), puff, lambda t, a, co: wine(co), 11, ref=(0, 1, 0)),
             paint(ball('elbow', CLOTH, el, 0.0460, 1), lambda co, n: mix(wine(co, 0.5), WINE_PALE, 0.25))]
    upper += moth_holes(upper[0], [(sh.lerp(el, k) + Vector(way).normalized() * 0.12, sh.lerp(el, k), size) for k, way, size in (((0.55, (0.5 * s, -1, 0.3), 0.017), (0.38, (s, 0.6, 0.6), 0.021)) if s > 0 else ((0.42, (s, -0.8, 0.4), 0.022), (0.72, (0.6 * s, -0.4, 1), 0.014)))])
    fore_path = [el.lerp(wr, k * 0.93) for k in (0, 0.07, 0.15, 0.24, 0.33, 0.42, 0.51, 0.60, 0.69, 0.705, 0.75, 0.96, 1)]

    def fore(t, a):
        t = (0, 0.07, 0.15, 0.24, 0.33, 0.42, 0.51, 0.60, 0.69, 0.705, 0.75, 0.96, 1)[round(t * 12)]
        r = table([(0, 0.041), (0.12, 0.045), (0.45, 0.037), (0.70, 0.034), (0.705, 0.046), (0.74, 0.050), (0.98, 0.056), (1, 0.054)], t)[0]
        r *= 1 + (0.08 * math.sin(a * 3 + t * 21 + s) + 0.05 * math.sin(t * 44 + a)) * (t < 0.7)
        return r, r

    def cuff(t, a, co):
        if t > 0.72:
            return GOLD if t > 0.97 or t < 0.8 else mix(wine(co, 0.7), WINE_DARK, 0.4)
        return wine(co)
    lower = [sweep('forearm', CLOTH, fore_path, fore, cuff, 11, ref=(0, 1, 0)), paint(ball('elbow', CLOTH, el, 0.0460, 1), lambda co, n: mix(wine(co, 0.5), WINE_PALE, 0.25))]
    # the glove: palm, thumb and, on the hand that points, a first finger that never quite closes
    parts = [strand([(0, 0.075, 0), (0, 0.02, 0), (0, -0.03, 0.002)], [0.026, 0.023, 0.030], sides=9),
             ball('palm', CLOTH, (0, -0.066, 0.000), (0.046, 0.066, 0.0195), 3), ball('heel', CLOTH, (0, -0.030, -0.004), (0.034, 0.036, 0.021), 2)]
    for x in FINGER_X:
        parts.append(strand([(x * 0.55, -0.035, 0.006), (x * 0.9, -0.085, 0.009), (x, KNUCKLE.y, KNUCKLE.z)], [0.010, 0.012, 0.0135], sides=6))
    thumb = [Vector((-0.026 * s, -0.022, -0.004)), Vector((-0.062 * s, -0.064, -0.020)), Vector((-0.070 * s, -0.112, -0.050)), Vector((-0.052 * s, -0.146, -0.074))]
    parts += [strand([a, a.lerp(b, 0.5), b], [r1, r1 * 0.85, r2], steps=2) for a, b, r1, r2 in zip(thumb, thumb[1:], (0.019, 0.0145, 0.0130), (0.0150, 0.0130, 0.0075))]
    stains = [(HAND[s] @ thumb[3], 0.06)]
    order = FINGER_X if s < 0 else FINGER_X[::-1]  # little finger first, first finger last (next to the thumb)
    if s > 0:
        order = tuple(reversed(FINGER_X))
    curl = []
    for i, x in enumerate(order):
        fan = (x / 0.036) * 0.10
        long = (0.84, 1.0, 1.08, 1.02)[i]
        if s > 0 and i == 3:
            more, pts = finger(x, (6, 13, 22), fan * 0.7, 1.10, 0.0128)
            parts += more
            stains.append((HAND[s] @ pts[3], 0.10))
        else:
            more, pts = finger(x, (30 + 3 * i, 96 + 4 * rnd.uniform(-1, 1), 138), fan, long)
            curl += more
            stains.append((HAND[s] @ pts[3], 0.09))
    hand = fuse(parts, 'glove', 0.0062, 1, 580 if s < 0 else 740)
    fingers = fuse(curl, 'fingers', 0.0058, 1, 640 if s < 0 else 480)
    for o in (hand, fingers):
        o.data.transform(HAND[s])
        glove_paint(o, stains)
    darts = []
    for x in (-0.020, 0.0, 0.020):  # the three stitched lines on the back of a glove
        darts.append(dye(tube('dart', CLOTH, [Vector((x * 0.7, -0.040, 0.0205)), Vector((x, -0.068, 0.0215)), Vector((x * 1.1, -0.098, 0.0185))], 0.0020, 3), '#6f604e'))
    for d in darts:
        d.data.transform(HAND[s])
    return upper, [*lower, hand, *darts], [fingers]


# ---------------------------------------------------------------- legs
HIP = {s: Vector((0.076 * s, 0.700, 1.420)) for s in (-1, 1)}
KNEE = {s: Vector((0.112 * s, 0.452, 0.758)) for s in (-1, 1)}
ANKLE = {s: Vector((0.100 * s, 0.712, 0.100)) for s in (-1, 1)}


def leg(s):
    hip, knee, ankle = HIP[s], KNEE[s], ANKLE[s]

    def striped(t, a, co):
        return trouser(co)

    def braid(a, b, shape, lengths_):
        """The gold stripe down the outside of the leg."""
        pts = frames([a.lerp(b, k) for k in lengths_])
        rows_ = []
        for k, (c, along, side, up) in zip(lengths_, pts):
            pair = []
            for turn in (-0.16, 0.16):
                angle = (0 if s > 0 else math.pi) + turn
                r = max(shape(k, angle)[0], shape(k, angle + 0.3)[0] * 0.99, shape(k, angle - 0.3)[0] * 0.99) + 0.003
                pair.append(c + side * math.cos(angle) * r + up * math.sin(angle) * r)
            rows_.append(pair)
        return ribbon('stripe', CLOTH, rows_, lambda co, n: mix(GOLD, GOLD_DARK, 0.45 + noise.noise(co * 15)))

    def upper(t, a):
        r = table([(0, 0.070), (0.25, 0.066), (0.7, 0.050), (1, 0.047)], t)[0] * (1 + 0.08 * math.sin(a * 3 + t * 13 + s) + 0.03 * math.sin(t * 34 + a))
        return r, r

    def lower(t, a):
        r = table([(0, 0.047), (0.2, 0.050), (0.6, 0.042), (0.85, 0.046), (1, 0.056)], t)[0] * (1 + 0.06 * math.sin(a * 3 + t * 15) + 0.05 * ease(t, 0.6, 1) * math.sin(a * 5) + 0.04 * math.sin(t * 34 + a))
        return r, r
    thigh = [sweep('thigh', CLOTH, [hip.lerp(knee, k / 9) for k in range(10)], upper, striped, 10), braid(hip, knee, upper, [k / 9 for k in range(10)]), paint(ball('knee', CLOTH, knee, 0.0500, 1), lambda co, n: mix(trouser(co), hue('#8a5a5a', CLOTH), 0.35 * clamp(-n.y)))]
    low_ = ankle + Vector((0, 0, 0.022))
    shin = [sweep('shin', CLOTH, [knee.lerp(low_, k / 9) for k in range(10)], lower, striped, 10, jag=0.016), braid(knee, low_, lower, [k / 9 for k in range(9)]), paint(ball('knee', CLOTH, knee, 0.0500, 1), lambda co, n: mix(trouser(co), hue('#8a5a5a', CLOTH), 0.35 * clamp(-n.y)))]
    foot = shoe(0.34, 0.041, '#4a2c1c', '#130b08', spats=True, faces=330)
    foot.data.transform(Matrix.Translation((ankle.x, ankle.y, 0)))
    return thigh, shin, [foot]


arms = {s: arm(s) for s in (-1, 1)}
legs = {s: leg(s) for s in (-1, 1)}
wheels = [wheel() for _ in FORKS]
for w in wheels:
    bake_ao([w], rays=12, reach=0.05, floor=0.4)
torso = body + trim
everything = [*frame, *cargo, *guest, *torso, *tails, *tags, *head, *seam, *label, eyelet] + [o for limb in (*arms.values(), *legs.values()) for part in limb for o in part]
bake_ao(everything, rays=18, reach=0.32, floor=0.18, power=1.15)
for o in label:  # the face stays readable under the cap
    paint(o, lambda co, n: 1.12)

# ---------------------------------------------------------------- nodes
HINGE = {}


def node(name, at, objs, parent=None):
    HINGE[name] = (Vector(at), parent)
    return pivot(name, at, objs, bpy.data.objects[parent] if parent else None)


node('trolley', (0, MID, 0), frame + cargo)
node('coat', COAT, guest, 'trolley')
for i, ((x, y), w) in enumerate(zip(FORKS, wheels)):
    w.data.transform(Matrix.Translation((x, y, R_WHEEL)))
    node(f'wheel_{i}', (x, y, R_WHEEL), [w], 'trolley')
node('pelvis', (0, 0.700, 1.420), [])
node('spine', (0, 0.705, 1.465), torso, 'pelvis')
node('tails', WAIST, tails, 'pelvis')
node('tags', TAGS, tags, 'pelvis')
node('head', NECK, head, 'spine')
node('seam', SEAM, seam, 'head')
node('label', LABEL, [*label, eyelet], 'head')
for s, side in ((-1, 'left'), (1, 'right')):
    node(f'{side}Arm', SHOULDER[s], arms[s][0], 'spine')
    node(f'{side}Forearm', ELBOW[s], arms[s][1], f'{side}Arm')
    node(f'{side}Fingers', HAND[s] @ KNUCKLE, arms[s][2], f'{side}Forearm')
    node(f'{side}Leg', HIP[s], legs[s][0], 'pelvis')
    node(f'{side}Shin', KNEE[s], legs[s][1], f'{side}Leg')
    node(f'{side}Foot', ANKLE[s], legs[s][2], f'{side}Shin')


# ================================================================ clips
"""
Every picture is worked out from a few plain settings: where the hips are, how the back bends, where hands and feet
must be. Arms and legs are then bent to reach those places, so gloves stay on the bar and shoes stay on the floor.
"""
TAU = math.tau
sin, cos = math.sin, math.cos
SIDES = {'left': -1, 'right': 1}
REST = {
    'root.l': (0, 0, 0), 'root.r': (0, 0, 0), 'root.s': (1, 1, 1), 'pelvis.l': (0, 0, 0), 'pelvis.r': (0, 0, 0), 'pelvis.s': (1, 1, 1),
    'spine.r': (0, 0, 0), 'head.r': (0, 0, 0), 'label.r': (0, 0, 0), 'seam.s': (1, 1, 1), 'tails.r': (0, 0, 0), 'tags.r': (0, 0, 0), 'coat.r': (0, 0, 0),
    'trolley.l': (0, 0, 0), 'trolley.r': (0, 0, 0), 'trolley.s': (1, 1, 1), **{f'wheel_{i}.r': (0, 0, 0) for i in range(4)},
}
for side, s in SIDES.items():
    REST.update({f'{side}.grip': (1,), f'{side}.hand': tuple(WRIST[s]), f'{side}.elbow': (0.55 * s, 0.75, -0.25), f'{side}.twist': (0,), f'{side}.fingers': (0, 0, 0),
                 f'{side}.foot': tuple(ANKLE[s]), f'{side}.sole': (0, 0, 0), f'{side}.knee': (0.05 * s, -1, 0)})
stretch = {}


def turned(r):
    return Euler([math.radians(a) for a in r]).to_matrix()


def frame_of(name, above, l=(0, 0, 0), r=(0, 0, 0)):
    at, parent = HINGE[name]
    return above @ Matrix.Translation(at - (HINGE[parent][0] if parent else Vector()) + Vector(l)) @ turned(r).to_4x4()


def axes(along, normal):
    x = along.normalized()
    z = (normal - x * normal.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def reach(above, top, a, b, c, target, pole, twist, label_):
    """Two-bone reach: returns the world turns of both bones, given their resting joints a, b, c."""
    start_ = above @ (a - HINGE[HINGE[top][1]][0])
    l1, l2 = (b - a).length, (c - b).length
    way = Vector(target) - start_
    far = way.length
    if far > (l1 + l2) * 0.9995:
        stretch[label_] = max(stretch.get(label_, 0), far - l1 - l2)
    d = min(far, (l1 + l2) * 0.9995)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    k = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    mid = start_ + way * l1 * k + pole * l1 * math.sqrt(1 - k * k)
    end = start_ + way * d
    bone1, bone2 = mid - start_, end - mid
    normal, rest = bone1.cross(bone2), (b - a).cross(c - b)
    r1 = axes(bone1, normal) @ axes(b - a, rest).transposed()
    r2 = Matrix.Rotation(math.radians(twist), 3, bone2) @ axes(bone2, normal) @ axes(c - b, rest).transposed()
    return r1, r2


def solve(spec, before):
    """Settings to node poses for moves.Stage. `before` keeps the angles running on from picture to picture."""
    v = {**REST, **spec}
    pose = {}

    def put(name, matrix):
        angles = matrix.to_euler('XYZ', before[name]) if name in before else matrix.to_euler('XYZ')
        before[name] = angles
        pose[name] = {'r': tuple(math.degrees(x) for x in angles)}
    for key in REST:
        name, _, channel = key.partition('.')
        if channel in ('l', 'r', 's'):
            pose.setdefault(name, {})[channel] = v[key]
    one = Matrix.Identity(4)
    trolley = frame_of('trolley', one, v['trolley.l'], v['trolley.r'])
    pelvis = frame_of('pelvis', one, v['pelvis.l'], v['pelvis.r'])
    spine = frame_of('spine', pelvis, r=v['spine.r'])
    for side, s in SIDES.items():
        hold = trolley @ (WRIST[s] - HINGE['trolley'][0])
        target = Vector(v[f'{side}.hand']).lerp(hold, clamp(v[f'{side}.grip'][0]))
        r1, r2 = reach(spine, f'{side}Arm', SHOULDER[s], ELBOW[s], WRIST[s], target, v[f'{side}.elbow'], v[f'{side}.twist'][0], f'{side} hand')
        put(f'{side}Arm', spine.to_3x3().transposed() @ r1)
        put(f'{side}Forearm', r1.transposed() @ r2)
        pose[f'{side}Fingers'] = {'r': v[f'{side}.fingers']}
        r1, r2 = reach(pelvis, f'{side}Leg', HIP[s], KNEE[s], ANKLE[s], v[f'{side}.foot'], v[f'{side}.knee'], 0, f'{side} foot')
        put(f'{side}Leg', pelvis.to_3x3().transposed() @ r1)
        put(f'{side}Shin', r1.transposed() @ r2)
        put(f'{side}Foot', r2.transposed() @ turned(v[f'{side}.sole']))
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
    total = times[-1]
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
        t = u * total
        i = max(0, min(len(times) - 2, sum(1 for x in times if x <= t + 1e-9) - 1))
        h = times[i + 1] - times[i]
        x = clamp((t - times[i]) / h)
        a, b, c, d = 2 * x ** 3 - 3 * x * x + 1, x ** 3 - 2 * x * x + x, -2 * x ** 3 + 3 * x * x, x ** 3 - x * x
        return {k: tuple(a * p + b * h * m + c * q + d * h * n for p, m, q, n in zip(rows[i], slopes[i], rows[i + 1], slopes[i + 1])) for k, (rows, slopes) in lines.items()}
    return spec_at


# ---------------------------------------------------------------- feet
HEEL, TOE, TIP = Vector((0, 0.075, -0.100)), Vector((0, -0.195, -0.100)), Vector((0, -0.268, -0.074))  # what the shoe rolls over, seen from the ankle


def on_floor(x, y, pitch):
    """Ankle position of a shoe that stands at y, rolled back on its heel (pitch < 0) or forward on its toe (pitch > 0)."""
    edge = HEEL if pitch < 0 else TOE
    ground = Vector((x, y, 0.100)) + edge
    return ground - turned((pitch, 0, 0)) @ edge


def step(side, phase, speed, seconds, stand, first, lift, strike, push):
    """One foot of a gait. During `stand` (part of the loop) the floor carries it backwards at exactly `speed`."""
    s = SIDES[side]
    x = ANKLE[s].x
    phase %= 1.0

    def standing(u):
        pitch = -strike * (1 - u / 0.16) if u < 0.16 else push * ((u - 0.52) / 0.48) ** 1.6 if u > 0.52 else 0.0
        return on_floor(x, first + speed * seconds * stand * u, pitch), pitch
    if phase <= stand:
        at, pitch = standing(phase / stand)
    else:
        k = (phase - stand) / (1 - stand)
        (p, a), (q, b) = standing(1.0), standing(0.0)
        drift = speed * seconds * (1 - stand) * 0.45  # leaves and meets the floor already moving with it
        y = (2 * k ** 3 - 3 * k * k + 1) * p.y + (k ** 3 - 2 * k * k + k) * drift + (3 * k * k - 2 * k ** 3) * q.y + (k ** 3 - k * k) * drift
        z = lerp(p.z, q.z, ease(k)) + lift * math.sin(math.pi * k ** 0.85) ** 1.3
        at = Vector((x + 0.012 * s * math.sin(math.pi * k), y, z))
        pitch = lerp(a, b, ease(k, 0.05, 0.92)) + 14 * math.sin(math.pi * k) * (1 - k)
        lowest = min((at + turned((pitch, 0, 0)) @ edge).z for edge in (HEEL, TOE, TIP))
        at.z += max(0, 0.035 * math.sin(math.pi * k) ** 0.5 - lowest)
    return {f'{side}.foot': tuple(at), f'{side}.sole': (pitch, -2 * s, 0)}


def bump(p, at, wide):
    d = (p - at + 0.5) % 1.0 - 0.5
    return math.exp(-(d / wide) ** 2)


WALK, RUSH = 2.3, 6.5


def walk(p):
    a = p * TAU
    tick = bump(p, 0.60, 0.045)  # once in every turn of the walk the head jerks, as if counting
    return {
        **step('left', p, WALK, 1.2, 0.52, 0.085, 0.075, 17, 38), **step('right', p + 0.5, WALK, 1.2, 0.52, 0.085, 0.075, 17, 38),
        'pelvis.l': (-0.030 * sin(a), 0.012 * sin(2 * a), -0.085 - 0.026 * cos(2 * a - 0.35)), 'pelvis.r': (1.5 * cos(2 * a), 4.0 * sin(a), 8 * cos(a)),
        'spine.r': (4 + 2.2 * cos(2 * a - 0.5), -5.5 * sin(a - 0.2), -11 * cos(a - 0.2)),
        'head.r': (-3 - 3 * cos(2 * a - 1.1), 5 * sin(a - 0.7) + 13 * tick, 5 * cos(a - 0.5) - 5 * tick),
        'label.r': (-3 - 5 * cos(2 * a - 1.9), 7 * sin(a - 1.5) - 9 * bump(p, 0.66, 0.06), 9 * sin(a - 1.1)),
        'tails.r': (13 + 8 * cos(2 * a - 1.6), 5 * sin(a - 1.0), 5 * sin(a - 0.8)),
        'tags.r': (6 + 13 * sin(2 * a - 0.8), 9 * sin(a - 0.6), 8 * sin(2 * a - 1.4)),
        'coat.r': (3.5 * sin(2 * a - 0.4), 4.5 * sin(a - 0.5), 7 * sin(a - 1.0)),
        'trolley.l': (0.006 * sin(a), 0.010 * cos(2 * a - 0.4), 0.0015 * (1 + sin(7 * a))), 'trolley.r': (0.12 * sin(7 * a), 0.18 * sin(5 * a), 0.7 * sin(a)),
        **{f'wheel_{i}.r': (5 * 360 * p, 0, 0) for i in (0, 2, 3)}, 'wheel_1.r': (5 * 360 * p, 5 * sin(6 * a + 1.2), 11 * sin(6 * a)),
    }


def rush(p):
    a = p * TAU
    jolt = abs(sin(a)) ** 0.7
    return {
        **step('left', p, RUSH, 0.6, 0.29, 0.200, 0.30, 10, 46), **step('right', p + 0.5, RUSH, 0.6, 0.29, 0.200, 0.30, 10, 46),
        'pelvis.l': (-0.022 * sin(a - 0.4), -0.050, -0.155 - 0.050 * cos(2 * a - 1.9)), 'pelvis.r': (9 + 2 * cos(2 * a), 5 * sin(a - 0.4), 13 * cos(a - 0.3)),
        'spine.r': (15 + 4 * cos(2 * a - 1.2), -6 * sin(a - 0.4), -17 * cos(a - 0.3) + 11),
        'head.r': (-24 - 5 * cos(2 * a - 1.8), 11 + 7 * sin(a - 0.8), 6 * cos(a - 0.6) - 8),
        'label.r': (-13 - 9 * cos(2 * a - 0.6), 9 * sin(a - 1.2), 13 * sin(a - 0.9)),
        'tails.r': (50 + 11 * cos(2 * a - 2.2), 7 * sin(a - 1.0), 7 * sin(a - 0.6)),
        'tags.r': (34 + 24 * sin(2 * a - 0.8), 16 * sin(a - 0.6), 18 * sin(2 * a - 1.4)),
        'coat.r': (17 + 8 * sin(2 * a - 0.6), 8 * sin(a - 0.5), 12 * sin(a - 1.0)),
        'trolley.l': (0.018 * sin(a), -0.060, 0.012 + 0.040 * jolt), 'trolley.r': (-1.3 + 2.4 * sin(2 * a + 0.5), 1.9 * sin(a + 0.4), 2.2 * sin(a - 0.6)),
        **{f'wheel_{i}.r': (7 * 360 * p, 0, 0) for i in (0, 2, 3)}, 'wheel_1.r': (7 * 360 * p, 7 * sin(3 * a + 1.2), 17 * sin(3 * a)),
        'right.grip': (0,), 'right.hand': (0.225 + 0.030 * sin(a), -0.720 - 0.050 * cos(2 * a - 0.8), 2.000 + 0.050 * sin(2 * a - 0.5)), 'right.elbow': (0.9, 0.2, -0.55),
        'right.fingers': (-62 + 13 * sin(2 * a), 0, 0), 'right.twist': (8 * sin(a),), 'left.fingers': (6, 0, 0),
    }


def flat(side, y, x=None, pitch=0.0):
    s = SIDES[side]
    return {f'{side}.foot': tuple(on_floor(ANKLE[s].x if x is None else x, y, pitch)), f'{side}.sole': (pitch, 0, 0)}


def porter(stage):
    play(stage, 'walk', 1.2, walk)

    # ---- notice: he stops dead; only the label goes on turning; then the head follows it, too far, and a finger points
    first = walk(0.0)
    halt = {**flat('left', 0.085), **flat('right', 0.74), 'pelvis.l': (0, -0.235, -0.065)}
    lifted = {**halt, 'right.foot': (0.108, 1.02, 0.26), 'right.sole': (26, 0, 0), 'pelvis.l': (0.0, -0.13, -0.10)}
    aim = {'right.grip': (0,), 'right.elbow': (0.75, 0.25, -0.75)}

    def still(head_, label_, spine_=(1, 0, 0), **more):
        return {**halt, 'head.r': head_, 'label.r': label_, 'spine.r': spine_, 'tails.r': (4, 0, 0), **{k.replace('_', '.', 1): v for k, v in more.items()}}
    play(stage, 'notice', 1.1, between([
        (0.00, first),
        (0.13, {**lifted, 'spine.r': (12, 0, -4), 'head.r': (14, 4, 2), 'label.r': (-34, 0, 4), 'tails.r': (-14, 0, 0), 'tags.r': (-34, 6, 0), 'coat.r': (-22, 0, 4), 'trolley.l': (0, -0.030, 0.028), 'trolley.r': (3.0, 0, 0)}),
        (0.27, {**still((-4, 0, 0), (0, 0, 0), (-3, 0, 0)), 'tags.r': (20, -5, 0), 'coat.r': (13, 0, -5), 'tails.r': (12, 0, 0)}),
        (0.34, {**still((-1, 0, 0), (-6, 0, 0)), 'tags.r': (-9, 3, 0), 'coat.r': (-6, 0, 3)}),
        (0.46, {**still((-1, 0, 0), (-13, 0, -56)), 'tags.r': (4, 0, 0), 'coat.r': (3, 0, 0)}),
        (0.55, {**still((-1, -4, 0), (-13, 0, -58))}),
        (0.63, {**still((-6, -7, 2), (-9, 0, 13)), 'right.grip': (1,), 'right.fingers': (-22, 0, 0)}),
        (0.72, {**still((-7, 30, 0), (-4, 6, -3), (3, 0, 4)), **aim, 'right.hand': (0.46, 0.02, 1.80), 'right.fingers': (6, 0, 0)}),
        (0.83, {**still((-8, 71, 0), (-4, -14, 0), (8, 0, 13)), **aim, 'right.hand': (0.330, -0.80, 1.800), 'right.fingers': (30, 0, 0)}),
        (0.92, {**still((-7, 62, 0), (-3, 7, 0), (6, 0, 10)), **aim, 'right.hand': (0.345, -0.74, 1.770), 'right.fingers': (25, 0, 0)}),
        (1.10, {**still((-8, 65, 0), (-3, 0, 0), (7, 0, 11)), **aim, 'right.hand': (0.340, -0.765, 1.775), 'right.fingers': (27, 0, 0)}),
    ]))

    play(stage, 'rush', 0.6, rush)

    # ---- grab: the trolley is flung aside, both hands come and lift, the label swings up and what is behind it opens
    lunge = {**flat('left', -0.20), **flat('right', 0.86, pitch=36), 'tails.r': (24, 0, 0)}
    away = {'trolley.l': (-1.45, 0.95, 0), 'trolley.r': (0, 0, 62), 'coat.r': (0, 0, 0)}

    def hands(x, y, z, open_=-62, twist=0, drop=0.0):
        return {'left.grip': (0,), 'right.grip': (0,), 'left.hand': (-x, y, z), 'right.hand': (x, y, z - drop), 'left.fingers': (open_, 0, 0), 'right.fingers': (open_, 0, 0),
                'left.elbow': (-0.8, 0.35, -0.6), 'right.elbow': (0.8, 0.35, -0.6), 'left.twist': (twist,), 'right.twist': (-twist,)}
    play(stage, 'grab', 0.9, between([
        (0.00, {**flat('left', 0.30), **flat('right', 0.86), 'pelvis.l': (0, -0.10, -0.05), 'spine.r': (3, 0, 0)}),
        (0.13, {**flat('left', 0.10, pitch=-14), **flat('right', 0.86), **hands(0.62, 0.16, 2.28, -78), 'pelvis.l': (0, 0.00, -0.12), 'spine.r': (-13, 0, 0), 'head.r': (-12, -14, 0), 'label.r': (-20, 0, 0),
                'trolley.l': (-0.55, 0.12, 0.09), 'trolley.r': (0, -13, 26), 'coat.r': (0, 24, 0), 'tails.r': (-12, 0, 0)}),
        (0.29, {**lunge, **away, **hands(0.40, -1.20, 1.52, -84, 10), 'pelvis.l': (0, -0.42, -0.20), 'spine.r': (25, 0, 0), 'head.r': (-20, 6, 0), 'label.r': (-34, 0, 0), 'coat.r': (0, -26, 0)}),
        (0.39, {**lunge, **away, **hands(0.225, -1.30, 1.50, -44, 20), 'pelvis.l': (0, -0.48, -0.24), 'spine.r': (30, 0, 0), 'head.r': (-27, 4, 0), 'label.r': (-16, 0, 0), 'coat.r': (0, 16, 0)}),
        (0.53, {**lunge, **away, **hands(0.270, -1.27, 1.58, -40, 22), 'pelvis.l': (0, -0.44, -0.18), 'spine.r': (22, 0, 0), 'head.r': (-17, -9, 0), 'label.r': (-96, 0, 6), 'seam.s': (2.6, 1, 1.02)}),
        (0.63, {**lunge, **away, **hands(0.290, -1.24, 1.69, -44, 24), 'pelvis.l': (0, -0.45, -0.17), 'spine.r': (21, 2, 0), 'head.r': (-13, 10, 3), 'label.r': (-142, 0, -8), 'seam.s': (6.8, 1, 1.10)}),
        (0.72, {**lunge, **away, **hands(0.285, -1.23, 1.715, -36, 24, 0.025), 'pelvis.l': (0, -0.47, -0.18), 'spine.r': (24, -2, 0), 'head.r': (-17, -8, -3), 'label.r': (-124, 0, 7), 'seam.s': (5.6, 1, 1.05)}),
        (0.80, {**lunge, **away, **hands(0.280, -1.22, 1.725, -42, 24, -0.025), 'pelvis.l': (0, -0.50, -0.18), 'spine.r': (25, 2, 0), 'head.r': (-15, 9, 3), 'label.r': (-138, 0, -5), 'seam.s': (7.6, 1, 1.12)}),
        (0.90, {**lunge, **away, **hands(0.270, -1.22, 1.730, -34, 24), 'pelvis.l': (0, -0.53, -0.18), 'spine.r': (27, 0, 0), 'head.r': (-17, -4, 0), 'label.r': (-130, 0, 0), 'seam.s': (8.2, 1, 1.14)}),
    ]))

    # ---- banish: struck, then folded: legs under, back over them, lid shut; the cage gives way and everything goes flat
    def folded(y, z, back, size, cage, **more):
        return {'left.foot': (-0.10, y - 0.02, z - 0.16), 'right.foot': (0.10, y - 0.02, z - 0.16), 'left.sole': (70, 0, 0), 'right.sole': (70, 0, 0), 'pelvis.l': (0, y - 0.70, z - 1.42), 'pelvis.s': size, 'spine.r': (back, 0, 0),
                'left.grip': (0,), 'right.grip': (0,), 'left.hand': (-0.13, y - 0.10, z + 0.02), 'right.hand': (0.13, y - 0.10, z + 0.02), 'left.elbow': (-0.25, 0.1, 1), 'right.elbow': (0.25, 0.1, 1),
                'head.r': (55, 0, 0), 'label.r': (-20, 0, 0), 'tails.r': (-60, 0, 0), 'tags.r': (-40, 0, 0), 'trolley.s': cage, **{k.replace('_', '.', 1): v for k, v in more.items()}}
    play(stage, 'banish', 1.2, between([
        (0.00, {**flat('left', 0.30), **flat('right', 0.86), 'pelvis.l': (0, -0.10, -0.05), 'spine.r': (3, 0, 0)}),
        (0.10, {**flat('left', 0.30), **flat('right', 0.86), **hands(0.50, 0.20, 2.62, -80), 'pelvis.l': (0, 0.04, -0.05), 'spine.r': (-20, 0, 9), 'head.r': (-26, 24, 0), 'label.r': (-82, 0, 20), 'trolley.l': (0, -0.05, 0.04), 'trolley.r': (-3.5, 0, 0), 'coat.r': (24, 0, 0), 'tails.r': (-20, 0, 0), 'tags.r': (-50, 0, 0)}),
        (0.24, {**flat('left', 0.30), **flat('right', 0.86), **hands(0.42, -0.10, 2.50, -60), 'pelvis.l': (0, -0.06, -0.10), 'spine.r': (-8, 0, -14), 'head.r': (-14, -34, 0), 'label.r': (-50, 0, -30), 'trolley.r': (2, 2, 0), 'coat.r': (-18, 0, 0), 'tags.r': (30, 0, 0)}),
        (0.46, folded(0.10, 1.34, 78, (1, 1, 1), (1, 1, 0.97), head_r=(28, 0, 0), label_r=(-60, 0, 0))),
        (0.62, folded(-0.12, 1.02, 116, (1, 1, 0.80), (1.02, 1.02, 0.62))),
        (0.72, folded(-0.14, 0.62, 118, (1.02, 0.94, 0.34), (1.06, 1.05, 0.36))),
        (0.80, folded(-0.14, 0.70, 114, (1, 0.94, 0.46), (1.03, 1.03, 0.44))),
        (0.92, folded(-0.14, 0.40, 118, (0.98, 0.90, 0.20), (1.12, 1.08, 0.20))),
        (1.02, {**folded(-0.16, 0.22, 118, (0.90, 0.80, 0.09), (1.16, 1.10, 0.07)), 'root.s': (1, 1, 1)}),
        (1.20, {**folded(-0.30, 0.10, 118, (0.80, 0.70, 0.05), (1.0, 1.0, 0.05)), 'root.s': (0.012, 0.012, 0.012), 'root.l': (0, -0.45, 0.01), 'root.r': (0, 0, 70)}),
    ]))


moves.CREATURES[NAME] = (porter, 'float')
for o in bpy.data.objects:
    if o.type == 'EMPTY':
        meshes = [c for c in o.children if c.type == 'MESH']
        print('NODE', o.name, '<', o.parent.name if o.parent else '-', [round(x, 3) for x in HINGE[o.name][0]], [(sum(len(p.vertices) - 2 for p in m.data.polygons), [x.name for x in m.data.materials]) for m in meshes])
finish(NAME, previews=())


# ================================================================ pictures
def pictures(wanted):
    scene = bpy.context.scene
    folder = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
    os.makedirs(folder, exist_ok=True)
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
            shader.inputs['Emission Strength'].default_value = 1.6
    stage = []

    def lamp(loc, color, energy, radius):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = loc
        scene.collection.objects.link(obj)
        stage.append(obj)
    # corridor light: wall lamps on both sides, one overhead behind, a little cold light from the far window
    lamp((1.7, -2.6, 2.1), '#ffb878', 230, 0.12)
    lamp((-1.7, -1.0, 2.3), '#ffb878', 150, 0.12)
    lamp((1.2, 2.6, 2.8), '#ffc08a', 120, 0.2)
    lamp((-1.8, 3.2, 2.0), '#7f98ff', 90, 0.3)
    plain = bpy.data.materials.new('floor')
    plain.use_nodes = True
    plain.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb('#3a2a26'), 1)
    plain.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    floor = box('floor', plain, (14, 14, 0.02), (0, 0, -0.0105))
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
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
    if 'quick' in wanted:  # plain grey-lit pictures, to judge movement only
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.view_settings.view_transform = 'Standard'
        scene.display.shading.light, scene.display.shading.color_type, scene.display.shading.show_shadows = 'STUDIO', 'VERTEX', True
    marks = {m.name: m.frame for m in scene.timeline_markers}
    lengths_ = {'walk': 36, 'notice': 33, 'rush': 18, 'grab': 27, 'banish': 36}
    everything_ = 'all' in wanted
    if everything_ or 'views' in wanted:
        scene.frame_set(marks['walk'] + 8)
        tiles = [picture(eye, (0, -0.05, 1.36), 60, 560, 760, 12) for eye in ((0.25, -5.0, 1.6), (3.1, -3.9, 1.6), (5.0, -0.1, 1.5))]
        power = [l.data.energy for l in stage]
        for l, e in zip(stage, power):
            l.data.energy = 0
        sky.inputs[0].default_value = (0.0022, 0.0022, 0.0030, 1)
        tiles.append(picture((0.25, -5.0, 1.6), (0, -0.05, 1.36), 60, 560, 760, 12))
        for l, e in zip(stage, power):
            l.data.energy = e
        sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
        save(tiles, 'views')
    if everything_ or 'close' in wanted:
        scene.frame_set(marks['walk'] + 8)
        save([picture((0.42, -1.55, 2.12), (0, -0.02, 2.40), 48, 620, 620, 16), picture((0.9, -2.7, 1.25), (0, -0.72, 0.92), 48, 620, 620, 16), picture((1.75, -0.75, 1.95), (0.12, 0.35, 1.72), 45, 620, 620, 16),
              picture((1.6, 3.2, 1.9), (0, 0.6, 1.5), 42, 620, 620, 16)], 'close', 2)
    if everything_ or 'scare' in wanted:
        tiles = []
        for clip, at, eye, look, lens in (('notice', 33, (0.0, -3.0, 1.62), (0.10, 0, 2.05), 50), ('grab', 12, (0.0, -2.05, 1.70), (0, -0.9, 1.72), 26), ('grab', 20, (0.0, -2.05, 1.75), (0, -0.9, 1.84), 26), ('grab', 27, (0.0, -2.05, 1.80), (0, -0.9, 1.88), 26)):
            scene.frame_set(marks[clip] + at)
            tiles.append(picture(eye, look, lens, 560, 560, 12))
        save(tiles, 'scare', 2)
    looks = {'walk': ((3.7, -3.4, 1.6), (0, 0.10, 1.32), 58), 'notice': ((1.5, -4.3, 1.6), (0, -0.05, 1.45), 54), 'rush': ((4.6, -2.2, 1.6), (0, 0.10, 1.28), 54),
             'grab': ((0.35, -3.3, 1.75), (0, -0.2, 1.62), 34), 'banish': ((3.0, -3.8, 1.8), (0, 0.0, 1.30), 50)}
    for name, (eye, look, lens) in looks.items():
        if everything_ or name in wanted:
            last = lengths_[name] * (7 / 8 if name in ('walk', 'rush') else 1)
            tiles = []
            for i in range(8):
                scene.frame_set(marks[name] + round(last * i / 7))
                tiles.append(picture(eye, look, lens, 320, 380, 5))
            save(tiles, name, 4)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{NAME}.blend'), compress=True)


chosen = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
if 'none' not in chosen:
    pictures(chosen)
