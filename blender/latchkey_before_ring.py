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

# ---------------------------------------------------------------- emerge: out of a black pool, seven seconds
# Everything below is made after the older clips, so that those stay exactly as they were. The new parts (pool...,
# string_..., lid...) have size 0 outside this clip. He comes up through the floor, so the floor must be solid.
import moves
from mathutils import Euler, Quaternion

EMERGE = 7.0
TOP = 0.03                              # thickness of the pool
HIPS = V((0, 0.03, 1.21))
ONTO_HEAD = Matrix.Translation((0, -0.21, 2.045)) @ Matrix.Rotation(math.radians(6), 4, 'Y') @ Matrix.Rotation(math.radians(9), 4, 'X') @ Matrix.Scale(1.12, 4)
TIP = {s: WR[s] + V((0.0, -0.01, -0.56)) for s in (-1, 1)}         # where the long fingers touch the floor
TOE = {s: AN[s] + V((0.01 * s, -0.33, -0.125)) for s in (-1, 1)}
SIDE = {-1: 'left', 1: 'right'}


def ease(kind, u):
    if kind == 'lin':
        return u
    if kind == 'in':
        return u ** 2.4
    if kind == 'out':
        return 1 - (1 - u) ** 2.6
    if kind == 'snap':
        return 1 - (1 - u) ** 5
    if kind == 'back':                  # a little too far, then settles
        return 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2
    return u * u * (3 - 2 * u)


def track(*keys):
    """Keys are (seconds, number or tuple, how to arrive there). Flat before the first and after the last."""
    def at(t):
        if t <= keys[0][0]:
            v = keys[0][1]
        elif t >= keys[-1][0]:
            v = keys[-1][1]
        else:
            i = next(i for i in range(1, len(keys)) if t < keys[i][0])
            a, b = keys[i - 1], keys[i]
            k = ease(b[2] if len(b) > 2 else 'io', (t - a[0]) / (b[0] - a[0]))
            if isinstance(a[1], tuple):
                return V([p + (q - p) * k for p, q in zip(a[1], b[1])])
            return a[1] + (b[1] - a[1]) * k
        return V(v) if isinstance(v, tuple) else v
    return at


def shiver(t, seed, speed=9.0):
    return noise.noise(V((t * speed, seed * 7.3, 1.7)))


# ---- the new parts
def surface(name, mat, verts, faces, normals, parent, tone=(0.46, 0.41, 0.54)):
    """
    A small mesh that is itself the moving node. (A mesh inside a node of size 0 would be exported with size 0 as well,
    and stay invisible.) Its shading normals are given, so that few triangles look round.
    """
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.normals_split_custom_set_from_vertices([tuple(V(n).normalized()) for n in normals])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return paint(obj, (lambda c, n: tone) if mat is wax else None)


def again(name, node, parent):
    """Another node with the same mesh."""
    obj = bpy.data.objects.new(name, node.data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def blot(name, sides, seed, uneven, parent):
    """A flat drop of thick liquid, radius about 1, with a round rim. All tops lie at one height and so melt into one pool."""
    round_ = [V((math.cos(i / sides * math.tau), math.sin(i / sides * math.tau), 0)) for i in range(sides)]
    edge = [d * (1 + uneven * (noise.noise(d * 1.1 + V((0, 0, seed))) + 0.6 * noise.noise(d * 2.6 + V((0, 0, seed + 9))))) for d in round_]
    up = V((0, 0, 1))
    verts = [up * TOP] + [e * 0.94 + up * TOP for e in edge] + edge
    normals = [up] + [up] * sides + [o + up * 0.12 for o in round_]
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(0, 1 + i, 1 + j), (1 + i, 1 + sides + i, 1 + sides + j, 1 + j)]
    return surface(name, wax, verts, faces, normals, parent)


def dome(name, sides, rings, parent):
    """`rings` is [(radius, height, slope of the normal outward), ...] from the top (radius 0) down."""
    verts, normals, faces = [V((0, 0, rings[0][1]))], [V((0, 0, 1))], []
    for r, h, k in rings[1:]:
        for i in range(sides):
            a = i / sides * math.tau
            verts.append(V((r * math.cos(a), r * math.sin(a), h)))
            normals.append(V((k * math.cos(a), k * math.sin(a), 1)))
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((0, 1 + i, 1 + j))
        for n in range(len(rings) - 2):
            a, b = 1 + n * sides, 1 + (n + 1) * sides
            faces.append((a + i, b + i, b + j, a + j))
    return surface(name, wax, verts, faces, normals, parent)


