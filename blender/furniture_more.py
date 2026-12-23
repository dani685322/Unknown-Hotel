"""Eight more pieces for the hotel, each with a small story. Original designs.

    blender --background --factory-startup --python blender/furniture_more.py [-- quick]

All helpers take GAME axes (x right, y up, front +z). Every piece is a top-level empty at the origin, stands on the floor and
has its back to -z. Things that can move are children of their own:
  rolldesk/drawerDesk.position.z = 0 .. 0.30 opens the middle drawer; `drawerDesk_place` is the middle of its floor.
  gramophone/gramophoneDisc.rotation.y turns the record, gramophone/gramophoneCrank.rotation.x the crank.
  foldingmirror/mirrorLeft and mirrorRight.rotation.y fold the wings (they stand at 0 as modelled).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# The boards and carving helpers come from furniture_wood.py: the file up to its build steps.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'furniture_wood.py'), encoding='utf8') as wood_file:
    exec(compile(wood_file.read().split('\nstart(41)')[0], 'furniture_wood.py', 'exec'))

GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-more.glb')
PICTURES = os.path.join(ROOT, 'pictures')
FOOTPRINT = {}


# ---------------------------------------------------------------- small helpers
def turn_about(objs, at, axis, degrees):
    """Turns finished parts about a line through `at` (game axes)."""
    m = Matrix.Translation(B(at)) @ Matrix.Rotation(math.radians(degrees), 4, B(axis)) @ Matrix.Translation(-B(at))
    for obj in objs:
        obj.data.transform(m)
        obj.data.update()
    return objs


def shift(objs, at):
    for obj in objs:
        obj.data.transform(Matrix.Translation(B(at)))
        obj.data.update()
    return objs


def dyed(obj, color, vary=0.22, worn=None, scale=9.0):
    """Cloth, paper, leather, china: one colour with stains, rubbed ridges and dark folds."""
    base, off = srgb(color), Vector((random.random() * 30, random.random() * 30, 0))
    light = srgb(worn) if worn else tuple(min(1, c * 1.7 + 0.02) for c in base)
    out = []
    for v, bend in zip(obj.data.vertices, curvature(obj)):
        c = tuple(q * (1 + 1.6 * vary * noise.noise(v.co * scale + off)) for q in base)
        out.append(mix(c, light, min(0.5, bend * 0.45)) if bend > 0 else tuple(q * (1 - 0.6 * min(1, -bend)) for q in c))
    return colour(obj, out)


def flat(mat, pts, at, color, axis='y', turn=0, vary=0.10):
    """A single sheet: lying (axis y) or standing (axis z). Points counter-clockwise as you look at it."""
    first = len(parts)
    obj = mesh([(p, q, 0) for p, q in pts], [list(range(len(pts)))], mat, angle=None)
    if axis == 'y':
        turn_about([obj], (0, 0, 0), (1, 0, 0), -90)
        turn_about([obj], (0, 0, 0), (0, 1, 0), turn)
    else:
        turn_about([obj], (0, 0, 0), (0, 0, 1), turn)
    shift(parts[first:], at)
    return dyed(obj, color, vary)


def rect(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def loft(mat, rings, caps=(True, True), closed=True):
    """Skins rings of points that all have the same count; looks outwards."""
    bm = bmesh.new()
    rows = [[bm.verts.new(B(p)) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n if closed else n - 1):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if caps[0]:
        bm.faces.new(rows[0][::-1])
    if caps[1]:
        bm.faces.new(rows[-1])
    if closed:
        bm.normal_update()
        middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        if sum((f.calc_center_median() - middle).dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return keep(add('part', bm, mat))


def cloth_sheet(points, color, worn=None, thick=0.006, vary=0.25, look=(0, 1, 0)):
    """A hanging or lying cloth: a grid of points [row][column], with a back of its own. Its good side is the one towards `look`."""
    rows, cols = len(points), len(points[0])
    verts = [p for row in points for p in row]
    faces = [(r * cols + k, r * cols + k + 1, (r + 1) * cols + k + 1, (r + 1) * cols + k) for r in range(rows - 1) for k in range(cols - 1)]
    a, b, c, e = (Vector(points[r][k]) for r, k in ((0, 0), (0, -1), (-1, -1), (-1, 0)))
    if (c - a).cross(e - b).dot(Vector(look)) < 0:
        faces = [f[::-1] for f in faces]
    obj = mesh(verts, faces, wood, angle=None)
    obj.data.update()
    under = mesh([tuple(Vector(p) + Vector((n[0], n[2], -n[1])) * -thick) for p, n in zip(verts, [tuple(v.normal) for v in obj.data.vertices])], [f[::-1] for f in faces], wood, angle=None)
    dyed(obj, color, vary, worn)
    dyed(under, color, vary, worn)
    return obj


def knob(x, y, z, r=0.016, mat=None, sides=8):
    return turned(mat or brass, [(r * 0.55, 0), (r * 0.45, r * 0.7), (r, r * 1.3), (r * 0.9, r * 2.0), (0, r * 2.3)], x, y, z, sides, (90, 0, 0))


def close(name, footprint, crooked=0.0, floor=0.26, children=(), reach=0.35):
    """Finishes a piece. `children`: (name, hinge, objects) that move by themselves."""
    moving = [o for _, _, objs in children for o in objs]
    body = [o for o in take() if o not in moving]
    everything = body + moving
    for obj in everything:
        for v in obj.data.vertices:
            v.co.z = max(0.0, v.co.z)
    solid = {}
    for obj in everything:   # what is near darkens, also from a part that moves
        solid[obj.name] = obj
    root_mesh = finish_part(body, None, crooked, floor, reach, seed=len(name))
    root = pivot(name, (0, 0, 0), [root_mesh])
    for child, hinge, objs in children:
        pivot(child, B(hinge), [finish_part(objs, None, 0.0, floor, 0.20, seed=1)] if objs else None, root)
    FOOTPRINT[name] = footprint


# ---------------------------------------------------------------- pieces
def rolldesk():
    """A writing desk whose roll top has stuck half way. The letter on it stops in the middle of a line."""
    TIMBER.update(wood='mahogany', darkwood='mahogany_dark')
    for sx in (-1, 1):
        x = sx * 0.435
        block(darkwood, 0.34, 0.66, 0.60, x, 0.41, -0.01, 0)
        board(wood, 0.62, 0.66, 0.02, sx * 0.605, 0.41, -0.01, 'y', 90 * sx, 4, 3, 0.004, 'lr')
        panel(darkwood, 0.46, 0.50, sx * 0.613, 0.41, -0.01, 90 * sx, 0, 0.6, strips=4, rows=2, tone=0.15)
        mould(wood, [(0.0, 0.0), (0.018, 0.0), (0.020, 0.055), (0.006, 0.075), (-0.01, 0.080)], 0.35, 0.30, -0.33)
        shift(parts[-1:], (x, 0, 0))
        if sx < 0:
            for y, h in ((0.200, 0.21), (0.415, 0.19), (0.615, 0.18)):
                board(wood, 0.32, h, 0.022, x, y, 0.300, 'x', 0, 2, 2, 0.006)
                panel(darkwood, 0.26, h - 0.05, x, y, 0.309, 0, 0, 0.45, 'x', 3, 2, tone=0.2)
                knob(x, y, 0.318, 0.017)
        else:
            board(wood, 0.32, 0.60, 0.022, x, 0.405, 0.300, 'y', 0, 3, 3, 0.006)
            panel(darkwood, 0.24, 0.50, x, 0.405, 0.309, 0, 0.06, 0.5, rows=3, tone=0.2)
            relief(brass, oval(0.026, 0.05, 8), [(0, 0), (0.004, 0.006), (0.008, 0.007)], x - 0.135, 0.42, 0.311)
    # The writing top with its worn green leather.
    mould(wood, [(-0.05, 0.735), (0.0, 0.740), (0.012, 0.750), (0.016, 0.770), (0.008, 0.782), (-0.02, 0.785)], 1.24, 0.335, -0.36)
    table_top(wood, 1.22, 0.785, 0.325, -0.36, 3, 2, 4)
    flat(wood, rect(0.72, 0.34), (0, 0.7862, 0.130), '#39452f', vary=0.3)
    flat(wood, rect(0.42, 0.26), (0.03, 0.7872, 0.150), '#8c7d5c', turn=-3)
    # Cheeks: quarter rounds that carry the roll.
    curve_ = [(0.300, 0.785), (0.292, 0.90), (0.255, 1.01), (0.185, 1.10), (0.085, 1.165), (-0.03, 1.19)]
    for sx in (-1, 1):
        rim = [(z, y) for z, y in curve_] + [(-0.355, 1.19), (-0.355, 0.785)]
        for side in (-1, 1):
            face = mesh([(sx * 0.585 + side * 0.014, y, z) for z, y in rim], [list(range(8)) if side < 0 else list(range(8))[::-1]], wood, angle=None)
            colour(face, [grainy('mahogany', 0.5 * noise.noise(Vector((p.co.y * 9, p.co.z * 3, sx * 4)))) for p in face.data.vertices])
        edge = mesh([(sx * 0.585 + e * 0.014, y, z) for z, y in curve_ for e in (-1, 1)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(5)], wood, angle=None)
        colour(edge, [grainy('mahogany', random.uniform(0.2, 0.8)) for _ in edge.data.vertices])
    # The roll: slats on the upper half of the curve; the last one hangs crooked.
    path = [Vector(p) for p in curve_]
    for k in range(9):
        t = 1.55 + k * 0.40
        i = min(4, int(t))
        z, y = path[i].lerp(path[i + 1], t - i)
        slope = math.degrees(math.atan2(path[i + 1].y - path[i].y, path[i].x - path[i + 1].x))
        obj = board(wood, 1.135, 0.046, 0.014, 0, 0, 0, 'x', 0, 1, 3, 0.007, 'bt', tone=0.1)
        turn_about([obj], (0, 0, 0), (1, 0, 0), -(90 - slope))
        if k == 0:
            turn_about([obj], (0, 0, 0), (0, 0, 1), -1.6)
        shift([obj], (0, y - 0.012, z - 0.012))
    board(wood, 1.24, 0.40, 0.030, 0, 1.205, -0.165, 'x', 0, 1, 1, 0, '')
    turn_about(parts[-1:], (0, 1.205, -0.165), (1, 0, 0), -90)
    mould(wood, [(-0.01, 1.185), (0.010, 1.190), (0.014, 1.205), (0.0, 1.218), (-0.02, 1.222)], 1.235, 0.030, -0.36)
    table_top(wood, 1.20, 1.2225, 0.018, -0.36, 2, 2, 4)
    # Pigeonholes.
    board(darkwood, 1.14, 0.40, 0.02, 0, 0.985, -0.34, 'x', 0, 3, 2, 0, '', tone=-0.3)
    board(wood, 1.14, 0.014, 0.20, 0, 0.985, -0.22, 'x', 0, 1, 3, 0.003, 'bt')
    for k in range(7):
        board(wood, 0.012, 0.36, 0.20, -0.54 + k * 0.18, 0.965, -0.22, 'y', 0, 1, 1, 0.002, 'lr')
    for k, (y, lean, color) in enumerate(((1.0, 8, '#cdbb90'), (1.0, -12, '#b7a47a'), (0.79, 20, '#cdbb90'), (1.0, 5, '#9a4b3c'), (0.79, -8, '#c4b184'), (1.0, 12, '#d6c79f'))):
        block(wood, 0.012, 0.13, 0.11, -0.45 + k * 0.18, y + 0.066, -0.20, 0, lean)
        dyed(parts[-1], color)
    # The unfinished letter, the pen beside it, a bottle that dried out.
    flat(wood, rect(0.17, 0.225), (0.02, 0.7882, 0.155), '#d9cba4', turn=7)
    for k in range(6):
        long = 0.125 if k < 5 else 0.038
        flat(wood, rect(long, 0.0045), (0.020 - (0.125 - long) / 2 + k * 0.0022, 0.7888, 0.085 + k * 0.022), '#33241a', turn=7, vary=0.4)
    rod(darkwood, [(0.055, 0.795, 0.232), (0.120, 0.793, 0.205), (0.205, 0.791, 0.170)], lambda t: 0.0045 - 0.002 * abs(t - 0.4), 5)
    turned(gloss, [(0.0, 0), (0.030, 0), (0.032, 0.006), (0.030, 0.030), (0.014, 0.038), (0.013, 0.050), (0.017, 0.054), (0.0, 0.052)], -0.24, 0.786, 0.10, 9)
    dyed(parts[-1], '#1b2230', 0.4, '#5a6a80')
    # The middle drawer.
    before = len(parts)
    board(wood, 0.50, 0.115, 0.022, 0, 0.672, 0.300, 'x', 0, 2, 3, 0.006, both=True)
    panel(darkwood, 0.43, 0.070, 0, 0.672, 0.309, 0, 0, 0.45, 'x', 2, 3, tone=0.2)
    for sx in (-1, 1):
        knob(sx * 0.15, 0.672, 0.318, 0.015)
        board(rawwood, 0.012, 0.080, 0.50, sx * 0.232, 0.668, 0.040, 'y', 0, 1, 1, 0, 'lrt')
    board(rawwood, 0.45, 0.075, 0.012, 0, 0.665, -0.205, 'x', 0, 1, 2, 0, 't', both=True)
    table_top(rawwood, 0.455, 0.6335, 0.288, -0.20, 2, 1, 2)
    drawer = parts[before:]
    close('rolldesk', (1.30, 0.74), reach=0.24, children=(('drawerDesk', (0, 0, 0), drawer),))
    pivot('drawerDesk_place', B((0, 0.6345, 0.05)), None, bpy.data.objects['drawerDesk'])


def hatstand():
    """A hat stand with one hat, one coat and an umbrella. The coat is buttoned up, as if somebody were in it."""
    TIMBER.update(wood='walnut', darkwood='walnut_dark')
    turned(wood, [(0.0, 0.14), (0.045, 0.15), (0.060, 0.19), (0.052, 0.25), (0.030, 0.28), (0.044, 0.31), (0.030, 0.35), (0.026, 0.60), (0.032, 0.86), (0.042, 0.89), (0.026, 0.93), (0.022, 1.25), (0.024, 1.50), (0.040, 1.54), (0.046, 1.60), (0.040, 1.67), (0.024, 1.70), (0.034, 1.75), (0.030, 1.80), (0.014, 1.84), (0.024, 1.88), (0.0, 1.95)], 0, 0, 0, 9)
    for k in range(4):   # bent feet
        a = math.radians(45 + 90 * k)
        c, s = math.cos(a), math.sin(a)
        rod(darkwood, [(c * r, y, s * r) for r, y in ((0.03, 0.22), (0.12, 0.23), (0.21, 0.15), (0.28, 0.05), (0.33, 0.020), (0.345, 0.030))], lambda t: 0.022 - 0.006 * t, 6)
    for k in range(6):   # bent hooks, two to each side
        a = math.radians(15 + 60 * k)
        c, s = math.cos(a), math.sin(a)
        rod(wood, [(c * r, y, s * r) for r, y in ((0.03, 1.58), (0.10, 1.55), (0.17, 1.60), (0.20, 1.70), (0.235, 1.755))], lambda t: 0.0145 - 0.004 * t, 5)
        keep(ball('part', darkwood, B((c * 0.24, 1.765, s * 0.24)), 0.022, 1))
    rod(brass, [(0.17 * math.cos(math.tau * k / 14), 0.72, 0.17 * math.sin(math.tau * k / 14)) for k in range(14)], 0.007, 4, True)
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        rod(brass, [(0.02 * math.cos(a), 0.70, 0.02 * math.sin(a)), (0.17 * math.cos(a), 0.72, 0.17 * math.sin(a))], 0.006, 4)
    turned(brass, [(0.0, 0.012), (0.105, 0.012), (0.125, 0.030), (0.132, 0.030), (0.112, 0.002), (0.0, 0.0)], -0.065, 0.003, -0.012, 12)
    # The hat, tipped a little.
    first = len(parts)
    turned(wood, [(0.0, 0.118), (0.055, 0.112), (0.084, 0.088), (0.092, 0.050), (0.094, 0.012), (0.120, 0.004), (0.142, 0.014), (0.146, 0.010), (0.120, -0.003), (0.085, -0.002)], 0, 0, 0, 14)
    dyed(parts[-1], '#29231f', 0.3, '#5b4c3f')
    parts[-1].data.transform(Matrix.Diagonal((0.90, 1.08, 1, 1)))
    turned(wood, [(0.0955, 0.006), (0.0965, 0.030), (0.094, 0.033)], 0, 0, 0, 14)
    dyed(parts[-1], '#4a2026', 0.2)
    parts[-1].data.transform(Matrix.Diagonal((0.90, 1.08, 1, 1)))
    turn_about(parts[first:], (0, 0, 0), (0, 0, 1), -11)
    shift(parts[first:], (0.215, 1.775, 0.060))
    # The coat: closed to the throat, sleeves hanging as if they had weight.
    x0, z0, top = 0.035, 0.255, 1.60
    rings = []
    for drop, w, d, push in ((0.0, 0.050, 0.035, -0.02), (0.03, 0.075, 0.050, -0.01), (0.07, 0.165, 0.075, 0.0), (0.13, 0.205, 0.092, 0.0), (0.30, 0.190, 0.090, 0.005), (0.52, 0.170, 0.080, 0.0), (0.75, 0.200, 0.092, 0.0), (1.00, 0.228, 0.100, 0.0), (1.13, 0.240, 0.104, 0.0)):
        ring = []
        for k in range(16):
            a = math.tau * k / 16
            fold = 0.020 * (drop / 1.13) * math.sin(5 * a + 1.2)
            ring.append((x0 + math.cos(a) * (w + fold), top - drop - (0.010 * math.sin(3 * a) if drop > 1.1 else 0), z0 + push + math.sin(a) * (d + fold)))
        rings.append(ring)
    dyed(loft(wood, rings, (True, False)), '#4b4437', 0.26, '#8a7b60', 7)
    rod(brass, [(x0, top - 0.02, z0 - 0.018), (x0 + 0.004, top + 0.09, z0 - 0.020), (0.044, 1.758, 0.232), (0.058, 1.790, 0.231), (0.074, 1.782, 0.232), (0.078, 1.762, 0.234)], 0.0042, 5)   # the hanger over the hook
    for s in (-1, 1):
        rod(wood, [(x0 + s * 0.150, top - 0.085, z0), (x0 + s * 0.222, top - 0.16, z0 + 0.010), (x0 + s * 0.250, top - 0.38, z0 + 0.030), (x0 + s * 0.240, top - 0.62, z0 + 0.055), (x0 + s * 0.232, top - 0.70, z0 + 0.060)], lambda t: 0.050 - 0.012 * t, 8)
        dyed(parts[-1], '#4b4437', 0.26, '#8a7b60', 7)
        flat(wood, [(0.004 * s, -0.17), (0.090 * s, -0.085), (0.055 * s, -0.03), (0.020 * s, -0.015)][::s], (x0, top, z0 + 0.092), '#3a352b', 'z', 0, 0.2)
    for k in range(6):
        turned(brass, [(0.012, 0), (0.012, 0.004), (0.0, 0.007)], x0 + 0.018, top - 0.20 - k * 0.115, z0 + 0.096 - 0.010 * (k in (2, 3)), 6, (90, 0, 0))
    # Umbrella in the ring.
    rod(wood, [(-0.130, 0.018, -0.020), (-0.127, 0.09, -0.021), (-0.120, 0.40, -0.024), (-0.110, 0.72, -0.028), (-0.105, 0.80, -0.030)], lambda t: 0.010 + 0.030 * math.sin(math.pi * min(1, t * 0.98)) ** 0.8, 8)
    dyed(parts[-1], '#20252b', 0.4, '#4b545c', 22)
    rod(darkwood, [(-0.105, 0.79, -0.030), (-0.102, 0.90, -0.031), (-0.092, 0.945, -0.034), (-0.068, 0.950, -0.040), (-0.058, 0.925, -0.043)], 0.0085, 6)
    close('hatstand', (0.70, 0.72))


def gramophone():
    """A gramophone on its cabinet. The needle rests at the end of the record."""
    TIMBER.update(wood='walnut', darkwood='walnut_dark')
    block(darkwood, 0.56, 0.72, 0.44, 0, 0.42, 0, 0)
    for sx in (-1, 1):
        board(wood, 0.44, 0.72, 0.02, sx * 0.281, 0.42, 0, 'y', 90 * sx, 4, 2, 0.004, 'lr')
        panel(darkwood, 0.30, 0.54, sx * 0.289, 0.42, 0, 90 * sx, 0.07, 0.5, rows=3, tone=0.2)
        for zz in (-0.19, 0.19):
            turned(darkwood, [(0.0, 0), (0.022, 0.0), (0.030, 0.02), (0.020, 0.045), (0.030, 0.06)], sx * 0.245, 0, zz, 8)
        board(wood, 0.060, 0.70, 0.03, sx * 0.250, 0.42, 0.220, 'y', 0, 1, 3, 0.006, 'lr')
        # Two doors; the right one stands open a hand's breadth.
        first = len(parts)
        board(wood, 0.215, 0.636, 0.018, sx * 0.1095, 0.440, 0.226, 'y', 0, 3, 3, 0.005, both=True)
        panel(darkwood, 0.165, 0.565, sx * 0.1095, 0.440, 0.233, 0, 0.05, 0.45, rows=3, tone=0.3)
        knob(sx * 0.022, 0.44, 0.236, 0.011)
        if sx > 0:
            turn_about(parts[first:], (0.217, 0, 0.226), (0, 1, 0), 24)
    mould(wood, [(-0.01, 0.055), (0.012, 0.058), (0.018, 0.070), (0.016, 0.100), (0.004, 0.115), (-0.01, 0.118)], 0.56, 0.225, -0.22)
    mould(wood, [(-0.01, 0.765), (0.004, 0.768), (0.012, 0.782), (0.024, 0.790), (0.026, 0.806), (0.016, 0.815), (-0.02, 0.818)], 0.56, 0.225, -0.22)
    table_top(wood, 0.60, 0.818, 0.240, -0.22, 3, 2, 3)
    # The box of the machine, its plate, the record.
    for turn in (0, 90, -90, 180):
        board(wood, 0.40, 0.13, 0.02, 0.19 * math.sin(math.radians(turn)), 0.885, 0.01 + 0.19 * math.cos(math.radians(turn)), 'x', turn, 2, 2, 0.004, 't')
    mould(darkwood, [(0.0, 0.822), (0.010, 0.824), (0.010, 0.836), (0.0, 0.842)], 0.40, 0.21, -0.19, True)
    table_top(darkwood, 0.40, 0.948, 0.205, -0.185, 1, 2, 2)
    scroll(gilded, 0.09, 0.885, 0.212, 0.028, 0.008, 1, (0.06, 0.01), 1.2, 9)
    scroll(gilded, -0.09, 0.885, 0.212, 0.028, 0.008, -1, (0.06, 0.01), 1.2, 9)
    # Horn: a brass elbow, then a flower of eight dented petals.
    rod(brass, [(0.13, 0.95, -0.145), (0.13, 1.03, -0.150), (0.10, 1.11, -0.155), (0.045, 1.16, -0.140), (0.0, 1.20, -0.105)], lambda t: 0.018 + 0.010 * t, 8)
    n, first, rings = 24, len(parts), []
    for t, r in ((0.0, 0.028), (0.14, 0.047), (0.27, 0.078), (0.36, 0.125), (0.42, 0.190), (0.430, 0.262)):
        wave = 0.075 * (r / 0.262) ** 1.5
        rings.append([(math.cos(a) * r * (1 + wave * abs(math.cos(4 * a)) - wave * 0.4), math.sin(a) * r * (1 + wave * abs(math.cos(4 * a)) - wave * 0.4), t - 0.030 * (r / 0.262) ** 2 * abs(math.cos(4 * a))) for a in (math.tau * k / n for k in range(n))])
    for inside in (0, 1):
        horn = mesh([p for ring in rings for p in ring], [((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) if inside else (i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n)) for i in range(5) for k in range(n)], brass, angle=None)
        off = 5.0 * inside
        colour(horn, [mix(mix((0.20, 0.045, 0.030), (0.62, 0.34, 0.09), min(1, max(0, (math.hypot(v.co.x, v.co.z) - 0.10) / 0.16)) if inside else 0.6), (0.10, 0.055, 0.025), max(0, min(0.8, 0.35 + 1.1 * noise.noise(v.co * 9 + Vector((off, 0, 0))) + (0.25 if abs(math.cos(4 * math.atan2(v.co.z, v.co.x))) < 0.3 else -0.1)))) for v in horn.data.vertices])
    turn_about(parts[first:], (0, 0, 0), (1, 0, 0), -32)
    turn_about(parts[first:], (0, 0, 0), (0, 1, 0), 9)
    shift(parts[first:], (0.0, 1.195, -0.110))
    # Tone arm and sound box.
    rod(brass, [(0.13, 0.96, -0.140), (0.135, 0.995, -0.10), (0.130, 0.993, -0.02), (0.085, 0.984, 0.045)], lambda t: 0.010 - 0.003 * t, 6)
    turned(brass, [(0.0, 0), (0.024, 0.0), (0.026, 0.006), (0.024, 0.012), (0.0, 0.013)], 0.072, 0.982, 0.050, 9, (90, 0, 28))
    # Records that nobody put back: on the floor against the side.
    for k, color in enumerate(('#6d5a40', '#40372c', '#73402f')):
        board(wood, 0.27, 0.27, 0.006, -0.340 - k * 0.018, 0.137, 0.03 + k * 0.025, 'y', -90, 1, 1, 0.001, both=True)
        dyed(parts[-1], color, 0.35)
        turn_about(parts[-1:], (-0.340 - k * 0.018, 0.0, 0), (0, 0, 1), -9 - 2 * k)
    # Moving: the record with its plate, and the crank.
    first = len(parts)
    turned(brass, [(0.146, 0.0), (0.150, 0.004), (0.150, 0.010), (0.146, 0.012)], -0.02, 0.952, 0.015, 20)
    disc = turned(gloss, [(0.143, 0.0125), (0.143, 0.0165), (0.134, 0.0170), (0.105, 0.0166), (0.076, 0.0168), (0.048, 0.0168), (0.047, 0.0172), (0.0, 0.0172)], -0.02, 0.952, 0.015, 24)
    at = B((-0.02, 0, 0.015))
    colour(disc, [(lambda r, a: (0.36, 0.065, 0.05) if r < 0.0475 else tuple(c * (0.7 + 0.9 * max(0, math.cos(2 * a + 0.6)) ** 6 + 0.3 * (round(r * 1000) % 3)) for c in (0.030, 0.027, 0.027)))(math.hypot(v.co.x - at.x, v.co.y - at.y), math.atan2(v.co.y - at.y, v.co.x - at.x)) for v in disc.data.vertices])
    turned(brass, [(0.005, 0.017), (0.004, 0.027), (0.0, 0.029)], -0.02, 0.952, 0.015, 6)
    record = parts[first:]
    first = len(parts)
    rod(brass, [(0.200, 0.880, 0.02), (0.262, 0.880, 0.02), (0.272, 0.872, 0.02), (0.272, 0.80, 0.02), (0.280, 0.790, 0.02), (0.292, 0.790, 0.02)], 0.0065, 5)
    turned(darkwood, [(0.0, 0), (0.010, 0.0), (0.014, 0.020), (0.012, 0.045), (0.0, 0.052)], 0, 0, 0, 7)
    turn_about(parts[-1:], (0, 0, 0), (0, 0, 1), -90)
    shift(parts[-1:], (0.288, 0.790, 0.02))
    crank = parts[first:]
    close('gramophone', (0.78, 0.66), children=(('gramophoneDisc', (-0.02, 0.952, 0.015), record), ('gramophoneCrank', (0.200, 0.880, 0.02), crank)))


def curiocase():
    """A cabinet of small collected things. One pane is out, and one pin holds nothing."""
    TIMBER.update(wood='mahogany', darkwood='mahogany_dark')
    w, d = 0.92, 0.38
    block(darkwood, w - 0.02, 0.52, d - 0.02, 0, 0.36, 0, 0)
    for sx in (-1, 1):
        board(wood, d, 0.54, 0.02, sx * (w / 2 - 0.010), 0.36, 0, 'y', 90 * sx, 3, 2, 0.004, 'lr')
        for sz in (-1, 1):
            turned(darkwood, [(0.0, 0), (0.026, 0.0), (0.034, 0.030), (0.022, 0.060), (0.034, 0.085), (0.034, 0.095)], sx * 0.40, 0, sz * 0.14, 8)
            board(wood, 0.040, 1.02, 0.040, sx * (w / 2 - 0.020), 1.155, sz * (d / 2 - 0.020), 'y', 0 if sz > 0 else 180, 1, 4, 0.005, 'lr')
        board(wood, 0.44, 0.46, 0.020, sx * 0.2225, 0.36, d / 2 - 0.002, 'y', 0, 3, 2, 0.005)
        panel(darkwood, 0.36, 0.38, sx * 0.2225, 0.36, d / 2 + 0.006, 0, 0.06, 0.6, rows=2, tone=0.2)
        knob(sx * 0.030, 0.38, d / 2 + 0.008, 0.013)
    mould(wood, [(-0.01, 0.085), (0.014, 0.088), (0.020, 0.100), (0.016, 0.125), (-0.005, 0.135)], w, d / 2, -d / 2)
    mould(wood, [(-0.01, 0.615), (0.006, 0.618), (0.014, 0.632), (0.012, 0.645), (-0.02, 0.650)], w, d / 2, -d / 2)
    mould(wood, [(-0.02, 1.655), (0.006, 1.658), (0.012, 1.672), (0.030, 1.685), (0.034, 1.705), (0.022, 1.715), (-0.19, 1.718)], w, d / 2, -d / 2)
    shell(gilded, 0, 1.705, d / 2 - 0.02, 0.090, 7, 0.013)
    # Back wall in faded cloth, floor and two shelves.
    back = board(wood, w - 0.04, 1.02, 0.012, 0, 1.155, -d / 2 + 0.012, 'y', 0, 5, 3, 0, '', both=True)
    dyed(back, '#39493f', 0.35, scale=5)
    table_top(wood, w - 0.03, 0.652, d / 2 - 0.01, -d / 2 + 0.01, 1, 2, 3)
    for y in (0.985, 1.315):
        board(wood, w - 0.05, 0.014, d - 0.06, 0, y, 0, 'x', 0, 1, 3, 0.003, 'bt')
    board(wood, 0.026, 0.98, 0.022, 0, 1.155, d / 2 - 0.014, 'y', 0, 1, 3, 0.004, 'lr')
    for y in (0.665, 1.640):
        board(wood, w - 0.07, 0.030, 0.026, 0, y, d / 2 - 0.016, 'x', 0, 1, 3, 0.004, 'bt')
    # What is left of the glass: light on the left pane, teeth of the broken right one.
    for x, y, long, wide in ((-0.32, 1.38, 0.42, 0.020), (-0.27, 1.36, 0.42, 0.006), (-0.14, 0.93, 0.36, 0.012)):
        sliver(gloss, x, y, d / 2 - 0.012, long, 24, wide, 0, 0)
        colour(parts[-1], [(0.105, 0.125, 0.122)] * 4)
    for pts in ([(0.018, 0.683), (0.150, 0.683), (0.060, 0.735), (0.018, 0.86)], [(0.415, 1.622), (0.300, 1.622), (0.375, 1.560), (0.415, 1.40)], [(0.415, 0.683), (0.415, 0.780), (0.330, 0.683)]):
        pane = mesh([(x, y, d / 2 - 0.012) for x, y in pts], [list(range(len(pts)))], gloss, angle=None)
        if pane.data.polygons[0].normal.y > 0:
            pane.data.flip_normals()
        colour(pane, [(0.075, 0.092, 0.090), (0.150, 0.172, 0.168), (0.050, 0.064, 0.064), (0.105, 0.125, 0.120)][:len(pts)])
    # Top shelf: butterflies on pins. The fourth pin holds nothing, only the pale shape on the cloth.
    y0, zb = 1.475, -d / 2 + 0.020
    for k, (x, size, color, spot) in enumerate(((-0.33, 1.0, '#8a5a24', '#2b1a10'), (-0.12, 1.25, '#56707c', '#16202a'), (0.12, 0.9, '#a08a5c', '#4a2c1c'), (0.33, 1.15, None, None))):
        wings = [(0.0, -0.004), (0.022, -0.050), (0.052, -0.040), (0.040, -0.004), (0.074, 0.030), (0.060, 0.062), (0.018, 0.040), (0.0, 0.010)]
        for s in (-1, 1):
            pts = [(x + s * p * size, y0 + q * size, zb + (0.0 if color is None else 0.004 + 0.35 * p * size)) for p, q in wings]
            obj = mesh(pts, [list(range(8)) if s > 0 else list(range(8))[::-1]], wood, angle=None)
            colour(obj, [srgb('#6c7a69')] * 8 if color is None else [srgb(color if j in (0, 3, 6, 7) else spot) for j in range(8)])
        if color:
            rod(darkwood, [(x, y0 - 0.034 * size, zb + 0.008), (x, y0, zb + 0.012), (x, y0 + 0.030 * size, zb + 0.008)], 0.0042, 5)
        rod(brass, [(x, y0 + 0.004, zb), (x, y0 + 0.006, zb + 0.030)], 0.0016, 3)
    # Middle shelf: door knobs, all from the same corridor, in a row.
    for k in range(6):
        x = -0.36 + k * 0.144
        turned(darkwood, [(0.030, 0.0), (0.030, 0.010), (0.0, 0.016)], x, 0.992, 0.03, 7)
        turned(brass if k % 2 else gloss, [(0.010, 0.016), (0.009, 0.034), (0.024, 0.044), (0.031, 0.062), (0.024, 0.080), (0.0, 0.086)], x, 0.992, 0.03, 7)
        if not k % 2:
            dyed(parts[-1], ('#d8cfb8', '', '#23272b', '', '#7c2f28')[k], 0.2)
    # Lower shelf: eggs in a tray, a bird's skull, a small wardrobe exactly like the ones upstairs.
    board(darkwood, 0.25, 0.018, 0.13, -0.29, 0.663, 0.05, 'x', 0, 1, 2, 0.004, 'lrbt')
    for k in range(6):
        ex, ez = -0.365 + 0.075 * (k % 3), 0.085 - 0.065 * (k // 3)
        if k != 4:
            egg = keep(lathe('part', gloss, [(0, 0), (0.014, 0.004), (0.021, 0.016), (0.018, 0.032), (0.008, 0.043), (0, 0.045)], 7, B((ex, 0.671, ez))))
            dyed(egg, ('#a9b9a6', '#c9b48c', '#93a7ad', '#d6cbb0', '', '#a98f70')[k], 0.45, scale=70)
        else:
            turned(darkwood, [(0.018, 0.0), (0.0, 0.001)], ex, 0.6725, ez, 8)
    skull = turned(wood, [(0, 0), (0.018, 0.006), (0.026, 0.022), (0.022, 0.040), (0, 0.048)], 0, 0, 0, 8)
    dyed(skull, '#cdc0a0', 0.2)
    rod(wood, [(0.0, 0.018, 0.015), (0.0, 0.015, 0.045), (0.0, 0.006, 0.078)], lambda t: 0.011 * (1 - 0.85 * t), 5)
    dyed(parts[-1], '#b7a57f', 0.2)
    for s in (-1, 1):
        keep(ball('part', darkwood, B((s * 0.019, 0.028, 0.012)), 0.0085, 1))
        dyed(parts[-1], '#14100d')
    turn_about(parts[-4:], (0, 0, 0), (0, 1, 0), 28)
    shift(parts[-4:], (-0.04, 0.654, 0.06))
    first = len(parts)
    TIMBER.update(wood='walnut', darkwood='walnut_dark')
    block(darkwood, 0.150, 0.225, 0.080, 0, 0.130, -0.012, 0)
    for s in (-1, 1):
        board(wood, 0.066, 0.200, 0.008, s * 0.036, 0.128, 0.034, 'y', 0, 2, 2, 0.002)
        if s > 0:
            turn_about(parts[-1:], (0.069, 0, 0.034), (0, 1, 0), 38)
        else:
            panel(darkwood, 0.044, 0.080, s * 0.036, 0.080, 0.038, 0, 0.012, 0.25, rows=1)
        keep(ball('part', brass, B((s * 0.010, 0.120, 0.042)), 0.004, 1)) if s < 0 else None
    mould(wood, [(0.0, 0.006), (0.007, 0.008), (0.007, 0.024), (0.0, 0.030)], 0.150, 0.030, -0.052, step=1)
    mould(wood, [(0.0, 0.236), (0.008, 0.244), (0.012, 0.258), (0.0, 0.262), (-0.03, 0.263)], 0.150, 0.030, -0.052, step=1)
    shift(parts[first:], (0.265, 0.654, 0.0))
    turn_about(parts[first:], (0.265, 0, 0), (0, 1, 0), -10)
    close('curiocase', (1.00, 0.46), reach=0.20)


def chair_at(x, z, yaw, tilt=0.0):
    """A bentwood chair with a pressed seat. Its front looks along +z before it is turned."""
    first = len(parts)
    turned(wood, [(0.0, 0.435), (0.170, 0.437), (0.196, 0.444), (0.200, 0.456), (0.190, 0.466), (0.165, 0.462), (0.0, 0.456)], 0, 0, 0, 14)
    for s in (-1, 1):
        rod(darkwood, [(s * 0.150, 0.440, 0.120), (s * 0.165, 0.22, 0.150), (s * 0.185, 0.0, 0.175)], lambda t: 0.0165 - 0.004 * t, 6)
        rod(darkwood, [(s * 0.185, 0.0, -0.215), (s * 0.170, 0.22, -0.180), (s * 0.160, 0.445, -0.150), (s * 0.165, 0.62, -0.175), (s * 0.150, 0.80, -0.215), (s * 0.090, 0.895, -0.238), (0.0, 0.915, -0.243)], lambda t: 0.015 + 0.002 * math.sin(t * 3), 6)
    rod(wood, [(-0.115, 0.462, -0.140), (-0.105, 0.62, -0.170), (-0.080, 0.74, -0.198), (0.0, 0.795, -0.212), (0.080, 0.74, -0.198), (0.105, 0.62, -0.170), (0.115, 0.462, -0.140)], 0.0105, 5)
    rod(darkwood, [(0.148 * math.cos(math.tau * k / 10), 0.24, 0.150 * math.sin(math.tau * k / 10) - 0.01) for k in range(10)], 0.009, 4, True)
    if tilt:
        turn_about(parts[first:], (0, 0, -0.2), (1, 0, 0), tilt)
    turn_about(parts[first:], (0, 0, 0), (0, 1, 0), yaw)
    shift(parts[first:], (x, 0, z))


def cardtable():
    """A card table and two chairs. Both hands lie face down, both glasses are full, and one chair has been pushed back in a hurry."""
    TIMBER.update(wood='walnut', darkwood='walnut_dark')
    s = 0.80
    mould(wood, [(-0.03, 0.690), (0.004, 0.694), (0.012, 0.705), (0.012, 0.722), (0.002, 0.732), (-0.035, 0.734)], s, s / 2, -s / 2, True, 0.4)
    for turn in (0, 90, 180, 270):
        a = math.radians(turn)
        board(darkwood, s - 0.10, 0.085, 0.020, 0.36 * math.sin(a), 0.650, 0.36 * math.cos(a), 'x', turn, 1, 3, 0.004, 'b')
    for sx in (-1, 1):
        for sz in (-1, 1):
            turned(wood, [(0.0, 0), (0.016, 0.0), (0.022, 0.03), (0.014, 0.06), (0.018, 0.20), (0.026, 0.44), (0.018, 0.50), (0.032, 0.54), (0.022, 0.585), (0.034, 0.60), (0.034, 0.695)], sx * 0.345, 0, sz * 0.345, 7)
    points, tints = [], []   # green baize: worn where elbows lay, a burn, dust along the edges
    m = 7
    for j in range(m + 1):
        for i in range(m + 1):
            x, z = (i / m - 0.5) * (s - 0.05), (0.5 - j / m) * (s - 0.05)
            worn = math.exp(-((x - 0.02) / 0.22) ** 2 - ((abs(z) - 0.30) / 0.09) ** 2)
            c = mix(srgb('#26462f'), srgb('#6f7a4e'), min(1, max(0, 0.18 + 0.5 * noise.noise(Vector((x * 5, z * 5, 1))) + 0.6 * worn)))
            points.append((x, 0.734, z))
            tints.append(mix(c, DUST, 0.35) if i in (0, m) or j in (0, m) else c)
    colour(mesh(points, [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(m) for i in range(m)], wood, angle=None), tints)
    # Cards: backs dark red with a pale border; five lie open in the middle.
    def card(x, z, turn, up=0, open_=False, lift=0.0012):
        y = 0.7352 + up * lift
        flat(gloss, rect(0.058, 0.088), (x, y, z), '#d5c7a2', turn=turn)
        if open_:
            for q in open_:
                a = math.radians(turn)
                flat(gloss, [(0, -0.011), (0.008, 0), (0, 0.011), (-0.008, 0)], (x + q * math.sin(a), y + 0.0005, z + q * math.cos(a)), '#8e2a22' if len(open_) % 2 else '#1d1a1a', turn=turn)
        else:
            flat(gloss, rect(0.046, 0.076), (x, y + 0.0005, z), '#6a231f', turn=turn, vary=0.35)
    for k, marks in enumerate(((0,), (-0.024, 0.024), (-0.028, 0, 0.028), (-0.020, 0.020))):
        card(-0.125 + k * 0.070, 0.01, random.uniform(-7, 7), 0, marks)
    card(0.190, 0.0, 14, 0)
    for z, sign in ((0.27, 1), (-0.27, -1)):
        for k in range(5):
            card(0.03 + (k - 2) * 0.021, z + 0.006 * abs(k - 2), -(k - 2) * 11 * sign, k)
    for k in range(6):   # the pack
        card(-0.255, 0.02, 4 + k * 2, k * 2.2)
    for x, z, high, color in ((0.24, 0.20, 5, '#7c2a22'), (0.275, 0.165, 3, '#c9b78c'), (0.235, -0.21, 2, '#c9b78c'), (-0.05, 0.115, 1, '#7c2a22'), (0.02, 0.125, 1, '#c9b78c'), (0.065, 0.10, 2, '#2c3b4e'), (-0.02, -0.115, 1, '#2c3b4e')):
        turned(gloss, [(0.0165, 0), (0.0175, 0.002), (0.0175, 0.0055 * high), (0.0155, 0.0055 * high + 0.001), (0, 0.0055 * high + 0.001)], x, 0.735, z, 9)
        dyed(parts[-1], color, 0.3)
    for x, z in ((-0.20, 0.27), (0.17, -0.30)):   # two full glasses
        turned(gloss, [(0.0, 0.001), (0.024, 0.0), (0.026, 0.006), (0.024, 0.040), (0.0, 0.040)], x, 0.735, z, 9)
        dyed(parts[-1], '#5a2a10', 0.3)
        turned(gloss, [(0.0252, 0.038), (0.029, 0.082), (0.027, 0.082), (0.0235, 0.042)], x, 0.735, z, 9)
        dyed(parts[-1], '#7f8a86', 0.3)
    turned(gloss, [(0.0, 0), (0.038, 0.0), (0.040, 0.008), (0.039, 0.135), (0.030, 0.165), (0.014, 0.190), (0.013, 0.245), (0.017, 0.248), (0.016, 0.262), (0.0, 0.262)], -0.30, 0.735, -0.24, 10)
    dyed(parts[-1], '#1d2f22', 0.4, '#5f7a62', 14)
    chair_at(-0.03, 0.63, 176)
    chair_at(0.16, -0.76, -31)
    parts_all = parts[:]
    shift(parts_all, (0, 0, 0.09))   # so that the whole group stands about the origin
    close('cardtable', (0.90, 2.00), reach=0.14)


def turnedchair():
    """A high chair that stands with its face to the wall. What you see is its back, a shawl, and a ball of wool that has rolled out."""
    TIMBER.update(wood='oak', darkwood='oak_dark')
    # Built facing the front, then turned round.
    for s in (-1, 1):
        turned(wood, [(0.0, 0.05), (0.026, 0.055), (0.030, 0.10), (0.020, 0.14), (0.028, 0.18), (0.022, 0.36), (0.032, 0.42), (0.024, 0.47), (0.026, 0.62), (0.020, 0.80), (0.028, 0.86), (0.020, 0.92), (0.022, 1.20), (0.030, 1.26), (0.018, 1.30), (0.028, 1.35), (0.024, 1.40), (0.0, 1.44)], s * 0.285, 0, -0.235, 9)
        turned(wood, [(0.0, 0.05), (0.026, 0.055), (0.030, 0.10), (0.020, 0.14), (0.028, 0.18), (0.022, 0.36), (0.032, 0.42), (0.020, 0.48), (0.026, 0.62), (0.030, 0.68)], s * 0.300, 0, 0.245, 8)
        rod(darkwood, [(s * 0.285, 0.72, -0.235), (s * 0.300, 0.715, -0.05), (s * 0.305, 0.705, 0.15), (s * 0.305, 0.700, 0.275), (s * 0.303, 0.675, 0.305)], lambda t: 0.026 + 0.008 * math.sin(math.pi * t), 7)
        # Rockers: worn flat in the middle.
        rod(darkwood, [(s * 0.290, 0.150, -0.46), (s * 0.290, 0.070, -0.36), (s * 0.292, 0.030, -0.20), (s * 0.294, 0.022, 0.0), (s * 0.298, 0.030, 0.20), (s * 0.300, 0.075, 0.38), (s * 0.300, 0.115, 0.44)], lambda t: 0.024 - 0.006 * abs(2 * t - 1), 6)
        rod(wood, [(s * 0.288, 0.27, -0.23), (s * 0.297, 0.27, 0.24)], 0.013, 6)
    for z, y in ((-0.235, 0.30), (0.245, 0.24)):
        rod(wood, [(-0.29, y, z), (0, y, z), (0.29, y, z)], lambda t: 0.013 + 0.008 * math.sin(math.pi * t), 6)
    board(wood, 0.58, 0.50, 0.035, 0, 0.425, 0.0, 'y', 0, 4, 2, 0.006)
    turn_about(parts[-1:], (0, 0.425, 0), (1, 0, 0), -90)
    first = len(parts)
    pts = 8
    cushion = [[(math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)) * 0.255 * k, y - (0.028 * (k < 0.6)), math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)) * 0.225 * k + 0.01) for a in (math.tau * (j + 0.5) / (pts * 2) for j in range(pts * 2))] for k, y in ((0.90, 0.445), (1.0, 0.470), (0.97, 0.500), (0.80, 0.515), (0.45, 0.515))]
    dyed(loft(wood, cushion), '#5a2430', 0.3, '#93604f')
    # The back: a cross rail, five boards that have shrunk apart, an arched head with a carved shell.
    # Seen from behind, so the good side of every board looks to -z here.
    for k in range(5):
        x, w = -0.206 + k * 0.103, 0.094
        board(wood, w, 0.70, 0.016, x, 0.880, -0.245, 'y', 180, 3, 3, 0.004, 'lr', both=True, knot=(0.01, 0.1) if k == 3 else None)
    for y, h in ((0.555, 0.060), (1.215, 0.075)):
        board(darkwood, 0.55, h, 0.034, 0, y, -0.245, 'x', 180, 2, 3, 0.006, 'bt', both=True)
    head = [(-0.27, 1.25), (0.27, 1.25), (0.262, 1.31), (0.19, 1.365), (0.10, 1.41), (0.0, 1.425), (-0.10, 1.41), (-0.19, 1.365), (-0.262, 1.31)]
    for side in (1, -1):
        obj = relief(wood, [(x, y - 1.3375) for x, y in head], [(0, -0.012), (0.0, 0.010), (0.010, 0.016), (0.030, 0.012)], 0, 1.3375, -0.245, 0 if side > 0 else 180)
    shell(gilded, 0, 0, 0, 0.085, 7, 0.012)
    turn_about(parts[-8:], (0, 0, 0), (0, 1, 0), 180)
    shift(parts[-8:], (0, 1.300, -0.258))
    # Shawl over the right shoulder of the back, with a fringe.
    ridge = sorted(head[1:])

    def crest(x):
        for (xa, ya), (xb, yb) in zip(ridge, ridge[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return ridge[0][1]

    def drape(u, drop, z):
        # `drop` below the head: over the front, across the top, then down the back, where it also covers half of the shell.
        x = -0.246 + 0.238 * u + 0.05 * max(0, drop) * (u - 0.3)
        if z < -0.27:
            fall = min(1, drop / 0.14)
            z -= 0.030 * min(1, max(0, (x + 0.115) / 0.05)) * (1 if drop < 0.17 else max(0.35, 1 - (drop - 0.17) / 0.25)) + fall * (0.008 + 0.016 * (0.5 + 0.5 * math.sin(u * 11 + drop * 3))) + 0.012 * drop
        return (x, crest(max(-0.262, min(0.262, x))) - drop - 0.05 * math.sin(u * 3.0 + 0.5) * max(0, drop), z)
    grid_ = [[drape(c / 6, drop, z) for c in range(7)] for drop, z in ((0.205, -0.207), (0.10, -0.212), (0.004, -0.215), (-0.017, -0.232), (-0.017, -0.260), (0.004, -0.279), (0.12, -0.283), (0.28, -0.283), (0.44, -0.283), (0.60, -0.283))]
    cloth_sheet(grid_, '#6a6354', '#a89c80', look=(0, 0, -1))
    for c in range(9):
        u = c / 8
        x, y, z = drape(u, 0.60, -0.283)
        rod(wood, [(x, y + 0.004, z), (x + random.uniform(-0.008, 0.008), y - 0.032, z - 0.004), (x + random.uniform(-0.012, 0.012), y - 0.066, z)], lambda t: 0.0042 * (1 - 0.6 * t), 3)
        dyed(parts[-1], '#8a8069', 0.2)
    turn_about(parts[:], (0, 0, 0), (0, 1, 0), 180)
    shift(parts[:], (0, 0, 0.02))
    # The ball of wool in front, its thread leading round the chair to where nobody can be seen.
    wool = keep(ball('part', wood, B((0.40, 0.045, 0.43)), 0.045, 2))
    dyed(wool, '#7d2a2a', 0.5, scale=60)
    for k in range(4):
        a = k * 0.8
        rod(wood, [(0.40 + 0.046 * math.cos(t) * math.cos(a), 0.045 + 0.046 * math.sin(t), 0.43 + 0.046 * math.cos(t) * math.sin(a)) for t in (math.tau * j / 10 for j in range(10))], 0.0030, 3, True)
        dyed(parts[-1], '#a04038', 0.3)
    rod(wood, [(0.37, 0.004, 0.42), (0.30, 0.004, 0.47), (0.20, 0.004, 0.43), (0.24, 0.004, 0.36), (0.36, 0.004, 0.30), (0.41, 0.004, 0.10), (0.39, 0.05, -0.12), (0.33, 0.42, -0.18), (0.31, 0.70, -0.17), (0.20, 0.62, -0.12)], 0.0032, 3)
    dyed(parts[-1], '#a04038', 0.3)
    close('turnedchair', (0.92, 1.00))


def mirror_wing(w, h, arch, shade):
    """One leaf, standing at the origin, facing +z. `shade(u, v)` paints the old silver."""
    z = 0.0
    outer = outline(w, h, arch)
    relief(wood, outer, [(0, -0.014), (0.0, 0.010), (0.008, 0.017), (0.020, 0.018), (0.030, 0.010), (0.036, 0.0), (0.040, 0.0)], 0, 0.10 + h / 2, z)
    back = relief(darkwood, outer, [(0, 0.0), (0.0, 0.012)], 0, 0.10 + h / 2, z - 0.002, 180)
    colour(back, [grainy('walnut_dark', 0.7 * noise.noise(Vector((v.co.x * 9, 0, v.co.z * 2)))) for v in back.data.vertices])
    if arch:
        inner = [(px * (1 - 2 * 0.040 / w), py * (1 - 2 * 0.040 / h)) for px, py in outer]
        crest = sorted(inner[2:])
        low, rows = inner[0][1], 9
        pts, tints, n = [], [], len(crest)
        for j in range(rows + 1):
            for x, y in crest:
                q = low + (y - low) * j / rows
                pts.append((x, q, 0.0))
                tints.append(shade(x / w + 0.5, (q + h / 2) / h))
        colour(mesh(pts, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(rows) for i in range(n - 1)], gloss, (0, 0.10 + h / 2, z + 0.003), 0, None), tints)
    for s in (-1, 1):   # feet
        rod(darkwood, [(s * (w / 2 - 0.02), 0.13, 0), (s * (w / 2 - 0.02), 0.07, 0.004), (s * (w / 2 - 0.015), 0.0, 0.010)], lambda t: 0.020 - 0.008 * math.sin(t * 2.6), 6)


def foldingmirror():
    """A tall mirror in three leaves. The old silver keeps a little lamp light, and in one leaf something pale that is not in the room."""
    TIMBER.update(wood='gilt', darkwood='walnut_dark')

    def silver(u, v, seed, pale=None):
        fog = 0.5 + 0.5 * noise.noise(Vector((u * 3 + seed, v * 6, seed)))
        c = mix((0.034, 0.042, 0.044), (0.21, 0.215, 0.195), fog * (0.30 + 0.70 * v))
        edge = min(u, 1 - u, v * 1.6, 1.02 - v)
        rust = max(0, 1 - edge / 0.16) * (0.55 + 0.9 * noise.noise(Vector((u * 9 + seed, v * 16, 4))))
        c = mix(c, (0.045, 0.028, 0.014), max(0, min(1, rust)))
        if pale:
            x, top = pale
            body = math.exp(-((u - x) / 0.12) ** 2) * (1 if v < top else math.exp(-((v - top) / 0.05) ** 2)) * min(1, v / 0.25)
            c = mix(c, (0.46, 0.45, 0.39), 0.66 * body)
        else:
            glow = math.exp(-((u - 0.55) / 0.22) ** 2 - ((v - 0.66) / 0.10) ** 2)
            c = mix(c, (0.66, 0.40, 0.15), 0.60 * glow)
        return c
    mirror_wing(0.62, 1.72, 0.20, lambda u, v: silver(u, v, 1.0))
    shell(wood, 0, 1.800, 0.004, 0.115, 9, 0.014, 84)
    for s in (-1, 1):
        scroll(wood, s * 0.16, 1.785, 0.012, 0.042, 0.012, s, (0.09, -0.075), 1.25, 11)
        flower(wood, 0.030, s * 0.27, 0.135, 0.016, 0, 6, 0.012, 2)
    shift(parts[:], (0, 0, -0.06))
    done = len(parts)
    wings = []
    for s, name in ((-1, 'mirrorLeft'), (1, 'mirrorRight')):
        first = len(parts)
        mirror_wing(0.50, 1.58, 0.16, (lambda u, v: silver(u, v, 5.0, (0.40, 0.70))) if s > 0 else (lambda u, v: silver(u, v, 9.0)))
        for y in (0.45, 1.35):
            rod(brass, [(-s * 0.256, y - 0.04, 0.0), (-s * 0.256, y + 0.04, 0.0)], 0.009, 6)
        shift(parts[first:], (s * 0.256, 0, 0))
        turn_about(parts[first:], (0, 0, 0), (0, 1, 0), -s * 34)
        shift(parts[first:], (s * 0.318, 0, -0.06))
        wings.append((name, (s * 0.318, 0, -0.06), parts[first:]))
    close('foldingmirror', (1.50, 0.46), children=wings)


def teatrolley():
    """A tea trolley laid for one. The tea is poured, the chair is somewhere else."""
    TIMBER.update(wood='mahogany', darkwood='mahogany_dark')
    w, d = 0.76, 0.42
    for y in (0.275, 0.735):
        table_top(wood, w - 0.02, y + 0.012, d / 2 - 0.01, -d / 2 + 0.01, 2, 2, 4)
        block(darkwood, w - 0.02, 0.012, d - 0.02, 0, y, 0, 0)
        mould(wood, [(-0.012, y - 0.014), (0.004, y - 0.010), (0.008, y + 0.004), (0.004, y + 0.030), (-0.004, y + 0.033), (-0.008, y + 0.012)], w, d / 2, -d / 2, True, 0.35)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (w / 2 - 0.030), sz * (d / 2 - 0.030)
            turned(wood, [(0.012, 0.155), (0.016, 0.20), (0.022, 0.262), (0.014, 0.31), (0.020, 0.35), (0.013, 0.45), (0.017, 0.56), (0.013, 0.65), (0.020, 0.80), (0.0, 0.825)], x, 0, z, 7)
        # Wheels: big ones at the back end, small castors at the other.
        for sz in (-1, 1):
            z = sz * (d / 2 + 0.012)
            r = 0.088 if sx < 0 else 0.050
            x = sx * (w / 2 - 0.030)
            rod(brass, [(x + r * math.cos(math.tau * k / 12), r + 0.006 + r * math.sin(math.tau * k / 12), z) for k in range(12)], 0.0070, 4, True)
            for k in range(3 if sx > 0 else 4):
                a = math.pi * k / (3 if sx > 0 else 4) + 0.3
                rod(brass, [(x - r * math.cos(a), r - r * math.sin(a), z), (x + r * math.cos(a), r + r * math.sin(a), z)], 0.0036, 4)
            turned(brass, [(0.013, -0.010), (0.016, 0.0), (0.010, 0.010), (0, 0.012)], x, r, z, 7, (90, 0, 0))
            rod(darkwood, [(x, 0.17, sz * (d / 2 - 0.030)), (x, 0.12, sz * (d / 2 - 0.015)), (x, r, z - sz * 0.004)], 0.011, 5)
    # The push bar.
    rod(brass, [(-w / 2 + 0.030, 0.80, -0.175), (-w / 2 - 0.05, 0.87, -0.175), (-w / 2 - 0.085, 0.885, -0.140), (-w / 2 - 0.090, 0.887, 0.0), (-w / 2 - 0.085, 0.885, 0.140), (-w / 2 - 0.05, 0.87, 0.175), (-w / 2 + 0.030, 0.80, 0.175)], 0.0085, 6)
    y = 0.748
    # A cloth, a little too small, with a darned corner hanging over the front.
    rows = []
    for j in range(6):
        z = -0.150 + 0.072 * j
        rows.append([(-0.27 + 0.108 * i + 0.012 * math.sin(j * 2.0), y + 0.0015 if j < 5 else y - 0.075 - 0.012 * math.sin(i * 1.7), (d / 2 + 0.014 + 0.005 * math.sin(i * 2.1)) if j == 5 else z) for i in range(6)])
    rows[4] = [(p[0], y + 0.026, d / 2 + 0.010) for p in rows[4]]
    rows.insert(4, [(p[0], y + 0.002, d / 2 - 0.022) for p in rows[4]])
    cloth_sheet(rows, '#cfc3a4', '#e6ddc4', 0.0012, 0.16)
    y += 0.004

    def china(profile, x, z, sides=12, color='#d9d2c0', at=y):
        obj = turned(gloss, profile, x, at, z, sides)
        dyed(obj, color, 0.12)
        for v, c in zip(obj.data.vertices, obj.data.color_attributes['Col'].data):   # a dark blue line under the rim
            if abs((v.co.z - at) - max(q[1] for q in profile) * 0.86) < 0.004:
                c.color = (0.030, 0.055, 0.14, 1)
        return obj
    china([(0.0, 0.004), (0.045, 0.0), (0.060, 0.010), (0.068, 0.045), (0.060, 0.080), (0.036, 0.098), (0.0, 0.112)], -0.17, -0.055, 12)
    keep(ball('part', gloss, B((-0.17, y + 0.119, -0.055)), 0.0105, 1))
    dyed(parts[-1], '#d9d2c0')
    rod(gloss, [(-0.112, y + 0.035, -0.045), (-0.085, y + 0.045, -0.040), (-0.070, y + 0.075, -0.036), (-0.050, y + 0.096, -0.031)], lambda t: 0.013 - 0.006 * t, 7)
    dyed(parts[-1], '#d9d2c0', 0.12)
    rod(gloss, [(-0.226, y + 0.075, -0.063), (-0.258, y + 0.078, -0.067), (-0.268, y + 0.050, -0.068), (-0.250, y + 0.026, -0.066), (-0.228, y + 0.024, -0.063)], 0.0062, 5)
    dyed(parts[-1], '#c9a45a', 0.2)
    china([(0.0, 0.003), (0.030, 0.0), (0.058, 0.010), (0.068, 0.016), (0.066, 0.018), (0.030, 0.006), (0.0, 0.006)], 0.02, 0.060, 12)
    china([(0.0, 0.007), (0.018, 0.007), (0.022, 0.012), (0.034, 0.034), (0.039, 0.056), (0.037, 0.056), (0.033, 0.045), (0.0, 0.045)], 0.02, 0.060, 12)
    tea = turned(gloss, [(0.0335, 0.0462), (0.0, 0.0462)], 0.02, y, 0.060, 12)
    if tea.data.polygons[0].normal.z < 0:
        tea.data.flip_normals()
    dyed(tea, '#4a210e', 0.2)
    rod(gloss, [(0.055, y + 0.048, 0.066), (0.076, y + 0.046, 0.070), (0.074, y + 0.026, 0.070), (0.048, y + 0.020, 0.065)], 0.0040, 5)
    dyed(parts[-1], '#c9a45a', 0.2)
    # A second saucer with no cup, turned upside down.
    china([(0.066, 0.0), (0.068, 0.003), (0.056, 0.010), (0.030, 0.018), (0.028, 0.021), (0.0, 0.020)], 0.215, 0.085, 13)
    china([(0.0, 0.003), (0.048, 0.0), (0.082, 0.012), (0.080, 0.014), (0.048, 0.005), (0.0, 0.005)], 0.205, -0.080, 12)
    wedge = mesh([(0, 0, 0), (0.075, 0, 0.016), (0.070, 0, -0.026), (0, 0.040, 0), (0.075, 0.040, 0.016), (0.070, 0.038, -0.026)], [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 5)], wood, angle=30)
    dyed(wedge, '#7a5028', 0.3)
    turn_about([wedge], (0, 0, 0), (0, 1, 0), 40)
    shift([wedge], (0.165, y + 0.006, -0.060))
    china([(0.0, 0.0), (0.022, 0.0), (0.032, 0.016), (0.034, 0.034), (0.028, 0.042), (0.0, 0.048)], -0.045, -0.105, 9)
    rod(brass, [(0.100, y + 0.004, 0.110), (0.112, y + 0.005, 0.070), (0.120, y + 0.004, 0.030), (0.123, y + 0.006, 0.008)], lambda t: 0.0024 + 0.0055 * max(0, t - 0.75) * 4, 5)
    # Below: a covered dish whose lid does not quite close, and a stack of folded napkins.
    low = 0.289
    turned(brass, [(0.0, 0.004), (0.110, 0.0), (0.135, 0.012), (0.132, 0.015), (0.105, 0.006)], 0.13, low, 0.0, 14)
    first = len(parts)
    turned(brass, [(0.112, 0.006), (0.114, 0.012), (0.108, 0.050), (0.085, 0.085), (0.045, 0.106), (0.012, 0.112), (0.016, 0.130), (0.0, 0.142)], 0.13, low, 0.0, 14)
    turn_about(parts[first:], (0.02, low + 0.006, 0), (0, 0, 1), 5)
    for k in range(4):
        block(wood, 0.150 - 0.003 * k, 0.012, 0.130, -0.20 + 0.003 * k, low + 0.007 + 0.0125 * k, 0.02, 0.003)
        dyed(parts[-1], ('#c4b793', '#cdc1a0', '#b9aa84', '#d2c8a9')[k], 0.2)
        turn_about(parts[-1:], (-0.20, 0, 0.02), (0, 1, 0), (3, -4, 2, -7)[k])
    close('teatrolley', (0.90, 0.50), reach=0.10)


# ---------------------------------------------------------------- pictures
def pictures(names):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        col = nodes.new('ShaderNodeVertexColor')
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], shader.inputs['Base Color'])
    plain = material('backdrop', '#3a2a22', 0.9)
    floor_ = box('floor', plain, (30, 6, 0.1), (0, 0, -0.05))
    wall = box('wall', plain, (30, 0.1, 6), (0, 1.6, 3))
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.045, 0.05, 1)
    scene.world = world
    lamps = []
    for color, power in (('#ffd9ad', 95), ('#ffb878', 40), ('#8fa4ff', 25)):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), power, 0.15
        lamp = bpy.data.objects.new('lamp', data)
        scene.collection.objects.link(lamp)
        lamps.append(lamp)
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.lens = 40
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 14
    size = (480, 520)
    scene.render.resolution_x, scene.render.resolution_y = size
    tiles = []
    for name in names:
        for root in [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']:
            for o in root.children_recursive:
                o.hide_render = root.name != name
        mine = [o for o in bpy.data.objects[name].children_recursive if o.type == 'MESH']
        bpy.context.view_layer.update()
        corners = [o.matrix_world @ Vector(c) for o in mine for c in o.bound_box]
        low, high = Vector(map(min, zip(*corners))), Vector(map(max, zip(*corners)))
        mid, reach = (low + high) / 2, (high - low).length / 2
        a, b = math.radians(-26 if name in ('foldingmirror', 'gramophone') else 26), math.radians(26 if name in ('cardtable', 'teatrolley') else 13)
        away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        camera.location = mid + away * reach * 2.75
        camera.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
        lamps[0].location, lamps[1].location, lamps[2].location = mid + Vector((-1.1, -1.7, 1.3)), mid + Vector((1.5, -1.6, 0.4)), mid + Vector((1.2, 0.9, 1.3))
        shot = os.path.join(PICTURES, '_more_tile.png')
        scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(shot, check_existing=False)
        pixels = np.empty(size[0] * size[1] * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(shot)
        tiles.append(pixels.reshape(size[1], size[0], 4))
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.concatenate([np.concatenate(tiles[k:k + 4], axis=1) for k in range(0, len(tiles), 4)][::-1], axis=0)
    out = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = os.path.join(PICTURES, 'furniture-more.png'), 'PNG'
    out.save()
    for obj in (floor_, wall):
        bpy.data.objects.remove(obj)


# ---------------------------------------------------------------- build
start(53)
wood = material('wood', '#ffffff', 0.62)   # white: the whole colour lies in the corners, see wood_tools.py
darkwood = material('~darkwood', '#512f1f', 0.62)   # only while building: becomes `wood`
rawwood = material('~rawwood', '#a98459', 0.62)
gilded = material('~gilt', '#a98a4c', 0.62)
brass = material('brass', '#ffffff', 0.38, 0.75)
gloss = material('decor-crystal', '#ffffff', 0.10, 0.10)
TIMBER.update({'rawwood': 'raw', 'gilt': 'gilt', 'decor-crystal': 'old'})
one_mesh = finish_part


def finish_part(objs, *args, **kw):
    """All kinds of wood become one real material, so a piece costs at most three draws."""
    for obj in objs:
        name = obj.data.materials[0].name
        if name.startswith('~') or name == 'wood':
            if not obj.get('aged'):
                age(obj, kind_of(obj.data.materials[0]), obj.get('along', 2))
            obj.data.materials.clear()
            obj.data.materials.append(wood)
        elif name == 'decor-crystal' and not obj.get('aged'):
            dyed(obj, '#b9b7aa')
    return one_mesh(objs, *args, **kw)


PIECES = (rolldesk, hatstand, gramophone, curiocase, cardtable, turnedchair, foldingmirror, teatrolley)
words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for make in PIECES:
    make()
for o in bpy.data.objects:
    if 'hinge' in o:
        del o['hinge']
for mat in [m for m in bpy.data.materials if m.name.startswith('~')]:
    bpy.data.materials.remove(mat)
os.makedirs(os.path.dirname(GLB), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE',
                          export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False,
                          export_extras=False, export_cameras=False, export_lights=False)
pack(GLB)
for make in PIECES:
    name = make.__name__
    mine = [o for o in bpy.data.objects[name].children_recursive if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in mine for v in o.data.vertices]
    print('PIECE %-14s x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  tris %d  %s' % (name, min(p.x for p in pts), max(p.x for p in pts), min(p.z for p in pts), max(p.z for p in pts), min(-p.y for p in pts), max(-p.y for p in pts), sum(len(p.vertices) - 2 for o in mine for p in o.data.polygons), sorted({m.name for o in mine for m in o.data.materials})))
if 'quick' not in words:
    pictures([w for w in words if w in {m.__name__ for m in PIECES}] or [m.__name__ for m in PIECES])
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    for k, make in enumerate(PIECES):
        bpy.data.objects[make.__name__].location = ((k - 3.5) * 1.7, 0, 0)
    for o in bpy.data.objects:
        o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'furniture-more.blend'), compress=True)
