"""The Latchkey: a lock that got up and ran. Black sealing wax poured into a lean runner, a brass lock-plate where
the face should be with white light behind the keyhole, and skeleton keys for fingers."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *

start(11)
wax = material('wax', '#1b1822', 0.16)
brass = material('brass', '#f2cf82', 0.3, 0.35)
light = material('glow-keyhole', '#eef6ff', 0.5, emit='#eef6ff')
seam = material('glow-seam', '#7fc4ff', 0.5, emit='#7fc4ff')
V = Vector
rnd = random.uniform


# ---------------------------------------------------------------- helpers
def prof(*r):
    """Smooth radius profile through evenly spaced values."""
    def f(t):
        x = min(max(t, 0), 1) * (len(r) - 1)
        i = min(int(x), len(r) - 2)
        k = x - i
        k = k * k * (3 - 2 * k)
        return r[i] * (1 - k) + r[i + 1] * k
    return f


def limb(points, *radii, steps=7, sides=10):
    return tube('m', wax, curve(points, steps), prof(*radii), sides)


def lump(loc, scale, rot=(0, 0, 0)):
    return ball('m', wax, loc, scale, 3, rot)


def drip(p, length, r, lean=(0, 0)):
    """A run of wax: fat where it leaves the body, thin neck, heavy bead at the end."""
    p = V(p)
    path = [p + V((lean[0] * t * t, lean[1] * t * t, 0.03 * (1 - t) - length * t)) for t in (i / 10 for i in range(11))]
    return tube('d', wax, path, prof(r * 1.5, r * 1.0, r * 0.68, r * 0.58, r * 0.62, r * 0.95, r * 0.25), 8)


def strand(a, b, r, sag=0.0, bow=(0, 0)):
    """Stretched wax between two places: thick at both ends, thin in the middle."""
    a, b = V(a), V(b)
    path = [a.lerp(b, t) + V((bow[0], bow[1], -sag)) * 4 * t * (1 - t) for t in (i / 12 for i in range(13))]
    return tube('s', wax, path, prof(r * 2.6, r * 1.1, r * 0.8, r * 1.1, r * 2.6), 8)


def cast(outline, angles):
    """Distance from the origin to a closed star-shaped outline in each direction."""
    out = []
    for a in angles:
        d, best = V((math.cos(a), math.sin(a))), 0
        for p, q in zip(outline, outline[1:] + outline[:1]):
            p, e = V(p), V(q) - V(p)
            den = d.x * e.y - d.y * e.x
            if abs(den) < 1e-9:
                continue
            t, u = (p.x * e.y - p.y * e.x) / den, (p.x * d.y - p.y * d.x) / den
            if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                best = max(best, t)
        out.append(best)
    return out


def tree_of(objs):
    verts, faces = [], []
    for o in objs:
        n = len(verts)
        verts += [v.co.copy() for v in o.data.vertices]
        faces += [[i + n for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(verts, faces)


def run(tree, a, b, angle, r, t0=0.0, t1=1.0, wander=0.25, out=0.5):
    """Wax that crawls down a surface from axis point a to b, and hangs free where the surface falls away under it."""
    a, b = V(a), V(b)
    drop, path, before = (b - a).length / 13, [], None
    for i in range(14):
        t = t0 + (t1 - t0) * i / 13
        c = a.lerp(b, t)
        ang = math.radians(angle) + wander * noise.noise(V((angle, t * 3, 5)))
        d = V((math.sin(ang), -math.cos(ang), 0))
        hit = tree.ray_cast(c + d * 0.8, -d, 0.8)[0]
        far = (hit - c).dot(d) if hit else 0.0
        far = max(far, before - 0.12 * drop) if before is not None else far
        before = far
        path.append(c + d * (far + r * out))
    return tube('d', wax, path, prof(r * 0.7, r * 1.25, r * 1.0, r * 0.8, r * 0.75, r * 1.3, r * 0.4), 8)


def ribbon(tree, points, width):
    """A glowing seam lying in the front of a surface. Points are (x, z)."""
    path = []
    for p, q in zip(points, points[1:]):
        for k in range(3):
            x, z = p[0] + (q[0] - p[0]) * k / 3, p[1] + (q[1] - p[1]) * k / 3
            hit = tree.ray_cast(V((x, -1, z)), V((0, 1, 0)), 2)[0]
            if hit:
                path.append(hit + V((0, 0.001, 0)))
    return tube('seam', seam, path, lambda t: width * (1 - 0.85 * t), 4)


# ---------------------------------------------------------------- torso
SH = {-1: V((-0.38, -0.05, 1.93)), 1: V((0.40, -0.02, 2.05))}      # one shoulder hangs lower
NECK = V((0, -0.12, 2.04))
parts = [
    limb([(0, 0.055, 1.25), (0, 0.035, 1.38), (0.012, 0.05, 1.50), (0, 0.06, 1.66)], 0.055, 0.05, 0.052, 0.12),
    lump((0, 0.05, 1.80), (0.20, 0.15, 0.23), (14, 0, 0)),
    lump((0, 0.055, 1.24), (0.105, 0.045, 0.065)),
    limb([(0, 0.12, 1.72), (0.01, 0.15, 1.95), (0, 0.06, 2.12), (0, -0.10, 2.13)], 0.10, 0.13, 0.115, 0.07),
    limb([(0, 0.0, 2.05), (0, -0.12, 2.12), (0, -0.20, 2.20)], 0.10, 0.068, 0.06),
]
for s in (-1, 1):
    S = SH[s]
    parts += [
        limb([(0.02 * s, 0.06, 2.12), (0.20 * s, 0.07, S.z + 0.09), S + V((0.01 * s, 0.02, 0.05))], 0.08, 0.088, 0.07),
        limb([(0.03 * s, -0.11, 1.80), (0.15 * s, -0.115, 1.88), S + V((-0.03 * s, -0.03, 0.0))], 0.05, 0.075, 0.06),
        limb([S + V((-0.05 * s, 0.06, -0.03)), (0.215 * s, 0.09, 1.74), (0.10 * s, 0.06, 1.52), (0.03 * s, 0.04, 1.36)], 0.075, 0.06, 0.035, 0.015),
        limb([S + V((-0.05 * s, 0, 0.03)), S + V((0.03 * s, 0, 0.01))], 0.09, 0.085),
        limb([(0.0, 0.05, 1.29), (0.085 * s, 0.03, 1.29), (0.12 * s, 0.03, 1.21)], 0.05, 0.046, 0.066),
        lump((0.16 * s, 0.0, 1.97 + 0.03 * s), (0.13, 0.10, 0.12)),
        strand((0.155 * s, 0.0, 1.62), (0.125 * s, 0.0, 1.27), 0.019, bow=(0.004 * s, -0.01)),
        strand((0.085 * s, -0.07, 1.60), (0.075 * s + 0.01, -0.03, 1.26), 0.016, bow=(0.016, -0.01)),
        strand((0.10 * s, 0.13, 1.64), (0.07 * s, 0.09, 1.25), 0.018, bow=(0.01 * s, 0.01)),
    ]
    for k, z in enumerate((1.76, 1.70, 1.64)):          # ribs pressing through the wax
        parts.append(limb([(0.03 * s, -0.095 + 0.012 * k, z - 0.02), (0.12 * s, -0.075 + 0.01 * k, z - 0.035), (0.185 * s - 0.018 * k * s, 0.02, z + 0.02)], 0.014, 0.018, 0.012, sides=8))
core = fuse(parts, 'core', 0.014, 3, 30000)
tree = tree_of([core])
wet = [core]
for ang, z0, z1, r in [(-68, 1.98, 1.50, .022), (-44, 1.93, 1.62, .017), (-31, 1.84, 1.42, .023), (30, 1.80, 1.52, .018), (44, 1.93, 1.36, .025), (63, 2.0, 1.62, .018),
                       (80, 2.0, 1.44, .022), (112, 2.0, 1.56, .02), (140, 2.05, 1.40, .026), (165, 2.05, 1.60, .02), (188, 2.05, 1.33, .026), (214, 2.05, 1.62, .018),
                       (238, 2.0, 1.45, .024), (262, 1.95, 1.60, .018)]:
    wet.append(run(tree, (0, 0.04, z0), (0, 0.04, z1), ang, r))
for ang, z1, r in [(-80, 1.02, .017), (-42, 1.07, .016), (38, 1.02, .018), (62, 1.10, .015), (95, 1.04, .018), (135, 1.08, .017), (222, 1.05, .018)]:
    wet.append(run(tree, (0, 0.04, 1.30), (0, 0.04, z1), ang, r))
body = fuse(wet, 'torso', 0.0105, 3, 5000)

# ---------------------------------------------------------------- head
KEY = [(0.072 * math.sin(a), 0.072 * math.cos(a)) for a in (math.radians(d) for d in range(-150, 151, 10))] + [(0.074, -0.205), (-0.074, -0.205)]
half = [(0, 0.235), (0.020, 0.19), (0.05, 0.168), (0.062, 0.135), (0.108, 0.125), (0.132, 0.08), (0.124, 0.03), (0.106, -0.02),
        (0.102, -0.08), (0.115, -0.15), (0.130, -0.20), (0.115, -0.245), (0.06, -0.262), (0.045, -0.295), (0.018, -0.315), (0, -0.37)]
PLATE = half + [(-x, y) for x, y in reversed(half[1:-1])]
N = 56
angles = [i / N * math.tau + math.pi / 2 for i in range(N)]
ri, ro = cast(KEY, angles), cast(PLATE, angles)


def bend(x, z):
    return 2.4 * x * x + (0.75 if z > 0 else 0.30) * z * z


def lockplate():
    # (0 = measured from the keyhole, 1 = from the outer edge), offset, height toward the viewer, brightness
    rings = [(0, 0.0, -0.03, .5), (0, 0.0, 0.022, 1), (0, 0.008, 0.032, 1), (0, 0.017, 0.022, .9), (0, 0.021, 0.004, .08),
             (1, -0.018, 0.004, .55), (1, -0.012, 0.015, 1), (1, -0.004, 0.013, 1), (1, 0.0, -0.002, .5), (1, -0.004, -0.07, .1)]
    bm = bmesh.new()
    loops, tone = [], []
    for kind, off, h, k in rings:
        loop = []
        for a, i, o in zip(angles, ri, ro):
            r = (i if kind == 0 else max(o, i + 0.04)) + off
            x, z = r * math.cos(a), r * math.sin(a)
            loop.append(bm.verts.new((x, -h + bend(x, z), z)))
            tone.append(k)
        loops.append(loop)
    for A, B in zip(loops, loops[1:]):
        for i in range(N):
            j = (i + 1) % N
            bm.faces.new((A[i], B[i], B[j], A[j]))
    obj = add('plate', bm, brass)
    paint(obj)
    for e, k in zip(obj.data.color_attributes['Col'].data, tone):
        e.color = (k, k, k, 1)
    bm = bmesh.new()
    mid = bm.verts.new((0, 0.012, 0))
    ring = [bm.verts.new((r * math.cos(a), 0.012 + bend(r * math.cos(a), r * math.sin(a)), r * math.sin(a))) for a, r in zip(angles, ri)]
    for i in range(N):
        bm.faces.new((mid, ring[i], ring[(i + 1) % N]))
    return obj, add('light', bm, light)


plate, shine = lockplate()
for o in (plate, shine):
    place(o, (0, -0.168, 0.20))
lobe = [
    lump((0, 0.03, 0.20), (0.135, 0.165, 0.27)),
    lump((0, -0.03, 0.17), (0.118, 0.115, 0.26)),
    lump((0, -0.02, 0.36), (0.105, 0.12, 0.13)),
    limb([(0, 0.02, 0.30), (0.0, 0.10, 0.42), (0.015, 0.22, 0.49), (0.035, 0.34, 0.47), (0.05, 0.44, 0.51)], 0.14, 0.115, 0.066, 0.034, 0.014),
    limb([(0, 0.09, -0.12), (0, 0.06, 0.0), (0, 0.04, 0.12)], 0.055, 0.075, 0.11),
]
skull = fuse(lobe, 'lobe', 0.012, 3, 30000)
tree = tree_of([skull, plate])
wet = [skull]
for x, z0, z1, r in [(-0.075, .47, .20, .017), (-0.04, .50, .345, .014), (0.018, .51, .325, .016), (0.062, .48, .10, .0), (0.09, .44, .255, .019)]:
    if not r:
        continue
    path, before = [], None                 # wax running over the top of the lock
    for i in range(12):
        z = z0 + (z1 - z0) * i / 11
        px = x * (1 + 0.35 * i / 11)
        hit = tree.ray_cast(V((px, -1, z)), V((0, 1, 0)), 2)[0]
        y = hit.y if hit else 0.0
        y = min(y, before + 0.004) if before is not None else y
        before = y
        path.append(V((px, y - r * 0.35, z)))
    wet.append(tube('d', wax, path, prof(r * 0.8, r * 1.3, r, r * 0.8, r * 1.35, r * 0.4), 8))
for ang, z1, r in [(70, -0.16, .017), (100, -0.05, .014), (-75, -0.09, .018), (-110, -0.20, .015), (150, -0.12, .018), (200, -0.06, .016)]:
    wet.append(run(tree, (0, 0.03, 0.36), (0, 0.03, z1), ang, r))
skull = fuse(wet, 'skull', 0.0095, 2, 2000)
head_parts = [skull, plate, shine]
for o in head_parts:
    place(o, (0.0, -0.21, 2.045), (9, 6, 0), 1.12)

# ---------------------------------------------------------------- arms
EL = {s: SH[s] + V((0.10 * s, 0.06, -0.60)) for s in (-1, 1)}
WR = {s: EL[s] + V((0.02 * s, -0.12, -0.50)) for s in (-1, 1)}
uppers, fores, keys = {}, {}, {}
for s in (-1, 1):
    S, E, W = SH[s], EL[s], WR[s]
    base = fuse([
        limb([S + V((-0.01 * s, 0, 0.03)), S + V((0.035 * s, -0.005, -0.10)), S.lerp(E, .42) + V((0.02 * s, 0, 0)), S.lerp(E, .75), E], 0.075, 0.092, 0.058, 0.043, 0.043),
        limb([S.lerp(E, .3) + V((0, -0.03, 0)), S.lerp(E, .55) + V((0, -0.038, 0)), S.lerp(E, .85) + V((0, -0.02, 0))], 0.025, 0.040, 0.018),
        limb([S.lerp(E, .15) + V((0, 0.04, 0)), S.lerp(E, .4) + V((0.01 * s, 0.045, 0)), E + V((0, 0.03, 0))], 0.03, 0.042, 0.025),
        lump(E, (0.043, 0.050, 0.050)),
    ], 'upper', 0.012, 3, 20000)
    tree = tree_of([base])
    uppers[s] = fuse([base, *[run(tree, S, E, a + 20 * s, r, t0, t1) for a, r, t0, t1 in
                              [(-60, .018, .02, .62), (20, .016, .0, .45), (80, .016, .1, .72), (150, .016, .05, .58), (215, .016, .0, .74)]]], 'upper', 0.0105, 2, 850)
    bits, metal = [
        lump(E, (0.043, 0.050, 0.050)),
        limb([E, E.lerp(W, .28) + V((0.012 * s, 0.0, 0)), E.lerp(W, .7), W], 0.040, 0.056, 0.034, 0.027),
        limb([W, W + V((0, -0.01, -0.09)), W + V((0, -0.005, -0.17))], 0.027, 0.052, 0.046),
        drip(E + V((0.01 * s, 0.045, 0.0)), 0.24, 0.016, (0.01 * s, 0.03)),
        drip(E.lerp(W, .3) + V((0.055 * s, 0.01, 0)), 0.21, 0.014, (0.03 * s, 0.02)),
        drip(E.lerp(W, .55) + V((0.0, 0.035, 0)), 0.20, 0.014, (0, 0.035)),
        drip(E.lerp(W, .45) + V((-0.03 * s, -0.02, 0)), 0.15, 0.012, (-0.02 * s, 0)),
    ], []
    for k, (x, y, ln) in enumerate([(-0.066, 0.0, 0.41), (-0.024, -0.02, 0.52), (0.022, -0.018, 0.47), (0.064, 0.0, 0.36), (-0.072, -0.035, 0.28)]):
        x *= -s                             # the index side faces the body
        ln *= rnd(0.94, 1.06)
        a = W + V((x * 0.75, y, -0.11 if k < 4 else -0.04))
        path = [a, a + V((x * 0.75, -0.045, -ln * 0.36)), a + V((x * 1.15, -0.05, -ln * 0.72)), a + V((x * 1.2, 0.02, -ln))]
        c = curve(path, 5)
        bits.append(tube('f', wax, c[:10], prof(0.029, 0.018, 0.026, 0.0165), 8))
        metal.append(tube('k', brass, c[8:], prof(0.015, 0.011, 0.011, 0.011, 0.013), 6))
        tip, side = c[-3], (1 if x > 0 else -1)
        for dz, w in ((0.027, 0.050), (-0.014, 0.072)):
            metal.append(box('b', brass, (w, 0.014, 0.026), tip + V((side * w / 2, 0.006, dz)), (18, 0, 0)))
    fores[s] = fuse(bits, 'fore', 0.0092, 2, 1400)
    keys[s] = metal

# ---------------------------------------------------------------- legs
HIP = {s: V((0.115 * s, 0.03, 1.21)) for s in (-1, 1)}
KN = {s: V((0.165 * s, -0.06, 0.68)) for s in (-1, 1)}
AN = {s: V((0.175 * s, 0.09, 0.14)) for s in (-1, 1)}
thighs, shins = {}, {}
for s in (-1, 1):
    H, K, A = HIP[s], KN[s], AN[s]
    base = fuse([
        limb([H + V((0, 0, 0.02)), H.lerp(K, .3) + V((0.022 * s, 0, 0)), H.lerp(K, .7), K], 0.068, 0.086, 0.054, 0.042),
        limb([H.lerp(K, .15) + V((0.025 * s, -0.04, 0)), H.lerp(K, .5) + V((0.028 * s, -0.045, 0)), K + V((0.008 * s, -0.015, 0.05))], 0.03, 0.045, 0.022),
        limb([H.lerp(K, .5) + V((-0.03 * s, -0.03, 0)), H.lerp(K, .8) + V((-0.022 * s, -0.02, 0)), K + V((-0.01 * s, -0.01, 0.0))], 0.02, 0.034, 0.018),
        lump(K, (0.043, 0.054, 0.056)),
    ], 'thigh', 0.012, 3, 20000)
    tree = tree_of([base])
    thighs[s] = fuse([base, *[run(tree, H, K, a + 25 * s, r, t0, t1) for a, r, t0, t1 in
                              [(-65, .015, .12, .62), (12, .013, .2, .8), (175, .015, .1, .72)]]], 'thigh', 0.011, 2, 850)
    shins[s] = fuse([
        lump(K + V((0, 0.004, 0)), (0.040, 0.046, 0.056)),
        limb([K, K.lerp(A, .5) + V((0, -0.01, 0)), A], 0.040, 0.034, 0.025),
        limb([K + V((0, 0.03, -0.04)), K.lerp(A, .3) + V((0.008 * s, 0.05, 0)), K.lerp(A, .65) + V((0, 0.03, 0)), A + V((0, 0.02, 0.04))], 0.025, 0.056, 0.026, 0.012),
        drip(K.lerp(A, .33) + V((0.02 * s, 0.085, 0)), 0.22, 0.014, (0, 0.02)),
        drip(K.lerp(A, .25) + V((0.045 * s, 0.02, 0)), 0.17, 0.013, (0.015 * s, 0.03)),
        limb([A + V((0, 0.0, 0.02)), A + V((0, 0.03, -0.06)), A + V((0, 0.02, -0.10))], 0.026, 0.036, 0.036),
        limb([A + V((0, 0.03, -0.10)), A + V((0.003 * s, -0.08, -0.085)), A + V((0.008 * s, -0.2, -0.105))], 0.03, 0.026, 0.03),
        limb([A, A + V((0.004 * s, -0.12, -0.06)), A + V((0.01 * s, -0.25, -0.108))], 0.032, 0.036, 0.030),
        *[limb([A + V((0.01 * s, -0.21, -0.10)), A + V((0.01 * s + t * 0.9, -0.30, -0.095)), A + V((0.01 * s + t * 1.2, -0.30 - ln, -0.126))], 0.028, 0.025, 0.009) for t, ln in ((-0.055 * s, .13), (0.0, .105), (0.05 * s, .07))],
    ], 'shin', 0.0105, 2, 1050)

# ---------------------------------------------------------------- light escaping through the wax
tree = tree_of([body])
seams = [ribbon(tree, p, w) for p, w in [
    ([(0.0, 2.02), (0.004, 1.93), (-0.008, 1.86), (0.006, 1.78), (-0.004, 1.70), (0.01, 1.60), (0.0, 1.50)], .0085),
    ([(-0.006, 1.88), (-0.05, 1.87), (-0.08, 1.82), (-0.125, 1.83)], .0055),
    ([(0.004, 1.83), (0.045, 1.79), (0.06, 1.73), (0.085, 1.70)], .0055),
    ([(0.003, 1.91), (0.06, 1.93), (0.11, 1.90), (0.17, 1.93)], .0055),
    ([(-0.003, 1.73), (-0.04, 1.69), (-0.055, 1.62)], .0045),
]]

# ---------------------------------------------------------------- colour, nodes
skins = [body, skull, *uppers.values(), *fores.values(), *thighs.values(), *shins.values()]


def tint(co, n):
    """Blood red where the wax is thick and high, nearly black toward hands and feet, paler on its beads and ridges."""
    k = min(max((co.z - 0.35) / 1.5, 0), 1)
    k = 0.5 + 0.5 * k * k
    mottled = 0.88 + 0.2 * noise.noise(co * 7)
    return (k * mottled, k * mottled * (0.8 + 0.2 * k), k * mottled * (1.25 - 0.3 * k))


for o in skins:
    paint(o, tint)
everything = [*skins, plate, shine, *seams, *(k for m in keys.values() for k in m)]
bake_ao(everything, floor=0.2)
pivot('body', (0, 0, 0), [body, *seams])
pivot('head', NECK, head_parts)
for s, side in ((-1, 'left'), (1, 'right')):
    arm = pivot(f'{side}Arm', SH[s], [uppers[s]])
    pivot(f'{side}Forearm', EL[s], [fores[s], *keys[s]], arm)
    leg = pivot(f'{side}Leg', HIP[s], [thighs[s]])
    pivot(f'{side}Shin', KN[s], [shins[s]], leg)
if os.environ.get('RUN'):            # a sprinting pose, to look for gaps at the joints
    for n, deg in dict(leftArm=-45, rightArm=45, leftForearm=-60, rightForearm=-50, leftLeg=35, rightLeg=-45, leftShin=50, rightShin=45, head=-12).items():
        bpy.data.objects[n].rotation_euler.x = math.radians(deg)
if os.environ.get('LOOK'):          # one large view while working: LOOK=turn,tilt
    turn, tilt = map(float, os.environ['LOOK'].split(','))
    import hotel_kit
    hotel_kit.MODELS = PREVIEWS
else:
    finish('latchkey')