def pool_parts(root, head):
    pool = bpy.data.objects.new('pool', None)
    bpy.context.scene.collection.objects.link(pool)
    pool.parent = root
    made = {'pool': pool, 'poolMain': blot('poolMain', 44, 3.1, 0.22, pool)}
    for i in range(5):
        made[f'poolArm_{i}'] = blot(f'poolArm_{i}', 16, 20.7 + 3 * i, 0.17, pool)
    made['poolSwell_0'] = dome('poolSwell_0', 12, [(0, 1, 0), (0.36, 0.74, 0.9), (0.68, 0.24, 1.0), (1, 0, 0.0)], pool)
    made['poolSwell_1'] = again('poolSwell_1', made['poolSwell_0'], pool)
    made['poolBubble_0'] = dome('poolBubble_0', 8, [(0, 1, 0), (0.72, 0.69, 1.0), (1, 0, 5.0)], pool)
    made['poolBubble_1'] = again('poolBubble_1', made['poolBubble_0'], pool)
    # A keyhole that opens in the liquid: a raised lip of wax round a little of his light.
    bow = [(0.072 * math.sin(a), 0.072 * math.cos(a) + 0.066, 0) for a in (math.radians(d) for d in range(150, -151, -30))]
    hole = [V(p) for p in [(-0.074, -0.139, 0), (0.074, -0.139, 0), *bow]]
    n, away = len(hole), [V((p.x, p.y - (0.066 if p.y > 0 else 0), 0)).normalized() for p in hole]
    up, lip = V((0, 0, 1)), [h + d * 0.028 for h, d in zip(hole, away)]
    verts = [*hole, *[h + up * 0.016 for h in hole], *[h - up * 0.006 for h in lip]]
    faces = [(0, 1, 2, n - 1)] + [(2, i, i + 1) for i in range(3, n - 1)] + [(n + i, 2 * n + i, 2 * n + (i + 1) % n, n + (i + 1) % n) for i in range(n)]
    hole = made['poolKeyhole_0'] = surface('poolKeyhole_0', wax, verts, faces, [up] * n + [up + d * 0.3 for d in away] + [d + up * 0.2 for d in away], pool)
    hole.data.materials.append(seam)
    for face in hole.data.polygons:
        face.material_index = 1 if min(face.vertices) < n else 0
    made['poolKeyhole_1'] = again('poolKeyhole_1', hole, pool)
    # A run of wax one metre long, hanging from its node: fat at both ends.
    verts, normals, faces = [], [], []
    for n, (z, r) in enumerate([(0.04, 0.052), (-0.16, 0.030), (-0.55, 0.020), (-0.86, 0.030), (-1.0, 0.080)]):
        for i in range(5):
            a = i / 5 * math.tau
            verts.append(V((r * math.cos(a), r * math.sin(a), z)))
            normals.append(V((math.cos(a), math.sin(a), 0)))
    for n in range(4):
        for i in range(5):
            j = (i + 1) % 5
            faces.append((n * 5 + i, n * 5 + 5 + i, n * 5 + 5 + j, n * 5 + j))
    made['string_0'] = surface('string_0', wax, verts, faces, normals, pool)
    for i in range(1, 6):
        made[f'string_{i}'] = again(f'string_{i}', made['string_0'], pool)
    # Two lids of wax over the keyhole. Each draws back to its outer edge, so the eye opens from a slit in the middle.
    tilt = ONTO_HEAD.to_3x3()
    for s, name in ((-1, 'lidLeft'), (1, 'lidRight')):
        verts, normals, faces = [], [], []
        for z, x in ((0.098, 0.022), (0.070, 0.066), (0.02, 0.088), (-0.05, 0.078), (-0.12, 0.080), (-0.19, 0.092), (-0.235, 0.075), (-0.262, 0.018)):
            for k, h, side in ((0.0, 0.047, 0.25), (1.0, 0.030, 1.1)):
                verts.append(tilt @ V((s * (x * k - 0.088), bend(x * k, z) - h, z)))
                normals.append(tilt @ V((s * side, -1, z * 2.5)))
        for i in range(7):
            a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2
            faces.append((a, d, c, b) if s > 0 else (a, b, c, d))
        node = made[name] = surface(name, wax, verts, faces, normals, head)
        node.delta_location = ONTO_HEAD @ V((s * 0.088, -0.168, 0.20)) - NECK
    return made


