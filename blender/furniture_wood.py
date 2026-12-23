"""Hotel furniture in carved wood: wardrobe, dresser, door casing, door leaf, reception. Original designs.

    blender --background --factory-startup --python blender/furniture_wood.py

All helpers here take GAME axes (x right, y up, front +z) and turn them into Blender's (front -Y).
"""
import json
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from wood_tools import *

ROOT = os.path.normpath(os.path.join(HERE, '..'))
GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-wood.glb')
parts = []
TIMBER = {'wood': 'walnut', 'darkwood': 'walnut_dark'}   # which kind of wood a material stands for; a piece may change it


def kind_of(mat):
    return TIMBER.get(mat.name.lstrip('~'))


def B(p):
    return Vector((p[0], -p[2], p[1]))


def spin(p, turn):
    a = math.radians(turn)
    return (p[0] * math.cos(a) + p[2] * math.sin(a), p[1], -p[0] * math.sin(a) + p[2] * math.cos(a))


def keep(obj):
    parts.append(obj)
    return obj


def mesh(verts, faces, mat, at=(0, 0, 0), turn=0, angle=38):
    bm = bmesh.new()
    vs = [bm.verts.new(B([a + b for a, b in zip(spin(v, turn), at)])) for v in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    obj = add('part', bm, mat)
    return keep(sharpen(obj, angle) if angle else obj)


def block(mat, w, h, d, x, y, z, bevel=0.008, tilt=0):
    """A board. Bevelled boards are smooth with weighted normals (soft worn edges); bevel 0 is 12 triangles."""
    obj = box('part', mat, (w, d, h), B((x, y, z)), (0, tilt, 0), bevel=bevel, segments=1, smooth=True)
    if not bevel:
        sharpen(obj, 30)
    kind = kind_of(mat)
    if kind:
        tone, off = random.uniform(-0.25, 0.12), Vector((random.random() * 40, 0, 0))
        colour(obj, [grainy(kind, tone + 0.5 * noise.noise(v.co * 4 + off)) for v in obj.data.vertices])
    return keep(obj)


def turned(mat, profile, x, y, z, sides=10, rot=(0, 0, 0)):
    return keep(lathe('part', mat, profile, sides, B((x, y, z)), rot))


def rod(mat, points, radius, sides=6, closed=False):
    return keep(tube('part', mat, [B(p) for p in points], radius, sides, closed))


def outline(w, h, arch=0.0, n=8):
    """Counter-clockwise from the lower left; the top edge may rise in an arch."""
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2)]
    if not arch:
        return pts + [(w / 2, h / 2), (-w / 2, h / 2)]
    return pts + [(w / 2 * math.cos(math.pi * k / n), h / 2 - arch + arch * math.sin(math.pi * k / n) ** 0.8) for k in range(n + 1)]


def relief(mat, base, rings, x, y, z, turn=0, angle=30):
    """Nested copies of an outline: (inset, height) from the outside in. Mouldings, raised fields, plaques."""
    w, h = (max(p[i] for p in base) - min(p[i] for p in base) for i in (0, 1))
    n = len(base)
    verts = [(px * (1 - 2 * i / w), py * (1 - 2 * i / h), up) for i, up in rings for px, py in base]
    faces = [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k) for r in range(len(rings) - 1) for k in range(n)]
    faces.append([(len(rings) - 1) * n + k for k in range(n)])
    return mesh(verts, faces, mat, (x, y, z), turn, angle)


RAISED = [(0, 0), (0.0, 0.022), (0.014, 0.032), (0.03, 0.026), (0.042, 0.006), (0.055, 0.006), (0.10, 0.026)]
RIDGES = (-0.95, -0.45, 0.80, 0.05, -1.0, -1.0, 0.45)   # the tone of each step: dirt in the groove, a rubbed ridge


def grid(kind, across, along, height, upright=True, face=1, knot=None, wander=0.40, tone=0.0, top=None):
    """A flat field of growth rings: (points, colours, faces). `across`, `along` are the cuts. Each ring darkens slowly and
    then breaks off, so both sides of a line have their own colour; lines wander together round a knot."""
    n, m, seed = len(across) - 1, len(along) - 1, random.random() * 60
    points, colours, faces = [], [], []
    wide = (across[-1] - across[0]) / n
    ways = 1 if random.random() < 0.5 else -1
    for i in range(n):
        rise = ways if random.random() < 0.8 else -ways
        ends = [random.uniform(0.05, 0.50) * rise + random.uniform(-0.16, 0.10), -random.uniform(0.15, 0.62) * rise + random.uniform(-0.10, 0.10)]
        first = len(points)
        for j in range(m + 1):
            for q in (0, 1):
                a, t = across[i + q], ends[q] + tone
                far = along[j] if top is None else along[0] + (top[i + q] - along[0]) * j / m
                t += 0.50 * noise.noise(Vector((i * 3.3 + q * 0.9 + seed, far * 2.1, seed))) + 0.22 * noise.noise(Vector((a * 3, far * 3, seed)))
                shift = 0.0
                if 0 < i + q < n:
                    shift = wide * wander * 1.6 * noise.noise(Vector((a * 2.5, far * 1.4, seed)))
                    if knot:
                        near = math.exp(-((far - knot[1]) / (wide * 2.6)) ** 2 - ((a - knot[0]) / (wide * 1.8)) ** 2)
                        shift += math.copysign(wide * 0.42 * near, a - knot[0])
                        t -= 0.55 * near
                else:
                    t -= 0.30
                if j in (0, m) and top is None:
                    t -= 0.16
                points.append((a + shift, far, height) if upright else (far, a + shift, height))
                colours.append(grainy(kind, t))
        for j in range(m):
            q = [first + 2 * j, first + 2 * j + 1, first + 2 * j + 3, first + 2 * j + 2]
            faces.append(q if upright == (face > 0) else q[::-1])
    return points, colours, faces


