"""Furniture that opens (wardrobe, dresser), what lies in the drawers, and the arm that takes it. Original designs.

    blender --background --factory-startup --python blender/furniture_live.py [-- wardrobe inside dresser finds junk arm]

The words after `--` choose the pictures (none: all of them, `quick`: no pictures at all).
All helpers take GAME axes (x right, y up, front +z). Every piece is a top-level empty at the origin.
  doorLeft.rotation.y = -angle opens the left door, doorRight.rotation.y = +angle the right one (up to 105 degrees).
  drawer*.position.z = 0 .. 0.42 opens a drawer; `<drawer>_place` is the middle of its floor.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# The carving helpers (block, panel, scroll, shell, pull ...) come from the still furniture: the file up to its build steps.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'furniture_wood.py'), encoding='utf8') as wood_file:
    exec(compile(wood_file.read().split('\nstart(41)')[0], 'furniture_wood.py', 'exec'))

GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-live.glb')
PICTURES = os.path.join(ROOT, 'pictures')
FINDS = ['coins_small', 'coins_large', 'roomkey', 'lockpicks', 'vitamins', 'bandage', 'battery', 'crucifix', 'lighterfuel']
JUNK = ['letter', 'letters', 'pencil', 'watch', 'comb', 'thread', 'photo', 'glove', 'spider_web', 'matches']
DRAWERS = ['drawerTop', 'drawerLeft', 'drawerRight', 'drawerBottom']
LOOK = {}
fine_ball = ball


def ball(name, mat, loc=(0, 0, 0), scale=1, detail=3, rot=(0, 0, 0)):
    """Small studs and knots (detail 1) as 36 triangles instead of 80; `shell` and `pull` pick this up."""
    if detail > 1:
        return fine_ball(name, mat, loc, scale, detail, rot)
    return place(lathe(name, mat, [(math.sin(math.pi * k / 4), -math.cos(math.pi * k / 4)) for k in range(5)], 6), loc, rot, scale)


# ---------------------------------------------------------------- materials: many looks, few real materials
def real(name, color, rough, metal=0.0, emit=None):
    mat = material(name, color, rough, metal, emit)
    LOOK[mat.name] = (mat, srgb(color), (1, 1, 1), name)
    return mat


def look(name, color, base):
    """A colour for building with. In the file it becomes `base`, tinted by vertex colours."""
    mat = material('~' + name, color)
    LOOK[mat.name] = (base, None, tuple(a / b for a, b in zip(srgb(color), LOOK[base.name][1])), name)
    return mat


# ---------------------------------------------------------------- shapes
def spun(mat, profile, x=0, y=0, z=0, sides=12, page=False, angle=40):
    """A lathed thing with crisp edges, standing up, or facing the front (page=True)."""
    return sharpen(turned(mat, profile, x, y, z, sides, (90, 0, 0) if page else (0, 0, 0)), angle)


def dome(mat, x, y, z, r, sides=6, page=True, high=0.8):
    return turned(mat, [(r, 0), (r * 0.7, r * 0.6 * high), (0, r * high)], x, y, z, sides, (90, 0, 0) if page else (0, 0, 0))


def bead(mat, at, size, sides=8, rows=4):
    obj = lathe('part', mat, [(math.sin(math.pi * k / rows), -math.cos(math.pi * k / rows)) for k in range(rows + 1)], sides)
    return keep(place(obj, B(at), (0, 0, 0), (size[0], size[2], size[1])))


def loft(mat, rings, caps=(True, True), angle=None, out=0):
    """Skins rings of points (game axes) that all have the same count. The larger side looks out (out=1 or -1 forces it)."""
    bm = bmesh.new()
    rows = [[bm.verts.new(B(p)) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if caps[0]:
        bm.faces.new(rows[0][::-1])
    if caps[1]:
        bm.faces.new(rows[-1])
    bm.normal_update()
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    if (out or sum((f.calc_center_median() - middle).dot(f.normal) * f.calc_area() for f in bm.faces)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    obj = add('part', bm, mat)
    return keep(sharpen(obj, angle) if angle else obj)


def plate(mat, pts, levels, at=(0, 0, 0), angle=30, back=True):
    """Any outline (counter-clockwise, facing the front) cut from sheet: levels are (true inset, height)."""
    n = len(pts)

    def inset(d):
        out = []
        for k in range(n):
            a, b, c = Vector(pts[k - 1]), Vector(pts[k]), Vector(pts[(k + 1) % n])
            u, v = (b - a).normalized(), (c - b).normalized()
            p, q = Vector((-u.y, u.x)), Vector((-v.y, v.x))
            out.append(b + (p + q) / max(0.45, 1 + p.dot(q)) * d)
        return out
    verts = [(p.x, p.y, up) for d, up in levels for p in inset(d)]
    faces = [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k) for r in range(len(levels) - 1) for k in range(n)]
    faces.append([(len(levels) - 1) * n + k for k in range(n)])
    if back:
        faces.append(list(range(n))[::-1])
    return mesh(verts, faces, mat, at, 0, angle)


def rect(w, h, x=0, y=0):
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


def flat(mat, pts, z, at=(0, 0, 0)):
    """Ink, dials, labels: a single face."""
    return mesh([(x, y, z) for x, y in pts], [list(range(len(pts)))], mat, at, 0, None)


def wrap(mat, r, a0, a1, y0, y1, seg=6):
    """A label on a round body, angles in degrees from the front."""
    angles = [math.radians(a0 + (a1 - a0) * k / seg) for k in range(seg + 1)]
    verts = [(r * math.sin(a), y, r * math.cos(a)) for y in (y0, y1) for a in angles]
    return mesh(verts, [(k, k + 1, seg + 2 + k, seg + 1 + k) for k in range(seg)], mat, angle=None)


def sheet(mat, path, thick, width, angle=50):
    """A strip of leather or gauze: a path of (x, y) with thickness, `width` along z."""
    pts = [Vector(p) for p in path]
    rings = []
    for k, p in enumerate(pts):
        along = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        side = Vector((-along.y, along.x)) * thick / 2
        a, b = p + side, p - side
        rings.append([(a.x, a.y, -width / 2), (a.x, a.y, width / 2), (b.x, b.y, width / 2), (b.x, b.y, -width / 2)])
    return loft(mat, rings, angle=angle)


def coil(r0, r1, turns, cx, cy, steps):
    """A spiral that ends at its lowest point, heading right."""
    out = []
    for k in range(steps + 1):
        t = k / steps
        a, r = -math.pi / 2 - (1 - t) * turns * math.tau, r0 + (r1 - r0) * t
        out.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return out


def move(objs, at=(0, 0, 0), yaw=0, tip=0, roll=0):
    """roll about the length of the room, then tip onto the back (90: the front looks up), then turn, then shift."""
    m = Matrix.Translation(B(at)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(-tip), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Y')
    for obj in objs:
        obj.data.transform(m)
        obj.data.update()
    return objs


# ---------------------------------------------------------------- colour and finish
def occlude(objs, reach, floor, off, power=1.1, rays=18, ground=None):
    """bake_ao of the kit with an offset that suits small things, and a floor under them."""
    verts, faces = [], []
    for obj in objs:
        first = len(verts)
        verts += [v.co.copy() for v in obj.data.vertices]
        faces += [[i + first for i in p.vertices] for p in obj.data.polygons]
    if ground is not None:
        first = len(verts)
        verts += [Vector((x, y, ground)) for x, y in ((-3, -3), (3, -3), (3, 3), (-3, 3))]
        faces.append([first, first + 1, first + 2, first + 3])
    tree = BVHTree.FromPolygons(verts, faces)
    golden = math.pi * (3 - math.sqrt(5))
    dirs = [Vector((math.cos(i * golden) * math.sqrt(1 - z * z), math.sin(i * golden) * math.sqrt(1 - z * z), z)) for i, z in ((i, (i + 0.5) / rays) for i in range(rays))]
    for obj in objs:
        if obj.data.materials[0].name.startswith('glow'):
            continue

        def shade(co, normal):
            if normal.length < 0.5:
                return 1.0
            turn, sky, start_at = normal.to_track_quat('Z', 'X'), 0.0, co + normal * off
            for d in dirs:
                hit = tree.ray_cast(start_at, turn @ d, reach)[3]
                sky += 1.0 if hit is None else hit / reach
            return floor + (1 - floor) * (sky / rays) ** power
        paint(obj, shade)


def settle(objs, reach=0.35, floor=0.30, off=0.006, dirt=True, hook=None, grain=5.0, tones=(0.88, 1.10), ground=None, crooked=0.0):
    """Tints, grain, dirt and occlusion; then one mesh with at most three materials."""
    for obj in objs:
        base, _, tint, name = LOOK[obj.data.materials[0].name]
        metal, off_noise = base.name in ('brass', 'gold', 'steel'), Vector((random.random() * 9, random.random() * 9, 0))
        tone, warm = (random.uniform(0.92, 1.04), 1.0) if metal else (random.uniform(*tones), random.uniform(0.96, 1.04) if base.name != 'bone' else random.uniform(0.985, 1.015))
        if dirt and not obj.get('aged'):   # large pieces: carved wood and handled brass
            if name == 'brass':
                brassy(obj)
            elif name in TIMBER:
                age(obj, TIMBER[name], obj.get('along', 2))
        if obj.get('aged'):
            tint, tone, warm = (1, 1, 1), (tone + 1) / 2, (warm + 1) / 2
        depth = 0.10 if obj.get('aged') else 0.17

        def shade(p, n):
            v = tone * (1 + depth * noise.noise(Vector((p.x * grain, p.y * grain, p.z * grain * 0.32)) + off_noise))
            if dirt:
                v *= (0.60 + 0.40 * min(1, max(0, p.z / 0.45))) * (1.10 if n.z > 0.6 and not metal else 1.0)
            c = hook((p.x, p.z, -p.y), n, name) if hook else 1.0
            c = c if isinstance(c, tuple) else (c, c, c)
            return (v * tint[0] * c[0], v * warm * tint[1] * c[1], v * (2 - warm) * tint[2] * c[2])
        paint(obj, shade)
        obj.data.materials.clear()
        obj.data.materials.append(base)
    occlude(objs, reach, floor, off, power=1.2, ground=ground)
    obj = join(objs, 'part')
    for v in obj.data.vertices:
        if crooked:
            v.co += Vector((noise.noise(v.co * 0.9), noise.noise(v.co * 0.9 + Vector((5, 5, 5))), 0)) * crooked
    soft = obj.modifiers.new('normals', 'WEIGHTED_NORMAL')
    soft.weight, soft.keep_sharp = 60, True
    return apply_modifiers(obj)


def small(name, hook=None, center=True, floor=0.30):
    """Finishes one small thing: centred on its base, occluded by itself and by what it lies on."""
    objs = take()
    pts = [v.co for o in objs for v in o.data.vertices]
    lo, hi = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
    shift = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) if center else Vector()
    for o in objs:
        o.data.transform(Matrix.Translation(shift))
        o.data.update()
    obj = settle(objs, 0.045, floor, 0.0008, False, hook, 45.0, (0.94, 1.06), -0.0004)
    pivot(name, (0, 0, 0), [obj])


# ---------------------------------------------------------------- wardrobe
PIN = (0.780, 0.552)   # hinge line: x, z
RAIL = (2.52, -0.14)   # clothes rail: y, z


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def planks(mat, width, y0, y1, count, rows=4, inner=3):
    """Tongue-and-groove boards facing the front, each its own tone. Returns them, to be turned into place."""
    first, edge, kind = len(parts), -width / 2, TIMBER[LOOK[mat.name][3]]
    cuts = [random.uniform(0.80, 1.20) for _ in range(count)]
    for c in cuts:
        w, proud, tone, seed = width * c / sum(cuts), random.uniform(0, 0.003), random.uniform(-0.40, 0.35), random.random() * 50
        across = strips_of(inner, edge + 0.007, edge + w - 0.007)
        lines = lines_of(inner, -0.25)
        cols = [(edge, -0.007, -1.0)] + [(u, proud, tone + t) for u, t in zip(across, lines)] + [(edge + w, -0.007, -1.0)]
        n = len(cols)
        verts = [(u, y0 + (y1 - y0) * r / rows, d) for r in range(rows + 1) for u, d, t in cols]
        tints = [grainy(kind, t + 0.5 * noise.noise(Vector((k * 3.3 + seed, r * 1.7, seed)))) for r in range(rows + 1) for k, (u, d, t) in enumerate(cols)]
        colour(mesh(verts, [(r * n + k, r * n + k + 1, r * n + k + n + 1, r * n + k + n) for r in range(rows) for k in range(n - 1)], mat, angle=None), tints)
        sharpen(parts[-1], 25)
        edge += w
    return parts[first:]


def garment(mat, x, f, profile, seed, sides=16, folds=6, amp=0.016, hem=0.02, sleeve=None, damp=0.7):
    """Hangs from the rail, its front looking along x * f. Profile rows: (drop, half width, half depth)."""
    top, z0, total, rings, folds_seen = RAIL[0] - 0.10, RAIL[1], profile[-1][0], [], []
    for drop, w, d in profile:
        t, ring = drop / total, []
        for k in range(sides):
            a = math.tau * k / sides
            c, s = math.cos(a), math.sin(a)
            wave = amp * t * (math.sin(folds * a + seed) + 0.5 * math.sin((2 * folds + 1) * a + 2 * seed)) * (1 - damp * ease((c - 0.7) * 5))
            folds_seen.append(max(0.45, 1 + 0.42 * wave / amp))
            ring.append((x + f * (math.copysign(abs(c) ** 0.75, c) * d + c * wave), top - drop - (hem * math.sin(3 * a + seed) if drop == total else 0),
                         z0 + math.copysign(abs(s) ** 0.8, s) * w + s * wave))
        rings.append(ring)
    body = paint(loft(mat, rings))
    for v, entry in zip(folds_seen, body.data.color_attributes['Col'].data):
        entry.color = (v, v, v, 1)
    if sleeve:
        long, r = sleeve
        for s in (-1, 1):
            rod(mat, [(x + f * 0.004, top - 0.075, z0 + s * 0.165), (x + f * 0.006, top - 0.12, z0 + s * 0.225), (x + f * 0.012, top - 0.10 - long * 0.45, z0 + s * 0.258),
                                    (x + f * 0.020, top - 0.10 - long * 0.75, z0 + s * 0.250), (x + f * 0.026, top - 0.10 - long, z0 + s * 0.238)], lambda t: r * (1.0 - 0.16 * t + 0.07 * math.sin(t * 19)), 5)
    # Hanger: wooden shoulders, wire hook over the rail.
    rod(brass, [(x, top - 0.01, z0), (x, RAIL[0] - 0.045, z0)] + [(x, RAIL[0] + 0.019 * math.sin(a), z0 + 0.019 * math.cos(a)) for a in (math.radians(d) for d in (-40, 50, 115, 180))], 0.0030, 3)


def on_front(objs, x, y, z, f):
    """Things made facing the front, moved to a garment that looks along x * f."""
    return move(objs, (x, y, z), 90 * f)


def clothes():
    top, z = RAIL[0] - 0.10, RAIL[1]
    coat = lambda w, d, long: [(0, 0.055, 0.030), (0.025, 0.10, d * 0.75), (0.07, 0.195, d * 0.95), (0.13, 0.225, d), (0.32, 0.205, d), (0.55, w * 0.86, d * 0.92), (0.80, w * 0.98, d), (long * 0.9, w * 1.08, d * 1.05), (long, w * 1.12, d * 1.05)]
    # Left: a long black-brown overcoat to the front, two old coats behind it.
    x, f = -0.646, 1
    garment(coat_black, x, f, coat(0.205, 0.050, 1.22), 1.0, 15, 5, 0.020, 0.012, (0.62, 0.043))
    first = len(parts)
    for s in (-1, 1):
        pts = [(s * 0.012, -0.34), (s * 0.105, -0.13), (s * 0.075, -0.105), (s * 0.115, -0.085), (s * 0.045, -0.012), (s * 0.030, -0.03)]
        plate(coat_lapel, pts if s > 0 else pts[::-1], [(0, 0), (0, 0.008), (0.004, 0.012)], back=False)
        plate(coat_lapel, rect(0.085, 0.030, s * 0.115, -0.66), [(0, 0), (0, 0.010), (0.003, 0.013)], back=False)
    plate(coat_lapel, rect(0.012, 0.86, 0.012, -0.77), [(0, -0.01), (0, 0.007), (0.003, 0.010)], back=False)
    for y in (-0.38, -0.50, -0.62, -0.74):
        for s in (-1, 1):
            dome(brass, s * 0.045, y, 0.004, 0.011, 5)
    plate(shirt, [(-0.028, -0.03), (0, -0.33), (0.028, -0.03), (0.04, -0.005), (-0.04, -0.005)], [(0, -0.01), (0, 0.003)], back=False)
    on_front(parts[first:], x + f * 0.050, top, z, f)
    garment(coat_green, -0.722, f, coat(0.20, 0.042, 1.05), 2.2, 10, 4, 0.014, 0.015, (0.60, 0.040))
    garment(coat_grey, -0.790, f, coat(0.21, 0.034, 1.35), 4.0, 8, 4, 0.010, 0.02)
    # Right: a faded evening dress to the front, then a travelling cape and a plum dress.
    x, f = 0.650, -1
    dress = lambda flare: [(0, 0.10, 0.026), (0.02, 0.135, 0.036), (0.07, 0.165, 0.046), (0.17, 0.158, 0.052), (0.30, 0.125, 0.043), (0.40, 0.108, 0.038), (0.50, 0.145, 0.046), (0.75, flare * 0.85, 0.055), (1.05, flare, 0.058), (1.28, flare * 1.08, 0.062)]
    garment(rose, x, f, dress(0.225), 0.4, 15, 5, 0.024, 0.010, damp=0.0)
    first = len(parts)
    for k in range(9):   # lace collar and a row of bows down the bodice
        a = math.pi * (1.08 + 0.84 * k / 8)
        plate(lace, [(0.022 * math.cos(math.tau * j / 6), 0.022 * math.sin(math.tau * j / 6)) for j in range(6)], [(0, 0), (0.004, 0.007)], (0.115 * math.cos(a), -0.015 + 0.075 * math.sin(a), 0.002 - 0.012 * abs(math.cos(a)) ** 3), back=False)
    for y in (-0.17, -0.25, -0.33):
        for s in (-1, 1):
            pts = [(0, -0.004), (s * 0.030, -0.017), (s * 0.026, 0.0), (s * 0.030, 0.015), (0, 0.004)]
            plate(sash, pts if s > 0 else pts[::-1], [(0, 0), (0.002, 0.009)], (0, y, 0), back=False)
    on_front(parts[first:], x + f * 0.049, top, z, f)
    rod(sash, [(x + 0.043 * math.cos(a), top - 0.405, z + 0.112 * math.sin(a)) for a in (math.tau * k / 10 for k in range(10))], 0.011, 4, True)
    for s in (-1, 1):
        bead(rose, (x, top - 0.115, z + s * 0.175), (0.044, 0.062, 0.050), 7, 3)
    garment(cape, 0.722, f, coat(0.235, 0.040, 0.95), 5.0, 10, 4, 0.020, 0.012)
    garment(plum, 0.790, f, dress(0.20), 3.0, 8, 4, 0.010, 0.02)


def slat(mat, cx, y, z, long=0.585, lean=-36, drop=0.0, tone=0.0):
    """One louvre board. `drop` turns it about its left end: a snapped one hangs."""
    b, c, kind, n = 0.040, 0.006, kind_of(mat), 3
    at = strips_of(n, -long / 2, long / 2, 0.4)
    tone, seed = tone + random.uniform(-0.35, 0.25), random.random() * 50
    rub = [random.uniform(0.2, 1.0) for _ in at]
    verts, tints, faces = [], [], []
    for p, q, t in ((-1, 1, 0.55), (1, 1, -0.15), (1, -1, -0.2), (-1, -1, -0.6)):   # the lower lip is rubbed, the top lies in the shade of the next one
        for k, u in enumerate(at):
            verts.append((u, p * b, q * c))
            tints.append(grainy(kind, tone + t * (rub[k] if t > 0.5 else 1) + 0.35 * noise.noise(Vector((u * 6, p * 3 + seed, q)))))
    m = n + 1
    for r in range(4):   # closed all round: the lower edge looks at whoever stands in front
        for k in range(n):
            faces.append((r * m + k, r * m + k + 1, ((r + 1) % 4) * m + k + 1, ((r + 1) % 4) * m + k))
    if drop:   # the end that came out of its slot shows
        faces.append((3 * m + n, 2 * m + n, m + n, n))
    obj = colour(mesh(verts, faces, mat, angle=None), tints)
    sharpen(obj, 40)
    middle = B((cx, y, z))
    turn = Matrix.Rotation(math.radians(lean + random.uniform(-4, 4)), 4, 'X')
    hang = Matrix.Translation(Vector((-long / 2, 0, 0))) @ Matrix.Rotation(math.radians(drop), 4, 'Y') @ Matrix.Translation(Vector((long / 2, 0, 0)))
    obj.data.transform(Matrix.Translation(middle) @ hang @ turn)
    return obj


def key(x, y, z, turn, lean, size=0.030):
    """A bow-tie of new wood let into a crack to hold it shut."""
    pts = [(-size, -size * 0.55), (0, -size * 0.18), (size, -size * 0.55), (size, size * 0.55), (0, size * 0.18), (-size, size * 0.55)]
    a = math.radians(lean)
    pts = [(p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a), 0) for p, q in pts]
    colour(mesh(pts, [(0, 1, 4, 5), (1, 2, 3, 4)], wood, (x, y, z), turn, None), [grainy('raw', t) for t in (-0.1, 0.3, 0.1, 0.5, -0.2, 0.2)])


def crack(points, z, wide=0.005):
    """A split that runs with the grain: black, thin at both ends."""
    verts = []
    for k, (x, y) in enumerate(points):
        w = wide * math.sin(math.pi * (k + 0.15) / (len(points) - 0.7)) / 2
        verts += [(x - w, y, z), (x + w, y, z)]
    colour(mesh(verts, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(points) - 1)], wood, angle=None), [(0.006, 0.004, 0.003)] * len(verts))


def scratches(x, y, z, lean, long, count=4, gap=0.021):
    """Four lines side by side on the inside of a door."""
    for k in range(count):
        d = (k - (count - 1) / 2) * gap
        sliver(wood, x + d + random.uniform(-0.003, 0.003), y + random.uniform(-0.03, 0.03) - abs(d) * 0.6, z, long * random.uniform(0.70, 1.1), lean + random.uniform(-4, 4), random.uniform(0.0045, 0.0075), 180, random.uniform(0.5, 1.0), 'raw')


def door(sx):
    """Closed position, hinge at (sx * PIN). An outside like the still wardrobe, a plainer inside."""
    cx, z = sx * 0.3895, 0.520
    for ex in (-1, 1):
        board(wood, 0.095, 2.556, 0.050, cx + ex * 0.339, 1.640, z, 'y', 0, 2, 5, 0.006, both=True, tone=0.05)
    for y, h in ((0.425, 0.126), (1.50, 0.11), (2.32, 0.10), (2.868, 0.10)):
        board(wood, 0.588, h, 0.044, cx, y, z, 'x', 0, 2, 3, 0.004, 'bt', both=True)
    board(darkwood, 0.60, 1.0, 0.014, cx, 0.96, z - 0.004, 'y', 0, 2, 1, 0, '', both=True, tone=-0.35)
    board(darkwood, 0.60, 0.48, 0.014, cx, 2.60, z - 0.004, 'y', 0, 5, 3, 0, '', both=True, tone=0.10)
    panel(wood, 0.55, 0.93, cx, 0.966, z + 0.002, 0, 0.13, 1.15, rows=5)
    flower(gilt, 0.085, cx, 0.98, z + 0.032, 0, 8, 0.026, 2)
    relief(darkwood, oval(0.29, 0.46, 14), [(0, 0), (0.0, 0.012), (0.014, 0.022), (0.03, 0.008)], cx, 0.98, z + 0.025)
    for k in range(9):
        y = 1.60 + k * 0.083
        if sx > 0 and k == 5:   # snapped: one end has come out of its slot
            slat(wood, cx - 0.02, y + 0.010, z - 0.004, 0.50, -30, 5.5, 0.1)
        elif sx < 0 and k == 2:   # put in new, never stained to match
            slat(rawwood, cx, y, z)
        else:
            slat(wood if k % 3 else darkwood, cx, y, z)
    shell(gilt, cx, 2.47, z, 0.24, 7, 0.024)
    for f in (-1, 1):
        scroll(gilt, cx + f * 0.20, 2.45, z, 0.055, 0.016, -f, (0.13, 0.02), 1.2, 7)
    # Inside: a flat panel, a worn plate with a knob to hold on to, and what somebody left there.
    board(darkwood, 0.54, 0.90, 0.012, cx, 0.966, z - 0.013, 'y', 180, 4, 3, 0.010, tone=0.25)
    board(darkwood, 0.54, 0.40, 0.012, cx, 2.595, z - 0.013, 'y', 180, 3, 2, 0.010, tone=0.15)
    hx, back, inner = sx * 0.051, z - 0.025, z - 0.0203
    if sx < 0:
        scratches(cx + 0.10, 1.22, inner, 9, 0.26)
        scratches(cx - 0.08, 1.05, inner, -14, 0.30)
        scratches(cx + 0.02, 1.49, z - 0.0232, 22, 0.085, 4, 0.017)
        for g in range(4):   # nights counted, low down, where somebody sat
            for k in range(4 if g < 3 else 2):
                sliver(wood, cx - 0.15 + g * 0.075 + k * 0.013, 0.72 + random.uniform(-0.004, 0.004), inner, random.uniform(0.048, 0.062), random.uniform(-5, 5), 0.004, 180, 0.8, 'raw')
            if g < 3:
                sliver(wood, cx - 0.13 + g * 0.075, 0.72, inner - 0.0006, 0.075, 58, 0.004, 180, 0.9, 'raw')
    else:
        scratches(cx - 0.09, 1.16, inner, -20, 0.34)
        scratches(hx + 0.01, 1.20, z - 0.0262, 4, 0.20, 3, 0.016)
        scratches(cx + 0.12, 0.86, inner, 12, 0.22)
        scratches(cx, 2.50, inner, 6, 0.20)
    relief(brass, oval(0.055, 0.17, 10), [(0, 0), (0.005, 0.005), (0.012, 0.007)], hx, 1.40, back, 180)
    keep(lathe('part', brass, [(0.010, 0), (0.009, 0.018), (0.021, 0.027), (0.019, 0.040), (0.0, 0.046)], 8, B((hx, 1.42, back - 0.004)), (-90, 0, 0)))
    # Outside brass: plate, knob, drop ring, hinges with their leaves.
    front = z + 0.025
    relief(brass, oval(0.075, 0.26, 12), [(0, 0), (0.006, 0.010), (0.016, 0.013)], hx, 1.36, front)
    turned(brass, [(0.012, 0), (0.012, 0.03), (0.026, 0.042), (0.024, 0.06), (0.0, 0.068)], hx, 1.41, front + 0.007, 8, (90, 0, 0))
    keep(torus('part', brass, 0.036, 0.007, B((hx, 1.355, front + 0.035)), (84, 0, 0), 9, 3))
    for k, y in enumerate((0.62, 1.50, 2.64)):
        metal = iron if sx > 0 and k == 1 else brass   # one hinge was replaced with what was in the drawer
        rod(metal, [(sx * PIN[0], y + d, PIN[1]) for d in (-0.058, 0.058)], 0.0105, 5)
        block(metal, 0.036, 0.10 if metal is brass else 0.15, 0.004, sx * 0.752, y, front + 0.001, 0)
    if sx < 0:   # the bead that covers the slit between the doors
        rod(darkwood, [(-0.015, y, front + 0.001) for y in (0.366, 1.0, 1.64, 2.3, 2.914)], 0.013, 6)
        # A split in the lower panel, held shut with two keys of new wood.
        zz = z + 0.002 + 0.026 * 1.15 + 0.0008
        crack([(cx - 0.176, 0.60), (cx - 0.170, 0.72), (cx - 0.178, 0.86), (cx - 0.171, 1.02), (cx - 0.176, 1.16)], zz)
        key(cx - 0.173, 0.72, zz + 0.0008, 0, 4)
        key(cx - 0.175, 1.03, zz + 0.0008, 0, -5)


def glove_in(x, y, z, mat):
    """A pale glove that hangs out of a cuff as if there were a hand in it."""
    bead(mat, (x, y - 0.030, z), (0.017, 0.045, 0.034), 8, 4)
    for k, (dz, long) in enumerate(((-0.022, 0.052), (-0.007, 0.066), (0.008, 0.070), (0.022, 0.060))):
        rod(mat, [(x, y - 0.055, z + dz), (x + 0.007, y - 0.075 - long * 0.5, z + dz * 1.15), (x - 0.004, y - 0.070 - long, z + dz * 1.1)], lambda t: 0.0092 - 0.0028 * t, 4)
    rod(mat, [(x + 0.010, y - 0.030, z + 0.024), (x + 0.028, y - 0.058, z + 0.034), (x + 0.026, y - 0.088, z + 0.030)], lambda t: 0.0095 - 0.003 * t, 4)


def boot(x, z, yaw, lean):
    """An old lace-up boot standing on the floor of the wardrobe."""
    first = len(parts)
    ring = lambda y, w, a, b, sag=0.0: [((w * math.cos(t)) + sag, y, (a + b) / 2 + (b - a) / 2 * math.sin(t)) for t in (math.tau * k / 7 for k in range(7))]
    loft(boot_black, [ring(0.0, 0.042, -0.055, 0.165), ring(0.020, 0.046, -0.058, 0.172), ring(0.055, 0.044, -0.056, 0.150), ring(0.085, 0.038, -0.052, 0.075), ring(0.13, 0.036, -0.050, 0.040), ring(0.21, 0.043, -0.054, 0.042, lean), ring(0.265, 0.046, -0.056, 0.044, lean * 2.2), ring(0.235, 0.036, -0.046, 0.034, lean * 2)], (False, True), 60)
    for y in (0.105, 0.135, 0.165, 0.195):
        rod(shirt, [(-0.018 + lean * y * 3, y, 0.040), (0.0 + lean * y * 3, y + 0.006, 0.046), (0.018 + lean * y * 3, y + 0.012, 0.040)], 0.0025, 3)
    move(parts[first:], (x, 0.376, z), yaw)


def wardrobe_shade(p, n, name):
    """Night gathers at the back of the inside; the middle of the floor is worn pale."""
    x, y, z = p
    if abs(x) > 0.8425 or not 0.36 < y < 2.932 or z > 0.47 or z < -0.612:
        return 1.0
    if name in ('oldwood', 'floorwood'):
        v = 0.20 + 0.72 * ease((z + 0.62) / 1.05)
        if name == 'floorwood':
            v *= 1 + 0.75 * math.exp(-(x / 0.33) ** 2 - ((z - 0.12) / 0.34) ** 2)
        return v * (0.75 if y > 2.6 else 1.0)
    return (0.62 if y > 2.6 else 0.62 + 0.38 * ease((z + 0.45) / 0.6)) if name != 'brass' else 0.8


def wardrobe():
    TIMBER.update(wood='walnut', darkwood='walnut_dark')
    for sx in (-1, 1):
        for sz in (-1, 1):
            if sx > 0 and sz > 0:   # this foot was lost: a block of firewood and a slip of card carry the corner
                board(rawwood, 0.15, 0.165, 0.15, sx * 0.835, 0.098, sz * 0.475, 'x', 9, 2, 2, 0.007, 'lrbt', tone=-0.35)
                board(rawwood, 0.17, 0.014, 0.17, sx * 0.835, 0.007, sz * 0.475, 'x', -6, 1, 1, 0.003, 'lrbt', tone=0.4)
                continue
            turned(darkwood, [(0.0, 0), (0.055, 0.0), (0.095, 0.05), (0.085, 0.10), (0.05, 0.13), (0.075, 0.16), (0.075, 0.19)], sx * 0.84, 0, sz * 0.48, 9 if sz > 0 else 5)
        block(darkwood, 0.054, 2.62, 1.105, sx * 0.873, 1.63, -0.0725, 0)
        # The side is a frame of its own round two panels.
        for zz, w in ((0.395, 0.125), (-0.535, 0.125)):
            board(wood, w, 2.62, 0.02, sx * 0.900, 1.63, zz, 'y', 90 * sx, 2, 5, 0.004, 'lr')
        for y, h in ((0.405, 0.125), (1.585, 0.12), (2.888, 0.105)):
            board(wood, 0.80, h, 0.02, sx * 0.898, y, -0.07, 'x', 90 * sx, 2, 3, 0.004, 'bt')
        for y, h in ((0.995, 1.05), (2.24, 1.18)):
            panel(darkwood, 0.80, h, sx * 0.898, y, -0.07, 90 * sx, strips=6, rows=4, knot=(0.08, -0.15) if y < 1 else (-0.12, 0.2), tone=0.15)
        # Fluted corner posts with a carved cap and foot; the doors hang on them.
        board(wood, 0.13, 2.62, 0.10, sx * 0.845, 1.63, 0.480, 'y', 0, 1, 5, 0.008, 'lr')
        for k in (-1, 0, 1):
            rod(darkwood, [(sx * 0.845 + k * 0.033, y, 0.529) for y in (0.62, 1.6, 2.62)], 0.012, 4)
        block(darkwood, 0.13, 0.20, 0.05, sx * 0.850, 0.44, 0.518, 0.010)
        block(darkwood, 0.13, 0.17, 0.05, sx * 0.850, 2.80, 0.518, 0.010)
        flower(gilt, 0.050, sx * 0.850, 2.80, 0.541, 0, 6, 0.024, 2)
    block(darkwood, 1.76, 2.62, 0.02, 0, 1.63, -0.628, 0)
    block(darkwood, 1.74, 0.05, 1.09, 0, 0.345, -0.065, 0)
    block(wood, 1.82, 0.05, 1.16, 0, 2.95, -0.04, 0)
    mould(wood, [(0.0, 0.17), (0.06, 0.17), (0.07, 0.19), (0.07, 0.27), (0.05, 0.30), (0.02, 0.32), (0.0, 0.345), (-0.06, 0.345)], 1.80, 0.545, -0.62, step=0.50)
    block(wood, 1.80, 0.17, 1.15, 0, 3.03, -0.045, 0)
    board(wood, 1.80, 0.17, 0.02, 0, 3.03, 0.530, 'x', 0, 2, 5, 0, '')
    for sx in (-1, 1):
        scroll(gilt, sx * 0.20, 3.035, 0.545, 0.058, 0.018, sx, (0.42, 0.03), 1.25, 8)
        scroll(gilt, sx * 0.74, 3.035, 0.545, 0.050, 0.016, -sx, (0.24, 0.03), 1.25, 8, -1)
    flower(gilt, 0.075, 0, 3.035, 0.541, 0, 8, 0.035, 2)
    for k in range(17):   # dentils: front, sides and underside; two have fallen off
        if k in (4, 13):
            continue
        x, a, b = -0.84 + k * 0.105, 0.025, 0.022
        verts = [(x + i * a, 3.135 + j * b, z) for z in (0.575, 0.535) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        t = random.uniform(-0.2, 0.3)
        colour(mesh(verts, [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7), (4, 5, 1, 0)], darkwood, angle=None), [grainy('walnut_dark', t + e) for e in (0.5, 0.2, 0.9, 0.7, -0.6, -0.6, -0.6, -0.6)])
        sharpen(parts[-1], 38)
    mould(wood, [(0.0, 3.11), (0.015, 3.155), (0.05, 3.165), (0.055, 3.185), (0.07, 3.215), (0.105, 3.235), (0.11, 3.27), (0.09, 3.285), (-0.5, 3.29)], 1.78, 0.54, -0.65, step=0.50)
    shell(gilt, 0, 3.275, 0.50, 0.155, 7, 0.021)
    for sx in (-1, 1):
        rod(wood, [(sx * (0.86 - 0.70 * t), 3.295 + 0.10 * t * t * (3 - 2 * t), 0.50) for t in (k / 6 for k in range(7))], lambda t: 0.018 + 0.016 * t, 5)
        scroll(wood, sx * 0.20, 3.37, 0.505, 0.05, 0.016, sx, (0.02, 0.0), 1.2, 8, -1)
        turned(darkwood, [(0.035, 0), (0.035, 0.02), (0.015, 0.035), (0.035, 0.07), (0.022, 0.105), (0.0, 0.135)], sx * 0.88, 3.28, 0.50, 8)
    # Inside: boards, floor, shelf with a hat box and a blanket, rail, clothes, a pair of boots.
    move(planks(oldwood, 1.68, 0.37, 2.925, 8, 3, 2), (0, 0, -0.606))
    for sx in (-1, 1):
        move(planks(oldwood, 1.04, 0.37, 2.925, 5, 2, 1), (sx * 0.838, 0, -0.085), -90 * sx)
    boot(-0.765, 0.13, 3, 0.0)
    boot(-0.660, 0.19, 12, 0.012)
    move(planks(floorwood, 1.68, -0.485, 0.600, 8, 5), (0, 0.372, 0), 0, 90)
    block(oldwood, 1.676, 0.024, 0.50, 0, 2.745, -0.353, 0)
    for sx in (-1, 1):
        block(oldwood, 0.024, 0.040, 0.48, sx * 0.822, 2.713, -0.353, 0)
        spun(brass, [(0.030, 0), (0.030, 0.006), (0.018, 0.012), (0.018, 0.02)], 0, 0, 0, 8)
        move(parts[-1:], (sx * 0.834, RAIL[0], RAIL[1]), 0, 0, -90 * sx)
    rod(brass, [(x, RAIL[0], RAIL[1]) for x in (-0.832, 0.832)], 0.0135, 8)
    spun(hatbox, [(0.150, 0), (0.152, 0.110), (0.160, 0.110), (0.160, 0.148), (0.150, 0.154), (0.0, 0.154)], -0.42, 2.758, -0.34, 13)
    rod(sash, [(-0.42 + 0.154 * math.cos(a), 2.825, -0.34 + 0.154 * math.sin(a)) for a in (math.tau * k / 13 for k in range(13))], 0.008, 3, True)
    for k, (w, m) in enumerate(((0.44, coat_grey), (0.42, plum), (0.40, shirt))):
        block(m, w, 0.042, 0.30, 0.40 + 0.01 * k, 2.780 + 0.043 * k, -0.33 + 0.01 * k, 0)
    clothes()
    glove_in(-0.646 + 0.026, RAIL[0] - 0.10 - 0.72, RAIL[1] + 0.238, lace)
    body = settle(take(), hook=wardrobe_shade)
    top = max(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:   # the crest ends at exactly 3.45
        if v.co.z > 3.2:
            v.co.z = 3.2 + (v.co.z - 3.2) * 0.25 / (top - 3.2)
    root = pivot('wardrobe', (0, 0, 0), [body])
    for sx, name in ((-1, 'doorLeft'), (1, 'doorRight')):
        door(sx)
        pivot(name, B((sx * PIN[0], 0, PIN[1])), [settle(take())], root)


# ---------------------------------------------------------------- dresser
def lining(cx, y, w, z0, z1, strips):
    """Old wallpaper on the drawer floor: faded stripes with sprigs, foxed at the edges."""
    step, rows = w / strips, 4
    page = lambda u, v, up=0.0: (cx - w / 2 + u, y + up, z1 + (z0 - z1) * v)
    for k in range(strips):
        verts = [page(step * (k + e), r / rows) for r in range(rows + 1) for e in (0, 1)]
        mesh(verts, [(r * 2, r * 2 + 1, r * 2 + 3, r * 2 + 2) for r in range(rows)], paper_light if k % 2 else paper_sage, angle=None)
        middle, flowers = step * (k + 0.5), 4 if k % 2 else 3
        for j in range(flowers):
            v = (j + 0.5) / flowers if k % 2 else (j + 1) / 4
            c = Vector(page(middle, v, 0.0011))
            verts, faces = [], []
            if k % 2:
                for q in range(4):   # four petals, a leaf-like cross turned by an eighth
                    a = math.pi / 4 + q * math.pi / 2
                    d, s = Vector((math.cos(a), 0, -math.sin(a))), Vector((-math.sin(a), 0, -math.cos(a)))
                    faces.append([len(verts) + i for i in range(4)])
                    verts += [c + d * 0.006, c + d * 0.024 - s * 0.012, c + d * 0.042, c + d * 0.024 + s * 0.012]
                mesh(verts, faces, paper_red, angle=None)
            else:
                mesh([c + Vector(o) for o in ((0, 0, 0.026), (0.013, 0, 0), (0, 0, -0.026), (-0.013, 0, 0))], [(0, 1, 2, 3)], paper_light, angle=None)


def drawer(name, cx, w, y, h, pulls, lock, strips, root, broken=None, crooked=0.0):
    drawer_front(w, h, cx, y, 0.415, pulls, lock, broken)
    if crooked:   # this one no longer runs true
        turn = Matrix.Translation(B((cx, y, 0))) @ Matrix.Rotation(math.radians(crooked), 4, 'Y') @ Matrix.Translation(-B((cx, y, 0)))
        for obj in parts:
            obj.data.transform(turn)
    low, half, tall = y - h / 2, w / 2 - 0.012, h - 0.075
    for s in (-1, 1):
        block(boxwood, 0.018, tall, 0.785, cx + s * (half - 0.009), low + 0.006 + tall / 2, 0.0, 0.003)
    block(boxwood, 2 * half - 0.036, tall - 0.012, 0.018, cx, low + 0.006 + tall / 2, -0.380, 0.003)
    block(boxwood, 2 * half - 0.034, 0.012, 0.77, cx, low + 0.010, 0.005, 0)
    floor = low + 0.0172
    lining(cx, floor, 2 * half - 0.040, -0.370, 0.391, strips)

    def shade(p, n, look_name):
        if not look_name.startswith('paper'):
            if look_name in ('wood', 'darkwood') and p[2] > 0.42:   # polished by a hundred years of fingers, dirty right round the plate
                near = min((((p[0] - cx - q) / 0.17) ** 2 + ((p[1] - y) / 0.10) ** 2 for q in pulls), default=9)
                return 1 + 0.45 * math.exp(-near)
            return 1.0
        u, v = min(1, (half - 0.02 - abs(p[0] - cx)) / 0.10), min(1, (0.38 - abs(p[2] - 0.01)) / 0.10)
        stain = noise.noise(Vector((p[0] * 4.0, p[2] * 4.0, y * 7))) + 0.5 * noise.noise(Vector((p[0] * 11, p[2] * 11, y * 7)))
        t = (0.66 + 0.34 * ease(max(0, min(u, v)))) * (1.0 + 0.26 * stain)
        return (t, t * (0.97 + 0.05 * stain), t * (0.90 + 0.12 * stain))
    node = pivot(name, (0, 0, 0), [settle(take(), 0.30, 0.34, hook=shade)], root)
    pivot(name + '_place', B((cx, floor + 0.0012, 0.0)), None, node)


def dresser_shade(p, n, name):
    x, y, z = p
    if abs(x) < 0.9605 and 0.23 < y < 1.16 and z < 0.43:
        return 0.16 + 0.84 * ease((z - 0.05) / 0.37)
    return 1.0


def dresser():
    TIMBER.update(wood='mahogany', darkwood='mahogany_dark')
    for sx in (-1, 1):
        board(wood, 0.90, 0.98, 0.05, sx * 0.985, 0.68, -0.03, 'y', 90 * sx, 4, 2, 0, 'lr')
        block(darkwood, 0.012, 0.98, 0.88, sx * 0.962, 0.68, -0.03, 0)
        panel(darkwood, 0.72, 0.80, sx * 1.01, 0.68, -0.04, 90 * sx, 0, 0.7, strips=5, rows=3, knot=(0.06, 0.05), tone=0.15)
        turned(wood, [(0.050, 0.20), (0.062, 0.23), (0.062, 0.28), (0.038, 0.31), (0.052, 0.36), (0.046, 0.52), (0.058, 0.62), (0.036, 0.66), (0.060, 0.70), (0.036, 0.74), (0.050, 0.82), (0.042, 1.00), (0.034, 1.08), (0.060, 1.11), (0.060, 1.16), (0.0, 1.162)], sx * 0.985, 0, 0.425, 12)
        board(wood, 0.052, 0.94, 0.045, sx * 0.943, 0.685, 0.385, 'y', 0, 1, 3, 0, 'lr')   # face frame: the drawers run inside it
        for sz in (-1, 1):
            zf = 0.42 * sz
            rod(darkwood, [(sx * 0.95, 0.24, zf - 0.02 * sz), (sx * 1.0, 0.17, zf + 0.02 * sz), (sx * 0.985, 0.09, zf + 0.01 * sz), (sx * 1.0, 0.035, zf + 0.03 * sz)], lambda t: 0.075 - 0.05 * math.sin(math.pi * min(1, t * 1.15) * 0.62) + 0.022 * t, 8)
            for k in (-1, 0, 1):
                bead(darkwood, (sx * 1.0 + k * 0.03, 0.027, zf + (0.062 - 0.012 * abs(k)) * sz), (0.021, 0.027, 0.034), 6, 3)
    # A splint with two screws holds the front left leg, which has been broken once.
    board(rawwood, 0.034, 0.17, 0.012, -1.0, 0.140, 0.452, 'y', 0, 1, 2, 0.003, 'lrbt', tone=-0.2, tilt=5)
    for y in (0.095, 0.185):
        dome(gilt, -1.0 - (y - 0.14) * 0.09, y, 0.458, 0.007, 6, True, 0.5)
    block(darkwood, 1.94, 0.98, 0.03, 0, 0.68, -0.465, 0)
    block(darkwood, 1.94, 0.03, 0.88, 0, 0.21, -0.03, 0)
    for y in (0.515, 0.845):
        block(darkwood, 1.92, 0.035, 0.830, 0, y, -0.035, 0)
        board(wood, 1.82, 0.035, 0.045, 0, y, 0.4025, 'x', 0, 1, 5, 0.004, 'bt')
    block(wood, 1.94, 0.03, 0.89, 0, 1.165, -0.02, 0)
    board(wood, 1.94, 0.045, 0.06, 0, 0.215, 0.40, 'x', 0, 1, 5, 0.006, 'bt')
    board(wood, 0.050, 0.300, 0.865, 0, 0.68, -0.0135, 'y', 0, 1, 2, 0.005, 'lr')
    shell(gilt, 0, 0.115, 0.42, 0.115, 7, 0.018)
    for sx in (-1, 1):
        scroll(darkwood, sx * 0.17, 0.165, 0.425, 0.045, 0.015, sx, (0.55, 0.035), 1.3, 12, -1)
        scroll(darkwood, sx * 0.83, 0.17, 0.425, 0.035, 0.012, -sx, (0.20, 0.02), 1.2, 10, -1)
    mould(wood, [(-0.06, 1.155), (0.02, 1.16), (0.03, 1.178), (0.055, 1.185), (0.075, 1.20), (0.075, 1.222), (0.062, 1.235)], 2.05, 0.45, -0.525)
    table_top(wood, 2.174, 1.235, 0.512, -0.525, 4, 2, 7)
    stain(wood, 0.24, 1.2362, 0.20, 0.043)
    stain(wood, 0.31, 1.2364, 0.25, 0.043, -0.6)
    stain(wood, -0.30, 1.2362, 0.33, 0.036, 0.9)
    low = min(v.co.z for o in parts for v in o.data.vertices)
    for o in parts:
        for v in o.data.vertices:
            if v.co.z < 0.1:
                v.co.z = 0.1 + (v.co.z - 0.1) * 0.1 / (0.1 - low)
    root = pivot('dresser', (0, 0, 0), [settle(take(), hook=dresser_shade)])
    drawer('drawerTop', 0, 1.82, 1.005, 0.275, (-0.52, 0.52), True, 13, root)
    drawer('drawerLeft', -0.4725, 0.875, 0.680, 0.283, (0.0,), False, 7, root)
    drawer('drawerRight', 0.4725, 0.875, 0.680, 0.280, (0.0,), False, 7, root, None, 0.45)
    drawer('drawerBottom', 0, 1.82, 0.3675, 0.247, (-0.52, 0.52), True, 13, root, 0.52)


# ---------------------------------------------------------------- things to find
CROWN = [(-0.50, -0.42), (0.50, -0.42), (0.62, 0.34), (0.27, 0.02), (0.0, 0.52), (-0.27, 0.02), (-0.62, 0.34)]


def coin(x, y, z, r=0.026, tilt=0, yaw=0, tip=0, sides=16, emblem=True):
    first = len(parts)
    spun(gold, ([(r * 0.96, 0), (r, 0.0010)] if sides > 12 else [(r, 0)]) + [(r, 0.0040), (r * 0.86, 0.0046), (r * 0.80, 0.0030), (0, 0.0030)], sides=sides, angle=30)
    if (tilt or tip) and sides > 12:
        flat(gold, [(r * 0.96 * math.cos(-math.tau * k / sides), r * 0.96 * math.sin(-math.tau * k / sides)) for k in range(sides)], 0)
        move(parts[-1:], tip=90)
    if emblem:
        plate(gold_light, [(a * r * 0.86, b * r * 0.86) for a, b in CROWN], [(0, 0.0026), (0.0008, 0.0046)], back=False)
        move(parts[-1:], tip=90)
    move(parts[first:], (x, y, z), yaw, tip, tilt)


def coins_small():
    coin(-0.026, 0, -0.012, yaw=20)
    coin(0.030, 0, -0.020, yaw=-35)
    coin(0.004, 0, 0.034, yaw=8)
    coin(0.004, 0.0060, -0.006, yaw=-12, tilt=5, tip=-6)
    small('coins_small')


def coins_large():
    # The purse lies on its side with the mouth towards the right front.
    n, rings = 16, []
    for s, r, fold in ((0.0, 0.022, 0.0), (0.008, 0.040, 0.02), (0.028, 0.052, 0.03), (0.055, 0.053, 0.05), (0.080, 0.041, 0.10), (0.100, 0.020, 0.20), (0.111, 0.023, 0.22), (0.128, 0.038, 0.18)):
        ring = []
        for k in range(n):
            a = math.tau * k / n
            rr = r * (1 + fold * math.cos(8 * a) + 0.05 * math.sin(3 * a + s * 40))
            ring.append((rr * math.cos(a) * 1.10, max(0.0005, 0.036 + rr * math.sin(a) * 0.92 - 0.10 * max(0, s - 0.06)), s))
        rings.append(ring)
    loft(purse, rings, (True, False))
    flat(purse_dark, [(0.030 * math.cos(math.tau * k / 10), 0.031 + 0.027 * math.sin(math.tau * k / 10)) for k in range(10)], 0.121)
    rod(gold_cord, [(0.0235 * math.cos(a) * 1.10, max(0.002, 0.0325 + 0.0225 * math.sin(a)), 0.104) for a in (math.tau * k / 8 for k in range(8))], 0.0034, 3, True)
    for s in (-1, 1):
        rod(gold_cord, [(s * 0.010, 0.053, 0.104), (s * 0.026, 0.048, 0.112), (s * 0.044, 0.018, 0.108), (s * 0.058, 0.003, 0.120)], 0.0026, 3)
        bead(gold_cord, (s * 0.061, 0.005, 0.122), (0.005, 0.005, 0.006), 4, 3)
    move(parts[:], (-0.055, 0, -0.050), 42)
    coin(0.030, 0.012, 0.024, yaw=30, tip=24, tilt=10, sides=11)
    coin(0.062, 0, 0.022, yaw=10, sides=11, emblem=False)
    coin(0.040, 0, 0.066, yaw=-30, sides=11)
    coin(0.092, 0, 0.060, yaw=60, sides=11)
    coin(0.066, 0.0052, 0.050, yaw=-15, tilt=4, tip=5, sides=11)
    coin(0.112, 0.0, 0.012, yaw=5, sides=10, emblem=False)
    small('coins_large')


def roomkey():
    # Drawn as on a page (y up the page, z towards the viewer), then laid down.
    z = 0.0075
    for a in (90, 180, 270):
        keep(torus('part', brass, 0.0150, 0.0046, B((-0.068 + 0.0190 * math.cos(math.radians(a)), 0.0190 * math.sin(math.radians(a)), z)), (90, 0, 0), 12, 4))
    dome(brass, -0.068, 0, z + 0.002, 0.0095, 8)
    first = len(parts)
    spun(brass, [(0.0070, -0.022), (0.0060, 0.0), (0.0110, 0.003), (0.0110, 0.007), (0.0070, 0.010), (0.0095, 0.015), (0.0060, 0.020), (0.0058, 0.105), (0.0082, 0.108), (0.0082, 0.112), (0.0056, 0.115), (0.0056, 0.142), (0.0040, 0.146), (0, 0.147)], sides=8, angle=50)
    move(parts[first:], (-0.046, 0, z), 0, 0, 90)
    bit = [(0.064, 0.0), (0.064, -0.036), (0.072, -0.036), (0.072, -0.026), (0.077, -0.026), (0.077, -0.038), (0.086, -0.038), (0.086, -0.021), (0.090, -0.021), (0.090, -0.034), (0.096, -0.034), (0.096, 0.0)]
    plate(brass, bit, [(0, -0.0042), (0, 0.0032), (0.0012, 0.0042)], (0, 0, z))
    # Round enamel tag on a split ring, plain side up: the game writes the number on it.
    tx, ty = -0.030, -0.066
    spun(brass, [(0.034, 0), (0.0352, 0.0012), (0.0352, 0.0045), (0.0325, 0.0058), (0.0300, 0.0044)], tx, ty, 0, 20, True)
    flat(enamel, [(0.0305 * math.cos(math.tau * k / 20), 0.0305 * math.sin(math.tau * k / 20)) for k in range(20)], 0.0047, (tx, ty, 0))
    hole = (tx - 0.020, ty + 0.0335)
    keep(torus('part', brass, 0.0062, 0.0020, B((hole[0], hole[1], 0.004)), (90, 0, 0), 9, 4))
    keep(torus('part', brass, 0.0135, 0.0014, B((hole[0] - 0.006, hole[1] + 0.010, 0.007)), (78, 14, 0), 11, 3))
    move(parts[:], tip=90, yaw=14)
    small('roomkey')


def lockpicks():
    sheet(leather, coil(0.0055, 0.0165, 1.8, -0.100, 0.0185, 18) + [(-0.06, 0.0018), (0.0, 0.0022), (0.06, 0.0018), (0.108, 0.0030), (0.122, 0.0065)], 0.0032, 0.130)
    first = len(parts)   # pocket with its stitching, drawn as on a page
    plate(leather_light, rect(0.170, 0.056, 0.024, -0.032), [(0, 0), (0, 0.0050), (0.0016, 0.0064)], (0, 0, 0.002), back=False)
    for k in range(6):
        x = -0.054 + k * 0.0312
        flat(thread_pale, rect(0.0016, 0.046, x, -0.032), 0.0090)
    flat(thread_pale, rect(0.160, 0.0016, 0.024, -0.0075), 0.0090)
    move(parts[first:], tip=90)
    tips = ([(0, -0.060), (0.0022, -0.066), (0.0075, -0.069)], [(0.002, -0.052), (-0.002, -0.056), (0.002, -0.060), (-0.002, -0.064), (0.0015, -0.069)], [(0, -0.058), (0.004, -0.063), (0, -0.070)],
            [(0, -0.062), (-0.004, -0.0665), (0.0005, -0.071)], [(0, -0.058), (0.004, -0.0625), (0.013, -0.0625)])
    for k, tip in enumerate(tips):
        x = -0.0384 + k * 0.0312
        rod(steel, [(x, 0.0075, 0.010), (x, 0.0085, -0.004)] + [(x + a, 0.0078, b) for a, b in tip], 0.0021, 4)
        spun(steel if k % 2 else brass, [(0.0036, 0), (0.0044, 0.002), (0.0036, 0.004), (0.0036, 0.016), (0, 0.017)], 0, 0, 0, 6)
        move(parts[-1:], (x, 0.0080, -0.016 + 0.004 * (k % 2)), 0, -90)
    # Strap with a buckle, hanging loose from the roll.
    sheet(leather_light, [(-0.112, 0.0365), (-0.100, 0.0375), (-0.086, 0.0335), (-0.079, 0.020), (-0.070, 0.006), (-0.050, 0.0045), (-0.034, 0.0060)], 0.0026, 0.014)
    move(parts[-1:], (0, 0, 0.030))
    plate(brass, rect(0.016, 0.020), [(0, 0), (0.001, 0.003), (0.004, 0.003), (0.004, 0.001)], back=False)
    move(parts[-1:], (-0.052, 0.0060, 0.030), 0, 90)
    small('lockpicks')


def vitamins():
    spun(glass, [(0, 0.002), (0.024, 0), (0.0310, 0.003), (0.0330, 0.008), (0.0330, 0.086), (0.0310, 0.094), (0.0240, 0.101), (0.0155, 0.106), (0.0150, 0.111)], sides=18, angle=60)
    spun(enamel, [(0.0175, 0.109), (0.0190, 0.111), (0.0190, 0.128), (0.0170, 0.132), (0, 0.132)], sides=14)
    for k in range(7):
        a = math.radians(-78 + 26 * k)
        block(ink, 0.0022, 0.016, 0.0022, 0.0187 * math.sin(a), 0.1195, 0.0187 * math.cos(a), 0)
    wrap(paper_light, 0.03345, -86, 86, 0.014, 0.082, 10)
    wrap(paper_red, 0.03385, -86, 86, 0.062, 0.078, 10)
    wrap(paper_green, 0.03385, -86, 86, 0.0165, 0.0195, 10)
    # A capsule in the header, a green chemist's cross below it, and lines of small print.
    wrap(paper_light, 0.0343, -34, 34, 0.0665, 0.0735, 5)
    wrap(paper_green, 0.0343, -52, -36, 0.026, 0.056, 2)
    wrap(paper_green, 0.0345, -62, -26, 0.036, 0.046, 4)
    for y, a in ((0.050, 62), (0.043, 48), (0.036, 60), (0.029, 38)):
        wrap(ink, 0.0342, -14, a, y, y + 0.0030, 4)
    move(parts[:], (0, 0.0331, 0.045), 0, 90)
    move(parts[:], yaw=32)
    for x, z, yaw in ((0.052, 0.040, 20), (0.070, 0.012, 75)):
        first = len(parts)
        spun(pill, [(0, -0.010), (0.0042, -0.0085), (0.0055, -0.005), (0.0055, 0.0)], sides=8, angle=70)
        spun(paper_red, [(0.0056, 0.0), (0.0056, 0.005), (0.0043, 0.0085), (0, 0.010)], sides=8, angle=70)
        move(parts[first:], (x, 0.0056, z), yaw, 0, 90)
    small('vitamins')


def bandage():
    roll = coil(0.0085, 0.0365, 3.0, 0, 0.0392, 36)
    sheet(gauze, roll + [(0.020, 0.0032), (0.038, 0.0068), (0.056, 0.0040), (0.074, 0.0030), (0.086, 0.0058)], 0.0054, 0.062)
    for s in (-1, 1):   # woven blue selvedge along both edges, round the roll and on the loose end
        z = s * 0.0245
        outer = [(x + (x / 0.0365) * 0.0033, 0.0392 + (y - 0.0392) * 1.09) for x, y in roll[-12:-1]]
        for line, e in ((outer, -0.0020), ([(0.026, 0.0082), (0.038, 0.0101), (0.056, 0.0073), (0.074, 0.0062)], 0.0020)):
            verts = [(x, y, z + q) for x, y in line for q in (e, -e)]
            mesh(verts, [(k * 2, k * 2 + 2, k * 2 + 3, k * 2 + 1) for k in range(len(line) - 1)], selvedge, angle=None)
    first = len(parts)   # safety pin, drawn as on a page
    loop = [(0.024, 0.0065, 0), (-0.018, 0.0060, 0), (-0.024, 0.0068, 0), (-0.0275, 0.0035, 0), (-0.0255, -0.0005, 0), (-0.0215, 0.0025, 0), (-0.0215, -0.0045, 0), (0.0, -0.0075, 0.002), (0.024, -0.0050, 0)]
    rod(steel, loop, 0.0013, 5)
    plate(steel, [(0.021, -0.0075), (0.029, -0.0060), (0.031, 0.001), (0.029, 0.0085), (0.021, 0.0095)], [(0, -0.0026), (0, 0.0016), (0.0016, 0.0030)])
    move(parts[first:], (0.057, 0.0095, 0.002), 78, 90)
    move(parts[:], yaw=-28)
    small('bandage', lambda p, n, name: 0.86 + 0.16 * noise.noise(Vector((p[0] * 30, p[1] * 90, p[2] * 30))) if name == 'gauze' else 1.0)


def battery():
    spun(black, [(0.0300, 0.012), (0.0300, 0.110)], sides=18)
    spun(brass, [(0, 0), (0.0270, 0), (0.0310, 0.003), (0.0322, 0.007), (0.0310, 0.012), (0.0322, 0.015), (0.0300, 0.017)], sides=18, angle=60)
    spun(brass, [(0.0300, 0.105), (0.0322, 0.107), (0.0310, 0.110), (0.0322, 0.115), (0.0290, 0.119), (0.0235, 0.119)], sides=18, angle=60)
    spun(black, [(0.0240, 0.119), (0.0225, 0.1165), (0.0120, 0.1165)], sides=12)
    spun(brass, [(0.0120, 0.116), (0.0120, 0.127), (0.0095, 0.130), (0, 0.130)], sides=10)
    wrap(paper_light, 0.0305, -80, 80, 0.030, 0.092, 9)
    wrap(paper_red, 0.0309, -80, 80, 0.0835, 0.0895, 9)
    wrap(paper_red, 0.0309, -80, 80, 0.0325, 0.0385, 9)
    for half in ([(-0.0025, 0.0805), (-0.0105, 0.0585), (0.0005, 0.0585), (0.0075, 0.0805)], [(-0.0010, 0.0620), (-0.0060, 0.0410), (0.0105, 0.0655), (0.0010, 0.0655)]):   # a spark
        mesh([(x, y, math.sqrt(0.0318 ** 2 - x * x)) for x, y in half], [(0, 1, 2, 3)], black, angle=None)
    wrap(black, 0.0311, 36, 62, 0.0690, 0.0725, 2)
    wrap(black, 0.0313, 46, 52, 0.0640, 0.0775, 1)
    wrap(black, 0.0311, 36, 62, 0.0470, 0.0505, 2)
    rod(red_wire, curve([(0.006, 0.123, 0.010), (0.020, 0.133, 0.022), (0.034, 0.128, 0.004), (0.046, 0.112, -0.020), (0.050, 0.092, -0.0285)], 3), 0.0022, 5)
    move(parts[:], (0, 0.0322, 0), 62, 90)
    small('battery')


def crucifix():
    def arm(long, flare=1.0):
        side = [(0.0095, 0.0095), (0.0125, long - 0.026), (0.0215 * flare, long - 0.0235), (0.0245 * flare, long - 0.0150), (0.0170 * flare, long - 0.0095), (0.0125, long - 0.0015)]
        return side + [(0, long + 0.0055)] + [(-a, b) for a, b in reversed(side[1:])]
    outline_pts = []
    for turn, long in ((0, 0.072), (90, 0.066), (180, 0.140), (270, 0.066)):
        a = math.radians(turn)
        outline_pts += [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in arm(long)]
    plate(glow, outline_pts, [(-0.0022, 0.0004), (-0.0020, 0.0048)], back=False, angle=None)
    plate(silver, outline_pts, [(0.0004, 0.0), (0.0, 0.0090), (0.0018, 0.0112), (0.0036, 0.0100)], back=False)
    b = 0.0046
    wooden = [(b, b), (b, 0.050), (-b, 0.050), (-b, b), (-0.044, b), (-0.044, -b), (-b, -b), (-b, -0.116), (b, -0.116), (b, -b), (0.044, -b), (0.044, b)]
    plate(ebony, wooden, [(-0.0004, 0.0090), (0, 0.0122), (0.0014, 0.0132)], back=False)
    for k in range(4):   # rays between the arms
        a = math.radians(45 + 90 * k)
        d, s = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))
        for t, long in ((-0.30, 0.0235), (0, 0.031), (0.30, 0.0235)):
            e = (d + s * t).normalized()
            q = Vector((-e.y, e.x))
            plate(silver, [tuple(e * 0.008 - q * 0.0026), tuple(e * long), tuple(e * 0.008 + q * 0.0026)], [(0, 0.003), (0.0004, 0.0092)], back=False)
    flower(silver, 0.0135, 0, 0, 0.0118, 0, 6, 0.0045)
    dome(glow, 0, 0, 0.0160, 0.0048, 8)
    for x, y in ((0, 0.0605), (0.0545, 0), (-0.0545, 0), (0, -0.1285)):
        dome(glow, x, y, 0.0100, 0.0042)
    keep(torus('part', silver, 0.0070, 0.0016, B((0, 0.0835, 0.0065)), (90, 0, 0), 9, 3))
    move(parts[:], tip=90, yaw=-16)
    small('crucifix')


def lighterfuel():
    n = 16
    ring = lambda y, k, thin=1.0: [(math.copysign(abs(math.cos(a)) ** 0.62, math.cos(a)) * 0.0365 * k, y, math.copysign(abs(math.sin(a)) ** 0.62, math.sin(a)) * 0.0185 * k * thin) for a in (math.tau * j / n for j in range(n))]
    loft(steel, [ring(0, 0.95), ring(0.002, 1.04), ring(0.007, 1.04), ring(0.008, 1.0)], (True, False), 50)
    loft(tin_red, [ring(0.008, 1.0), ring(0.103, 1.0)], (False, False), 60)
    loft(steel, [ring(0.103, 1.0), ring(0.104, 1.04), ring(0.109, 1.04), ring(0.113, 0.88), ring(0.119, 0.42, 1.5)], (False, True), 50)
    spun(brass, [(0.0105, 0.118), (0.0105, 0.124), (0.0070, 0.127), (0.0060, 0.140), (0.0085, 0.141), (0.0085, 0.150), (0.0050, 0.153), (0, 0.153)], sides=10, angle=35)
    plate(paper_light, [(x, y + 0.055) for x, y in oval(0.050, 0.064, 14)], [(0, 0.0165), (0.0006, 0.0192)], back=False)
    flame = lambda k: [(0, -0.022 * k), (0.0105 * k, -0.017 * k), (0.0140 * k, -0.005 * k), (0.0100 * k, 0.006 * k), (0.0060 * k, 0.012 * k), (0.0030 * k, 0.026 * k), (-0.0040 * k, 0.012 * k), (-0.0075 * k, 0.002 * k), (-0.0115 * k, 0.007 * k), (-0.0140 * k, -0.006 * k), (-0.0100 * k, -0.017 * k)]
    plate(paper_red, flame(1.0), [(0, 0.0190), (0.0005, 0.0200)], (0, 0.054, 0), back=False)
    flat(paper_amber, flame(0.55), 0.0206, (0.0005, 0.048, 0))
    for y in (0.0145, 0.0965):
        flat(paper_light, rect(0.052, 0.0034, 0, y), 0.0189)
    move(parts[:], (0, 0.0193, 0.07), 0, 90)
    move(parts[:], yaw=24)
    small('lighterfuel')


# ---------------------------------------------------------------- junk
def envelope(at=(0, 0, 0), yaw=0, w=0.168, h=0.112, mat=None):
    first = len(parts)
    plate(mat or paper_light, rect(w, h), [(0.0006, 0), (0, 0.0014), (0.0008, 0.0030)], back=False)
    return first


def letter():
    first = envelope()
    w, h = 0.084, 0.056
    for s in (-1, 1):
        pts = [(s * w * 0.985, -h * 0.97), (s * w * 0.985, h * 0.97), (s * 0.010, -0.004)]
        plate(paper_cream, pts if s > 0 else pts[::-1], [(0, 0.0030), (0.0006, 0.0036)], back=False)
    plate(paper_light, [(-w * 0.95, -h * 0.97), (w * 0.95, -h * 0.97), (0.006, 0.004), (-0.006, 0.004)], [(0, 0.0032), (0.0006, 0.0044)], back=False)
    plate(paper_cream, [(0.012, -0.016), (w * 0.985, h * 0.98), (-w * 0.985, h * 0.98), (-0.012, -0.016)], [(0, 0.0040), (0.0010, 0.0058)], back=False)
    # Wax: a lumpy pool, a pressed ring, the hotel's crown.
    blob = [((0.0175 + 0.0022 * math.sin(3 * a) + 0.0016 * math.sin(5 * a + 1)) * math.cos(a), (0.0175 + 0.0022 * math.sin(3 * a) + 0.0016 * math.sin(5 * a + 1)) * math.sin(a)) for a in (math.tau * k / 18 for k in range(18))]
    plate(wax, blob, [(0, 0.0050), (0.0006, 0.0082), (0.0026, 0.0096), (0.0050, 0.0092), (0.0058, 0.0076)], (0, -0.013, 0), back=False)
    plate(wax, [(a * 0.0125, b * 0.0125) for a, b in CROWN], [(0, 0.0074), (0.0007, 0.0094)], (0, -0.013, 0), back=False)
    move(parts[first:], tip=90, yaw=-12)
    small('letter')


def letters():
    y = 0
    for k, mat in enumerate((paper_cream, paper_light, paper_blue_pale, paper_cream, paper_light)):
        first = len(parts)
        plate(mat, rect(0.150 - 0.004 * (k % 3), 0.100 - 0.003 * (k % 2)), [(0.0006, 0), (0, 0.0014), (0.0008, 0.0044)], back=False)
        if k == 4:   # address and a stamp
            for j, w in enumerate((0.052, 0.060, 0.036)):
                flat(ink, rect(w, 0.0022, 0.022 + w / 2 - 0.028, -0.016 - 0.0095 * j), 0.0048)
            plate(paper_red, rect(0.018, 0.022, 0.058, 0.033), [(0, 0.0044), (0.0006, 0.0050)], back=False)
            flat(paper_light, oval(0.010, 0.013, 8), 0.0053, (0.058, 0.033, 0))
        move(parts[first:], (random.uniform(-0.003, 0.003), y, random.uniform(-0.003, 0.003)), random.uniform(-3.5, 3.5), 90)
        y += 0.0046
    block(ribbon, 0.011, y + 0.0016, 0.1045, -0.022, y / 2 + 0.0004, 0, 0)
    block(ribbon, 0.1545, y + 0.0016, 0.011, 0, y / 2 + 0.0004, -0.006, 0)
    top = y + 0.0015
    for s in (-1, 1):   # the bow: two loops standing up, two tails
        path = [(0, 0.002), (s * 0.014, 0.011), (s * 0.028, 0.012), (s * 0.033, 0.006), (s * 0.026, 0.0025), (s * 0.012, 0.0025), (0, 0.002)]
        sheet(ribbon, path, 0.0012, 0.0095, 60)
        move(parts[-1:], (-0.022, top, -0.006), 18 * s)
        sheet(ribbon, [(0, 0.0025), (s * 0.016, 0.0035), (s * 0.030, 0.0010), (s * 0.042, 0.0015)], 0.0012, 0.0085, 60)
        move(parts[-1:], (-0.022, top, -0.004), -38 * s)
    bead(ribbon, (-0.022, top + 0.003, -0.006), (0.0055, 0.0038, 0.0060), 6, 3)
    move(parts[:], yaw=9)
    small('letters')


def pencil():
    spun(pencil_paint, [(0, 0), (0.0048, 0.0), (0.0056, 0.003), (0.0052, 0.010), (0.0060, 0.016), (0.0060, 0.128)], sides=6, angle=25)
    spun(gold_paint, [(0.0062, 0.020), (0.0062, 0.026)], sides=6)
    spun(raw_wood, [(0.0060, 0.128), (0.0022, 0.152)], sides=6, angle=25)
    spun(ink, [(0.0022, 0.152), (0.0004, 0.162), (0, 0.162)], sides=6)
    move(parts[:], (0, 0.0055, 0), 0, 0, 90)
    for x, z, a in ((0.105, 0.012, 20), (0.118, 0.018, 70), (0.096, 0.017, 130)):   # shavings
        sheet(raw_wood, [(0.0035 * math.cos(t), 0.0035 + 0.003 * math.sin(t)) for t in (-1.6, -0.4, 0.8, 2.0)], 0.0007, 0.007, 60)
        move(parts[-1:], (x, 0, z), a)
    move(parts[:], yaw=24)
    small('pencil')


def watch():
    n = 18
    spun(brass, [(0.0200, 0), (0.0290, 0.0045), (0.0310, 0.0085), (0.0295, 0.0125), (0.0262, 0.0140), (0.0250, 0.0122)], 0, 0, 0, n, True, 50)
    flat(enamel, [(0.0254 * math.cos(math.tau * k / n), 0.0254 * math.sin(math.tau * k / n)) for k in range(n)], 0.0122)
    for k in range(12):
        a, long = math.tau * k / 12, 0.0062 if k % 3 == 0 else 0.0036
        d, s = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a))) * (0.0011 if k % 3 == 0 else 0.0007)
        flat(ink, [tuple(d * (0.0228 - long) - s), tuple(d * 0.0228 - s), tuple(d * 0.0228 + s), tuple(d * (0.0228 - long) + s)], 0.0126)
    for a, long, wide in ((118, 0.0125, 0.0017), (84, 0.0185, 0.0012)):   # stopped at five to eleven
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a))))
        s = Vector((-d.y, d.x)) * wide
        flat(ink, [tuple(-d * 0.004), tuple(d * long * 0.6 - s), tuple(d * long), tuple(d * long * 0.6 + s)], 0.0131)
    flat(paper_grey, [(-0.024, -0.004), (-0.009, -0.0075), (0.004, -0.018), (0.007, -0.0235), (0.0032, -0.0180), (-0.0095, -0.0085)], 0.0136)   # cracked glass
    spun(brass, [(0.0035, 0), (0.0035, 0.004), (0.0060, 0.005), (0.0060, 0.010), (0, 0.011)], 0, 0.030, 0.0075, 7)
    keep(torus('part', brass, 0.0085, 0.0014, B((0, 0.0455, 0.0062)), (90, 0, 0), 9, 3))
    rod(brass, [(0.006, 0.052, 0.003), (0.024, 0.060, 0.0025), (0.044, 0.050, 0.0025), (0.050, 0.030, 0.0025), (0.044, 0.010, 0.0025), (0.052, -0.012, 0.0025), (0.044, -0.030, 0.0025)], lambda t: 0.0021 if round(t * 6) % 2 else 0.0016, 4)
    move(parts[:], tip=90, yaw=10)
    small('watch')


def comb():
    teeth, left, pts = 17, -0.066, []
    for k in range(teeth):
        x = left + k * 0.0080
        drop = {5: 0.020, 11: 0.013, 12: 0.017}.get(k, 0.036)
        pts += [(x, -0.004), (x + 0.0010, -drop), (x + 0.0032, -drop), (x + 0.0044, -0.004)]
    pts += [(0.070, -0.032), (0.072, 0.006)] + [(0.072 * math.cos(a), 0.006 + 0.016 * math.sin(a) ** 0.7) for a in (math.pi * k / 8 for k in range(1, 8))] + [(-0.072, 0.006), (-0.071, -0.032)]
    plate(horn, pts, [(0, 0), (0.0003, 0.0042)], back=False, angle=40)
    for k in range(5):
        dome(brass, -0.044 + 0.022 * k, 0.0105, 0.0040, 0.0024, 5)
    move(parts[:], tip=90, yaw=-20)
    small('comb', lambda p, n, name: 0.55 + 1.5 * max(0, 0.45 + noise.noise(Vector((p[0] * 55, p[2] * 90, 3)))) if name == 'horn' else 1.0)


def thread():
    spun(raw_wood, [(0.0165, 0), (0.0180, 0.0015), (0.0180, 0.0050), (0.0110, 0.0085)], sides=11, angle=35)
    spun(thread_red, [(0.0125, 0.0080), (0.0152, 0.0115), (0.0145, 0.0150), (0.0158, 0.0185), (0.0148, 0.0220), (0.0156, 0.0255), (0.0125, 0.0310)], sides=10, angle=80)
    spun(raw_wood, [(0.0110, 0.0300), (0.0180, 0.0335), (0.0180, 0.0370), (0.0165, 0.0385), (0.0050, 0.0385), (0.0042, 0.0340), (0, 0.0340)], sides=11, angle=35)
    rod(thread_red, curve([(0.0152, 0.018, 0.004), (0.022, 0.010, 0.012), (0.032, 0.0010, 0.022), (0.050, 0.0010, 0.014), (0.062, 0.0010, 0.030), (0.046, 0.0012, 0.044), (0.022, 0.0018, 0.036)], 2), 0.0009, 3)
    rod(steel, [(0.020, 0.0018, 0.0352), (0.010, 0.0015, 0.0375), (-0.036, 0.0009, 0.049)], lambda t: 0.0014 * (1 - 0.8 * t), 3)
    small('thread')


def photo():
    w, h = 0.116, 0.150
    plate(darkwood, rect(w, h), [(0, 0), (0, 0.0080), (0.0025, 0.0105), (0.0055, 0.0115), (0.0095, 0.0085), (0.0110, 0.0060)], back=False)
    plate(gold_paint, rect(w - 0.021, h - 0.021), [(0, 0.0060), (0.0004, 0.0078), (0.0020, 0.0078), (0.0026, 0.0062)], back=False)
    flat(paper_cream, rect(w - 0.026, h - 0.026), 0.0064)
    flat(sepia, oval(0.070, 0.098, 16), 0.0068)
    # The sitter: shoulders, a high collar, hair, and a smooth face with nothing in it.
    flat(sepia_dark, [(-0.0265, -0.0335), (0, -0.0480), (0.0265, -0.0335), (0.0235, -0.0200), (0.0100, -0.0120), (-0.0100, -0.0120), (-0.0235, -0.0200)], 0.0072)
    flat(paper_light, [(-0.0062, -0.0170), (0, -0.0250), (0.0062, -0.0170), (0.0056, -0.0060), (-0.0056, -0.0060)], 0.0076)
    flat(sepia_dark, [(x, y + 0.0110) for x, y in oval(0.0290, 0.0400, 12)], 0.0075)
    flat(paper_light, [(x, y + 0.0065) for x, y in oval(0.0215, 0.0300, 12)], 0.0080)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - 0.0085), sy * (h / 2 - 0.0085)
            plate(gold_paint, [(x, y - 0.0095), (x + 0.0095, y), (x, y + 0.0095), (x - 0.0095, y)], [(0, 0.0080), (0.0010, 0.0122)], back=False)
            dome(gold_paint, x, y, 0.0120, 0.0040, 6)
    move(parts[:], tip=90, yaw=13)
    small('photo')


def glove():
    # A left glove lying palm down, fingers slack. Drawn as on a page, then pressed flat.
    ring = lambda y, x, w, d, n=8: [(x + w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), y, d * math.sin(a)) for a in (math.tau * k / n for k in range(n))]
    loft(leather_dark, [ring(-0.052, 0, 0.034, 0.013), ring(-0.028, 0.001, 0.028, 0.013), ring(0.004, 0.002, 0.040, 0.017), ring(0.034, 0.0, 0.041, 0.014)])
    loft(leather_light, [ring(-0.066, 0, 0.040, 0.0150), ring(-0.062, 0, 0.0405, 0.0165), ring(-0.050, 0, 0.0350, 0.0150)], angle=50)
    for x, long, lean, r in ((-0.0295, 0.044, -0.010, 0.0088), (-0.0100, 0.060, -0.004, 0.0098), (0.0100, 0.063, 0.004, 0.0100), (0.0295, 0.054, 0.013, 0.0096)):
        rod(leather_dark, [(x, 0.026, 0), (x + lean * 0.4, 0.034 + long * 0.5, 0.004), (x + lean, 0.032 + long * 0.92, 0), (x + lean * 1.1, 0.032 + long, -0.004)], lambda t, q=r: q * (1.0 if t < 0.7 else 0.55), 6)
    rod(leather_dark, [(0.028, -0.018, 0), (0.048, 0.004, 0.003), (0.058, 0.028, 0), (0.060, 0.036, -0.003)], lambda t: 0.0115 * (1.0 if t < 0.7 else 0.55), 6)
    for x in (-0.018, 0.0, 0.018):
        rod(leather_light, [(x * 0.8, -0.014, 0.0165), (x, 0.010, 0.0185), (x * 1.05, 0.028, 0.0155)], 0.0014, 3)
    dome(brass, 0.0, -0.055, 0.015, 0.0045)
    for o in parts:
        place(o, (0, 0, 0), (0, 0, 0), (1, 0.62, 1))
    move(parts[:], tip=90, yaw=-28)
    small('glove')


def spider_web():
    """For the corner where a left wall (x = 0) meets a back wall (z = 0); the corner itself is the origin."""
    hub = Vector((0.004, 0.016, 0.004))
    ends = [Vector(p) for p in ((0.001, 0.052, 0.128), (0.001, 0.118, 0.094), (0.004, 0.146, 0.030), (0.034, 0.150, 0.004), (0.098, 0.112, 0.001), (0.132, 0.044, 0.001))]
    at = lambda k, t: hub + (ends[k] - hub) * t + Vector((0.020, -0.012, 0.020)) * math.sin(math.pi * t) * (0.4 + 0.6 * math.sin(math.pi * k / 5))
    thread_of = lambda pts, r: keep(tube('part', silk, [B(p) for p in pts], r, 3, cap=False))
    for k in range(6):
        thread_of([at(k, t) for t in (0, 0.35, 0.7, 1.0)], 0.0008)
    for t in (0.26, 0.46, 0.66, 0.86):
        for k in range(5):
            if (t, k) == (0.86, 1):   # torn
                continue
            a, b = at(k, t), at(k + 1, t)
            thread_of([a, (a + b) / 2 + (hub - (a + b) / 2) * 0.16 + Vector((0, -0.003, 0)), b], 0.0006)
    for p, r in ((at(2, 0.55), 0.0050), (at(4, 0.66), 0.0034)):   # wrapped flies
        bead(silk, tuple(p), (r, r * 1.6, r), 5, 3)
    small('spider_web', center=False, floor=0.8)


def matches():
    first = len(parts)
    w, h, d = 0.070, 0.046, 0.019
    block(paper_blue, w, h, d, 0, 0, 0, 0.0012)
    plate(paper_light, rect(w - 0.010, h - 0.010), [(0, 0.0094), (0.0004, 0.0100)], back=False)
    flat(paper_red, oval(0.030, 0.030, 12), 0.0104)
    flat(paper_light, [((0.0125 if k % 2 == 0 else 0.0055) * math.sin(math.tau * k / 10), (0.0125 if k % 2 == 0 else 0.0055) * math.cos(math.tau * k / 10)) for k in range(10)][::-1], 0.0108)
    for s in (-1, 1):
        block(ink, w - 0.004, 0.0008, d - 0.005, 0, s * h / 2, 0, 0)
    # The tray, slid out to the right.
    for s in (-1, 1):
        block(raw_wood, 0.040, 0.0016, 0.0150, 0.052, s * 0.0195, 0, 0)
    block(raw_wood, 0.0016, 0.0390, 0.0150, 0.0715, 0, 0, 0)
    block(raw_wood, 0.040, 0.0390, 0.0016, 0.052, 0, -0.0068, 0)
    for k in range(6):
        y, z = -0.0145 + 0.0058 * k, -0.0035 + 0.0012 * (k % 2)
        block(raw_wood, 0.034, 0.0022, 0.0022, 0.047, y, z, 0)
        bead(match_red, (0.0655, y, z), (0.0032, 0.0021, 0.0021), 5, 3)
    move(parts[first:], (0, d / 2, 0), 0, 90)
    for x, z, yaw, head in ((0.010, 0.046, 12, match_red), (0.050, 0.040, -38, ink)):   # a fresh one and a burnt one
        first = len(parts)
        block(raw_wood, 0.044, 0.0024, 0.0024, 0, 0.0014, 0, 0)
        bead(head, (0.023, 0.0020, 0), (0.0036, 0.0022, 0.0022), 5, 3)
        move(parts[first:], (x, 0, z), yaw)
    move(parts[:], yaw=-8)
    small('matches')


# ---------------------------------------------------------------- the player's left arm
WRIST = (0.0, 0.0, -0.45)


def finger(base, dirs, lengths, r, up=(0, 1, 0), ball_joint=False):
    """Three carved segments with a groove at each joint, and an inlaid nail."""
    p = Vector(base)
    if ball_joint:
        bead(bone, tuple(p), (r * 0.86, r * 0.86, r * 0.86), 6, 3)
    for k, (d, long) in enumerate(zip(dirs, lengths)):
        d, rr = Vector(d).normalized(), r * (1 - 0.09 * k)
        a, b = p + d * r * 0.16, p + d * (long + r * 0.10)
        steps, sizes = ((0, 0.16, 0.80, 1.0), (0.66, 1.0, 0.95, 0.66)) if k < 2 else ((0, 0.18, 0.62, 0.86, 1.0), (0.66, 1.0, 0.97, 0.74, 0.34))
        rod(bone, [a + (b - a) * t for t in steps], lambda t, q=rr: q * sizes[round(t * (len(sizes) - 1))], 7)
        p = p + d * long
    d = Vector(dirs[2]).normalized()
    side = d.cross(Vector(up)).normalized()
    top = side.cross(d).normalized()
    lean = (top + d * 0.22).normalized()   # the nail follows the taper of the tip
    along = side.cross(lean).normalized()
    c = p - d * lengths[2] * 0.36 + top * r * 0.60
    obj = lathe('part', bone_nail, [(1, 0), (0.72, 0.8), (0, 1)], 6)
    axes = Matrix((B(side) * r * 0.50, B(along) * r * 0.66, B(lean) * r * 0.20)).transposed().to_4x4()
    obj.data.transform(Matrix.Translation(B(c)) @ axes)
    if axes.determinant() < 0:
        obj.data.flip_normals()
    obj.data.update()
    keep(obj)


def heading(yaw, pitch):
    """Away from the camera (-z), turned right by yaw and down by pitch."""
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.sin(y) * math.cos(p), -math.sin(p), -math.cos(y) * math.cos(p))


def palm(cup):
    ring = lambda s, w, h, x=0.0, y=0.0: [(x + w * math.copysign(abs(math.cos(a)) ** 0.72, math.cos(a)), y + h * math.copysign(abs(math.sin(a)) ** 0.85, math.sin(a)) - cup * abs(math.cos(a)) ** 2, WRIST[2] - s) for a in (math.tau * k / 12 for k in range(12))]
    loft(bone, [ring(-0.028, 0.0235, 0.0185), ring(0.006, 0.0245, 0.0180), ring(0.030, 0.0320, 0.0180, 0.002), ring(0.062, 0.0420, 0.0175, 0.001), ring(0.088, 0.0425, 0.0150, 0.0), ring(0.099, 0.0370, 0.0095, 0.0)], (False, True), 60)
    bead(bone, (0.030, -0.007, WRIST[2] - 0.036), (0.0165, 0.0140, 0.0270), 8, 4)


def hand(name, root, grip):
    random.seed(8)   # the same tones in both hands: the game swaps one for the other
    palm(0.004 if grip else 0.0)
    z = WRIST[2] - 0.097
    # The left hand, back up: the thumb is on the right, then index, middle, ring and little finger.
    rows = ((0.0305, 0.041, 0.027, 0.021, 0.0098), (0.0105, 0.045, 0.030, 0.022, 0.0101), (-0.0100, 0.042, 0.028, 0.021, 0.0096), (-0.0295, 0.033, 0.021, 0.018, 0.0085))
    open_pose = ((9, (6, 20, 34)), (3, (12, 30, 46)), (-4, (17, 40, 58)), (-13, (16, 36, 52)))
    grip_pose = ((3, (34, 100, 146)), (1, (38, 106, 156)), (-2, (42, 110, 160)), (-5, (44, 112, 160)))
    for (x, a, b, c, r), (yaw, pitches) in zip(rows, grip_pose if grip else open_pose):
        dirs = [heading(yaw, q) for q in pitches]
        ups = heading(yaw, pitches[2] - 90)
        finger((x, 0.0015 - 0.004 * abs(x / 0.03), z + 0.10 * abs(x)), dirs, (a, b, c), r, ups)
    if grip:
        finger((0.041, -0.012, WRIST[2] - 0.050), (heading(8, 38), heading(-26, 34), heading(-48, 14)), (0.034, 0.029, 0.023), 0.0112, (0.5, 0.75, 0.2), True)
    else:
        finger((0.041, -0.008, WRIST[2] - 0.044), (heading(52, 16), heading(34, 18), heading(22, 20)), (0.035, 0.030, 0.024), 0.0112, (0.25, 1, 0), True)
    pivot(name, B(WRIST), [settle(take(), 0.05, 0.30, 0.001, False, bone_shade, 28.0, (0.95, 1.05))], root)


def bone_shade(p, n, name):
    """Old limewood: long grain, grime in the hollows, tips handled darker."""
    if not name.startswith('bone'):
        return 1.0
    v = 1 + 0.12 * noise.noise(Vector((p[0] * 160, p[1] * 160, p[2] * 14)))
    crack = 0.62 if abs(noise.noise(Vector((p[0] * 38, p[1] * 38, p[2] * 9)))) < 0.018 else 1.0
    return (v * crack, v * crack * 0.985, v * crack * 0.96)


def sleeve_shade(p, n, name):
    """Creases darker in the valleys, cloth rubbed pale on the ridges and at the elbow."""
    if name != 'coat_dark':
        return 1.0
    a, r = math.atan2(p[1], p[0]), math.hypot(p[0], p[1])
    usual = 0.0700 - 0.0155 * min(1, max(0, (-p[2] - 0.004) / 0.376))
    return max(0.45, min(1.7, 1 + (r - usual) * 62 + 0.12 * math.sin(3 * a)))


def arm():
    n, rings = 14, []
    rows = [(-0.004, 0.052), (0.004, 0.066)] + [(0.004 + 0.376 * k / 11, 0.0700 - 0.0155 * k / 11) for k in range(1, 12)]
    for i, (s, r) in enumerate(rows):
        ring = []
        for k in range(n):
            a = math.tau * k / n
            fold = 0.0062 * math.sin(i * 2.35 + 1.1 * math.sin(a + 0.4) + 0.7 * math.sin(2 * a)) * (1.25 - s * 1.4)   # creases that run round the arm
            crumple = 0.0070 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, s * 15)))
            rr = r + (fold + crumple if i > 1 else 0)
            ring.append((rr * math.cos(a) * 0.96, rr * math.sin(a) - 0.004 * math.sin(math.pi * s / 0.4), -s))
        rings.append(ring)
    loft(coat_dark, rings, (True, False))
    cuff = lambda s, r: [(r * math.cos(math.tau * k / n) * 0.97, r * math.sin(math.tau * k / n), -s) for k in range(n)]
    loft(coat_cuff, [cuff(0.352, 0.0520), cuff(0.348, 0.0605), cuff(0.356, 0.0630), cuff(0.408, 0.0600), cuff(0.413, 0.0560), cuff(0.400, 0.0500)], (False, False), 55)
    loft(shirt, [cuff(0.392, 0.0445), cuff(0.431, 0.0415), cuff(0.434, 0.0385), cuff(0.408, 0.0350)], (False, False), 55)
    for r, s, back_to in ((0.0520, 0.401, coat_deep), (0.0360, 0.409, coat_deep)):   # darkness up the sleeve
        flat(back_to, [(r * math.cos(-math.tau * k / 10), r * math.sin(-math.tau * k / 10)) for k in range(10)], -s)
    for s in (0.368, 0.392):
        first = len(parts)
        spun(brass, [(0.0068, 0), (0.0068, 0.0022), (0.0050, 0.0036), (0, 0.0024)], sides=7)
        move(parts[first:], (0, 0.0605 - (s - 0.368) * 0.05, 0))
        move(parts[first:], (0, 0, -s), 0, 0, 38)
    rod(coat_cuff, [(math.sin(math.radians(118)) * r, math.cos(math.radians(118)) * r, -s) for s, r in ((0.02, 0.068), (0.14, 0.064), (0.26, 0.059), (0.352, 0.055))], 0.0022, 3)
    root = pivot('arm', (0, 0, 0), [settle(take(), 0.05, 0.34, 0.001, False, sleeve_shade, 18.0, (0.97, 1.03))])
    hand('handOpen', root, False)
    hand('handGrip', root, True)


# ---------------------------------------------------------------- checking the exported file
def read_glb():
    data = open(GLB, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]
    kinds, wide = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}, {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def array(i):
        a = doc['accessors'][i]
        v, n = doc['bufferViews'][a['bufferView']], wide[a['type']]
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    return len(data), doc, array


def check():
    size, doc, array = read_glb()
    nodes, info, problems = doc['nodes'], {}, []
    want = {'wardrobe': (10800, ['doorLeft', 'doorRight']), 'dresser': (7000, DRAWERS), 'arm': (3000, ['handOpen', 'handGrip']), **{n: (900, []) for n in FINDS}, **{n: (400, []) for n in JUNK}}
    top = [nodes[i]['name'] for i in doc['scenes'][0]['nodes']]
    print(f'CHECK {size / 1e6:.3f} MB; {len(top)} top-level nodes; animations {len(doc.get("animations", []))}, textures {len(doc.get("textures", []))}, lights {"KHR_lights_punctual" in doc.get("extensionsUsed", [])}, cameras {len(doc.get("cameras", []))}')
    print('  missing', sorted(set(want) - set(top)), 'extra', sorted(set(top) - set(want)))

    def walk(i, shift, owner, parent):
        node = nodes[i]
        if any(k in node for k in ('rotation', 'scale', 'matrix')):
            problems.append('transform on ' + node['name'])
        shift = shift + np.array(node.get('translation', (0, 0, 0)))
        if 'mesh' not in node:
            owner = node['name']
            info[owner] = {'at': shift, 'parent': parent, 'v': [], 'f': [], 'm': [], 'colour': True, 'count': 0}
        else:
            for p in doc['meshes'][node['mesh']]['primitives']:
                pos, idx = array(p['attributes']['POSITION']) + shift, array(p['indices']).reshape(-1, 3)
                me = info[owner]
                me['v'].append(pos)
                me['f'].append(idx + me['count'])
                me['count'] += len(pos)
                me['m'] += [doc['materials'][p['material']]['name']] * len(idx)
                me['colour'] &= 'COLOR_0' in p['attributes'] and 'NORMAL' in p['attributes']
        for c in node.get('children', []):
            walk(c, shift, owner, node['name'])
    for i in doc['scenes'][0]['nodes']:
        walk(i, np.zeros(3), None, None)
    for name, me in info.items():
        me['v'] = np.concatenate(me['v']) if me['v'] else np.zeros((0, 3))
        me['f'] = np.concatenate(me['f']) if me['f'] else np.zeros((0, 3), int)
    for name in top:
        family = [name] + [k for k, me in info.items() if me['parent'] == name or (me['parent'] and info[me['parent']]['parent'] == name)]
        if np.abs(info[name]['at']).max() > 1e-6:
            problems.append(name + ' is not at the origin')
        every = np.concatenate([info[k]['v'] for k in family])
        tris, mats = sum(len(info[k]['f']) for k in family), sorted({m for k in family for m in info[k]['m']})
        lo, hi = every.min(0), every.max(0)
        print('  %-12s x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  tris %d  %s' % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], tris, mats))
        limit, children = want.get(name, (0, []))
        if tris > limit or len(mats) > 3 or not all(info[k]['colour'] for k in family) or (name in FINDS and tris < 200):
            problems.append(f'{name}: {tris} of {limit} triangles, {len(mats)} materials, colours {all(info[k]["colour"] for k in family)}')
        if name in FINDS and hi[1] - lo[1] > 0.16:
            problems.append(name + ' is too tall for a drawer')
        if name in FINDS + JUNK and name != 'spider_web' and abs(lo[1]) > 0.002:
            problems.append(f'{name} does not rest on its base: {lo[1]:.4f}')
        for k in family[1:]:
            v = info[k]['v']
            print('      %-18s parent %-12s hinge (%.3f, %.3f, %.3f) %s tris %d' % (k, info[k]['parent'], *info[k]['at'], ('x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f' % tuple(q for a in range(3) for q in (v[:, a].min(), v[:, a].max()))) if len(v) else 'empty', len(info[k]['f'])))
        for c in children:
            if c not in info or info[c]['parent'] != name:
                problems.append(f'{name} lacks {c}')

    def tree(name, turn=0, slide=0, only=None):
        me = info[name]
        v = me['v'] - me['at']
        if turn:
            a = math.radians(turn)
            v = np.stack([v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a), v[:, 1], -v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)], 1)
        v = v + me['at'] + (0, 0, slide)
        f = me['f'] if only is None else me['f'][[only(m) for m in me['m']]]
        return BVHTree.FromPolygons(v.tolist(), f.tolist()), v, f

    def hits(a, b, limit=3):
        pairs = a[0].overlap(b[0])
        where = [a[1][a[2][i]].mean(0).round(3).tolist() for i, _ in pairs[:limit]]
        return len(pairs), where
    body = tree('wardrobe')
    for angle in list(range(0, 105, 5)) + [105]:
        left, right = tree('doorLeft', -angle), tree('doorRight', angle)
        for label, a, b in (('doorLeft/body', left, body), ('doorRight/body', right, body), ('doors', left, right)):
            n, where = hits(a, b)
            if n:
                problems.append(f'{label} touch at {angle} degrees: {n} pairs near {where}')
    slides = (0, 0.1, 0.2, 0.3, 0.42)
    carcass = tree('dresser')
    for name in DRAWERS:
        for s in slides:
            mine = tree(name, 0, s)
            for other, b in [('dresser', carcass)] + [(d, tree(d)) for d in DRAWERS if d != name]:
                n, where = hits(mine, b)
                if n:
                    problems.append(f'{name} at {s} touches {other}: {n} pairs near {where}')
    # Free space: boxes that must stay empty.
    def free(label, target, lo, hi, only=None):
        c = [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        box_f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        t, v, f = tree(target, only=only)
        cut = len(BVHTree.FromPolygons(c, box_f).overlap(t))
        used = v[np.unique(f)]
        inside = int(np.all((used > np.array(lo)) & (used < np.array(hi)), axis=1).sum())
        print(f'  free {label}: {np.round(np.array(hi) - np.array(lo), 3).tolist()} m, triangles in the way {cut}, points inside {inside}')
        if cut or inside:
            problems.append('not free: ' + label)
    free('carcass (without clothes and rail)', 'wardrobe', (-0.775, 0.380, -0.590), (0.775, 2.685, 0.485), lambda m: m == 'wood')
    free('middle, under the rail', 'wardrobe', (-0.55, 0.385, -0.590), (0.55, 2.500, 0.485))
    free('middle, in front of the rail', 'wardrobe', (-0.55, 0.385, -0.090), (0.55, 2.900, 0.485))
    for name in DRAWERS:
        x, y, z = info[name + '_place']['at']
        half = 0.85 if name in ('drawerTop', 'drawerBottom') else 0.39
        for target in ('dresser', name):
            free(f'{name} above its floor, against {target}', target, (x - half, y + 0.001, -0.36), (x + half, y + 0.161 if target == 'dresser' else y + 0.16, 0.36))
    tag = info['roomkey']
    enamel_v = tag['v'][np.unique(tag['f'][[m == 'paper' for m in tag['m']]])]
    print('  roomkey tag face: centre', enamel_v.mean(0).round(4).tolist(), 'width', (enamel_v.max(0) - enamel_v.min(0)).round(4).tolist())
    print('  TOTAL', sum(len(me['f']) for me in info.values()), 'triangles')
    print('PROBLEMS', len(problems))
    for p in problems:
        print('   -', p)


# ---------------------------------------------------------------- pictures
def show_colours():
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        mix, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        mix.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], mix.inputs[7])
        links.new(mix.outputs[2], shader.inputs['Base Color'])


class Studio:
    def __init__(self):
        self.scene, self.extra = bpy.context.scene, []
        self.scene.render.engine = 'BLENDER_EEVEE'
        self.scene.eevee.taa_render_samples = 16
        self.scene.render.image_settings.file_format = 'PNG'
        world = bpy.data.worlds.new('world')
        world.use_nodes = True
        self.sky = world.node_tree.nodes['Background'].inputs[0]
        self.scene.world = world
        self.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        self.camera.data.clip_start = 0.01
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        self.plain = bpy.data.materials.new('backdrop')
        self.plain.use_nodes = True
        self.plain.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.055, 0.035, 0.026, 1)
        self.plain.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.85

    def lamp(self, at, power, color='#ffd9ad', size=0.12):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.energy, data.color, data.shadow_soft_size = power * 3.2, srgb(color), size
        obj = bpy.data.objects.new('lamp', data)
        obj.location = B(at)
        self.scene.collection.objects.link(obj)
        self.extra.append(obj)

    def slab(self, size, at):
        obj = box('slab', self.plain, (size[0], size[2], size[1]), B(at))
        self.extra.append(obj)

    def clear(self):
        for obj in self.extra:
            bpy.data.objects.remove(obj)
        self.extra = []

    def only(self, *names):
        for root in [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']:
            for o in [root, *root.children_recursive]:
                o.hide_render = root.name not in names

    def shoot(self, eye, target, lens=28, size=(1200, 800), sky=0.05):
        self.sky.default_value = (sky, sky * 0.93, sky * 0.95, 1)
        self.camera.location, self.camera.data.lens = B(eye), lens
        self.camera.rotation_euler = (B(target) - B(eye)).to_track_quat('-Z', 'Y').to_euler()
        self.scene.render.resolution_x, self.scene.render.resolution_y = size
        path = os.path.join(PICTURES, '_live_tile.png')
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        pixels = np.empty(size[0] * size[1] * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(path)
        return pixels.reshape(size[1], size[0], 4)

    def save(self, name, rows):
        """Rows of tiles, top row first."""
        whole = np.concatenate([np.concatenate(r, axis=1) for r in rows[::-1]], axis=0)
        out = bpy.data.images.new(name, whole.shape[1], whole.shape[0])
        out.pixels.foreach_set(whole.ravel())
        out.filepath_raw, out.file_format = os.path.join(PICTURES, f'furniture-live-{name}.png'), 'PNG'
        out.save()
        bpy.data.images.remove(out)
        print('PICTURE', name)


def doors(angle):
    bpy.data.objects['doorLeft'].rotation_euler.z = math.radians(-angle)
    bpy.data.objects['doorRight'].rotation_euler.z = math.radians(angle)


def lay(name, drawer_name, dx, dz, yaw=0, lift=0.0):
    """A second copy of a thing, lying in a drawer (pictures only)."""
    copies = []
    for child in bpy.data.objects[name].children:
        c = child.copy()
        c.name, c.hide_render = 'laid', False
        bpy.context.scene.collection.objects.link(c)
        c.parent = bpy.data.objects[drawer_name + '_place']
        c.location, c.rotation_euler.z = B((dx, lift, dz)), math.radians(yaw)
        copies.append(c)
    return copies


def pictures(wanted):
    s, o = Studio(), bpy.data.objects
    everything = not wanted
    if everything or 'wardrobe' in wanted:
        s.only('wardrobe')
        s.slab((9, 0.1, 9), (0, -0.05, 0))
        s.slab((12, 9, 0.1), (0, 4.5, -0.75))
        s.lamp((-1.2, 2.4, 3.6), 130)
        s.lamp((1.6, 1.5, 2.6), 45, '#ffb878')
        doors(102)
        a = s.shoot((0.75, 1.65, 4.3), (0, 1.66, 0), 27, (600, 680))
        doors(0)
        b = s.shoot((-1.5, 1.7, 4.2), (0, 1.66, 0), 27, (600, 680))
        c = s.shoot((-0.55, 1.6, 2.2), (-0.15, 1.35, 0.5), 27, (600, 680))
        doors(95)
        d = s.shoot((0.15, 1.45, 1.9), (-0.80, 1.35, 0.75), 24, (600, 680), 0.08)
        doors(0)
        s.save('wardrobe', [[a, b], [c, d]])
        s.clear()
    if everything or 'inside' in wanted:
        s.only('wardrobe', 'dresser')
        o['dresser'].location, o['dresser'].rotation_euler.z = B((0.35, 0, 4.0)), math.pi
        s.slab((9, 0.1, 9), (0, -0.05, 3))
        s.slab((9, 5, 0.1), (0, 2.5, 4.7))
        s.lamp((-0.6, 2.7, 2.6), 90)
        doors(math.degrees(math.acos(1 - 0.03 / PIN[0])))   # a gap of 6 cm
        s.lamp((0.25, 2.2, -0.3), 2.2, '#8fa4ff')
        a = s.shoot((0, 1.6, -0.18), (0, 1.52, 1.0), 20, (600, 540), 0.012)
        doors(100)
        b = s.shoot((0, 1.6, 0.62), (-0.42, 1.62, -0.6), 18, (600, 540), 0.03)
        c = s.shoot((0, 1.6, 0.62), (0.42, 1.55, -0.6), 18, (600, 540), 0.03)
        s.save('inside', [[a, b, c]])
        o['dresser'].location, o['dresser'].rotation_euler.z = (0, 0, 0), 0
        s.clear()
    if everything or 'dresser' in wanted:
        s.only('dresser')
        s.slab((9, 0.1, 9), (0, -0.05, 0))
        s.slab((12, 9, 0.1), (0, 4.5, -0.62))
        s.lamp((0.4, 2.3, 1.6), 38)
        s.lamp((-1.4, 1.7, 2.2), 25, '#ffb878')
        laid = lay('roomkey', 'drawerTop', -0.10, 0.02, 0) + lay('coins_small', 'drawerTop', 0.22, 0.10) + lay('letter', 'drawerTop', -0.42, 0.06) + lay('glove', 'drawerTop', 0.52, 0.0) + lay('spider_web', 'drawerTop', -0.872, -0.369)
        laid += lay('vitamins', 'drawerLeft', 0.0, 0.0) + lay('comb', 'drawerLeft', -0.22, 0.12) + lay('photo', 'drawerLeft', 0.24, -0.02)
        laid += lay('coins_large', 'drawerRight', 0.0, 0.02) + lay('watch', 'drawerRight', -0.24, 0.10) + lay('thread', 'drawerRight', 0.24, 0.12)
        laid += lay('crucifix', 'drawerBottom', 0.0, 0.02) + lay('battery', 'drawerBottom', -0.28, 0.06) + lay('letters', 'drawerBottom', 0.36, 0.04) + lay('lockpicks', 'drawerBottom', -0.60, 0.05) + lay('matches', 'drawerBottom', 0.62, 0.08)
        tiles = []
        for name in DRAWERS:
            o[name].location.y = -0.42
            x = o[name + '_place'].location.x
            tiles.append(s.shoot((x * 0.8, 1.62, 1.28 if name == 'drawerTop' else 1.55), (x, o[name + '_place'].location.z, 0.36), 26, (560, 400), 0.06))
            o[name].location.y = 0
        s.save('drawers', [tiles[:2], tiles[2:]])
        for name, d in zip(DRAWERS, (0.30, 0, 0.42, 0.16)):
            o[name].location.y = -d
        s.save('dresser', [[s.shoot((1.35, 1.65, 3.0), (0, 0.62, 0.1), 32, (960, 610), 0.06)]])
        for name in DRAWERS:
            o[name].location.y = 0
        for c in laid:
            o.remove(c)
        s.clear()
    for sheet_name, names, cols in (('finds', FINDS, 5), ('junk', JUNK, 5)):
        if everything or sheet_name in wanted:
            s.only(*names)
            s.slab((3, 0.1, 2), (0, -0.05, 0))
            s.lamp((-0.7, 1.1, 0.7), 11)
            s.lamp((0.8, 0.7, 0.9), 5, '#ffc890')
            for k, n in enumerate(names):
                o[n].location = B(((k % cols - (cols - 1) / 2) * 0.265 + (0.13 if names is FINDS and k >= cols else 0), 0, (k // cols - 0.5) * 0.29))
            s.save(sheet_name, [[s.shoot((0, 0.98, 0.80), (0, 0, 0.015), 34, (1200, 640), 0.10)]])
            for n in names:
                o[n].location = (0, 0, 0)
            s.clear()
    if everything or 'arm' in wanted:
        s.only('arm')
        s.slab((3, 0.1, 3), (0, -0.75, -1.0))
        s.slab((5, 5, 0.1), (0, 0, -1.6))
        s.slab((0.1, 5, 5), (-1.3, 0, 0))
        s.lamp((0.35, 0.35, -0.25), 3.2, '#ffc890')
        s.lamp((-0.7, 0.8, -0.2), 9)
        o['arm'].location = B((-0.19, -0.33, -0.04))
        o['arm'].rotation_euler = (math.radians(13), 0, math.radians(-10))
        tiles = []
        for shown, hidden in (('handOpen', 'handGrip'), ('handGrip', 'handOpen')):
            for c in o[hidden].children:
                c.hide_render = True
            for c in o[shown].children:
                c.hide_render = False
            tiles.append(s.shoot((0, 0, 0), (0, -0.12, -0.6), 26, (560, 440), 0.10))
        for shown, hidden in (('handOpen', 'handGrip'), ('handGrip', 'handOpen')):
            for c in o[hidden].children:
                c.hide_render = True
            for c in o[shown].children:
                c.hide_render = False
            tiles.append(s.shoot((0.22, 0.02, -0.42), (-0.12, -0.22, -0.60), 34, (560, 440), 0.10))
        s.save('arm', [tiles[:2], tiles[2:]])
        o['arm'].location, o['arm'].rotation_euler = (0, 0, 0), (0, 0, 0)
        s.clear()
    if wanted:
        return
    # The scene to walk round in: pieces side by side, doors and drawers half open.
    o['wardrobe'].location.x, o['dresser'].location.x, o['arm'].location = -1.8, 0.9, (2.6, 0, 1.2)
    doors(52)
    for name, d in zip(DRAWERS, (0.21, 0.21, 0.12, 0.21)):
        o[name].location.y = -d
    for k, n in enumerate(FINDS + JUNK):
        o[n].location = (2.6 + (k % 5) * 0.30, -0.9 + (k // 5) * 0.32, 0.8)
    s.slab((1.8, 0.05, 1.6), (3.2, 0.774, 0.42))
    s.slab((12, 0.1, 8), (0.8, -0.05, 0))
    s.lamp((-1.5, 2.6, 3.0), 160)
    s.lamp((2.5, 2.6, 2.6), 130)
    s.only(*[r.name for r in o if r.parent is None and r.type == 'EMPTY'])
    o['handGrip'].location.x += 0.22   # beside the open hand
    s.save('all', [[s.shoot((0.9, 2.1, 6.8), (0.7, 1.45, 0), 30, (1100, 590), 0.06)]])
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'furniture-live.blend'), compress=True)


# ---------------------------------------------------------------- build
start(47)
wood_real = real('wood', '#ffffff', 0.60)   # white: the whole colour lies in the corners, see wood_tools.py
brass_real = real('brass', '#ffffff', 0.38, 0.75)
wood, brass = look('wood', '#86532f', wood_real), look('brass', '#d9a548', brass_real)
TIMBER.update(oldwood='old', floorwood='old', boxwood='raw', rawwood='raw', gilt='gilt')
rawwood, gilt = look('rawwood', '#a98459', wood_real), look('gilt', '#a98a4c', wood_real)
iron = look('iron', '#5d554e', brass_real)
gold = real('gold', '#ffc64a', 0.32, 0.65)
steel = real('steel', '#c4c6cb', 0.36, 0.70)
cloth = real('cloth', '#ffffff', 0.94)
paper = real('paper', '#ffffff', 0.88)
leather_real = real('leather', '#ffffff', 0.55)
gloss = real('gloss', '#ffffff', 0.28)      # glass, wax, horn, paint
ivory = real('bone', '#ffffff', 0.58)
glow = real('glow-crucifix', '#d9a24e', 0.5, 0.0, '#c98a35')

darkwood, oldwood, floorwood = look('darkwood', '#512f1f', wood_real), look('oldwood', '#6b4529', wood_real), look('floorwood', '#6a4a30', wood_real)
boxwood, raw_wood = look('boxwood', '#96693f', wood_real), look('raw_wood', '#b98d58', wood_real)
ebony = look('ebony', '#3a2016', wood_real)
boot_black = look('boot_black', '#35291f', cloth)
coat_black, coat_lapel = look('coat_black', '#4a3d36', cloth), look('coat_lapel', '#63524a', cloth)
coat_green, coat_grey, cape = look('coat_green', '#3d4a38', cloth), look('coat_grey', '#5b5650', cloth), look('cape', '#5c3226', cloth)
rose, lace, sash, plum = look('rose', '#7d5052', cloth), look('lace', '#d3c3a4', cloth), look('sash', '#5e2430', cloth), look('plum', '#4c2f45', cloth)
shirt, hatbox = look('shirt', '#cbbd9f', cloth), look('hatbox', '#8a7a5a', cloth)
coat_dark, coat_cuff, coat_deep = look('coat_dark', '#3f3631', cloth), look('coat_cuff', '#574639', cloth), look('coat_deep', '#120e0c', cloth)
paper_light, paper_sage, paper_red = look('paper_light', '#cdb88c', paper), look('paper_sage', '#8d9276', paper), look('paper_red', '#93402f', paper)
paper_cream, paper_blue_pale, paper_blue = look('paper_cream', '#dccaa2', paper), look('paper_blue_pale', '#9fb0b0', paper), look('paper_blue', '#3f5a74', paper)
paper_green, paper_amber, paper_grey = look('paper_green', '#3d5a40', paper), look('paper_amber', '#f0b04a', paper), look('paper_grey', '#8b8a84', paper)
enamel, ink = look('enamel', '#efe6cf', paper), look('ink', '#231c19', paper)
sepia, sepia_dark = look('sepia', '#8c6f4c', paper), look('sepia_dark', '#3c2b1e', paper)
gold_paint, gold_light = look('gold_paint', '#d9a548', brass_real), look('gold_light', '#ffe08a', gold)
pencil_paint = look('pencil_paint', '#a8671f', wood_real)
silk, gauze, ribbon = look('silk', '#cfcdc6', cloth), look('gauze', '#e2d7bd', cloth), look('ribbon', '#8c2b34', cloth)
selvedge = look('selvedge', '#4c6c8c', cloth)
thread_red, thread_pale, gold_cord = look('thread_red', '#a32a2c', cloth), look('thread_pale', '#d8c49a', leather_real), look('gold_cord', '#c89a48', leather_real)
leather, leather_light, leather_dark = look('leather_brown', '#7a4a2a', leather_real), look('leather_light', '#96623a', leather_real), look('leather_dark', '#4b3429', leather_real)
purse, purse_dark = look('purse', '#74302c', leather_real), look('purse_dark', '#1c0c0a', leather_real)
glass, wax, horn, black, pill = look('glass', '#6e3512', gloss), look('wax', '#a01f1f', gloss), look('horn', '#a8642a', gloss), look('black', '#1d1c1f', gloss), look('pill', '#eadfc6', paper)
red_wire, match_red, tin_red, silver = look('red_wire', '#8c2a22', gloss), look('match_red', '#b03020', paper), look('tin_red', '#a83a22', steel), look('silver', '#d8b56a', brass_real)
bone, bone_nail = look('bone_pale', '#d9c4a0', ivory), look('bone_nail', '#ead9ba', ivory)

for build in (wardrobe, dresser, coins_small, coins_large, roomkey, lockpicks, vitamins, bandage, battery, crucifix, lighterfuel,
              letter, letters, pencil, watch, comb, thread, photo, glove, spider_web, matches, arm):
    build()
for o in bpy.data.objects:
    if 'hinge' in o:
        del o['hinge']
for mat in [m for m in bpy.data.materials if not m.users or m.name.startswith('~')]:
    bpy.data.materials.remove(mat)
os.makedirs(os.path.dirname(GLB), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE',
                          export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False,
                          export_extras=False, export_cameras=False, export_lights=False)
pack(GLB)
check()
words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if 'quick' not in words:
    show_colours()
    pictures(words)