# ---- the body
def frame_of(along, normal):
    a = along.normalized()
    n = (normal - a * normal.dot(a)).normalized()
    return Matrix((a, n, a.cross(n))).transposed()


def two_bones(a0, b0, c0, n0, a, c, pole):
    """Turns for an upper and a lower limb (joints at rest a0, b0, c0, bending round n0) so that it reaches from a to c, bent toward pole."""
    u, l = b0 - a0, c0 - b0
    way = c - a
    far = min(max(way.length, abs(u.length - l.length) + 0.01), u.length + l.length - 0.002)
    d = way.normalized()
    side = (pole - d * pole.dot(d)).normalized()
    along = (u.length_squared - l.length_squared + far * far) / (2 * far)
    b = a + d * along + side * math.sqrt(max(u.length_squared - along * along, 0))
    end, n1 = a + d * far, side.cross(d)
    return frame_of(b - a, n1) @ frame_of(u, n0).transposed(), frame_of(end - b, n1) @ frame_of(l, n0).transposed(), (end - c).length


def turned(v):
    return Euler([math.radians(a) for a in v]).to_matrix()


HIP_AT = track((0, (0, .45, -4.0)), (1.3, (0, .45, -3.2)), (1.75, (0.03, .42, -2.78), 'out'), (2.32, (0.02, .40, -2.62)), (2.50, (0.03, .40, -2.60)), (2.74, (0, .44, -2.52)), (3.02, (0.02, .50, -2.13), 'back'),
               (3.16, (0.02, .50, -2.17)), (3.42, (-0.02, .50, -1.93), 'out'), (3.80, (0.08, .48, -1.30), 'back'), (3.93, (0.03, .46, -1.47), 'in'), (4.27, (-0.05, .36, -0.60), 'back'),
               (4.40, (-0.02, .33, -0.66)), (4.62, (0.02, .30, -0.37), 'out'), (4.74, (0.02, .30, -0.39)), (5.22, (0.02, .30, -0.39)), (5.36, (0.02, .31, -0.47)), (5.66, (0, .06, -0.19)), (5.96, (0, .01, -0.05), 'out'),
               (6.38, (0, .02, -0.05)), (6.52, (0, .04, -0.06)), (6.80, (0, -.06, -0.19)), (7.0, (0, 0, -0.14)))
HIP_TURN = track((3.0, (0, 0, 0)), (3.7, (0, 9, -8)), (3.93, (0, -4, 5), 'in'), (4.25, (0, -11, 9)), (4.62, (0, 5, -4)), (5.22, (0, 5, -4)), (5.7, (0, -5, 5)), (6.0, (0, 0, 0)))
SPINE = track((0, (14, 0, 0)), (1.85, (16, -9, 4)), (2.2, (15, -6, 0)), (2.42, (18, -15, 7)), (2.62, (17, -9, 2)), (2.84, (21, 9, -6), 'out'), (3.04, (24, 3, 0)), (3.42, (22, -3, 4)), (3.72, (44, 12, -13)), (3.93, (56, -5, 7), 'in'), (4.22, (70, -13, 12)), (4.45, (74, 3, -2)),
              (4.62, (63, 5, -5), 'out'), (5.22, (63, 5, -5)), (5.38, (70, 6, -7)), (5.70, (26, -9, 10)), (6.0, (-11, 2, 0), 'back'), (6.38, (-9, 0, 0)), (6.52, (-15, 0, 0)), (6.82, (34, 0, 0), 'in'), (7.0, (41, 0, 0), 'out'))