def board(mat, w, h, d, x, y, z, grain='y', turn=0, strips=3, rows=4, bevel=0.006, edges='lrbt', both=False, knot=None, wander=0.40, tone=0.0, wear=1.0, tilt=0):
    """One plank with its grain, rubbed edges and darker ends. Its front looks along +z (before `turn`); only `edges` that can be seen are built."""
    kind, tone = kind_of(mat), tone + random.uniform(-0.30, 0.20)
    hw, hh, cut = w / 2, h / 2, {e: (bevel if e in edges else 0) for e in 'lrbt'}
    x0, x1, y0, y1 = -hw + cut['l'], hw - cut['r'], -hh + cut['b'], hh - cut['t']
    upright = grain == 'y'
    verts, tints, faces = [], [], []
    for face in ((1, -1) if both else (1,)):
        across = strips_of(strips if face > 0 else max(1, strips - 1), *((x0, x1) if upright else (y0, y1)))
        along = strips_of(rows, *((y0, y1) if upright else (x0, x1)), 0.35)
        p, c, f = grid(kind, across, along, face * d / 2, upright, face, knot, wander, tone)
        faces += [[k + len(verts) for k in q] for q in f]
        verts += p
        tints += c

        def quad(ring, shades, out):
            a, b, e = (Vector(ring[k]) for k in (0, 1, 2))
            if (b - a).cross(e - b).dot(Vector(out)) < 0:
                ring, shades = ring[::-1], shades[::-1]
            faces.append(list(range(len(verts), len(verts) + 4)))
            verts.extend(ring)
            tints.extend(shades)
        for e in edges:
            side = e in 'lr'
            run = along if side == upright else (across[0], across[-1])
            s = -1 if e in 'lb' else 1
            inner, outer = (x0 if s < 0 else x1, s * hw) if side else (y0 if s < 0 else y1, s * hh)
            lo, hi = (-hh, hh) if side else (-hw, hw)
            ends = ('b' in edges, 't' in edges) if side else ('l' in edges, 'r' in edges)
            put = (lambda q, r, zz: (r, q, zz)) if side else (lambda q, r, zz: (q, r, zz))
            zf, zb = face * d / 2, face * (d / 2 - bevel)
            far = [lo if k == 0 and ends[0] else hi if k == len(run) - 1 and ends[1] else q for k, q in enumerate(run)]
            rub = [grainy(kind, tone + wear * max(0.05, 0.50 + 0.85 * noise.noise(Vector((q * 3.1 + x * 7, inner * 9 + y * 5, z * 3 + face))))) for q in run]
            if bevel:
                for k in range(len(run) - 1):
                    quad([put(run[k], inner, zf), put(run[k + 1], inner, zf), put(far[k + 1], outer, zb), put(far[k], outer, zb)], [rub[k], rub[k + 1], rub[k + 1], rub[k]], (s * side, s * (not side), face))
            if face > 0:   # the thickness, once; sawn ends are dark
                low = -(d / 2 - (bevel if both else 0))
                sawn = grainy(kind, tone + (-0.30 if side == upright else -0.75))
                quad([put(far[0], outer, zb), put(far[-1], outer, zb), put(far[-1], outer, low), put(far[0], outer, low)], [sawn] * 4, (s * side, s * (not side), 0))
    if tilt:
        a = math.radians(tilt)
        verts = [(p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a), p[2]) for p in verts]
    return colour(mesh(verts, faces, mat, (x, y, z), turn, None), tints)


def panel(mat, w, h, x, y, z, turn=0, arch=0.0, deep=1.0, grain='y', strips=5, rows=3, knot=None, tone=0.0):
    """A raised field in its frame. The field itself carries the grain."""
    fit = min(1, min(w, h) / 0.30)
    rings = [(i * fit, u * deep) for i, u in RAISED]
    base, kind, tone = outline(w, h, arch), kind_of(mat), tone + random.uniform(-0.16, 0.12)
    n, verts, tints = len(base), [], []
    for (i, up), t in zip(rings, RIDGES):
        for px, py in base:
            verts.append((px * (1 - 2 * i / w), py * (1 - 2 * i / h), up))
            tints.append(grainy(kind, t + tone * 0.5 + 0.45 * noise.noise(Vector((px * 7 + x, py * 7 + y, i * 20 + z)))))
    faces = [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k) for r in range(len(rings) - 1) for k in range(n)]
    frame = sharpen(colour(mesh(verts, faces, mat, (x, y, z), turn, None), tints), 30)
    inner = verts[-n:]
    if arch:
        crest = sorted(inner[2:], key=lambda p: p[0])
        p, c, f = grid(kind, [q[0] for q in crest], [inner[0][1] + (inner[2][1] - inner[0][1]) * j / rows for j in range(rows + 1)], rings[-1][1], True, 1, knot, 0.40, tone, [q[1] for q in crest])
    else:
        (x0, y0), (x1, y1) = inner[0][:2], inner[2][:2]
        upright = grain == 'y'
        p, c, f = grid(kind, strips_of(strips, *((x0, x1) if upright else (y0, y1))), strips_of(rows, *((y0, y1) if upright else (x0, x1)), 0.35), rings[-1][1], upright, 1, knot, 0.40, tone)
    colour(mesh(p, f, mat, (x, y, z), turn, None), c)
    return frame


def oval(w, h, n=20):
    return [(w / 2 * math.cos(math.tau * k / n), h / 2 * math.sin(math.tau * k / n)) for k in range(n)]


def flower(mat, r, x, y, z, turn=0, petals=6, deep=0.035, fine=3):
    """A carved rosette: scalloped rings around a button."""
    n = petals * fine
    ring = lambda size, up, wave: [(size * (1 + wave * math.cos(petals * a)) * math.cos(a), size * (1 + wave * math.cos(petals * a)) * math.sin(a), up * (1 + 0.5 * wave * math.cos(petals * a))) for a in (math.tau * k / n for k in range(n))]
    rows = [ring(r, 0, 0.12), ring(r * 0.92, deep * 0.7, 0.16), ring(r * 0.42, deep * 0.35, 0.05), ring(r * 0.30, deep * 1.1, 0)]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(3) for k in range(n)] + [[3 * n + k for k in range(n)]]
    return mesh(sum(rows, []), faces, mat, (x, y, z), turn, 50)


def scroll(mat, x, y, z, r, thick, way=1, tail=(0.3, 0.0), turns=1.35, steps=15, flip=1):
    """A C-scroll: an eye winding out to a leaf-like tail. `way` mirrors left and right, `flip` up and down."""
    pts = []
    for k in range(steps):
        t = k / (steps - 1)
        a = -math.pi / 2 - (1 - t) * turns * math.tau
        rr = r * (0.22 + 0.78 * t)
        pts.append((x + way * -math.cos(a) * rr, y + flip * math.sin(a) * rr, z + 0.012 * (1 - t)))
    end = pts[-1]
    for k in range(1, 5):
        t = k / 4
        pts.append((end[0] + way * tail[0] * t, end[1] + flip * (tail[1] * t + 0.18 * r * math.sin(t * math.pi)), z))
    return rod(mat, pts, lambda t: thick * (0.75 + 0.55 * math.sin(math.pi * min(1, t * 1.15)) ** 2) * (1 if t < 0.8 else max(0.12, (1 - t) / 0.2)), 4)


def shell(mat, x, y, z, r, ribs=7, thick=0.028, spread=78):
    """A scallop: fat ribs fanning up from a knot."""
    for k in range(ribs):
        a = math.radians(spread * (2 * k / (ribs - 1) - 1))
        reach = r * (1 - 0.22 * abs(2 * k / (ribs - 1) - 1))
        rod(mat, [(x + math.sin(a) * reach * t, y + math.cos(a) * reach * t, z + 0.045 * math.sin(math.pi * t) ** 0.7) for t in (0.05, 0.5, 0.85, 1.0)], lambda t, q=thick: q * (0.45 + 0.8 * t if t < 0.8 else 0.55), 4)
    keep(ball('part', mat, B((x, y, z + 0.02)), (thick * 1.7, thick * 1.5, thick * 1.5), 1))


