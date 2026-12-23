"""The Rosace: the great plaster rose above the grand stair, 2.4 m across, that has torn itself off its ceiling.

Three rings of old white plaster that turn against each other like the stones of a mill: outside seven pieces with
acanthus leaves (the eighth is missing: laths and horsehair), then a ring of shells, inside a rose of small leaves going
round the other way. In the middle a broken hole with the torn iron lamp hook, wires and laths. No face, nothing that glows.

    blender --background --factory-startup --threads 2 --python blender/rosace.py -- [views] [moves]

Origin: the middle of the rose. At rest it stands upright and looks towards -y (the game's +z). In `fly` it leans with
its front edge up, so that the edge scrapes along a ceiling 0.8 m above the origin.
The tools for plaster (leaf, shard, slab, lumps ...) are in plaster_tools.py, the studio for the pictures in truck_tools.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plaster_tools import *
import small_ones as so
import frights as fr

ROSE = 'rosace'
TAU = math.tau
sin, cos = math.sin, math.cos
SLOTS, GONE = 8, 1            # pieces of the outer ring, and the one that is missing
HINGE_R = 0.735
TILT = 50                     # degrees from upright while it flies
SPIN, BACKSPIN, CATCH = 3, 2, 8   # turns of the mill and of the rose in one loop, and how often it catches
FLOOR = -3.85                 # where the rubble lands: the floor under a ceiling of 4.65 m


def around(a, r, y=0.0):
    """A point of the disc: a = 0 is the top."""
    return Vector((sin(a) * r, y, cos(a) * r))


def slot(k):
    return (k + 0.5) / SLOTS * TAU


# ================================================================ rings of moulding
def ring(name, mat, radii, na, height, back, a0=0.0, a1=TAU, rag=None):
    """A ring (or a piece of one) of moulding. height(r, a) is how far it stands out towards the front."""
    whole = abs(a1 - a0 - TAU) < 1e-6
    angles = np.linspace(a0, a1, na + (0 if whole else 1), endpoint=not whole)
    bm, columns = bmesh.new(), []
    r = np.array(radii)
    for a in angles:
        rr = r.copy()
        if rag:
            lo, hi = rag(a)
            rr = r[0] + lo + (r - r[0]) * ((r[-1] + hi - r[0] - lo) / (r[-1] - r[0]))
        h = height(rr, np.full_like(rr, a))
        front = [(sin(a) * q, -float(z), cos(a) * q) for q, z in zip(rr, h)]
        m = (rr[0] + rr[-1]) / 2
        rough = 0.02 * noise.noise(Vector((sin(a) * 6, cos(a) * 6, 3)))
        rear = [(sin(a) * rr[-1], back, cos(a) * rr[-1]), (sin(a) * m, back + 0.025 + rough, cos(a) * m), (sin(a) * rr[0], back, cos(a) * rr[0])]
        columns.append([bm.verts.new(p) for p in front + rear])
    n = len(columns[0])
    for i in range(len(columns) if whole else len(columns) - 1):
        a, b = columns[i], columns[(i + 1) % len(columns)]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if not whole:
        bm.faces.new(columns[0])
        bm.faces.new(list(reversed(columns[-1])))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add(name, bm, mat)


def torus_line(r, at, half):
    return np.sqrt(np.clip(1 - ((r - at) / half) ** 2, 0, 1))


def broken(obj, at, way):
    """Snaps off what lies beyond a plane and closes the break with raw plaster."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    got = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=way, clear_outer=True)
    edges = [e for e in got['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return sharpen(obj, 55)


# ================================================================ the whole thing
def build():
    so.begin(29)
    rnd = random.Random(29)
    plaster = so.white('plaster', 0.86)
    iron = so.white('iron', 0.55, 0.35)
    pale, raw, grime, soot, gold, old_gold, wood, hair = (rgb(c) for c in ('#fbf9f1', '#d3cab6', '#8f8472', '#2a231f', '#d39a35', '#8a5f20', '#8a5f3a', '#4a3322'))
    flat = lambda c, p: np.broadcast_to(c, p.shape)

    def polar(p):
        return np.hypot(p[:, 0], p[:, 2]), np.arctan2(p[:, 0], p[:, 2])

    cracks = [jag(q, 0.05) for q in ([(0.10, 0.12), (0.22, 0.34), (0.20, 0.52), (0.34, 0.66)], [(-0.12, 0.06), (-0.34, 0.12), (-0.50, 0.02), (-0.72, 0.10)], [(0.02, -0.14), (-0.06, -0.36), (0.08, -0.52), (0.02, -0.74)],
                                     [(-0.34, 0.12), (-0.40, 0.34), (-0.52, 0.50)], [(0.08, -0.52), (0.30, -0.60)], [(0.13, -0.04), (0.36, -0.10), (0.52, 0.02), (0.72, -0.06)])]

    def crack(x, z):
        """0 in a crack, 1 away from it."""
        d = np.full(np.shape(x), 9.0)
        for path in cracks:
            q, t = path_distance(x, z, path)
            d = np.minimum(d, q)
        return np.clip(d / 0.016, 0, 1)

    def skin(relief, gilt):
        """Old white paint: grime in the hollows, what is left of the gold on the crests, raw plaster where it broke."""
        def shade(p, n):
            r, a = polar(p)
            x, z = p[:, 0], p[:, 2]
            c = mix(flat(pale, p), grime, 0.24 * ramp(0.1, 0.8, lumps(x, z, 3.2, 21)) + 0.14 * ramp(0.2, 0.9, lumps(x, z, 11, 22)))
            low = 1 - relief(p, r, a)
            c = mix(c, grime * 0.80, 0.62 * np.clip(low, 0, 1))
            left_ = ramp(-0.22, 0.20, lumps(x + 3, z, 4.5, 23) + 0.45 * lumps(x, z, 15, 24))
            c = mix(c, mix(flat(gold, p), old_gold, 0.4 + 0.4 * lumps(x, z, 21, 25)), 0.92 * np.clip(gilt(p, r, a), 0, 1) * left_)
            c = mix(c, soot, 0.80 * (1 - crack(x, z)) * ramp(0.2, -0.4, n[:, 1]))
            c = mix(c, soot, 0.55 * np.exp(-np.maximum(r - 0.13, 0) / 0.05))  # a hundred years of lamp smoke
            c = mix(c, raw * 0.80, 0.9 * ramp(0.15, 0.6, n[:, 1]))
            return c * (0.94 + 0.08 * lumps(x, z, 17, 26))[:, None]
        return shade

    # ---------------------------------------------------------------- the rose: a rope, nine small leaves, a broken hole
    LEAVES = 9
    hole_rag = lambda a: (0.035 * noise.noise(Vector((sin(a) * 2.3, cos(a) * 2.3, 9))) + 0.022 * noise.noise(Vector((sin(a) * 8, cos(a) * 8, 2))) + 0.040 * so.bell((a - 2.2 + math.pi) % TAU - math.pi, 0.35), 0.0)

    def rose_h(r, a):
        rope = torus_line(r, 0.408, 0.027)
        h = 0.175 + 0.055 * ramp(0.42, 0.20, r)
        h = h + rope * (0.020 + 0.022 * np.abs(np.sin(17 * a + 60 * r)))
        h = h + 0.018 * torus_line(r, 0.352, 0.012)
        return h - 0.030 * (1 - crack(np.sin(a) * r, np.cos(a) * r)) + 0.006 * lumps(np.sin(a) * r, np.cos(a) * r, 9, 3)
    disc = sharpen(reduce_(ring('rose', plaster, (0.105, 0.150, 0.20, 0.27, 0.330, 0.343, 0.352, 0.362, 0.382, 0.395, 0.408, 0.422, 0.434), 102, rose_h, 0.02, rag=hole_rag), 1900), 48)
    tint(disc, skin(lambda p, r, a: np.where(r > 0.375, np.abs(np.sin(17 * a + 60 * r)), 0.55 + 0.3 * (np.abs(r - 0.352) < 0.013)), lambda p, r, a: np.where(r > 0.38, ramp(0.35, 0.8, np.abs(np.sin(17 * a + 60 * r))), (np.abs(r - 0.352) < 0.008) * 1.0)))
    rose = [disc]

    def dress(o, base, way, long, wide, tone=1.0, worn=0.0):
        """Colours of a leaf: gold along its rib and tip, grime between the lobes."""
        b, w = np.array(base), np.array(way)
        s = np.cross(w, (0, -1, 0))

        def shade(p, n):
            u, v = (p - b) @ w / long, (p - b) @ s / (wide / 2)
            x, z = p[:, 0], p[:, 2]
            c = mix(flat(pale * tone, p), grime, 0.45 * bump(np.abs(v) - 0.42, 0.16) + 0.30 * ramp(0.35, 0.0, u) + 0.22 * ramp(0.2, 0.9, lumps(x, z, 5, 31)))
            left_ = ramp(-0.15 + worn, 0.30 + worn, lumps(x + 5, z, 5.5, 33) + 0.4 * lumps(x, z, 17, 34))
            c = mix(c, mix(flat(gold, p), old_gold, 0.35 + 0.45 * lumps(x, z, 19, 25)), 0.92 * left_ * np.clip(bump(v, 0.15) + ramp(0.86, 1.0, u) + 0.7 * bump(np.abs(v) - 0.86, 0.10), 0, 1) * ramp(0.0, -0.35, n[:, 1]))
            return mix(c, raw * 0.78 * tone, 0.92 * ramp(0.10, 0.5, n[:, 1])) * (0.94 + 0.08 * lumps(x, z, 15, 26))[:, None]
        return tint(o, shade)
    for i in range(LEAVES):
        a = (i + 0.2) / LEAVES * TAU
        if i == 4:
            continue  # one has gone
        base, way = around(a, 0.165, -0.205), around(a, 1)
        o = leaf(plaster, base, way, 0.225, 0.215, curl=1.5, rise=0.95, lobes=3, faces=130, thick=0.022, sway=rnd.uniform(-0.02, 0.02))
        rose.append(dress(o, base, way, 0.225, 0.215, rnd.uniform(0.9, 1.02)))

    # what is left of the ceiling it hung from: laths behind the hole, laths that stick out of it
    def lath(at, way, long, wide, face=(0, -1, 0), tone=1.0, blunt=0.8, bend=0.0):
        o = shard(plaster, at, way, long, wide, 0.016, facing=face, blunt=blunt, split=True, bend=bend)
        t = wood * tone * rnd.uniform(0.75, 1.15)
        foot, w = np.array(at), np.array(Vector(way).normalized())
        return tint(o, lambda p, n: mix(mix(flat(t, p), pale * 0.75, 0.75 * ramp(0.15, 0.5, lumps(p[:, 0] + p[:, 1], p[:, 2] * 1.3, 13, 41))), t * 1.7, 0.7 * ramp(0.86, 1.0, (p - foot) @ w / long)))
    dark = ring('dark', plaster, (0.02, 0.10, 0.20), 14, lambda r, a: -0.030 - 0.05 * np.ones_like(r), 0.09)
    rose.append(tint(dark, lambda p, n: flat(rgb('#0c0908'), p)))
    for z, x0, long in ((-0.105, -0.19, 0.36), (-0.052, -0.20, 0.40), (0.004, -0.21, 0.25), (0.058, -0.17, 0.38), (0.112, -0.20, 0.36)):
        rose.append(lath((x0, 0.012 + rnd.uniform(-0.008, 0.008), z), (1, rnd.uniform(-0.03, 0.03), rnd.uniform(-0.05, 0.05)), long, 0.040, tone=0.62))
    for a, long, out in ((1.95, 0.24, 1.1), (2.45, 0.30, 1.5), (5.2, 0.18, 1.2)):  # torn through and bent outwards
        rose.append(lath(around(a, 0.11, -0.10), around(a, 0.55) + Vector((0, -out, 0)), long, 0.036, face=around(a, 1), tone=1.0, bend=0.03))

    def hairs(spots, long, thick=0.0035):
        """Horsehair that held the plaster together."""
        items = []
        for at, way in spots:
            for _ in range(5):
                items.append((Vector(at) + Vector((rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.5), rnd.uniform(-1, 1))) * 0.02, (Vector(way).normalized() + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.55) * long * rnd.uniform(0.6, 1.3), thick))
        return so.spikes('hair', plaster, items, tuple(hair * 0.7), tuple(hair * 1.6))
    rose.append(hairs([(around(a, 0.14, -0.15), around(a, -0.6) + Vector((0, -0.6, 0))) for a in (0.3, 1.2, 2.2, 3.4, 4.4, 5.5)], 0.075))

    # ---------------------------------------------------------------- the mill: twelve shells between two mouldings
    SHELLS = 12

    def shell_at(r, a):
        """Across (-1 to 1) and up (0 to 1) in the shell this place belongs to, and how much of a shell it is."""
        u = ((a / TAU * SHELLS) % 1.0) * 2 - 1
        v = np.clip((r - 0.487) / 0.178, 0, 1.2)
        q = u / (0.16 + 0.80 * np.sqrt(np.clip(v, 0, 1)))
        edge = v - (0.98 - 0.26 * q * q + 0.045 * np.abs(np.cos(q * math.pi * 3)))
        return q, v, ramp(1.04, 0.92, np.abs(q)) * ramp(0.03, -0.05, edge)

    def mill_h(r, a):
        q, v, inside = shell_at(r, a)
        rib = 0.50 + 0.50 * np.abs(np.cos(q * math.pi * 3))
        h = 0.095 + inside * (0.022 + 0.080 * np.sqrt(np.clip(1 - 0.75 * q * q, 0, 1)) * (0.35 + 0.65 * v) * rib)
        h = h + 0.045 * bump(np.hypot(q * 0.5, (v - 0.03) * 1.6), 0.16)          # the hinge of the shell, a knob
        h = np.where(r < 0.482, 0.165 + 0.02 * torus_line(r, 0.466, 0.016), h)
        eggs = np.abs(np.cos(a * 22))
        h = np.where(r > 0.676, 0.075 + 0.060 * torus_line(r, 0.702, 0.030) * (0.30 + 0.70 * eggs ** 0.6), h)
        return h - 0.035 * (1 - crack(np.sin(a) * r, np.cos(a) * r)) + 0.005 * lumps(np.sin(a) * r, np.cos(a) * r, 8, 5)
    band = ring('mill', plaster, (0.448, 0.456, 0.466, 0.477, 0.486, 0.505, 0.535, 0.565, 0.595, 0.620, 0.640, 0.656, 0.674, 0.684, 0.701, 0.718, 0.728), 192, mill_h, 0.035,
                rag=lambda a: (0, -0.010 - 0.030 * max(0, noise.noise(Vector((sin(a) * 5, cos(a) * 5, 7)))) - (0.05 * so.bell(a - slot(GONE), 0.22))))
    reduce(band, 3500)
    sharpen(band, 58)

    def mill_relief(p, r, a):
        q, v, inside = shell_at(r, a)
        return np.where((r > 0.485) & (r < 0.675), inside * (0.35 + 0.65 * np.abs(np.cos(q * math.pi * 3))), 0.25 + 0.75 * np.abs(np.cos(a * 22)))
    tint(band, skin(mill_relief, lambda p, r, a: np.where((r > 0.487) & (r < 0.675), shell_at(r, a)[2] * (0.75 * ramp(0.70, 0.95, np.abs(np.cos(shell_at(r, a)[0] * math.pi * 3))) * ramp(0.3, 0.8, shell_at(r, a)[1])), ramp(0.55, 0.9, np.abs(np.cos(a * 22))) * (r > 0.68) + 1.0 * (r < 0.480))))
    mill = [band]
    a = slot(GONE)  # where the eighth piece was: laths, nails and hair
    for k, (off, long) in enumerate(((-0.27, 0.30), (-0.14, 0.42), (0.00, 0.36), (0.13, 0.47), (0.26, 0.27))):
        at = around(a + off, 0.60, 0.030)
        mill.append(lath(at, around(a, 1) + around(a + math.pi / 2, off * 0.35) + Vector((0, rnd.uniform(-0.25, 0.02), 0)), long + 0.10, 0.052, tone=1.05))
    for r, long in ((0.80, 0.52), (0.93, 0.44)):  # and the battens they were nailed to
        mill.append(lath(around(a, r, 0.052) - around(a + math.pi / 2, long / 2), around(a + math.pi / 2, 1), long, 0.06, tone=0.7))
    mill.append(hairs([(around(a + q, 0.71, -0.03), around(a, 1) + Vector((0, -0.6, 0))) for q in (-0.28, -0.12, 0.05, 0.2, 0.3)], 0.12, 0.004))
    for k in range(4):  # laths that still stick to its back
        b = k / 4 * TAU + 0.3
        mill.append(lath(around(b, 0.50, 0.066) - around(b + math.pi / 2, 0.30), around(b + math.pi / 2, 1), 0.62, 0.055, tone=0.65))

    # ---------------------------------------------------------------- the outer ring, in pieces that can fold like petals
    sectors = {}
    half = TAU / SLOTS / 2 - 0.020
    for k in range(SLOTS):
        if k == GONE:
            continue
        c = slot(k)

        def rim_h(r, a):
            dart = np.abs(np.cos((a - c) / half * math.pi * 1.5))
            return 0.060 + 0.052 * torus_line(r, 0.790, 0.040) * (0.35 + 0.65 * dart ** 0.7) + 0.012 * torus_line(r, 0.742, 0.012)
        base = ring('rim', plaster, (0.732, 0.742, 0.752, 0.768, 0.790, 0.812, 0.832, 0.870), 12, rim_h, 0.035, c - half, c + half, rag=lambda a: (0, 0.03 * noise.noise(Vector((sin(a) * 9, cos(a) * 9, k)))))
        sharpen(base, 52)
        tint(base, skin(lambda p, r, a: 0.15 + 0.85 * np.abs(np.cos((a - c) / half * math.pi * 1.5)), lambda p, r, a: ramp(0.6, 0.95, np.abs(np.cos((a - c) / half * math.pi * 1.5))) * (np.abs(r - 0.79) < 0.04) + 1.0 * (r < 0.752)))
        parts = [base]
        between_ = leaf(plaster, around(c, 0.80, -0.030), around(c, 1), 0.36, 0.26, curl=0.9, rise=0.25, lobes=3, faces=100, thick=0.022)
        parts.append(dress(between_, around(c, 0.80), around(c, 1), 0.36, 0.26, 0.80, 0.25))
        for s in (-1, 1):
            b = c + s * half * 0.50
            long, wide = 0.455 * rnd.uniform(0.96, 1.05), 0.385
            root_, way = around(b, 0.790, -0.075), around(b, 1)
            o = leaf(plaster, root_, way, long, wide, curl=rnd.uniform(1.15, 1.6), rise=rnd.uniform(0.42, 0.62), lobes=4, faces=220, thick=0.030, sway=rnd.uniform(-0.03, 0.03))
            tone = rnd.uniform(0.92, 1.03)
            snapped = (k, s) in ((0, 1), (3, -1), (5, 1))
            if snapped:
                cut = root_ + way * long * rnd.uniform(0.48, 0.62)
                broken(o, cut, (way + around(b + math.pi / 2, rnd.uniform(-0.7, 0.7)) + Vector((0, rnd.uniform(-0.3, 0.3), 0))).normalized())
                parts.append(hairs([(cut + around(b + math.pi / 2, q) + Vector((0, -0.05, 0)), way) for q in (-0.07, 0.0, 0.07)], 0.10, 0.0035))
            parts.append(dress(o, root_, way, long, wide, tone))
        if k in (0, 2, 5):  # a lath still nailed behind
            parts.append(lath(around(c, 0.92, 0.05) - around(c + math.pi / 2, 0.20), around(c + math.pi / 2, 1), 0.44, 0.05, tone=0.75))
        sectors[k] = around(c, HINGE_R, 0.0), parts, c

    # ---------------------------------------------------------------- the lamp hook, torn; wires; a link of the chain
    black, rust, shine, copper = rgb('#4a4341'), rgb('#8a4a2a'), rgb('#cfc6b8'), rgb('#d07a3a')

    def metal(o, bright=0.35):
        return tint(o, lambda p, n: mix(mix(flat(black, p), rust, 0.45 + 0.5 * lumps(p[:, 0] * 2 + p[:, 1], p[:, 2] + p[:, 1], 14, 51)), shine, bright * ramp(0.2, 0.9, lumps(p[:, 0] + p[:, 1] * 2, p[:, 2], 23, 52))))
    # bent when it tore: seen from below it lies across the rose
    J = [(0.0, 0.06, 0.0), (0.0, -0.09, 0.002), (0.018, -0.185, -0.030), (0.062, -0.255, -0.115), (0.095, -0.285, -0.215), (0.150, -0.300, -0.285), (0.222, -0.300, -0.275), (0.248, -0.300, -0.200), (0.236, -0.305, -0.150)]
    hook = [metal(limb_(iron, curve(J, 3), lambda t: 0.0265 * (1 - 0.62 * t ** 3) * (1 + 0.10 * sin(t * 40)), 8))]
    hook.append(metal(sharpen(lathe('nut', iron, [(0.024, -0.024), (0.050, -0.024), (0.054, -0.010), (0.050, 0.014), (0.024, 0.014)], 6, (0, -0.095, 0), (90, 0, 0)), 30), 0.6))
    hook.append(metal(sharpen(lathe('plate', iron, [(0.020, -0.006), (0.075, -0.010), (0.092, 0.0), (0.075, 0.006), (0.020, 0.008)], 11, (0.012, -0.045, 0.0), (74, 14, 0)), 30)))
    for at, rot, r in (((0.158, -0.325, -0.340), (62, 0, 12), 0.030), ((0.150, -0.350, -0.440), (20, 74, 0), 0.030)):  # what is left of the chain
        hook.append(metal(torus('link', iron, r, 0.0095, at, rot, 12, 5, (1, 2.0, 1)), 0.6))
    COPPER = []
    for pts, tone, r in (([(-0.05, 0.03, 0.03), (-0.075, -0.14, 0.05), (-0.135, -0.27, 0.03), (-0.12, -0.39, -0.03), (-0.17, -0.48, 0.00), (-0.23, -0.50, 0.06)], '#6b2a22', 0.0095),
                         ([(0.03, 0.03, 0.05), (0.055, -0.15, 0.085), (0.04, -0.28, 0.14), (0.085, -0.37, 0.155), (0.07, -0.47, 0.105)], '#3b3a2a', 0.0095),
                         ([(-0.02, 0.03, -0.05), (-0.04, -0.12, -0.085), (-0.10, -0.22, -0.12), (-0.09, -0.33, -0.18), (-0.02, -0.39, -0.20)], '#6b2a22', 0.0085)):
        line = curve(pts, 4)
        c = rgb(tone)
        hook.append(tint(limb_(iron, line, lambda t: r * (1 + 0.14 * sin(t * 95)), 4), lambda p, n: flat(c, p) * (0.7 + 0.5 * (np.sin(p[:, 1] * 260) > 0))[:, None]))
        end, way = line[-1], (line[-1] - line[-2]).normalized()
        hook.append(so.spikes('strand', iron, [(end, (way + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.45) * 0.05, 0.0035) for _ in range(5)], tuple(copper), tuple(copper * 1.3)))

    # ---------------------------------------------------------------- loose pieces and dust
    chunks = []
    for i, (a, r, y, size) in enumerate(((0.4, 1.20, -0.30, 0.130), (2.1, 1.24, -0.16, 0.100), (3.7, 1.17, -0.34, 0.145), (5.2, 1.25, -0.22, 0.085))):
        at = around(a, r, y)
        if i % 2 == 0:  # a piece with half a leaf on it
            way = (around(a + 1.2, 1) + Vector((0, -0.4, 0))).normalized()
            o = leaf(plaster, at, way, size * 2.3, size * 1.7, faces=110, thick=0.03)
            broken(o, at + way * size * 1.25, (way + around(a, 0.6)).normalized())
            chunks.append(dress(o, at, way, size * 2.3, size * 1.7))
        piece = slab(plaster, at, size, 0.55)
        chunks.append(tint(piece, lambda p, n: mix(mix(flat(pale, p), raw * 0.8, ramp(-0.2, 0.5, n[:, 1] + 0.6 * lumps(p[:, 0], p[:, 2], 6, 61))), gold, 0.75 * ramp(0.35, 0.6, lumps(p[:, 0], p[:, 2] + p[:, 1], 9, 62)))))
        chunks.append(hairs([(at + around(a, size * 0.6), around(a + 0.8, 1))], 0.09, 0.003))
    dust, tones = bmesh.new(), []
    for i in range(105):  # flakes: near the grinding edges they are thick, behind it they thin out and sink
        t = rnd.random() ** 1.5
        a = rnd.uniform(0, TAU)
        r = (0.52 + 0.72 * rnd.random() ** 0.6) * (1 - 0.35 * t)
        p = around(a, r, 0.05 + 1.25 * t)
        p.z = p.z * 0.72 - 0.28   # all of it below the ceiling
        size = rnd.uniform(0.006, 0.022) * (1 - 0.4 * t)
        q = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized() * size for _ in range(4)]
        v = [dust.verts.new(p + w) for w in q]
        for f in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)):
            dust.faces.new([v[j] for j in f])
        tones += [tuple(pale * rnd.uniform(0.7, 1.0))] * 4
    bmesh.ops.recalc_face_normals(dust, faces=dust.faces)
    dust = [so.colored('dust', dust, plaster, tones, False)]

    # ---------------------------------------------------------------- shadows, then the joints
    front = rose + mill + [o for _, parts, _ in sectors.values() for o in parts]
    bake_ao(front, rays=20, reach=0.18, floor=0.32, power=1.0)
    bake_ao(hook, rays=14, reach=0.08, floor=0.45, power=1.0)
    bake_ao(chunks, rays=14, reach=0.12, floor=0.40, power=1.0)
    for what, group in (('rose', rose), ('mill', mill), ('pieces', front[len(rose) + len(mill):]), ('hook', hook), ('chunks', chunks), ('dust', dust)):
        print('COUNT', what, so.count(group))
    so.node('body', (0, 0, 0), [])
    so.node('rose', (0, 0, 0), rose, 'body')
    so.node('mill', (0, 0, 0), mill, 'body')
    for k, (at, parts, c) in sectors.items():
        so.node(f'petal_{k + 1}', at, parts, 'mill')
    so.node('hook', (0, 0, 0), hook, 'body')
    so.node('chunks', (0, 0, 0), chunks, 'body')
    so.node('dust', (0, 0, 0), dust)
    HINGES = {f'petal_{k + 1}': (at, c) for k, (at, _, c) in sectors.items()}
    return lambda stage: clips(stage, HINGES)