HANG = track((0, (26, 0, 0)), (2.4, (4, 0, 0)), (2.74, (-12, 6, 0)), (3.05, (-18, -9, 0)), (3.18, (-14, -9, 5)), (3.34, (-20, 10, 8)), (3.44, (-16, 9, 8)), (3.76, (24, -12, -8)), (3.98, (46, 9, 5)), (4.28, (14, 13, 0)), (4.45, (34, -6, 0)), (4.55, (28, 3, 0)))
# The head finds the player in two jerks, stays on him while the body unfolds, and is given back to `run` at the end.
STARE = track((4.52, 0.0), (4.585, 0.52, 'snap'), (4.69, 0.50), (4.755, 1.0, 'snap'))
COCK = track((4.52, 0), (4.585, -13, 'snap'), (4.69, -13), (4.755, 0, 'snap'), (5.78, 0), (5.88, 15, 'snap'), (6.4, 12), (6.6, 0))
TO_RUN = track((6.50, 0.0), (7.0, 1.0))
STANDING = track((6.86, 0.0), (7.0, 1.0))        # the right leg carries him until the last moment
TREMBLE = track((5.85, 0.0), (6.0, 1.0), (6.34, 1.0), (6.5, 0.25), (6.9, 0.0))
EFFORT = track((3.35, 0.0), (3.55, 1.0), (4.2, 1.0), (4.5, 0.0))
HAND = {
    1: track((1.4, (.42, -.30, -.7)), (1.56, (.42, -.31, -.06), 'out'), (1.75, (.42, -.32, .19)), (1.82, (.42, -.32, .21)), (2.02, (.45, -.34, .64), 'out'), (2.12, (.46, -.36, .66)), (2.22, (.33, -.44, .60)), (2.32, (.52, -.58, .62)),
             (2.43, (.60, -1.08, .03), 'in'), (2.49, (.60, -1.08, .03)), (2.56, (.55, -1.00, .13)), (2.64, (.63, -1.14, .03), 'in'), (5.24, (.63, -1.14, .03)), (5.44, (.80, -1.02, .34)),
             (5.72, (1.30, -.80, 1.30)), (6.06, (1.32, -.56, 2.82), 'back'), (6.38, (1.32, -.56, 2.79)), (6.54, (1.22, -.26, 2.95)), (6.9, (1.2, -1.0, 1.9))),
    -1: track((2.1, (-.46, -.24, -.7)), (2.27, (-.46, -.25, -.06), 'out'), (2.43, (-.46, -.26, .17)), (2.48, (-.46, -.26, .19)), (2.64, (-.50, -.32, .50), 'out'), (2.73, (-.50, -.36, .50)), (2.84, (-.66, -1.00, .03), 'in'), (4.28, (-.66, -1.00, .03)),
              (4.44, (-.80, -.84, .36)), (4.62, (-.72, -.64, .30)), (4.74, (-.73, -.67, .28)), (5.22, (-.73, -.67, .28)), (5.40, (-.70, -.74, .22)), (5.78, (-1.22, -.84, 1.10)), (6.12, (-1.46, -.52, 2.50), 'back'),
              (6.38, (-1.46, -.52, 2.47)), (6.54, (-1.36, -.24, 2.66)), (6.9, (-1.2, -1.0, 1.8))),
}
ELBOW = track((1.4, (.6, .7, -.2)), (2.3, (.75, .5, .4)), (3.4, (.8, .4, .65)), (5.24, (.8, .4, .6)), (5.72, (.35, .9, .0)), (6.06, (.15, .6, -.8)))
ROLL = {1: track((1.75, 0), (2.1, 35), (2.24, -30), (2.34, 20), (2.46, 0), (5.3, 0), (5.75, 45), (6.12, -12, 'back'), (6.4, 0)),      # the hands arrive last
        -1: track((2.45, 0), (2.66, -30), (2.86, 0), (4.3, 0), (4.5, 28), (4.7, 14), (5.25, 14), (5.8, -45), (6.18, 12, 'back'), (6.42, 0))}