def mould(mat, profile, w, front, back, closed=False, step=0.42):
    """A moulding [(outward, y), ...] running round the front and sides (and back) with mitred corners. Ridges are rubbed, hollows are dirty."""
    def corner(sx, sz, o):
        zz = front + o if sz > 0 else (back - o if closed else back)
        return (sx * (w / 2 + o), zz)
    order = [(-1, -1), (-1, 1), (1, 1), (1, -1)] + ([(-1, -1)] if closed else [])
    kind, verts, faces, tints, bends = kind_of(mat), [], [], [], []
    for i in range(len(profile)):   # how much each line of the profile stands out
        if 0 < i < len(profile) - 1:
            a, b = Vector(profile[i]) - Vector(profile[i - 1]), Vector(profile[i + 1]) - Vector(profile[i])
            bends.append(math.atan2(a.x * b.y - a.y * b.x, a.dot(b)))
        else:
            bends.append(-0.5)
    drift = [random.uniform(-0.28, 0.22) for _ in profile]
    for a, b in zip(order, order[1:]):
        length = (Vector(corner(*b, 0)) - Vector(corner(*a, 0))).length
        cuts = max(1, round(length / (step if a[1] > 0 and b[1] > 0 else step * 2.2)))
        at = [k / cuts + (random.uniform(-0.25, 0.25) / cuts if 0 < k < cuts else 0) for k in range(cuts + 1)]
        first, wide = len(verts), cuts + 1
        for i, (o, y) in enumerate(profile):
            (ax, az), (bx, bz) = corner(*a, o), corner(*b, o)
            for t in at:
                px, pz = ax + (bx - ax) * t, az + (bz - az) * t
                rub = 0.5 + 0.9 * noise.noise(Vector((px * 2.3, i * 1.7, pz * 2.3 + y)))
                bend = bends[i]
                tone = drift[i] + (min(1, bend / 0.8) * 0.75 * max(0.1, rub) if bend > 0 else max(-1, bend / 0.8) * 0.75) + 0.3 * noise.noise(Vector((px * 5, i * 9.1, pz * 5)))
                verts.append((px, y, pz))
                c = grainy(kind, tone)
                flat_top = i and profile[i][1] - profile[i - 1][1] < 0.25 * abs(profile[i][0] - profile[i - 1][0]) and profile[i][0] < profile[i - 1][0]
                tints.append(mix(c, DUST, 0.45) if flat_top else c)
        faces += [(first + i * wide + k, first + i * wide + k + 1, first + (i + 1) * wide + k + 1, first + (i + 1) * wide + k) for i in range(len(profile) - 1) for k in range(cuts)]
    return sharpen(colour(mesh(verts, faces, mat, angle=None), tints), 38)


def pull(x, y, z, r=0.055, broken=False):
    """Brass drop handle: stamped oval plate, two studs, a swinging bail. A broken one hangs from its left stud."""
    relief(brass, oval(r * 3.4, r * 1.7, 12), [(0, 0), (0.004, 0.008), (0.014, 0.010), (0.02, 0.006)], x, y, z)
    bail = [(r * 1.15 * math.cos(a), r * 1.1 * math.sin(a), 0.022 + 0.016 * -math.sin(a)) for a in (math.pi + math.pi * k / 7 for k in range(8))]
    if broken:
        a = math.radians(-66)
        bail = [((p + r * 1.15) * math.cos(a) - q * math.sin(a) - r * 1.15, (p + r * 1.15) * math.sin(a) + q * math.cos(a), u) for p, q, u in bail]
    rod(brass, [(x + p, y + q, z + u) for p, q, u in bail], 0.009, 5)
    for s in (-1, 1):
        keep(ball('part', brass if s < 0 or not broken else darkwood, B((x + s * r * 1.15, y, z + (0.018 if s < 0 or not broken else 0.002))), 0.017 if s < 0 or not broken else 0.010, 1))


def table_top(mat, w, y, z0, z1, planks=3, strips=2, rows=6, grain_x=True):
    """A level top glued up from planks (front edge z0, back edge z1), a little dusty."""
    kind = kind_of(mat)
    cuts = strips_of(planks, -z0, -z1, 0.25)
    for a, b in zip(cuts, cuts[1:]):
        p, c, f = grid(kind, strips_of(strips, a, b), strips_of(rows, -w / 2, w / 2, 0.35), 0.0, False, 1, None, 0.35, random.uniform(-0.22, 0.20))
        colour(mesh([(u, y + up, -v) for u, v, up in p], f, mat, angle=None), [mix(q, DUST, 0.16) for q in c])