def reduce_(o, faces):
    return reduce(o, faces)


def limb_(mat, line, radius, sides):
    return tube('limb', mat, line, radius, sides)


# ================================================================ movement
def grind(u):
    """How a mill turns that is full of rubble: it sticks, and jumps on. Gives the way (0 to 1) and the jolt of this moment."""
    k = u * CATCH
    f = k - math.floor(k)
    return (k + 0.13 * sin(TAU * f)) / CATCH, math.exp(-7 * f) * cos(f * 15) if f < 0.98 else 0.0


def fold(c, deg):
    """A petal turned about its hinge: 0 lies flat, 90 stands up from the rose, 180 lies on its face."""
    return Matrix.Rotation(math.radians(deg), 3, (cos(c), 0, -sin(c)))


def clips(stage, hinges):
    spin_y = lambda deg: Matrix.Rotation(math.radians(deg), 3, 'Y')

    def fly(u, t, angles):
        a = TAU * u
        way, jolt = grind(u)
        sink = (u * CATCH / 2) % 1.0 if u < 1 else 0.0    # at every other jolt it sheds a new cloud, which stays behind and sinks
        pose = {
            'root': {'l': (0.030 * sin(2 * a), 0, 0.022 * jolt + 0.015 * sin(a)), 'r': (0, 1.6 * jolt + 1.2 * sin(3 * a), 1.5 * sin(2 * a + 1))},
            'body': {'r': (TILT + 2.6 * jolt + 2.0 * sin(a + 0.6), 3.0 * sin(2 * a), 0)},
            'mill': {'r': (0, 360 * SPIN * way, 0)},
            'rose': {'r': (0, -360 * BACKSPIN * way, 0), 'l': (0, 0.012 * jolt, 0)},
            'hook': {'r': (13 * sin(4 * a - 0.5) + 5 * jolt - 8, -360 * u, 11 * sin(3 * a))},
            'chunks': {'r': (3 * sin(2 * a), 360 * 2 * u, 3 * sin(a)), 'l': (0, 0.05 * sin(3 * a), 0)},
            'dust': {'r': (0, 9 * sin(2 * a), 0), 'l': (0, 0.34 * sink, -0.30 * sink ** 1.6), 's': (0.92 + 0.12 * sink, 0.75 + 0.5 * sink, 0.92 + 0.12 * sink)}}
        for i, (name, (at, c)) in enumerate(hinges.items()):
            top = cos(c + math.radians(360 * SPIN * way))              # 1 where the leaves scrape along the ceiling
            d = 3 + 11 * max(0.0, top) ** 2 + 3.5 * jolt * (1 if i % 2 else -0.6) + 2.0 * sin(6 * a + i * 2.1)
            pose[name] = {'r': angles(name, fold(c, d))}
        return pose
    so.play(stage, 'fly', 60, fly)

    # It flattens itself against the ceiling, swings down like a lid on a hinge, and the leaves close round the picture.
    lid = so.between([
        (0.00, {'tilt': (TILT,), 'roll': (0,), 'push': (0,), 'up': (0,), 'fold': (3,), 'spin': (0,), 'rose': (0,), 'hook': (-8, 0)}),
        (0.11, {'tilt': (80,), 'roll': (-4,), 'push': (-0.16,), 'up': (0.10,), 'fold': (-15,), 'spin': (10,), 'rose': (-12,), 'hook': (24, 6)}),
        (0.16, {'tilt': (81,), 'roll': (-5,), 'push': (-0.17,), 'up': (0.11,), 'fold': (-17,), 'spin': (12,), 'rose': (-14,), 'hook': (26, 6)}),
        (0.30, {'tilt': (4,), 'roll': (5,), 'push': (0.95,), 'up': (0.10,), 'fold': (22,), 'spin': (58,), 'rose': (-70,), 'hook': (-34, -8)}),
        (0.36, {'tilt': (15,), 'roll': (3,), 'push': (0.93,), 'up': (0.12,), 'fold': (34,), 'spin': (76,), 'rose': (-96,), 'hook': (16, 10)}),
        (0.56, {'tilt': (11,), 'roll': (0,), 'push': (1.15,), 'up': (0.10,), 'fold': (96,), 'spin': (138,), 'rose': (-190,), 'hook': (-14, -6)}),
        (0.62, {'tilt': (12,), 'roll': (-1,), 'push': (1.17,), 'up': (0.10,), 'fold': (93,), 'spin': (144,), 'rose': (-200,), 'hook': (10, 4)}),   # it catches once more
        (0.80, {'tilt': (8,), 'roll': (0,), 'push': (1.36,), 'up': (0.07,), 'fold': (146,), 'spin': (196,), 'rose': (-262,), 'hook': (-6, -2)}),
        (0.90, {'tilt': (8,), 'roll': (0,), 'push': (1.42,), 'up': (0.06,), 'fold': (151,), 'spin': (202,), 'rose': (-270,), 'hook': (2, 0)})])

    def scream(u, t, angles):
        q = {k: v for k, v in lid(t).items()}
        rage = so.ease(t, 0.18, 0.30) * (1 - 0.5 * so.ease(t, 0.6, 0.9))
        shake = rage * sin(t * 88)
        pose = {
            'root': {'l': (0.010 * shake, -q['push'][0], q['up'][0] + 0.010 * rage * sin(t * 71)), 'r': (0, q['roll'][0] + 0.8 * shake, 0)},
            'body': {'r': (q['tilt'][0] + 0.9 * rage * sin(t * 77), 0, 0)}, 'mill': {'r': (0, q['spin'][0] + 1.3 * shake, 0)}, 'rose': {'r': (0, q['rose'][0] - 1.6 * shake, 0)},
            'hook': {'r': (q['hook'][0], -60 * t, q['hook'][1])}, 'chunks': {'r': (0, 500 * t, 0), 's': (1 - 0.18 * so.ease(t, 0.4, 0.85),) * 3},
            'dust': {'r': (0, 200 * t, 0), 'l': (0, -0.75 * rage, 0), 's': (1 + 0.25 * rage, 1, 1 + 0.25 * rage)}}
        for i, (name, (at, c)) in enumerate(hinges.items()):
            late = 7 * sin(i * 2.4)
            pose[name] = {'r': angles(name, fold(c, q['fold'][0] + late * so.ease(t, 0.2, 0.4) * (1 - 0.6 * so.ease(t, 0.7, 0.85)) + 1.6 * rage * sin(t * 80 + i)))}
        return pose
    so.play(stage, 'scream', 27, scream)

    # The mill jams. The rings let go of each other, one after the other, and what falls is only plaster.
    BODY = Matrix.Rotation(math.radians(TILT), 4, 'X')
    G = 13.0
    luck = random.Random(4)
    plan = {'rose': (0.17, (0.0, -0.25, 0.0), (-190, 60, 30), Vector((0, 0, 0))), 'mill': (0.27, (0.05, -0.1, 0.1), (-42, 0, 26), Vector((0, 0, 0))), 'hook': (0.34, (0.1, -0.6, 0.0), (150, 90, -120), Vector((0, 0, 0)))}
    for i, (name, (at, c)) in enumerate(hinges.items()):
        out = BODY.to_3x3() @ around(c, 1)
        plan[name] = (0.13 + 0.030 * ((i * 3) % 7), (out.x * 1.0, out.y * 0.8 - 0.25, out.z * 0.9), tuple(luck.choice((-1, 1)) * luck.uniform(150, 330) for _ in range(3)), at)

    def banish(u, t, angles):
        jam = so.ease(t, 0.0, 0.05) - so.ease(t, 0.05, 0.16)
        rattle = 1 - so.ease(t, 0.10, 0.30)
        body = Matrix.Translation((0.012 * rattle * sin(t * 90), 0, 0.05 * jam)) @ BODY @ Matrix.Rotation(math.radians(3 * rattle * sin(t * 70)), 4, 'Z')
        turn0 = 30 * so.ease(t, 0, 0.06) - 9 * so.ease(t, 0.06, 0.12)
        flat_ = 1 - 0.97 * so.ease(t, 0.90, 1.0)   # at last it is only dust on the floor
        pose = {'root': {'l': (0, 0, FLOOR * (1 - flat_)), 's': (1, 1, flat_)}, 'body': {'l': tuple(body.to_translation()), 'r': angles('body', body.to_3x3())}}
        worlds = {'body': body}
        for name, (start_, v, w, at) in plan.items():
            spin = turn0 if name != 'rose' else -turn0
            here = body @ Matrix.Rotation(math.radians(spin), 4, 'Y') @ Matrix.Translation(at)
            if name.startswith('petal'):
                here = here @ fold(hinges[name][1], 3 + 14 * so.ease(t, 0.02, start_)).to_4x4()
            s = max(0.0, t - start_)
            if s > 0:
                p = here.to_translation() + Vector(v) * s + Vector((0, 0, -G / 2 * s * s))
                if p.z < FLOOR + 0.12:      # lands, jumps a little, and goes to dust
                    hit = start_ + math.sqrt(max(0.0, 2 * (here.to_translation().z - FLOOR - 0.12) / G))
                    p.z = FLOOR + 0.12 + 0.9 * max(0.0, t - hit) * (1 - 5 * (t - hit))
                    p.z = max(p.z, FLOOR + 0.10)
                turned = Euler_(tuple(math.radians(a * s) for a in w)) @ here.to_3x3()
                here = Matrix.Translation(p) @ turned.to_4x4()
            worlds[name] = here
            parent = worlds['mill'] if name.startswith('petal') and 'mill' in worlds else body
            local = parent.inverted() @ here
            pose[name] = {'l': tuple(local.to_translation() - at), 'r': angles(name, local.to_3x3().normalized())}
        s = max(0.0, t - 0.10)
        away = body.inverted().to_3x3() @ Vector((0, -0.2 * s, -min(G / 2 * s * s, 3.55)))
        pose['chunks'] = {'l': tuple(away), 'r': (0, 260 * t, 0), 's': (1 + 0.3 * s,) * 3}
        puff = so.ease(t, 0.06, 0.5)
        pose['dust'] = {'l': (0, -0.55 * puff, -G / 5 * s * s), 'r': (30 * t, 90 * t, 0), 's': (1 + 0.75 * puff,) * 3}
        return pose
    plan = {k: plan[k] for k in ('rose', 'mill', 'hook', *hinges)}  # parents first
    so.play(stage, 'banish', 30, banish)