def body_at(t, run0, toes):
    """Turn of every joint, how far the hips are from their place, where each part is in the world, and how far limbs miss their marks."""
    local, world, miss = {}, {}, {}
    shake = V([shiver(t, 1), shiver(t, 2), shiver(t, 3)]) * (1.1 * EFFORT(t)) + V([shiver(t, 4, 17), shiver(t, 5, 19), shiver(t, 6, 15)]) * (3.2 * TREMBLE(t))
    hips, over = HIPS + HIP_AT(t), TO_RUN(t)

    def settle(name, M):
        k = STANDING(t) if name in ('rightLeg', 'rightShin') else over
        local[name] = M.to_quaternion().slerp(run0[name], k).to_matrix() if k else M
        return local[name]
    Rp = turned(HIP_TURN(t))
    Rs = Rp @ turned(SPINE(t) + shake)
    back = Rp.transposed() @ Rs
    Rp = settle('pelvis', Rp)
    Rs = Rp @ settle('spine', back)
    world['pelvis'], world['spine'] = (hips, HIPS, Rp), (hips, HIPS, Rs)
    neck = hips + Rs @ (NECK - HIPS)
    Rh, look = Rs @ turned(HANG(t)), STARE(t)
    if look:
        gaze = (ONTO_HEAD.to_3x3() @ V((0, -1, 0))).normalized()
        want = (V((0, -6, 1.7)) - (neck + V((0, -0.2, 0.25)))).normalized()
        aim = Matrix.Rotation(math.radians(COCK(t) + 4 * TREMBLE(t) * shiver(t, 8, 16)), 3, want) @ gaze.rotation_difference(want).to_matrix()
        Rh = Rh.to_quaternion().slerp(aim.to_quaternion(), look).to_matrix()
    world['head'] = (neck, NECK, Rs @ settle('head', Rs.transposed() @ Rh))
    for s in (-1, 1):
        arm, fore, leg, shin = (SIDE[s] + part for part in ('Arm', 'Forearm', 'Leg', 'Shin'))
        S, pole = hips + Rs @ (SH[s] - HIPS), ELBOW(t)
        goal = HAND[s](t) + V([shiver(t, 11 + s + k, 16) for k in (0, 5, 10)]) * (0.06 * TREMBLE(t))
        Ru, Rl, miss[SIDE[s] + 'Hand'] = two_bones(SH[s], EL[s], TIP[s], (EL[s] - SH[s]).cross(TIP[s] - EL[s]), S, goal, V((pole.x * s, pole.y, pole.z)))
        Rl = Matrix.Rotation(math.radians(ROLL[s](t)), 3, (Rl @ (TIP[s] - EL[s])).normalized()) @ Rl
        bent = Ru.transposed() @ Rl
        Ru = Rs @ settle(arm, Rs.transposed() @ Ru)
        world[arm] = (S, SH[s], Ru)
        world[fore] = (S + Ru @ (EL[s] - SH[s]), EL[s], Ru @ settle(fore, bent))
        H = hips + Rp @ (HIP[s] - HIPS)
        z = H.z - (0.40 if s > 0 else 0.62)             # one foot finds the floor before the other
        goal = toes[s] + V((0, 0, z if z < -0.08 else -0.08 * max(0.0, 1 - (z + 0.08) / 0.16) ** 2))
        Ru, Rl, miss[SIDE[s] + 'Foot'] = two_bones(HIP[s], KN[s], TOE[s], (KN[s] - HIP[s]).cross(AN[s] - KN[s]), H, goal, V((0.45 * s, -1, 0.15)))
        bent = Ru.transposed() @ Rl
        Ru = Rp @ settle(leg, Rp.transposed() @ Ru)
        world[leg] = (H, HIP[s], Ru)
        world[shin] = (H + Ru @ (KN[s] - HIP[s]), KN[s], Ru @ settle(shin, bent))
    return local, hips - HIPS, world, miss