def stain(mat, x, y, z, r, tone=-0.8, n=16, wide=0.007):
    """The ring a wet glass left on a table top."""
    turn = random.random() * 6
    pts = [((r + e) * math.cos(math.tau * k / n), (r + e) * math.sin(math.tau * k / n)) for k in range(n) for e in (-wide / 2, wide / 2)]
    tints = [grainy(kind_of(mat), tone * (0.35 + 0.65 * abs(math.sin(math.pi * (k // 2) / n + turn)))) for k in range(2 * n)]
    return colour(mesh([(x + p, y, z + q) for p, q in pts], [(2 * k, 2 * ((k + 1) % n), 2 * ((k + 1) % n) + 1, 2 * k + 1) for k in range(n)], mat, angle=None), tints)


def sliver(mat, x, y, z, length, lean, wide=0.004, turn=0, tone=0.6, kind=None):
    """A scratch: a long thin cut that shows the bare wood."""
    a = math.radians(lean)
    d, s = (math.sin(a), math.cos(a)), (math.cos(a) * wide / 2, -math.sin(a) * wide / 2)
    pts = [(-d[0] * length * 0.5, -d[1] * length * 0.5, 0), (-d[0] * length * 0.1 + s[0], -d[1] * length * 0.1 + s[1], 0), (d[0] * length * 0.5, d[1] * length * 0.5, 0), (-d[0] * length * 0.2 - s[0], -d[1] * length * 0.2 - s[1], 0)]
    return colour(mesh(pts, [(0, 1, 2, 3)], mat, (x, y, z), turn, None), [grainy(kind or kind_of(mat), tone * k) for k in (0.3, 1.0, 0.5, 0.9)])


def finish_part(objs, limits=None, crooked=0.004, floor=0.34, reach=0.35, seed=0):
    """Wood tones, dirt, occlusion, a little warping with age, exact outer sizes; joins into one mesh."""
    global parts
    for obj in objs:
        metal = obj.data.materials[0].name == 'brass'
        if obj.data.materials[0].name == '~gilt':   # gilded carving is wood with another colour
            age(obj, 'gilt')
            obj.data.materials.clear()
            obj.data.materials.append(wood)
        if not obj.get('aged'):
            brassy(obj) if metal else age(obj, kind_of(obj.data.materials[0]), obj.get('along', 2), front=obj.get('front'))
        tone, warm, off = random.uniform(0.88, 1.10), random.uniform(0.95, 1.04), Vector((random.random() * 9, random.random() * 9, 0))

        def shade(p, n):
            grain = 1 + 0.10 * noise.noise(Vector((p.x * 5, p.y * 5, p.z * 1.6)) + off)
            dirt = 0.62 + 0.38 * min(1, max(0, p.z / 0.45))
            v = (0.9 * grain if metal else tone * grain) * dirt
            return (v, v * (1.0 if metal else warm), v * (0.95 if metal else 2 - warm - 0.05))
        paint(obj, shade)
    bake_ao(objs, 18, reach, floor, 1.1)
    obj = join(objs, 'part')
    me = obj.data
    for v in me.vertices:
        s = Vector((seed * 7.3, 0, 0))
        v.co += Vector((noise.noise(v.co * 0.9 + s), noise.noise(v.co * 0.9 + s + Vector((5, 5, 5))), 0)) * crooked
    if limits:
        for axis, (lo, hi) in limits.items():
            now = [v.co[axis] for v in me.vertices]
            a, b = min(now), max(now)
            for v in me.vertices:
                v.co[axis] = lo + (v.co[axis] - a) * (hi - lo) / (b - a)
    me.update()
    wn = obj.modifiers.new('normals', 'WEIGHTED_NORMAL')
    wn.weight, wn.keep_sharp = 60, True
    apply_modifiers(obj)
    parts = []
    return obj


def take():
    global parts
    got, parts = parts, []
    return got


# ---------------------------------------------------------------- pieces
def wardrobe():
    for sx in (-1, 1):
        for sz in (-1, 1):
            turned(darkwood, [(0.0, 0), (0.055, 0.0), (0.095, 0.05), (0.085, 0.10), (0.05, 0.13), (0.075, 0.16), (0.075, 0.19)], sx * 0.84, 0, sz * 0.48, 8)
        block(wood, 0.06, 2.62, 1.06, sx * 0.87, 1.63, -0.03)
        for y, h in ((0.98, 1.05), (2.28, 1.15)):
            panel(darkwood, 0.82, h, sx * 0.90, y, -0.03, 90 * sx)
        # Fluted corner posts with a carved cap and foot.
        block(wood, 0.13, 2.62, 0.10, sx * 0.845, 1.63, 0.49, 0.012)
        for k in (-1, 0, 1):
            rod(darkwood, [(sx * 0.845 + k * 0.033, y, 0.541) for y in (0.62, 2.62)], 0.012, 5)
        block(darkwood, 0.15, 0.20, 0.05, sx * 0.845, 0.44, 0.53, 0.012)
        block(darkwood, 0.15, 0.17, 0.05, sx * 0.845, 2.80, 0.53, 0.012)
        flower(wood, 0.055, sx * 0.845, 2.80, 0.553, 0, 6, 0.028)
        # Door: stiles, rails, arched lower panel, louvres at eye height, carved head panel.
        first = len(parts)
        cx, z = sx * 0.392, 0.49
        for ex in (-1, 1):
            block(wood, 0.095, 2.58, 0.065, cx + ex * 0.340, 1.63, z)
        for y, h in ((0.41, 0.14), (1.50, 0.11), (2.32, 0.10), (2.87, 0.10)):
            block(wood, 0.59, h, 0.06, cx, y, z - 0.002, 0)
        block(darkwood, 0.60, 1.0, 0.02, cx, 0.96, z - 0.02, 0)
        block(darkwood, 0.60, 0.48, 0.02, cx, 2.60, z - 0.02, 0)
        panel(wood, 0.55, 0.93, cx, 0.962, z - 0.01, 0, 0.13, 1.25)
        flower(wood, 0.085, cx, 0.98, z + 0.022, 0, 8, 0.03)
        relief(darkwood, oval(0.29, 0.46, 16), [(0, 0), (0.0, 0.012), (0.014, 0.022), (0.03, 0.008)], cx, 0.98, z + 0.016)
        for k in range(9):
            board = block(wood if k % 3 else darkwood, 0.585, 0.082, 0.014, cx, 1.60 + k * 0.083, z, 0)
            pitch = Matrix.Translation(B((cx, 1.60 + k * 0.083, z))) @ Matrix.Rotation(math.radians(-38 + random.uniform(-4, 4)), 4, 'X') @ Matrix.Translation(-B((cx, 1.60 + k * 0.083, z)))
            board.data.transform(pitch)
        shell(wood, cx, 2.47, z + 0.0, 0.24, 7, 0.024)
        for f in (-1, 1):
            scroll(wood, cx + f * 0.20, 2.45, z + 0.0, 0.055, 0.016, -f, (0.13, 0.02), 1.2, 8)
        # Brass: long plate, knob and drop ring, hinges.
        hx = sx * 0.095
        relief(brass, oval(0.075, 0.26, 12), [(0, 0), (0.006, 0.010), (0.016, 0.013)], hx, 1.36, z + 0.033)
        turned(brass, [(0.012, 0), (0.012, 0.03), (0.026, 0.042), (0.024, 0.06), (0.0, 0.068)], hx, 1.41, z + 0.04, 8, (90, 0, 0))
        keep(torus('part', brass, 0.036, 0.007, B((hx, 1.355, z + 0.068)), (84, 0, 0), 10, 4))
        for y in (0.6, 1.5, 2.65):
            rod(brass, [(sx * 0.783, y + d, z + 0.036) for d in (-0.06, 0.06)], 0.013, 6)
        if sx > 0:  # this door has dropped on its hinges and no longer shuts flush
            hinge = B((0.783, 0.4, 0.46))
            drop = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(0.45), 4, 'Y') @ Matrix.Rotation(math.radians(1.6), 4, 'Z') @ Matrix.Translation(-hinge)
            for p in parts[first:]:
                p.data.transform(drop)
    block(darkwood, 0.03, 2.55, 0.03, -0.012, 1.63, 0.533, 0.008)
    block(darkwood, 1.74, 2.62, 0.03, 0, 1.63, -0.545, 0)
    block(darkwood, 1.74, 0.05, 1.04, 0, 0.345, -0.03, 0)
    block(wood, 1.82, 0.05, 1.10, 0, 2.95, -0.01, 0)
    mould(wood, [(0.0, 0.17), (0.06, 0.17), (0.07, 0.19), (0.07, 0.27), (0.05, 0.30), (0.02, 0.32), (0.0, 0.345), (-0.06, 0.345)], 1.80, 0.545, -0.56)
    block(wood, 1.80, 0.17, 1.10, 0, 3.03, -0.01)
    for sx in (-1, 1):
        scroll(darkwood, sx * 0.20, 3.035, 0.545, 0.058, 0.018, sx, (0.42, 0.03), 1.3, 10)
        scroll(darkwood, sx * 0.74, 3.035, 0.545, 0.050, 0.016, -sx, (0.24, 0.03), 1.3, 10, -1)
    flower(darkwood, 0.075, 0, 3.035, 0.541, 0, 8)
    for k in range(17):
        block(darkwood, 0.05, 0.045, 0.03, -0.84 + k * 0.105, 3.135, 0.56, 0)
    mould(wood, [(0.0, 3.11), (0.015, 3.155), (0.05, 3.165), (0.055, 3.185), (0.07, 3.215), (0.105, 3.235), (0.11, 3.27), (0.09, 3.285), (-0.5, 3.29)], 1.78, 0.54, -0.60)
    # Crest: scallop between two swan necks.
    shell(wood, 0, 3.275, 0.50, 0.155, 7, 0.021)
    for sx in (-1, 1):
        rod(wood, [(sx * (0.86 - 0.70 * t), 3.295 + 0.10 * t * t * (3 - 2 * t), 0.50) for t in (k / 6 for k in range(7))], lambda t: 0.018 + 0.016 * t, 5)
        scroll(wood, sx * 0.20, 3.37, 0.505, 0.05, 0.016, sx, (0.02, 0.0), 1.2, 10, -1)
        turned(darkwood, [(0.035, 0), (0.035, 0.02), (0.015, 0.035), (0.035, 0.07), (0.022, 0.105), (0.0, 0.135)], sx * 0.88, 3.28, 0.50, 8)
    node = finish_part(take(), {0: (-1, 1), 1: (-0.65, 0.65), 2: (0, 3.45)}, 0.008, seed=1)
    pivot('wardrobe', (0, 0, 0), [node])


def drawer_front(w, h, x, y, z, pulls, lock=True, broken=None):
    board(wood, w, h, 0.045, x, y, z, 'x', 0, 2, 4, 0.010, both=True)
    panel(darkwood, w - 0.07, h - 0.06, x, y, z + 0.020, 0, 0, 0.8, 'x', 4, 5 if w > 1.2 else 3)
    for px in pulls:
        pull(x + px, y + 0.005, z + 0.042, broken=px == broken)
    if lock:
        relief(brass, oval(0.035, 0.06, 8), [(0, 0), (0.004, 0.008), (0.009, 0.009)], x, y + 0.02, z + 0.038)


def dresser():
    for sx in (-1, 1):
        block(wood, 0.05, 0.98, 0.90, sx * 0.985, 0.68, -0.03)
        panel(darkwood, 0.72, 0.80, sx * 1.01, 0.68, -0.04, 90 * sx, 0, 0.7)
        # Turned corner columns running down into paw feet.
        turned(wood, [(0.050, 0.20), (0.062, 0.23), (0.062, 0.28), (0.038, 0.31), (0.052, 0.36), (0.046, 0.52), (0.058, 0.62), (0.036, 0.66), (0.060, 0.70), (0.036, 0.74), (0.050, 0.82), (0.042, 1.00), (0.034, 1.08), (0.060, 1.11), (0.060, 1.16)], sx * 0.985, 0, 0.425, 10)
        for sz in (-1, 1):
            zf = 0.42 * sz
            rod(darkwood, [(sx * 0.95, 0.24, zf - 0.02 * sz), (sx * 1.0, 0.17, zf + 0.02 * sz), (sx * 0.985, 0.09, zf + 0.01 * sz), (sx * 1.0, 0.035, zf + 0.03 * sz)], lambda t: 0.075 - 0.05 * math.sin(math.pi * min(1, t * 1.15) * 0.62) + 0.022 * t, 8)
            for k in (-1, 0, 1):
                keep(ball('part', darkwood, B((sx * 1.0 + k * 0.03, 0.026, zf + (0.062 - 0.012 * abs(k)) * sz)), (0.021, 0.034, 0.028), 1))
    block(darkwood, 1.94, 0.98, 0.03, 0, 0.68, -0.465, 0)
    block(darkwood, 1.94, 0.03, 0.88, 0, 0.21, -0.03, 0)
    for y in (0.515, 0.845):
        block(wood, 1.94, 0.035, 0.89, 0, y, -0.02, 0.006)
    block(wood, 1.94, 0.03, 0.89, 0, 1.165, -0.02, 0.006)
    block(wood, 1.94, 0.045, 0.06, 0, 0.215, 0.40)
    block(wood, 0.05, 0.31, 0.06, 0, 0.68, 0.40, 0.006)
    # Middle row: two drawers; bottom row: one, which has slipped a finger's width open.
    for sx in (-1, 1):
        drawer_front(0.90, 0.285, sx * 0.48, 0.68, 0.415, (-0.0,), False)
    drawer_front(1.87, 0.25, 0, 0.372, 0.440, (-0.52, 0.52))
    # Carved apron.
    shell(darkwood, 0, 0.115, 0.42, 0.115, 7, 0.018)
    for sx in (-1, 1):
        scroll(darkwood, sx * 0.17, 0.165, 0.425, 0.045, 0.015, sx, (0.55, 0.035), 1.3, 12, -1)
        scroll(darkwood, sx * 0.83, 0.17, 0.425, 0.035, 0.012, -sx, (0.20, 0.02), 1.2, 10, -1)
    mould(wood, [(-0.06, 1.155), (0.02, 1.16), (0.03, 1.178), (0.055, 1.185), (0.075, 1.20), (0.075, 1.222), (0.062, 1.235)], 2.05, 0.45, -0.525)
    me = [(-1.087, 1.235, 0.512), (1.087, 1.235, 0.512), (1.087, 1.235, -0.525), (-1.087, 1.235, -0.525)]
    mesh(me, [(0, 1, 2, 3)], wood)
    body = take()
    # Top drawer: a real box behind the front.
    drawer_front(1.87, 0.275, 0, 1.005, 0.415, (-0.52, 0.52))
    for sx in (-1, 1):
        block(wood, 0.022, 0.19, 0.74, sx * 0.90, 0.985, 0.025, 0)
    block(wood, 1.80, 0.19, 0.022, 0, 0.985, -0.345, 0)
    block(wood, 1.80, 0.018, 0.74, 0, 0.90, 0.025, 0)
    drawer = take()
    top = finish_part(drawer, None, 0.0, seed=2)
    node = finish_part(body, {0: (-1.1, 1.1), 1: (-0.525, 0.525), 2: (0, 1.235)}, 0.003, seed=2)
    root = pivot('dresser', (0, 0, 0), [node])
    pivot('topDrawer', (0, 0, 0), [top], root)


def doorframe():
    TIMBER.update(wood='oak', darkwood='oak_dark')
    for sx in (-1, 1):
        block(darkwood, 0.34, 3.42, 0.34, sx * 1.240, 1.71, 0, 0)
        for turn in (90, -90):   # the reveal, seen in passing, and the outer edge
            side = sx * (-1 if turn == 90 else 1)
            board(wood, 0.352, 3.42, 0.02, 1.240 * sx + math.copysign(0.171, turn), 1.71, 0, 'y', turn, 2 if side < 0 else 1, 4, 0, '')
        for face, turn in ((1, 0), (-1, 180)):
            z = 0.18 * face
            board(darkwood, 0.385, 0.42, 0.045, sx * 1.250, 0.21, z + 0.012 * face, 'y', turn, 2, 2, 0.012, 'lrt', tone=-0.1)
            panel(wood, 0.27, 0.28, sx * 1.250, 0.22, z + 0.032 * face, turn, 0, 0.6, strips=3, rows=2)
            for e in (-1, 1):   # the edges of the casing beside the fluting
                board(wood, 0.052, 2.52, 0.03, sx * 1.240 + e * 0.156, 1.72, z + 0.008 * face, 'y', turn, 1, 4, 0.008, 'lr')
            board(darkwood, 0.27, 2.52, 0.016, sx * 1.240, 1.72, z + 0.008 * face, 'y', turn, 1, 3, 0, '', tone=-0.3)
            for k in (-1.5, -0.5, 0.5, 1.5):
                rod(wood, [(sx * 1.240 + k * 0.056, y, z + 0.024 * face) for y in (0.50, 1.3, 2.1, 2.94)], 0.015, 5)
            board(darkwood, 0.375, 0.05, 0.05, sx * 1.250, 0.455, z + 0.014 * face, 'x', turn, 1, 2, 0.012, 'lrbt')
            board(darkwood, 0.375, 0.05, 0.05, sx * 1.250, 2.98, z + 0.014 * face, 'x', turn, 1, 2, 0.012, 'lrbt')
            board(wood, 0.36, 0.36, 0.03, sx * 1.250, 3.20, z + 0.010 * face, 'y', turn, 4, 2, 0.010, 'lrbt')
            flower(gilded, 0.125, sx * 1.250, 3.20, z + 0.024 * face, turn, 8, 0.024)
    block(darkwood, 2.86, 0.44, 0.35, 0, 3.625, 0, 0)
    for face, turn in ((1, 0), (-1, 180)):
        z = 0.18 * face
        board(wood, 2.86, 0.44, 0.02, 0, 3.625, z - 0.010 * face, 'x', turn, 4, 7, 0, 'b', knot=(0.02, 0.9), tone=-0.05)
        rod(darkwood, [(x, 3.432, z + 0.004 * face) for x in (-1.40, -0.5, 0.5, 1.40)], 0.020, 6)
        relief(darkwood, oval(0.80, 0.40, 24), [(0, -0.01), (0.0, 0.018), (0.012, 0.034), (0.034, 0.038), (0.050, 0.022), (0.056, 0.008)], 0, 3.64, z, turn)
    for sx in (-1, 1):
        scroll(gilded, sx * 0.53, 3.62, 0.190, 0.100, 0.032, sx, (0.34, 0.06), 1.35, 16)
        scroll(gilded, sx * 1.22, 3.63, 0.190, 0.090, 0.028, -sx, (0.32, 0.06), 1.35, 16, -1)
        scroll(darkwood, sx * 0.53, 3.62, -0.190, 0.085, 0.020, sx, (0.70, 0.05), 1.2, 12)
    mould(wood, [(-0.02, 3.79), (0.0, 3.80), (0.012, 3.825), (0.030, 3.835), (0.035, 3.855), (0.065, 3.875), (0.067, 3.905), (0.05, 3.915), (-0.17, 3.925)], 2.866, 0.158, -0.158, True)
    # Crown: swan necks curling in to a scallop.
    shell(gilded, 0, 3.80, 0.150, 0.20, 9, 0.022, 84)
    for sx in (-1, 1):
        rod(wood, [(sx * (1.36 - 1.02 * t), 3.918 + 0.055 * t * t * (3 - 2 * t), 0.130) for t in (k / 8 for k in range(9))], lambda t: 0.015 + 0.014 * t, 6)
        scroll(wood, sx * 0.32, 3.945, 0.150, 0.048, 0.015, sx, (0.02, 0), 1.2, 12, -1)
    # Where a wedge once held the door: a bruise in the edge, and a mend at the height of the lock.
    board(darkwood, 0.045, 0.30, 0.012, 1.115, 1.62, 0.196, 'y', 0, 1, 2, 0.003, 'lrbt', tone=0.9)
    for y in (1.52, 1.72):
        relief(gilded, oval(0.016, 0.016, 7), [(0, 0), (0.003, 0.004)], 1.115, y, 0.202)
    obj = finish_part(take(), {1: (-0.225, 0.225), 2: (0, 4.0)}, 0.0, seed=3)
    pivot('doorframe', (0, 0, 0), [obj])


def doorleaf():
    TIMBER.update(wood='oak', darkwood='oak_dark')
    block(darkwood, 2.08, 3.38, 0.05, 0, 1.70, -0.005, 0)
    for face, turn in ((1, 0), (-1, 180)):
        z = 0.052 * face
        for x, w, e in ((-0.94, 0.22, 'lr'), (0.94, 0.22, 'lr'), (0, 0.17, 'lr')):
            board(wood, w, 3.40, 0.055, x, 1.70, z, 'y', turn, 3 if x else 2, 5, 0.008, e, tone=0.08)
        for y, h, e in ((0.15, 0.30, 't'), (1.45, 0.26, 'bt'), (3.29, 0.22, 'b')):
            for sx in (-1, 1):
                board(wood, 0.76, h, 0.050, sx * 0.457, y, z, 'x', turn, 2, 2, 0.007, e, tone=-0.12)
    for sx in (-1, 1):
        for face, turn, deep in ((0.020, 0, 1.4), (-0.030, 180, 1.2)):
            panel(wood, 0.735, 1.01, sx * 0.457, 0.81, face, turn, 0, deep, strips=5, rows=3, knot=(0.05 * sx, -0.10), tone=0.10)
            panel(wood, 0.735, 1.59, sx * 0.457, 2.38, face, turn, 0.20 if turn == 0 else 0, deep, strips=5, rows=3, knot=(-0.08, 0.1) if turn else None, tone=0.10)
    for sx in (-1, 1):
        relief(darkwood, oval(0.30, 0.44, 14), [(0, 0), (0.004, 0.018), (0.022, 0.021), (0.040, 0.006)], sx * 0.457, 0.81, 0.055)
    # Years of keys that missed, and of trolleys that did not stop.
    for x, y, long, lean in ((0.80, 1.44, 0.085, 52), (0.83, 1.40, 0.060, 70), (0.905, 1.42, 0.055, -40), (0.925, 1.47, 0.045, -65)):
        sliver(wood, x, y, 0.0805, long, lean, 0.004, 0, 0.9, 'raw')
    for x, y, long, lean in ((-0.62, 0.21, 0.34, 84), (0.20, 0.235, 0.46, 93), (0.55, 0.19, 0.22, 80), (-0.18, 0.12, 0.30, 88)):
        sliver(wood, x, y, 0.0778, long, lean, 0.007, 0, -0.9)
    leaf = take()
    for face in (1, -1):
        relief(brass, oval(0.11, 0.36, 12), [(0, 0), (0.006, 0.010), (0.02, 0.013)], 0.86, 1.56, 0.078 * face, 0 if face > 0 else 180)
        turned(brass, [(0.034, 0), (0.018, 0.012), (0.016, 0.035), (0.040, 0.050), (0.048, 0.068), (0.036, 0.086), (0.0, 0.092)], 0.86, 1.62, 0.085 * face, 12, (90 * face, 0, 0))
    block(darkwood, 0.012, 0.045, 0.006, 0.86, 1.475, 0.090, 0)
    hardware = take()
    for obj in leaf:  # exact 2.1 x 3.4 x 0.16 for the leaf itself; the knobs stand proud of it
        for v in obj.data.vertices:
            v.co.x = max(-1.05, min(1.05, v.co.x))
            v.co.z = max(0.0, min(3.4, v.co.z))
            v.co.y = max(-0.0806, min(0.08, v.co.y))
    for obj in leaf:   # rubbed pale beside the knob, grey along the bottom
        for v, c in zip(obj.data.vertices, obj.data.color_attributes['Col'].data if 'Col' in obj.data.color_attributes else []):
            hand = math.exp(-((v.co.x - 0.90) / 0.15) ** 2 - ((v.co.z - 1.55) / 0.34) ** 2)
            c.color = (*(q * (1 + 0.55 * hand) for q in c.color[:3]), 1)
    pivot('doorleaf', (0, 0, 0), [finish_part(leaf + hardware, None, 0.0, seed=4)])


def reception():
    TIMBER.update(wood='mahogany', darkwood='mahogany_dark')
    block(darkwood, 4.30, 0.98, 1.12, 0, 0.62, -0.04, 0)
    mould(wood, [(0.0, 0.0), (0.05, 0.0), (0.055, 0.02), (0.055, 0.13), (0.035, 0.155), (0.015, 0.17), (0.0, 0.19)], 4.34, 0.54, -0.60, True)
    mould(wood, [(-0.02, 1.04), (0.02, 1.05), (0.03, 1.08), (0.075, 1.11), (0.08, 1.13), (0.0, 1.135)], 4.32, 0.53, -0.60, True)
    mould(wood, [(-0.2, 1.165), (0.03, 1.165), (0.045, 1.18), (0.05, 1.205), (0.04, 1.228), (0.025, 1.24), (0.0, 1.24)], 4.50, 0.70, -0.70, True)
    table_top(wood, 4.50, 1.24, 0.70, -0.70, 4, 3, 10)
    for x, zz, r, t in ((1.32, 0.22, 0.045, -0.8), (1.40, 0.28, 0.045, -0.5), (-1.45, 0.36, 0.038, 0.8)):
        stain(wood, x, 1.2412, zz, r, t)
    block(darkwood, 4.36, 0.05, 1.20, 0, 1.15, -0.02, 0)
    for k in range(5):
        x = -1.70 + 0.85 * k
        panel(wood, 0.66, 0.80, x, 0.615, 0.520, 0, 0.12, 1.5, rows=3, tone=(0.1, -0.1, 0.15, 0.0, -0.15)[k])
        relief(darkwood, oval(0.24, 0.32, 14), [(0, 0.0), (0.0, 0.012), (0.014, 0.022), (0.03, 0.008)], x, 0.60, 0.555)
        flower(gilded, 0.062, x, 0.60, 0.560, 0, 6, 0.026)
    for k in range(6):
        x = -2.125 + 0.85 * k
        board(wood, 0.13, 0.86, 0.06, x, 0.61, 0.535, 'y', 0, 2, 3, 0.010, 'lr')
        board(darkwood, 0.075, 0.50, 0.02, x, 0.50, 0.568, 'y', 0, 1, 2, 0.005, 'lrbt')
        # Bracket under the counter: an S-scroll seen from the side.
        rod(darkwood, [(x, 0.80, 0.575), (x, 0.88, 0.60), (x, 0.96, 0.595), (x, 1.03, 0.63), (x, 1.10, 0.68), (x, 1.15, 0.675)], lambda t: 0.024 + 0.026 * t, 6)
        keep(ball('part', wood, B((x, 0.79, 0.59)), (0.045, 0.030, 0.036), 1))
    for sx in (-1, 1):
        for z in (-0.32, 0.22):
            panel(wood, 0.46, 0.80, sx * 2.15, 0.615, z, 90 * sx, 0, 1.2, strips=5, rows=3)
    # Brass foot rail and its brackets; bell; ledger.
    rod(brass, [(-2.16, 0.24, 0.55), (-2.16, 0.24, 0.66), (-2.12, 0.24, 0.70), (-1.1, 0.236, 0.70), (0, 0.235, 0.70), (1.1, 0.236, 0.70), (2.12, 0.24, 0.70), (2.16, 0.24, 0.66), (2.16, 0.24, 0.55)], 0.022, 7)
    for x in (-1.275, -0.425, 0.425, 1.275):
        rod(brass, [(x, 0.30, 0.55), (x, 0.31, 0.63), (x, 0.24, 0.70)], 0.013, 6)
        keep(ball('part', brass, B((x, 0.238, 0.70)), 0.032, 1))
    turned(darkwood, [(0.0, 0), (0.095, 0.0), (0.095, 0.014), (0.07, 0.026), (0.0, 0.026)], 0.75, 1.24, 0.34, 14)
    turned(brass, [(0.078, 0.032), (0.074, 0.042), (0.066, 0.070), (0.044, 0.095), (0.012, 0.106), (0.010, 0.122), (0.018, 0.128), (0.014, 0.140), (0.0, 0.143)], 0.75, 1.24, 0.34, 16)
    for s in (-1, 1):   # the open register: yellowed pages, ruled lines, a few lines of ink that stop
        page = block(wood, 0.27, 0.022, 0.36, -0.55 + s * 0.136, 1.262, 0.20, 0.006, s * 4)
        colour(page, [mix(srgb('#d9c79f'), srgb('#a48c62'), 0.5 + 0.5 * noise.noise(v.co * 9)) for v in page.data.vertices])
        for k in range(8 if s < 0 else 3):
            line = sliver(wood, -0.55 + s * 0.136 + random.uniform(-0.008, 0.008), 0, 0, 0.19 if k % 3 else 0.14, 90, 0.005, 0, 0)
            line.data.transform(Matrix.Translation(B((0, 1.2738, 0.07 + 0.034 * k))) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
            colour(line, [srgb('#4a3424')] * len(line.data.vertices))
    cover = block(darkwood, 0.58, 0.012, 0.39, -0.55, 1.247, 0.20, 0.004)
    colour(cover, [srgb('#4d1f1c')] * len(cover.data.vertices))
    # Key rack: cupboard below, five rows of pigeonholes above, a crooked cornice.
    z = -1.0
    block(darkwood, 3.30, 2.30, 0.03, 0, 1.25, -1.175, 0)
    block(wood, 3.34, 1.02, 0.34, 0, 0.51, z - 0.01, 0.010)
    for k in range(4):
        panel(wood, 0.72, 0.72, -1.23 + 0.82 * k, 0.55, z + 0.16, 0, 0, 0.8, strips=5, rows=2)
    mould(wood, [(0.0, 1.0), (0.03, 1.01), (0.035, 1.04), (0.015, 1.055), (-0.35, 1.055)], 3.32, z + 0.165, -1.19)
    cols, rows, x0, y0, dx, dy = 10, 5, -1.62, 1.06, 0.324, 0.252
    for c in range(cols + 1):
        block(wood, 0.026 if 0 < c < cols else 0.07, 1.27, 0.28, x0 + c * dx, 1.69, z - 0.03, 0)
    for r in range(1, rows + 1):
        block(wood, 3.25, 0.022, 0.275, 0, y0 + r * dy, z - 0.03, 0)
    for r in range(rows):
        for c in range(cols):
            if random.random() < 0.60:
                x, y, zz = x0 + (c + 0.5) * dx, y0 + (r + 0.80) * dy, z + 0.055
                lean = random.uniform(-0.16, 0.16)
                at = lambda u, v: (x + u * math.cos(lean) - v * math.sin(lean), y + u * math.sin(lean) + v * math.cos(lean), zz)
                block(brass, 0.008, 0.008, 0.13, x, y + 0.026, zz - 0.06, 0)
                rod(brass, [at(0.026 * math.cos(a), 0.026 * math.sin(a)) for a in (math.tau * k / 8 for k in range(8))], 0.0065, 4, True)
                rod(brass, [at(0, -0.026), at(0, -0.135)], 0.007, 4)
                block(brass, 0.030, 0.026, 0.007, *at(0.017, -0.118), 0)
            elif random.random() < 0.55:   # a letter nobody fetched
                x, y = x0 + (c + 0.5) * dx + random.uniform(-0.05, 0.05), y0 + r * dy + 0.075
                note = mesh([(-0.065, -0.045, 0), (0.065, -0.045, 0), (0.065, 0.045, 0), (-0.065, 0.045, 0)], [(0, 1, 2, 3)], wood, (x, y, z + 0.02), random.uniform(-25, 25), None)
                note.data.transform(Matrix.Translation(B((x, y, 0))) @ Matrix.Rotation(math.radians(random.uniform(-24, 24)), 4, 'Y') @ Matrix.Translation(-B((x, y, 0))))
                colour(note, [mix(srgb('#cdbb94'), srgb('#8f7a55'), random.random()) for _ in range(4)])
    for sx in (-1, 1):
        scroll(gilded, sx * 0.24, 2.40, z + 0.125, 0.045, 0.013, sx, (1.05, 0.0), 1.3, 11)
    board(wood, 3.34, 0.09, 0.32, 0, 2.375, z - 0.02, 'x', 0, 2, 6, 0.006, 'lrbt')
    mould(wood, [(0.0, 2.40), (0.02, 2.43), (0.05, 2.445), (0.075, 2.475), (0.078, 2.50), (0.06, 2.512), (-0.2, 2.515)], 3.34, z + 0.14, -1.19)
    shell(gilded, 0, 2.45, z + 0.17, 0.15, 7, 0.02)
    obj = finish_part(take(), {0: (-2.3, 2.3), 2: (0, 2.6)}, 0.004, seed=5)
    pivot('reception', (0, 0, 0), [obj])


# ---------------------------------------------------------------- export, check, picture
def check():
    data = open(GLB, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + size])
    nodes = doc['nodes']
    print(f'CHECK {len(data) / 1e6:.2f} MB, top level:', [nodes[i]['name'] for i in doc['scenes'][0]['nodes']], 'animations', len(doc.get('animations', [])))

    def walk(i, shift, out):
        n = nodes[i]
        if 'rotation' in n or 'scale' in n:
            print('  WARNING transform on', n['name'])
        shift = [a + b for a, b in zip(shift, n.get('translation', (0, 0, 0)))]
        if 'mesh' in n:
            for p in doc['meshes'][n['mesh']]['primitives']:
                a = doc['accessors'][p['attributes']['POSITION']]
                out.append(([m + s for m, s in zip(a['min'], shift)], [m + s for m, s in zip(a['max'], shift)], doc['accessors'][p['indices']]['count'] // 3, doc['materials'][p['material']]['name'], 'COLOR_0' in p['attributes']))
        for c in n.get('children', []):
            walk(c, shift, out)
        return out
    for i in range(len(nodes)):
        if 'mesh' in nodes[i]:
            continue
        got = walk(i, (0, 0, 0), [])
        lo, hi = [min(g[0][k] for g in got) for k in range(3)], [max(g[1][k] for g in got) for k in range(3)]
        print('  %-10s x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  tris %d  %s colours %s' % (nodes[i]['name'], lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], sum(g[2] for g in got), sorted({g[3] for g in got}), all(g[4] for g in got)))
        for g in got:
            if g[3] == 'brass':
                print('      brass z %.3f..%.3f y %.3f..%.3f' % (g[0][2], g[1][2], g[0][1], g[1][1]))


def picture():
    scene = bpy.context.scene
    frame = [bpy.data.objects['doorframe_mesh'].matrix_world @ v.co for v in bpy.data.objects['doorframe_mesh'].data.vertices]
    print('OPENING half width %.4f, height %.4f' % (min(abs(p.x) for p in frame if p.z < 3.39), min(p.z for p in frame if abs(p.x) < 1.04)))
    for name, x in (('wardrobe', -7.3), ('dresser', -4.9), ('doorframe', -2.0), ('doorleaf', 0.85), ('reception', 4.6)):
        bpy.data.objects[name].location.x = x
    bpy.data.objects['topDrawer'].location.y = -0.25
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
    for x, y, z, power, color in ((-6, -5, 4.6, 520, '#ffe6c8'), (0, -5, 4.6, 520, '#ffe6c8'), (5, -5, 4.6, 520, '#ffe6c8'), (-9, -2, 2, 160, '#8fa4ff'), (-4, -7, 1.6, 420, '#ffe6c8'), (4, -7, 1.6, 420, '#ffe6c8')):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.energy, data.color, data.shadow_soft_size = power, srgb(color), 0.3
        lamp = bpy.data.objects.new('lamp', data)
        lamp.location = (x, y, z)
        scene.collection.objects.link(lamp)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.06, 0.055, 0.06, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.lens = 50
    camera.location = (1.2, -21.5, 4.4)
    camera.rotation_euler = (Vector((-0.75, 0, 1.75)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x, scene.render.resolution_y = 1300, 420
    camera.data.lens = 43
    scene.render.filepath = os.path.join(ROOT, 'pictures', 'furniture-wood.png')
    scene.render.image_settings.file_format = 'PNG'
    os.makedirs(os.path.join(ROOT, 'pictures'), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    if os.environ.get('HOTEL_CLOSE'):
        camera.data.lens, scene.render.filepath = 88, os.environ['HOTEL_CLOSE']
        camera.rotation_euler = (Vector((-5.2, 0, 1.85)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = 1800, 900
        bpy.ops.render.render(write_still=True)
    # the door in its frame, as you stand before it; close by the lock; the back; the counter
    o = bpy.data.objects
    lamps = [l for l in o if l.type == 'LIGHT']
    o['doorleaf'].location.x = o['doorframe'].location.x
    for l in lamps:
        l.data.energy *= 0.22
    data = bpy.data.lights.new('hand', 'POINT')
    data.energy, data.color, data.shadow_soft_size = 170, srgb('#ffc890'), 0.15
    hand = bpy.data.objects.new('hand', data)
    scene.collection.objects.link(hand)
    camera.data.lens = 24
    tiles = []
    for eye, aim, light in (((-1.7, -4.2, 1.65), (-2.0, 0, 1.95), (-3.0, -2.6, 2.8)), ((-1.45, -1.3, 1.60), (-1.25, 0, 1.45), (-2.2, -1.6, 2.2)), ((-2.3, 3.6, 1.65), (-2.0, 0, 1.8), (-1.0, 2.6, 2.7)), ((3.4, -3.6, 1.7), (4.4, 0, 1.15), (4.0, -2.6, 2.9))):
        camera.location, hand.location = eye, light
        camera.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = 600, 640
        shot = os.path.join(ROOT, 'pictures', '_wood_tile.png')
        scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(shot, check_existing=False)
        pixels = np.empty(600 * 640 * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(shot)
        tiles.append(pixels.reshape(640, 600, 4))
    sheet = np.concatenate([np.concatenate(tiles[2:], axis=1), np.concatenate(tiles[:2], axis=1)], axis=0)
    out = bpy.data.images.new('close', sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = os.path.join(ROOT, 'pictures', 'furniture-wood-close.png'), 'PNG'
    out.save()
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'furniture-wood.blend'), compress=True)


start(41)
wood = material('wood', '#ffffff', 0.60)   # white: the whole colour lies in the corners, see wood_tools.py
darkwood = material('darkwood', '#ffffff', 0.68)
brass = material('brass', '#ffffff', 0.38, 0.75)
gilded = material('~gilt', '#a98a4c')
for build in (wardrobe, dresser, doorframe, doorleaf, reception):
    build()
for o in bpy.data.objects:
    if 'hinge' in o:
        del o['hinge']
bpy.data.materials.remove(gilded)
os.makedirs(os.path.dirname(GLB), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE',
                          export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False,
                          export_extras=False, export_cameras=False, export_lights=False)
pack(GLB)
check()
picture()