def Euler_(r):
    return so.Euler(r).to_matrix()


# ================================================================ pictures
def pictures(wanted):
    import truck_tools

    class Studio(truck_tools.Set):
        label = ROSE
    fr.show_colours()
    st = Studio((0.010, 0.008, 0.009))
    scene = st.scene
    mark = {m.name: m.frame for m in scene.timeline_markers}
    wall, top = st.paint('wall', '#5a3526', 0.9), st.paint('ceiling', '#6a5c4c', 0.9)
    hall = [box('wall', wall, (0.2, 40, 4.65), (-4, 10, FLOOR + 2.32)), box('wall', wall, (0.2, 40, 4.65), (4, 10, FLOOR + 2.32)), box('ceiling', top, (8.4, 40, 0.1), (0, 10, 0.86)), box('floor', wall, (8.4, 40, 0.1), (0, 10, FLOOR - 0.05))]
    key = st.lamp((1.6, -3.0, -0.9), '#ffb870', 240, 0.10)
    over = st.lamp((-2.6, -1.0, 0.4), '#ffc98a', 150, 0.2)
    cold = st.lamp((2.2, 3.0, -0.6), '#8fa6ff', 160, 0.3)
    near = st.lamp((0.5, -1.4, 0.6), '#ffd2a8', 0, 0.05)
    scene.cycles.max_bounces = 2
    lens = 18 / math.tan(math.radians(36))
    if 'views' in wanted:
        for o in hall:
            o.hide_render = True
        scene.frame_set(0)
        a = st.shot((0.0, -4.4, 0.0), (0, 0, 0), 52, 560, 560, 8)
        b = st.shot((2.6, -3.3, -0.7), (0, 0.1, 0), 52, 560, 560, 8)
        c = st.shot((0.35, -1.25, -0.25), (0, 0, 0), 42, 560, 560, 8)
        for o in hall:
            o.hide_render = False
        scene.frame_set(mark['fly'] + 7)
        d = st.shot((0.5, -5.2, FLOOR + 1.7), (0, 0, -0.1), 40, 560, 560, 8)
        st.save([[a, b], [c, d]], 'views')
        scene.frame_set(mark['fly'] + 7)
        e = st.shot((0.6, -13, FLOOR + 1.7), (0, 0, -1.2), 36, 560, 320, 6)
        for o in (key, over, cold):
            o.data.energy *= 0.04
        f = st.shot((0.6, -13, FLOOR + 1.7), (0, 0, -1.2), 36, 560, 320, 6)
        for o in (key, over, cold):
            o.data.energy /= 0.04
        st.save([[e, f]], 'far')
    if 'moves' in wanted:
        scene.cycles.use_denoising = False
        if 'fly' in wanted:
            st.strip('fly', 60, 'fly', ((0.9, -4.6, FLOOR + 1.7), (0, 0, -0.15), 40), (220, 220), True)
        st.strip('banish', (0, 4, 8, 12, 16, 20, 25, 28), 'banish', ((2.2, -6.0, FLOOR + 1.7), (0, 0, -1.7), 30), (220, 220))
        for o in hall:
            o.hide_render = True
        near.data.energy, key.data.energy = 60, 120
        st.strip('scream', 27, 'scream', ((0, -2.3, 0), (0, 0, 0), lens), (240, 240))
    scene.frame_set(1)


if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    so.export(ROSE, build())
    import slim_glb
    import truck_tools
    slim_glb.slim(os.path.join(MODELS, ROSE + '.glb'), ('mill', 'rose', 'chunks'))
    slim_glb.look(os.path.join(MODELS, ROSE + '.glb'), ('fly',))
    fr.bounds(ROSE)
    if set(asked) & {'views', 'moves'}:
        pictures(asked)
    truck_tools.store(ROSE)