# ---- the pool
SPREAD = track((0, 0.0), (0.034, 0.012, 'lin'), (0.20, 0.035), (0.42, 0.22), (0.56, 0.25), (0.86, 0.70), (1.0, 0.74), (1.40, 1.12), (2.4, 1.12), (3.4, 1.08), (3.9, 0.90), (4.3, 0.58), (4.62, 0.30), (4.80, 0.0, 'in'))
THICK = track((0, 0.0), (0.034, 0.3, 'lin'), (0.5, 1.0), (4.62, 1.0), (4.82, 0.8))
# direction (degrees, -90 is toward the player), how far, how wide, how late
ARMS = [(-52, 1.10, 0.36, 0.10), (-128, 1.16, 0.33, 0.0), (8, 1.20, 0.38, 0.16), (100, 1.10, 0.42, 0.06), (178, 1.17, 0.35, 0.22)]
SWELLS = [  # place, then (width, height)
    [((.42, -.32), track((1.36, (.16, 0.0)), (1.52, (.26, .07)), (1.60, (.24, .05)), (1.75, (.21, .24), 'in'), (1.90, (.25, .08), 'out'), (2.2, (.26, .05)), (2.46, (.2, 0.0)))),
     ((.0, -.10), track((2.52, (.25, 0.0)), (2.70, (.44, .10)), (2.78, (.42, .12)), (2.90, (.40, .24)), (3.10, (.46, .10), 'out'), (3.45, (.50, .09)), (3.8, (.48, .11)), (4.2, (.40, .08)), (4.55, (.3, 0.0))))],
    [((-.20, .16), track((1.10, (.2, 0.0)), (1.32, (.30, .08)), (1.46, (.34, 0.0), 'in'))),
     ((-.46, -.26), track((2.16, (.18, 0.0)), (2.43, (.22, .22), 'in'), (2.56, (.26, .07), 'out'), (2.75, (.24, .04)), (2.95, (.2, 0.0)))),
     ((.10, .30), track((3.7, (.2, 0.0)), (3.9, (.34, .07)), (4.2, (.3, 0.0))))],
]
BUBBLES = [  # x, y, radius, from, burst at
    [(.02, -.01, .06, .24, .50), (.22, -.22, .10, .66, .92), (-.52, -.20, .12, 1.02, 1.34), (.70, -.25, .10, 1.66, 1.96), (-.70, -.42, .11, 2.10, 2.38), (.62, .05, .12, 2.8, 3.1), (-.55, -.35, .10, 3.45, 3.7)],
    [(-.12, .06, .07, .46, .72), (-.10, -.36, .09, .84, 1.10), (.42, -.50, .13, 1.18, 1.46), (-.30, -.62, .10, 1.72, 2.02), (.05, -.70, .13, 2.30, 2.62), (-.85, .05, .10, 3.0, 3.3), (.45, -.30, .09, 3.85, 4.1)],
]
KEYHOLES = [  # x, y, turn, size, opens, closed again
    [(-.28, -.24, 12, .72, .96, 1.22), (.04, -.54, 4, .95, 1.27, 1.60)],
    [(.36, .10, -12, .85, 1.05, 1.45)],
]
STRINGS = [  # part of him, place on it at rest, place in the pool, from, breaks at, thickness
    [('rightForearm', WR[1] + V((0, 0, -.05)), (.44, -.50), 1.80, 2.36, 1.0), ('spine', SH[1] + V((.02, -.06, -.06)), (.46, -.12), 3.36, 4.26, 1.25)],
    [('leftForearm', WR[-1] + V((0, 0, -.05)), (-.50, -.46), 2.46, 2.80, 1.0), ('spine', SH[-1] + V((-.02, -.06, -.06)), (-.44, -.06), 3.42, 4.06, 1.25), ('spine', V((-.15, -.07, 1.66)), (-.22, -.24), 4.16, 4.60, 0.9)],
    [('head', ONTO_HEAD @ V((.04, .36, .46)), (.06, .30), 2.84, 3.90, 1.1), ('spine', V((.10, .10, 1.62)), (.16, .16), 3.96, 4.56, 1.0)],
    [('head', ONTO_HEAD @ V((0, -.20, -.15)), (.02, -.44), 3.06, 4.50, 1.15)],
    [('head', ONTO_HEAD @ V((-.12, -.10, .22)), (-.21, -.30), 2.92, 3.76, 1.0), ('leftLeg', KN[-1], (-.24, -.30), 4.20, 4.62, 0.9)],
    [('head', ONTO_HEAD @ V((.12, -.10, .10)), (.20, -.27), 2.98, 3.62, 1.0), ('spine', V((.16, -.10, 1.74)), (.24, -.40), 3.70, 4.44, 1.0)],
]


def pool_at(t, world, toes):
    """(place, turn, size) of every part of the pool. Parts that are not named are gone for the moment."""
    if not 0 < t < 5.6:
        return {}
    out, none = {'pool': (V(), Quaternion(), V((1, 1, 1)))}, Quaternion()
    flat = lambda angle: Quaternion((0, 0, 1), angle)
    still = track((4.62, 1.0), (4.82, 0.0))(t)          # nothing moves while he stares
    wob = lambda seed, speed=2.2: noise.noise(V((t * speed, seed * 5.1, 3.3))) * still
    R, thick = SPREAD(t), THICK(t)
    home = V((0, -0.16, 0)) * track((3.6, 0.0), (4.6, 1.0))(t)
    if R > 1e-3:
        out['poolMain'] = (home, flat(0.35 * wob(1, 1.1)), V((R * (1 + .10 * wob(2)), R * (1 + .10 * wob(3)), thick)))
    for i, (deg, far, wide, late) in enumerate(ARMS):
        r = SPREAD(t - late * min(1, t)) if t < 3 else R
        a = math.radians(deg + 16 * wob(20 + i, 1.3))
        reach = r * far * (1 + .16 * wob(10 + i, 2.6)) * min(1, r * 3)
        long, across = reach * 0.46, r * wide * (1 + .25 * wob(15 + i))
        spot = home + V((math.cos(a), math.sin(a), 0)) * (reach - long)
        if i < 2:                                       # these two end as a puddle under each foot and soak into it
            gather = track((3.9, 0.0), (4.72, 1.0))(t)
            left = track((5.24, 1.0), (5.58, 0.0, 'in'))(t)
            foot = toes[1 if i == 0 else -1] + V((0, 0.17, 0))
            spot = spot.lerp(V((foot.x, foot.y, 0)), gather)
            long, across = long + (0.31 * left - long) * gather, across + (0.17 * left - across) * gather
            a += ((-math.pi / 2 - a + math.pi) % math.tau - math.pi) * gather
        if long > 1e-3:
            spot.z = -0.0004 * (i + 1)                  # a hair apart, or the flat tops flicker through each other
            out[f'poolArm_{i}'] = (spot, flat(a), V((long, across, thick)))
    for i, lives in enumerate(SWELLS):
        for (x, y), size in lives:
            r, h = size(t)
            if h > 1e-4:
                out[f'poolSwell_{i}'] = (V((x, y, TOP - 0.002)), flat(0.4 * wob(30 + i)), V((r * (1 + .2 * wob(31 + i, 5)), r * (1 + .2 * wob(33 + i, 5)), h)))
    for i, lives in enumerate(BUBBLES):
        for x, y, r, a, b in lives:
            if a < t < b:
                u = (t - a) / (b - a)
                r, burst = r * ease('out', min(1, u / 0.78)), max(0.0, (u - 0.80) / 0.20)
                out[f'poolBubble_{i}'] = (V((x, y, TOP - 0.003)), none, V((r * (1 + .5 * burst), r * (1 + .5 * burst), r * 0.95 * (1 - burst) ** 2)))
    for i, lives in enumerate(KEYHOLES):
        for x, y, deg, size, a, b in lives:
            if a < t < b:
                gap = max(.02, min(1, ease('out', min(1, (t - a) / 0.12)), (b - t) / 0.09))
                out[f'poolKeyhole_{i}'] = (V((x, y, TOP + 0.004)), flat(math.radians(deg)), V((size * gap, size * 1.75 * (0.55 + 0.45 * gap), min(1, 0.2 + 1.2 * gap))))
    for i, lives in enumerate(STRINGS):
        for part, rest, (x, y), a, b, w in lives:
            at, origin, M = world[part]
            top = at + M @ (rest - origin)
            shrink = min(1, max(R, 0.25) / 0.9)
            foot = V((x * shrink, y * shrink, TOP - 0.012))
            if not a < t < b + 0.2 or top.z < foot.z + 0.02:
                continue
            w *= min(1, (t - a) / 0.1 + 0.2) * (1 - 0.4 * min(1, max(0, (t - b + 0.12) / 0.12)))
            if t > b:                                   # it tears off and drops back into the pool
                top = top.lerp(foot, ((t - b) / 0.2) ** 2)
            way = foot - top
            w *= min(1.5, max(0.55, (0.45 / max(way.length, 0.05)) ** 0.4))
            out[f'string_{i}'] = (top, V((0, 0, -1)).rotation_difference(way), V((w, w, way.length)))
    return out


def lid_at(t):
    if t <= 0 or t >= 4.90:
        return V()
    return V((1 - track((4.765, 0.0), (4.80, 0.13, 'out'), (4.825, 0.13), (4.89, 0.98, 'out'))(t), 1, 1))


def emerge(stage):
    scene, nodes = bpy.context.scene, dict(stage.nodes)
    scene.frame_set(next(m.frame for m in scene.timeline_markers if m.name == 'run'))
    joints = ['pelvis', 'spine', 'head', *(side + part for side in ('left', 'right') for part in ('Arm', 'Forearm', 'Leg', 'Shin'))]
    run0 = {k: nodes[k].rotation_euler.to_quaternion() for k in joints}
    down = nodes['pelvis'].location.copy()
    # The right foot stands from the start where the first step of `run` needs it; the left stands a little wide and back.
    H = HIPS + down + run0['pelvis'].to_matrix() @ (HIP[1] - HIPS)
    Ru = (run0['pelvis'] @ run0['rightLeg']).to_matrix()
    toe = H + Ru @ (KN[1] - HIP[1]) + Ru @ run0['rightShin'].to_matrix() @ (TOE[1] - KN[1])
    toes = {1: V((toe.x, toe.y, TOE[1].z)), -1: TOE[-1] + V((-0.05, 0.05, 0))}
    print('EMERGE right toes in the first picture of run:', [round(c, 3) for c in toe])
    new = pool_parts(nodes['root'], nodes['head'])
    nodes.update(new)
    names, count, first = [*joints, *new], round(EMERGE * moves.FPS), int(stage.frame)
    film, worst = [], {}
    for i in range(count + 1):
        t = i / moves.FPS
        local, hip, world, miss = body_at(t, run0, toes)
        for k, m in miss.items():
            if m > worst.get(k, (0, 0))[0] and 2.0 < t < 6.4:
                worst[k] = (m, t)
        pose = {k: (hip if k == 'pelvis' else None, M.to_quaternion(), None) for k, M in local.items()}
        if i == count:
            pose = {k: (down if k == 'pelvis' else None, run0[k], None) for k in joints}
        else:
            pose.update(pool_at(t, world, toes))
        for k in ('lidLeft', 'lidRight'):
            pose[k] = (None, None, lid_at(t))
        film.append(pose)
    # A part that is gone waits where it will come up next, so that nothing flies across between two pictures.
    for k in new:
        for i in range(count + 1):
            if k not in film[i]:
                near = next((film[j][k] for j in (i + 1,) if j <= count and k in film[j]), None) or (film[i - 1][k] if i else None) or next(p[k] for p in film if k in p)
                film[i][k] = (near[0], near[1], V((1e-4, 1e-4, 1e-4)) if 0 < i < count else V())
    print('EMERGE farthest from its mark:', {k: f'{m * 100:.1f} cm at {t:.2f} s' for k, (m, t) in worst.items()})
    for k in names:
        node, data, turn_ = nodes[k], nodes[k].animation_data_create(), None
        data.action = bpy.data.actions.new(f'emerge.{k}')
        for i, pose in enumerate(film):
            place_, quat, size = pose[k]
            if place_ is not None:
                node.location = place_
                node.keyframe_insert('location', frame=first + i)
            if quat is not None:
                node.rotation_euler = turn_ = quat.to_euler('XYZ', turn_) if turn_ else quat.to_euler('XYZ')
                node.keyframe_insert('rotation_euler', frame=first + i)
            if size is not None:
                node.scale = size
                node.keyframe_insert('scale', frame=first + i)
        action, slot = data.action, data.action_slot
        line = data.nla_tracks.new()
        line.name = 'emerge'
        strip = line.strips.new('emerge', first, action)
        if slot:
            strip.action_slot = slot
        strip.extrapolation = 'HOLD' if k in new else 'NOTHING'     # the first and last picture of every new part has size 0
        data.action = None
        if k not in new:
            node.rotation_euler, node.location, node.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    scene.timeline_markers.new('emerge', frame=first)
    scene.frame_end = first + count
    stage.frame = scene.frame_end + 10
    print('EMERGE new triangles:', sum(len(p.vertices) - 2 for node in new.values() if node.type == 'MESH' for p in node.data.polygons))


def all_clips(stage):
    moves.seek(stage)
    emerge(stage)


moves.CREATURES['latchkey'] = (all_clips, 'biped')
if os.environ.get('RUN'):            # a sprinting pose, to look for gaps at the joints
    for n, deg in dict(leftArm=-45, rightArm=45, leftForearm=-60, rightForearm=-50, leftLeg=35, rightLeg=-45, leftShin=50, rightShin=45, head=-12).items():
        bpy.data.objects[n].rotation_euler.x = math.radians(deg)
if os.environ.get('LOOK'):          # one large view while working: LOOK=turn,tilt
    turn, tilt = map(float, os.environ['LOOK'].split(','))
    import hotel_kit
    hotel_kit.MODELS = PREVIEWS
else:
    finish('latchkey')