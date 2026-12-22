"""The Rainy Courtyard (door 90): original set pieces, the plan and its checks. Run with

    blender --background --factory-startup --threads 4 --python blender/courtyard.py

Same rules as library.py: pieces at the origin (metres, Z up, front toward -Y, which is +Z in the game), exported to
src/assets/rooms/courtyard.glb. The plan is in game coordinates (x right, y up, the room runs toward -z); d = -z.
"""
import json
import os
import shutil
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *

W, L, H = lib.W, lib.L, lib.H = 30.0, 38.0, 14.0
BRICK, LIME, SLATE, GRANITE = rgb('#6a453d'), rgb('#96938a'), rgb('#465362'), rgb('#7d8286')
MOSS, HEDGE, DEAD, BARK = rgb('#46562c'), rgb('#35542f'), rgb('#8a5426'), rgb('#564a40')
FE, COPPER, GLASS, MURK, PLANK = rgb('#3a4248'), rgb('#4f8072'), rgb('#26374c'), rgb('#12201c'), rgb('#4e3a2c')
WARM = np.array([1, .62, .28])
FC = (0.0, 19.0)  # the fountain


class Court(Piece):
    """A piece that has stood in the rain: blotches, dark streaks, and moss near the ground."""

    def __init__(self, name, mat='stone'):
        super().__init__(name); self.mat = mat

    def build(self, reach=.5, floor=.22, lamps=(), blotch=.35, moss=0.0, streak=0.0):
        for i, (q, t) in enumerate(zip(self.points, self.tones)):
            t = t * (1 + blotch * noise.noise(q * 1.3 + Vector((5, 2, 9))) + blotch * .6 * noise.noise(q * 4.1))
            if streak: t = t * (1 - streak * max(0, noise.noise(Vector((q.x * 2.7, q.y * 2.7, q.z * .22)))) * 1.6)
            if moss:
                k = max(0, min(1, (1 - q.z / moss) * .8 + .5 * noise.noise(q * 1.9)))
                t = t * (1 - k * .75) + MOSS * k * .75
            self.tones[i] = np.clip(t, 0, 1)
        return super().build(reach, floor, lamps)

    def sheet(self, xs, zs, y, tone, hole=lambda x, z: False):
        """An upright wall of shared points with openings."""
        at = {}
        def spot(i, j):
            if (i, j) not in at: at[i, j] = self.add([(xs[i], y, zs[j])], [tone])
            return at[i, j]
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                if not hole((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2):
                    self.tie([spot(i, j), spot(i + 1, j), spot(i + 1, j + 1), spot(i, j + 1)], False)

    def take(self, obj, tone, matrix=Matrix()):
        """Adds a sculpted mesh from the kit and removes the original."""
        mesh = obj.data
        first = self.add([matrix @ v.co for v in mesh.vertices], [tone(v.co) if callable(tone) else tone for v in mesh.vertices])
        for f in mesh.polygons: self.tie([first + i for i in f.vertices])
        bpy.data.objects.remove(obj)

    def leaf(self, at, normal, size, tone, spin):
        n = Vector(normal).normalized(); a = n.orthogonal().normalized(); a = Matrix.Rotation(spin, 3, n) @ a; b = n.cross(a)
        c = Vector(at)
        self.face([c - a * size, c - b * size * .55 + n * size * .25, c + a * size, c + b * size * .55 + n * size * .25], [tone * .7, tone, tone * 1.25, tone], False)


# ---------------------------------------------------------------- the hotel around it
ROWS = (1.2, 5.0, 8.7)  # window sills; every opening is 1.4 x 2.2


def sash(p, x, z, row, seed):
    r = random.Random(seed)
    with p.wall((x, -.30, z)):
        p.sweep(rect(1.4, 2.2, 0, 1.1), [(.16, 0), (.16, .05, 1.0), (.04, .075, 1.35), (0, .03, 1.1), (0, -.20, .5)], LIME)
        p.box((1.95, .13, .2), (0, -.1, .1), LIME * 1.1, 'D')
        for w in (-.75, .75): p.box((.16, .2, .13), (w, -.26, .065), LIME * .8, 'DB')
        if row == 0:
            p.plate([(-.13, 2.3), (.13, 2.3), (.2, 2.72), (-.2, 2.72)], .12, LIME * 1.1)
        elif row == 1:
            p.box((1.86, .1, .17), (0, 2.42, .085), LIME, 'D')
            p.plate([(-1.0, 2.47), (1.0, 2.47), (0, 2.95)], .15, LIME * 1.05)
            p.face([(-.68, 2.53, .155), (.68, 2.53, .155), (0, 2.83, .155)], LIME * .5, False)
        else:
            top = [(.95 * math.cos(a), 2.12 + .36 * math.sin(a)) for a in (math.radians(k) for k in range(15, 166, 30))]
            p.plate([(-.92, 2.2), (.92, 2.2)] + top, .09, LIME)
        p.mat = 'water'
        for i in range(2):
            for j in range(3):
                a, b, t = -.7 + i * .7, j * .7333, GLASS * r.uniform(.45, 1.5)
                p.face([(a, b, -.18), (a + .7, b, -.18), (a + .7, b + .7333, -.18), (a, b + .7333, -.18)], [t * .6, t * .8, t * 1.5, t * 1.1], False)
        p.mat = 'stone'
        p.box((.07, 2.2, .05), (0, 1.1, -.155), LIME * .75, 'DFB')
        for y in (.733, 1.467): p.box((1.4, .06, .04), (0, y, -.155), LIME * .75, 'DLR')


def facade(name, half, cols, door=False):
    """Three storeys: rusticated stone below, brick above, cornice and parapet. 12.5 m high, 0.6 deep."""
    p = Court(name)
    edge = [-half, half] + [c + w for c in cols for w in (-.7, .7)]
    inside = lambda x, z: any(abs(x - c) < .7 for c in cols) and any(s < z < s + 2.2 for s in ROWS[1:])
    p.sheet(sorted(edge), [4.1, 5.0, 6.1, 7.2, 8.0, 8.7, 9.8, 10.9, 11.3], -.30, BRICK, inside)
    low = [c for c in cols if c or not door]
    shut = lambda x, z: (any(abs(x - c) < .7 for c in low) and 1.2 < z < 3.4) or (door and abs(x) < 1.2 and z < 3.5)
    xs = sorted([-half, half] + [c + w for c in low for w in (-.7, .7)] + ([-1.2, 1.2] if door else []))
    p.sheet(xs, [0, 1.2, 2.3, 3.4, 3.5, 4.1] if door else [.4, 1.2, 2.3, 3.4, 4.1], -.30, LIME * .55, shut)
    if door:
        for w in (-1, 1):
            q = [(w * 1.2, -.3, 0), (w * 1.2, 0, 0), (w * 1.2, 0, 3.5), (w * 1.2, -.3, 3.5)]
            p.face(q if w < 0 else q[::-1], LIME * .5)
        p.face([(-1.2, 0, 3.5), (1.2, 0, 3.5), (1.2, -.3, 3.5), (-1.2, -.3, 3.5)][::-1], LIME * .4)
    k = 0
    for c in cols:
        for row, z in enumerate(ROWS):
            if c in low or row: k += 1; sash(p, c, z, row, len(name) * 100 + k)
    runs = [(-half, -1.64), (1.64, half)] if door else [(-half, half)]
    for a, b in runs:
        p.sweep([(a, -.30), (b, -.30)], [(.13, 0, .8), (.13, .42), (.07, .50, 1.4), (0, .53, 1.2)], GRANITE, False)
    # Rusticated blocks.
    spans = [(-half, -.88), (.88, half)] if not door else [(-half, -3.49 - 0), (3.49, half)]
    with p.wall((0, -.30, 0)):
        for j in range(6):
            z = .56 + j * .585
            for i, (a, b) in enumerate(spans if j < 5 else ([(-half, -.42), (.42, half)] if not door else [(-half, -2.7), (-2.65, -1.64), (1.64, 2.65), (2.7, half)])):
                cut = [a, (a + b) / 2 + (.18 if (i + j) % 2 else -.18), b] if b - a > .9 and j < 5 else [a, b]
                for u, v in zip(cut, cut[1:]):
                    if v - u > .1: p.sweep(rect(v - u - .035, .55, (u + v) / 2, z + .29), [(0, 0), (-.03, .05, 1.1)], LIME * (.62 + .22 * ((i * 7 + j * 5 + int(u * 9)) % 5) / 4), cap=1.0)
    # Brick patches where the plaster dust has washed out.
    r = random.Random(len(name) + 3)
    for _ in range(16 if door else 9):
        x, z = r.uniform(-half + .4, half - .4), r.choice((r.uniform(4.5, 4.8), r.uniform(7.95, 8.05), r.uniform(5, 7), r.uniform(8.8, 10.8)))
        if any(abs(x - c) < 1.12 for c in cols) and not 4.4 < z < 4.75: continue
        for u in range(r.randint(1, 3)):
            with p.wall((0, -.30, 0)): p.box((.24, .075, .02), (x + u * .13, z + u * .095, .01), BRICK * r.uniform(.6, 1.7), 'D')
    for x in ([-half + .1, half - .1] + ([-1.3, 1.3] if door else [])):
        w = .36 if abs(x) < half - .2 else .2
        side = '' if w > .3 else 'L' if x < 0 else 'R'
        p.box((w, .1, 6.8), (x, -.35, 7.85), LIME * .8, 'BTD' + side)
        for z in (4.6, 7.75, 11.1): p.box((w + (.08 if w > .3 else .05), .15, .2), (x + (0 if w > .3 else -.025 * (1 if x > 0 else -1)), -.375, z), LIME, 'B' + side)
    line = [(-half, -.30), (half, -.30)]
    p.sweep(line, [(0, 4.12, .6), (.1, 4.16, .9), (.1, 4.27, 1.1), (.16, 4.31, 1.3), (.16, 4.38, 1.4), (0, 4.42, 1.4)], LIME, False)
    p.sweep(line, [(0, 8.12, .6), (.08, 8.16, .9), (.08, 8.27, 1.3), (0, 8.32, 1.4)], LIME, False)
    p.sweep(line, [(0, 11.2, .6), (.05, 11.24, 1.2), (.05, 11.48, .8), (.2, 11.54, .6), (.22, 11.7, 1.2), (.29, 11.78, 1.4), (.29, 11.88, 1.4), (-.06, 11.96, 1.1), (-.06, 12.34), (0, 12.38, 1.3), (0, 12.5, 1.4), (-.29, 12.52, 1.3)], LIME, False)
    n = round(half * 2 / .95)
    for k in range(n):
        x = -half + (k + .5) * 2 * half / n
        p.box((.13, .15, .24), (x, -.42, 11.41), LIME * .9, 'BT')
    if door:
        with p.wall((0, -.26, 0)):
            p.sweep([(-2.3, 12.4), (2.3, 12.4), (0, 13.3)], [(0, 0), (0, .16, 1.3), (-.12, .18, 1.4), (-.16, .06, .8)], LIME, cap=.7)
            with p.moved((0, 0, .06)): keyhole(p, 0, 12.78, .95)
        for w in (-1, 1):
            p.mat = 'iron'
            with p.moved((w * 3.52, -.36, 0)):
                p.pipe(curve([(0, 0, 2.7), (0, -.16, 2.62), (0, -.3, 2.75), (0, -.3, 2.95)], 2), .022, FE, 4)
                lantern(p, 0, -.3, 2.95, .8)
            p.mat = 'stone'
    return p.build(.45, .25, blotch=.3, moss=.9, streak=.35, lamps=[((w * 3.2, -.75, 3.1), WARM, 1.6, 2.2) for w in (-1, 1)] if door else ())


def lantern(p, x, y, z, s=1.0):
    """A six-sided street lantern standing on (x, y, z), 0.62 tall at size 1."""
    old = p.mat
    with p.moved((x, y, z)):
        p.mat = 'glow-lamp'
        p.turn([(.085 * s, .05 * s), (.14 * s, .36 * s)], LIME, 6)
        p.mat = 'iron'
        p.turn([(.0, 0), (.05 * s, 0), (.1 * s, .045 * s, 1.5), (.085 * s, .06 * s)], FE, 6)
        p.turn([(.12 * s, .345 * s, .5), (.19 * s, .36 * s, 1.5), (.1 * s, .47 * s, 1.2), (.05 * s, .5 * s, 1.5), (.055 * s, .55 * s), (0, .64 * s)], FE, 6)
        for k in range(6):
            a = k / 6 * math.tau
            p.pipe([(r * s * math.cos(a), r * s * math.sin(a), h * s) for r, h in ((.095, .05), (.148, .36))], .011 * s, FE, 3)
    p.mat = old


def lit(name, ghost=False):
    """A lamplit room behind a sash: lies in the opening of any window, behind the glazing bars."""
    p = Court(name, 'glow-window')
    with p.wall((0, -.30, 0)):
        p.face([(-.7, 0, -.173), (.7, 0, -.173), (.7, 2.2, -.173), (-.7, 2.2, -.173)], LIME, False)
        p.mat = 'stone'
        for w in (-1, 1):
            edge = [(w * .7, 2.2), (w * .03, 2.2), (w * .08, 1.85), (w * .2, 1.45), (w * .38, 1.12), (w * .54, .94), (w * .50, .84), (w * .46, .5), (w * .44, 0), (w * .7, 0)]
            for (a, b), (c, d) in zip(edge[1:], edge[2:-1]):
                for f, g, t in ((0, .5, .5), (.5, 1, 1.5)):
                    q = [(a + (w * .7 - a) * f, b, -.170), (a + (w * .7 - a) * g, b, -.170), (c + (w * .7 - c) * g, d, -.170), (c + (w * .7 - c) * f, d, -.170)]
                    p.face(q if w < 0 else q[::-1], [WINE * t, WINE * .6, WINE * .4, WINE * t], False)
        p.face([(-.7, 1.98, -.169), (.7, 1.98, -.169), (.7, 2.2, -.169), (-.7, 2.2, -.169)], WINE * .5, False)
        if ghost:  # somebody very tall, with a hand on the glass
            body = [(-.3, 0), (.24, 0), (.2, .6), (.13, .95), (.25, 1.2), (.31, 1.42), (.36, 1.62), (.42, 1.66), (.4, 1.4), (.33, 1.14), (.2, 1.42), (.07, 1.5), (.09, 1.62), (.08, 1.78), (.0, 1.86), (-.09, 1.8), (-.11, 1.64), (-.07, 1.5), (-.24, 1.4), (-.29, 1.1), (-.3, .6)]
            ink = rgb('#0b0a10')
            for tri in ([20, 0, 1, 2], [20, 2, 3, 19], [19, 3, 4, 18], [18, 4, 10, 11], [18, 11, 17, 17], [17, 11, 12, 16], [16, 12, 13, 15], [15, 13, 14, 14], [4, 9, 5, 10], [9, 8, 6, 5], [8, 7, 6, 6]):
                loop = [body[i] for i in dict.fromkeys(tri)]
                if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1])) < 0: loop = loop[::-1]
                p.face([(a - .02, b, -.1685) for a, b in loop], ink, False)
    return p.build(.1, .9, blotch=.1)


def ivy(name, seed, tall):
    """Climbs a 3.8 m bay from the ground, round the windows."""
    r, p = random.Random(seed), Court(name)
    leaves = []
    window = lambda x, z, m: abs(x) < .7 - m and any(s + m < z < s + 2.2 - m for s in ROWS)
    def climb(x, z, top, thick, side, deep):
        pts, a = [], 0
        while z < top:
            pts.append((x, -.36 - .01 * math.sin(z * 5), z))
            a += r.uniform(-.35, .35); a *= .85
            if window(x, z + .4, -.1): a += .5 * (1 if x > 0 else -1)
            x = max(-1.75, min(1.75, x + math.sin(a) * .28)); z += .3
            for _ in range(5 if z < top * .75 else 3):
                leaves.append((x + r.gauss(0, .17), z + r.uniform(-.2, .2)))
            if deep and r.random() < .3 and z > 1: climb(x, z, z + r.uniform(.8, 2.6), thick * .5, r.choice((-1, 1)), deep - 1)
        if len(pts) > 2 and deep == 2: p.pipe(pts[::3] + [pts[-1]], lambda t: thick * (1 - .7 * t), BARK, 3)
    for x, share in ((-1.45, 1), (-1.15, .5), (1.4, .62)): climb(x, 0, tall * share, .045, 1, 2)
    r.shuffle(leaves)
    count = 0
    for x, z in leaves:
        if abs(x) > 1.72 or z < .12 or window(x, z, .12) or count > 365: continue
        count += 1
        out = -.46 if z < .55 else -.37 if z < 4.1 else -.335
        p.leaf((x, out - r.uniform(0, .07) - (.14 if 4.1 < z < 4.45 or 8.1 < z < 8.35 else 0), z), (r.uniform(-.5, .5), -1, r.uniform(-.1, .8)), r.uniform(.13, .21), HEDGE * r.uniform(.55, 1.7) if r.random() < .93 else DEAD * .55, r.uniform(0, 6.3))
    return p.build(.3, .4, blotch=.2)


def drain():
    p = Court('drainpipe', 'iron')
    p.pipe([(0, -.62 + .15, 11.2), (0, -.45, 8.6), (0, -.52, 8.3), (0, -.52, 8.05), (0, -.45, 7.8), (0, -.45, 4.6), (0, -.53, 4.42), (0, -.53, 4.08), (0, -.45, 3.85), (0, -.47, .5), (0, -.62, .18)], .06, FE * 1.2, 6)
    for z in (9.8, 6.9, 5.4, 2.9, 1.2): p.box((.2, .14, .07), (0, -.42, z), FE * 1.5, 'B')
    with p.moved((0, -.45, 10.95)): p.turn([(.06, 0), (.17, .22, 1.3), (.17, .32, 1.5), (.1, .32, .3)], FE * 1.2, 4)
    return p.build(.3, blotch=.5)


def balcony():
    """Under a first-floor window; origin on the boundary at the ground."""
    p = Court('balcony')
    p.sweep([(-1.25, -.4), (-1.25, -1.15), (1.25, -1.15), (1.25, -.4)][::1], [(-.1, 4.44, .5), (0, 4.5, .9), (.05, 4.58, 1.3), (.05, 4.66, 1.4), (-.02, 4.68, 1.3)], LIME, False)
    p.face([(-1.25, -1.15, 4.68), (1.25, -1.15, 4.68), (1.25, -.3, 4.68), (-1.25, -.3, 4.68)], LIME)
    p.face([(-1.15, -1.05, 4.44), (1.15, -1.05, 4.44), (1.15, -.3, 4.44), (-1.15, -.3, 4.44)][::-1], LIME * .5)
    rail = [(-1.2, -.4), (-1.2, -1.1), (1.2, -1.1), (1.2, -.4)]
    for z, t in ((4.78, .016), (5.38, .016), (5.55, .03)): p.pipe([(x, y, z) for x, y in rail], t, FE, 4)
    spots = [(-1.2 + k * .2, -1.1) for k in range(13)] + [(w * 1.2, -1.1 + k * .2) for w in (-1, 1) for k in (1, 2, 3)]
    for i, (x, y) in enumerate(spots):
        p.pipe([(x, y, 4.68), (x, y, 5.55)], .011, FE, 3)
        if i < 13 and i % 2:
            ring = [(x + .085 * math.cos(a), y, 5.08 + .15 * math.sin(a)) for a in (k / 8 * math.tau for k in range(9))]
            p.pipe(ring, .010, FE * 1.4, 3)
    for w in (-1, 1): p.pipe([(w * .95, -.34, 4.42 - .24), (w * .95, -.55, 4.3), (w * .95, -.95, 4.42)], .035, FE, 4)
    return p.build(.4, blotch=.3, streak=.3)


def chimney():
    p = Court('chimney')
    with p.moved((0, -.18, 12.45)):
        p.sweep(rect(1.15, .27), [(.02, 0), (.02, .08, 1.3), (0, .1), (0, .52), (.03, .56, 1.3), (.03, .64, 1.4), (-.06, .66)], BRICK * .9, cap=.5)
        for x in (-.36, 0, .36):
            with p.moved((x, 0, .64)): p.turn([(.1, 0), (.08, .05), (.075, .22), (.1, .24, 1.3), (.1, .28), (.05, .28, .2)], rgb('#8a5a44'), 5)
    return p.build(.3)


def porch():
    """A slate lean-to on iron posts against a facade: shelter for a wardrobe or a chest."""
    p = Court('porch')
    slope = lambda out: 4.06 - (out - .32) * .235
    r = random.Random(7)
    for j in range(6):
        a, b = .32 + j * .34, .32 + (j + 1) * .34 + .05
        for i in range(9):
            x, w = -1.62 + i * .36 + (.09 if j % 2 else 0), .345
            e, drop, t = b + r.uniform(-.03, .02), r.uniform(0, .015), SLATE * r.uniform(.6, 1.35)
            u, v = max(x, -1.6), min(x + w, 1.6)
            q = [(u, -e, slope(e) + .075 - drop), (v, -e, slope(e) + .075), (v, -a, slope(a) + .045), (u, -a, slope(a) + .045)]
            p.face(q, [t * 1.2, t * 1.2, t * .6, t * .6])
            p.face([(u, -e, slope(e) + .045), (v, -e, slope(e) + .045), q[1], q[0]], t * .5)
    p.face([(-1.6, -.32, slope(.32)), (1.6, -.32, slope(.32)), (1.6, -2.4, slope(2.4)), (-1.6, -2.4, slope(2.4))], PLANK * .7)
    for w in (-1, 1):
        q = [(w * 1.6, -.32, slope(.32) - .1), (w * 1.6, -2.42, slope(2.42) - .1), (w * 1.6, -2.42, slope(2.42) + .1), (w * 1.6, -.32, slope(.32) + .1)]
        p.face(q if w < 0 else q[::-1], PLANK * 1.3); p.face([(x - w * .05, y, z) for x, y, z in (q[::-1] if w < 0 else q)], PLANK)
    z = slope(2.4)
    p.box((3.3, .06, .13), (0, -2.42, z + .0), PLANK * 1.4, 'B')
    for i in range(16):  # a cut valance
        x = -1.6 + i * .2
        p.face([(x, -2.43, z - .06), (x + .1, -2.43, z - .06 - .15), (x + .2, -2.43, z - .06)], PLANK * 1.2, False)
        p.face([(x + .2, -2.42, z - .06), (x + .1, -2.42, z - .06 - .15), (x, -2.42, z - .06)], PLANK * .7, False)
    p.mat = 'iron'
    for w in (-1, 1):
        x = w * 1.45
        with p.moved((x, -2.2, 0)):
            p.turn([(.09, 0), (.09, .14, 1.3), (.05, .2), (.06, .32, 1.4), (.038, .4), (.032, 2.9), (.06, 2.95, 1.4), (.04, 3.02), (.07, 3.56, 1.3)], FE, 6)
        p.pipe(curve([(x, -2.2, 2.75), (x - w * .1, -2.2, 3.25), (x - w * .5, -2.2, 3.63)], 2), .02, FE, 4)
        p.pipe(curve([(x, -2.2, 2.75), (x, -1.95, 3.3), (x, -1.2, 3.86)], 2), .02, FE, 4)
        p.pipe([(x, -.30, 3.1), (x, -1.1, 3.88)], .02, FE, 4)
    with p.moved((-1.45, -2.4, 2.35)):
        p.pipe(curve([(0, .18, .4), (0, .05, .85), (0, -.08, .75), (0, -.05, .56)], 2), .014, FE, 3)
        lantern(p, 0, -.05, 0, .85)
    return p.build(.5, .3, blotch=.3, lamps=[((-1.45, -2.3, 2.6), WARM, 1.5, 2.6)])


# ---------------------------------------------------------------- the middle of the garden
def folded(name, mat, rows, folds=9, seed=0, sides=54):
    """Cloth: rings [(z, rx, ry, x, y, depth of the folds)] closed at both ends, for the sculptor's remesh."""
    bm = bmesh.new(); rings = []
    for z, rx, ry, x, y, deep in rows:
        ring = []
        for k in range(sides):
            a = k / sides * math.tau
            f = 1 + deep * (math.sin(folds * a + z * 1.7 + seed) + .5 * math.sin(folds * 1.7 * a - z * 2.3 + 2 * seed))
            ring.append(bm.verts.new((x + rx * f * math.cos(a), y + ry * f * math.sin(a), z)))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(sides): bm.faces.new((low[i], low[(i + 1) % sides], high[(i + 1) % sides], high[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return add(name, bm, mat)


def keeper(faces, key=True):
    """The Keeper of the house: a hooded stone woman, taller than anyone, a keyhole for a face, leaning on a great key."""
    m = MATS['stone']
    robe = [(0, .60, .56, 0, .04, .15), (.12, .55, .50, 0, .03, .16), (.5, .42, .37, 0, .02, .15), (1.0, .31, .26, .01, .02, .12), (1.35, .235, .19, .02, .01, .07), (1.55, .215, .165, .02, 0, .03), (1.8, .26, .18, .01, 0, .02), (1.98, .25, .16, 0, .01, .01), (2.08, .13, .12, 0, 0, 0)]
    parts = [folded('robe', m, robe, 9, 1)]
    parts.append(folded('cloak', m, [(.02, .66, .30, 0, .42, .09), (.5, .50, .22, 0, .30, .09), (1.1, .38, .16, 0, .20, .07), (1.7, .33, .13, 0, .13, .04), (2.05, .22, .12, 0, .10, .02), (2.25, .16, .12, 0, .08, 0)], 8, 4))
    parts.append(ball('hood', m, (0, -.01, 2.30), (.205, .245, .27), 4, (14, 0, 0)))
    parts.append(ball('peak', m, (0, .10, 2.46), (.13, .20, .15), 3, (-35, 0, 0)))
    parts.append(ball('cowl', m, (0, -.01, 2.05), (.25, .2, .1), 3))
    # The hand on the key, and the hand held out to whoever comes in.
    parts.append(tube('arm1', m, curve([(-.22, .0, 1.93), (-.40, -.10, 1.62), (-.44, -.34, 1.62), (-.42, -.44, 1.68)], 6), lambda t: .095 - .035 * t, 10))
    parts.append(folded('sleeve1', m, [(1.08, .05, .11, -.42, -.22, .06), (1.3, .07, .15, -.42, -.24, .08), (1.6, .085, .13, -.42, -.26, .03), (1.72, .05, .06, -.42, -.28, 0)], 7, 2, 30))
    parts.append(tube('arm2', m, curve([(.22, .0, 1.93), (.42, -.12, 1.74), (.50, -.45, 1.72), (.47, -.72, 1.80)], 6), lambda t: .095 - .045 * t, 10))
    parts.append(folded('sleeve2', m, [(1.02, .05, .12, .49, -.34, .06), (1.3, .07, .19, .49, -.38, .08), (1.62, .08, .2, .49, -.40, .03), (1.76, .05, .1, .49, -.40, 0)], 7, 3, 30))
    parts.append(ball('palm', m, (.465, -.78, 1.805), (.05, .075, .026), 3))
    for k in range(4):
        x = .425 + k * .027
        parts.append(tube('finger', m, curve([(x, -.82, 1.81), (x - .005, -.90, 1.835), (x - .01, -.975 + .012 * abs(k - 1.4), 1.80)], 3), lambda t: .017 - .006 * t, 6))
    parts.append(ball('fist', m, (-.42, -.47, 1.70), (.06, .06, .07), 3))
    body = fuse(parts, 'keeper', .026, 2, faces)
    carve(body, [ball('hollow', m, (0, -.215, 2.30), (.142, .15, .195), 3, (10, 0, 0))])
    return body


def statue():
    p = Court('statue')
    stain = lambda q: GRANITE * (1.25 - .45 * max(0, 1 - abs(q.x) / .12) * (q.y < -.05) * (q.z < 2.25))
    p.take(keeper(3100), stain)
    face(p)
    p.pipe([(-.42, -.50, 0), (-.42, -.485, 1.3), (-.42, -.48, 2.52)], .032, GRANITE * 1.1, 7)
    ring = [(-.42 + .15 * math.cos(a), -.48, 2.68 + .17 * math.sin(a)) for a in (k / 14 * math.tau for k in range(15))]
    p.pipe(ring, .034, GRANITE * 1.2, 6)
    for z in (2.42, 2.5):
        with p.moved((-.42, -.48, z)): p.turn([(.03, -.03), (.065, 0, 1.3), (.03, .03)], GRANITE, 7)
    for z, w in ((.12, .24), (.3, .17), (.42, .24)): p.box((w, .05, .08), (-.42 - w / 2, -.50, z), GRANITE * 1.1)
    return p.build(.4, .2, blotch=.3, moss=.7, streak=.5)


def face(p, matrix=Matrix()):
    """A smooth blank oval with a keyhole, deep in the hood."""
    with Within(p, matrix @ Matrix.Translation((0, -.115, 2.30)) @ Matrix.Rotation(math.radians(100), 4, 'X')):
        n = 14
        rim = [(.118 * math.cos(a), .165 * math.sin(a), 0) for a in (k / n * math.tau for k in range(n))]
        mid = [(x * .62, y * .62, .035) for x, y, _ in rim]
        a, b, c = p.add(rim, [LIME * .5] * n), p.add(mid, [LIME * 1.25] * n), p.add([(0, 0, .046)], [LIME * 1.3])
        for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i)); p.tie((b + i, b + (i + 1) % n, c))
        ink = rgb('#050506')
        p.face([(.036 * math.cos(t), .035 + .036 * math.sin(t), .050) for t in (math.radians(k) for k in range(-60, 241, 50))] + [(-.034, -.075, .046), (.034, -.075, .046)], ink, False)
        for x in (-.02, .012): p.face([(x - .006, -.155, .012), (x + .008, -.155, .012), (x + .010, -.07, .048), (x - .008, -.07, .048)], ink * 3, False)


def fountain():
    p = Court('fountain')
    ring = lambda r, n: [(r * math.cos(a), r * math.sin(a)) for a in ((k + .5) / n * math.tau for k in range(n))]
    p.sweep(ring(2.85, 24), [(.26, 0, .8), (.26, .13, 1.1), (.12, .19, 1.3), (.05, .27, .8), (.05, .46, .9), (.17, .53, .7), (.21, .60, 1.2), (.16, .67, 1.4), (-.20, .67, 1.3), (-.24, .61, .9), (-.24, .40, .4)], LIME * .85)
    for k in range(8):
        a = k * 45
        with p.moved(rot=(0, 0, a)):
            p.box((.34, .3, .56), (0, -2.99, .28), LIME * .8, 'BD')
            with p.wall((0, -3.14, 0)): p.sweep(rect(.22, .34, 0, .3), [(0, .02), (-.035, .002, .6)], LIME * .8, cap=1.1)
            if k % 2:
                p.box((.42, .42, .1), (0, -2.86, .71), LIME, 'D')
                with p.moved((0, -2.86, .76)): p.turn([(.12, 0), (.07, .06), (.17, .2, 1.2), (.19, .3), (.13, .42), (.05, .47, 1.3), (.06, .53), (0, .6)], LIME, 8)
    p.mat = 'water'
    disc = ring(2.62, 24)
    p.face([(x, y, .50) for x, y in disc], [MURK * (1 + .9 * noise.noise(Vector((x, y, 0)))) for x, y in disc], False)
    p.mat = 'stone'
    r = random.Random(5)
    for _ in range(9):  # duckweed
        a, q, s = r.uniform(0, 6.3), r.uniform(1.1, 2.35), r.uniform(.12, .42)
        p.face([(q * math.cos(a) + s * r.uniform(.6, 1.1) * math.cos(t), q * math.sin(a) + s * r.uniform(.6, 1.1) * math.sin(t), .506) for t in (k / 9 * math.tau for k in range(9))], MOSS * r.uniform(.8, 1.6), False)
    for _ in range(26):
        a, q = r.uniform(0, 6.3), r.uniform(.9, 2.5)
        p.leaf((q * math.cos(a), q * math.sin(a), .512), (0, 0, 1), r.uniform(.05, .09), DEAD * r.uniform(.6, 1.4), a * 3)
    p.turn([(.78, .45, .6), (.74, .62), (.5, .70, 1.3), (.36, .82), (.3, 1.0), (.38, 1.12, 1.2), (.3, 1.18), (.55, 1.28, .7), (1.05, 1.40, .8), (1.28, 1.55, 1.0), (1.32, 1.62, 1.4), (1.24, 1.66, 1.4), (1.16, 1.60)], LIME * .85, 20, flute=.05)
    p.mat = 'water'; p.face([(1.2 * math.cos(a), 1.2 * math.sin(a), 1.605) for a in (k / 20 * math.tau for k in range(20))], MURK, False); p.mat = 'stone'
    for k in range(17):  # slime and drips where the bowl runs over
        a = k * .37 + r.uniform(-.1, .1)
        c, s = math.cos(a), math.sin(a)
        w = r.uniform(.015, .035)
        p.face([(1.33 * c - w * s, 1.33 * s + w * c, 1.6), (1.31 * c, 1.31 * s, r.uniform(1.12, 1.4)), (1.33 * c + w * s, 1.33 * s - w * c, 1.6)][::-1], [MOSS * .6, MOSS * .25, MOSS * .6], False)
    with p.moved((0, 0, 0)):
        p.sweep(ring(.60, 8), [(.12, 1.58), (.12, 1.72, 1.1), (.02, 1.78, 1.4), (.0, 1.96, .9), (.1, 2.02, 1.3), (.1, 2.10, 1.4)], LIME, cap=1.0)
    return p.build(.6, .2, blotch=.35, moss=.6, streak=.5)


def fallen():
    """Another Keeper, long since toppled from her plinth. The hood has rolled away from the shoulders."""
    p = Court('fallen')
    def slice_(obj, co, no, both=False):
        bm = bmesh.new(); bm.from_mesh(obj.data)
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        if both: bmesh.ops.holes_fill(bm, edges=[e for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)], sides=0)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
    body = keeper(1600)
    head = bpy.data.objects.new('head', body.data.copy()); bpy.context.scene.collection.objects.link(head)
    slice_(body, (0, 0, 1.99), (.25, .1, 1), True); slice_(head, (0, 0, 2.03), (.1, .1, -1), True)
    lie = Matrix.Translation((-1.05, .1, .30)) @ Matrix.Rotation(math.radians(14), 4, 'Z') @ Matrix.Rotation(math.radians(86), 4, 'Y') @ Matrix.Rotation(math.radians(70), 4, 'Z')
    body.data.transform(lie); slice_(body, (0, 0, .005), (0, 0, -1))
    p.take(body, GRANITE * 1.15)
    roll = Matrix.Translation((1.55, -.62, .21)) @ Matrix.Rotation(math.radians(-24), 4, 'Z') @ Matrix.Rotation(math.radians(-62), 4, 'X') @ Matrix.Rotation(math.radians(18), 4, 'Y') @ Matrix.Translation((0, 0, -2.3))
    head.data.transform(roll); slice_(head, (0, 0, .005), (0, 0, -1))
    p.take(head, GRANITE * 1.15); face(p, roll)
    with p.moved((-1.75, .35, 0), (0, 0, 9)):
        p.sweep(rect(1.1, 1.1), [(.1, 0), (.1, .16, 1.2), (0, .24, 1.4), (0, .62), (.06, .68, 1.3), (.06, .78, 1.4)], LIME, cap=.9)
        p.box((.3, .26, .16), (.2, -.1, .84), GRANITE, 'D')
    r = random.Random(2)
    for k in range(9):
        with p.moved((r.uniform(-.9, 1.9), r.uniform(-1.0, .9), .05), (r.uniform(0, 60), r.uniform(0, 60), r.uniform(0, 90))): p.box((r.uniform(.08, .2),) * 3, (0, 0, 0), GRANITE * r.uniform(.8, 1.2))
    return p.build(.5, .2, blotch=.35, moss=.55, streak=.2)


def hedge(name, length, depth, height, seed, radius=0):
    """A clipped hedge gone ragged. With `radius`, a quarter-ring round the origin (at 45 degrees)."""
    r, p = random.Random(seed), Court(name)
    nx, ny, nz = round(length / .31), round(depth / .31), round(height / .31)
    def warp(q):
        if not radius: return q
        a = math.pi / 4 - q.x / radius
        return Vector(((radius + q.y) * math.cos(a), (radius + q.y) * math.sin(a), q.z))
    def pose(i, j, k):
        q = Vector((-length / 2 + length * i / nx, -depth / 2 + depth * j / ny, height * k / nz))
        out = Vector(((i == nx) - (i == 0), (j == ny) - (j == 0), (k == nz) * 1.0))
        q -= out * (.03 if out.length > 1.1 else 0)
        if k == 0: q -= Vector((out.x, out.y, 0)) * .03; q.z = -.02
        if out.length: q += out.normalized() * (.07 * noise.noise(q * 2.1 + Vector((seed, 0, 0))) + r.uniform(-.055, .055)) * (k > 0)
        return q, out
    at, spots = {}, []
    def point(i, j, k):
        if (i, j, k) not in at:
            q, out = pose(i, j, k)
            t = HEDGE * r.uniform(.55, 1.45) * (.5 + .6 * k / nz) * (1.25 if k == nz else 1)
            if k == 0: t = BARK * .5
            at[i, j, k] = p.add([warp(q)], [t * .72])
            if k > 0: spots.append((q, out))
        return at[i, j, k]
    def quad(cells): p.tie([point(*c) for c in cells])
    for i in range(nx):
        for k in range(nz): quad([(i, 0, k), (i + 1, 0, k), (i + 1, 0, k + 1), (i, 0, k + 1)]); quad([(i + 1, ny, k), (i, ny, k), (i, ny, k + 1), (i + 1, ny, k + 1)])
        for j in range(ny): quad([(i, j, nz), (i + 1, j, nz), (i + 1, j + 1, nz), (i, j + 1, nz)])
    for j in range(ny):
        for k in range(nz): quad([(nx, j, k), (nx, j + 1, k), (nx, j + 1, k + 1), (nx, j, k + 1)]); quad([(0, j + 1, k), (0, j, k), (0, j, k + 1), (0, j + 1, k + 1)])
    for _ in range(int((length + depth) * (height * .8 + .9) * 27.5)):
        q, out = r.choice(spots)
        q = q + Vector((r.uniform(-.16, .16) * (out.x == 0), r.uniform(-.16, .16) * (out.y == 0), r.uniform(-.16, .16) * (out.z == 0))) + out * .012
        n = (out + Vector((r.uniform(-.55, .55), r.uniform(-.55, .55), r.uniform(-.1, .7))))
        if radius:
            a = math.pi / 4 - q.x / radius
            n = Vector((n.x * math.sin(a) + n.y * math.cos(a), -n.x * math.cos(a) + n.y * math.sin(a), n.z))
        p.leaf(warp(q), n, r.uniform(.10, .165), HEDGE * r.uniform(.5, 1.35) * (.62 + .5 * q.z / height) if r.random() < .975 else DEAD * .5, r.uniform(0, 6.3))
    return p.build(.45, .3, blotch=.3)


def topiary():
    """Once a chess queen, now grown into something hooded that seems to watch the path."""
    r, p = random.Random(8), Court('topiary')
    p.sweep(rect(.74, .74), [(0, 0), (0, .3), (.05, .34, 1.3), (.05, .42, 1.4), (-.04, .43)], LIME * .8, cap=.4)
    rows, n, spots = [], 12, []
    for z, rx, ry, y in ((.42, .16, .16, 0), (.55, .42, .40, 0), (.9, .43, .40, 0), (1.25, .33, .30, 0), (1.55, .27, .23, 0), (1.78, .37, .26, -.02), (1.92, .28, .22, -.04), (2.0, .15, .15, -.07), (2.14, .21, .23, -.12), (2.32, .20, .23, -.12), (2.47, .1, .14, -.04), (2.53, .01, .01, 0)):
        ring = [(rx * math.cos(a) * f, y + ry * math.sin(a) * f, z + .02 * f) for a, f in ((k / n * math.tau, r.uniform(.9, 1.1)) for k in range(n))]
        rows.append(p.add(ring, [HEDGE * r.uniform(.55, 1.5) for _ in ring])); spots += [(q, (q[0], q[1] - y, .1)) for q in ring]
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i))
    for _ in range(85):
        q, out = r.choice(spots)
        p.leaf(Vector(q) + Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), r.uniform(-.08, .08))), Vector(out).normalized() + Vector((r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, .7))), r.uniform(.06, .11), HEDGE * r.uniform(.8, 2.0), r.uniform(0, 6.3))
    return p.build(.4, .3, blotch=.4)


def tree(name, seed, tall, lean):
    r, p = random.Random(seed), Court(name)
    def grow(at, way, length, thick, level):
        steps = (8, 5, 3, 2)[level]
        pts = [Vector(at)]
        for k in range(steps):
            way = (way + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.6, .7))) * (.20, .36, .42, .45)[level]).normalized()
            pts.append(pts[-1] + way * length / steps)
        ends = (.5, .4, .35, .15)[level]
        p.pipe(pts, lambda t: thick * (1 - (1 - ends) * t) * (1 + (.9 * max(0, 1 - t * 7) + .12 * math.sin(t * 19) if level == 0 else 0)), BARK * (1 + .18 * level), (8, 5, 3, 3)[level])
        if level == 3: return
        n = (5, 4, 3)[level]
        for k in range(n):
            t = .45 + .55 * (k + r.uniform(.3, 1)) / n if level == 0 else .3 + .7 * (k + r.uniform(.2, 1)) / n
            i = min(steps - 1, int(t * steps)); spot = pts[i].lerp(pts[i + 1], min(1, t * steps - i))
            a = k * 2.4 + r.uniform(-.4, .4)
            side = Vector((math.cos(a), math.sin(a), r.uniform(.1, .7)))
            grow(spot, (way * .25 + side).normalized(), length * r.uniform(.42, .62), thick * (1 - .55 * t) * .55, level + 1)
    grow((0, 0, 0), Vector((lean, -.05, 1)), tall * .62, .27, 0)
    for k in range(6):  # roots
        a = k * 1.05 + .3
        c, s = math.cos(a), math.sin(a)
        p.pipe([(.12 * c, .12 * s, .42), (.38 * c, .38 * s, .12), (.75 * c - .1 * s, .75 * s + .1 * c, .02), (1.0 * c - .25 * s, 1.0 * s + .25 * c, -.02)], lambda t: .13 * (1 - .85 * t), BARK, 5)
    return p.build(.5, .3, blotch=.5, moss=.8)


def lamp():
    p = Court('lamp', 'iron')
    p.sweep(rect(.34, .34), [(.03, 0), (.03, .1, 1.3), (0, .13), (0, .24), (-.05, .28, 1.4)], FE, cap=1.0)
    p.turn([(.11, .26), (.12, .36, 1.4), (.07, .42), (.09, .62), (.1, .74, 1.4), (.055, .8, 1.3), (.05, .86), (.036, 2.35), (.07, 2.4, 1.5), (.036, 2.45), (.034, 2.62), (.06, 2.7, 1.4), (.03, 2.75)], FE, 8)
    for w in (-1, 1):
        p.pipe(curve([(w * .03, 0, 2.1), (w * .2, 0, 2.18), (w * .27, 0, 2.36), (w * .15, 0, 2.42), (w * .13, 0, 2.32)], 3), .013, FE * 1.4, 4)
    lantern(p, 0, 0, 2.74, 1.25)
    return p.build(.3, .35, blotch=.4, lamps=[((0, -.25, 3.0), WARM, .8, 1.4)])


def pavilion():
    """An iron bandstand, 4.9 across and 5.6 high, with a verdigris roof. Open toward its front."""
    p = Court('pavilion')
    R, n = 2.35, 8
    corner = lambda k, r: (r * math.cos(math.radians(22.5 + 45 * k)), r * math.sin(math.radians(22.5 + 45 * k)))
    for k in range(n):  # a worn chequer floor
        for i, (r0, r1) in enumerate(((.0, .8), (.8, 1.6), (1.6, 2.5))):
            a, b, c, d = corner(k, r0), corner(k, r1), corner(k + 1, r1), corner(k + 1, r0)
            m1, m0 = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2), ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2)
            for q, dark in (([a, b, m1, m0], (i + k) % 2), ([m0, m1, c, d], (i + k + 1) % 2)):
                q = q[1:3] + q[:1] if i == 0 else q
                p.face([(x, y, .03) for x, y in q], (SLATE * .45 if dark else LIME * .9), False)
    with p.moved((0, 0, 0)):
        outline = [corner(k, 2.5) for k in range(n)]
    # Roof, seen from above and from below.
    prof = [(2.72, 2.78, .8), (2.75, 2.86, 1.3), (2.45, 3.02), (1.75, 3.24), (1.05, 3.62), (.55, 4.12), (.28, 4.6), (.2, 4.82, 1.3)]
    for k in range(n):
        for (r0, z0, *s0), (r1, z1, *s1) in zip(prof, prof[1:]):
            q = [(*corner(k, r0), z0), (*corner(k + 1, r0), z0), (*corner(k + 1, r1), z1), (*corner(k, r1), z1)]
            t = COPPER * (.72 + .3 * ((k * 3) % 4) / 3) * (s1[0] if s1 else 1)
            p.face(q, [t * 1.1, t * .9, t * .8, t * 1.0])
            if z0 < 3.7 and z0 > 2.8: p.face([(x * .985, y * .985, z - .03) for x, y, z in reversed(q)], COPPER * .4)
        p.face([(*corner(k, 2.72), 2.78), (*corner(k + 1, 2.72), 2.78), (*corner(k + 1, 2.3), 2.78), (*corner(k, 2.3), 2.78)][::-1], FE)
        for a, b in zip([0, .33, .66], [.33, .66, 1]):  # a fretted valance
            u, v = Vector(corner(k, 2.72)).lerp(Vector(corner(k + 1, 2.72)), a), Vector(corner(k, 2.72)).lerp(Vector(corner(k + 1, 2.72)), b)
            m = (u + v) / 2
            tri = [(*u, 2.8), (*m, 2.6), (*v, 2.8)]
            p.face(tri, COPPER * 1.2, False); p.face(tri[::-1], COPPER * .4, False)
    p.mat = 'iron'
    for k in range(n):
        x, y = corner(k, R)
        with p.moved((x, y, 0)): p.turn([(.1, 0), (.1, .1, 1.3), (.055, .16), (.07, .28, 1.4), (.04, .34), (.034, 2.2), (.07, 2.26, 1.5), (.035, 2.32), (.06, 2.78, 1.3)], FE * 1.1, 6)
        p.pipe([(*corner(k, r + .02), z + .03) for r, z, *_ in prof[1:]], lambda t: .035 - .018 * t, COPPER * .8, 4)
        a, b = Vector((*corner(k, R), 0)), Vector((*corner(k + 1, R), 0))
        up = Vector((0, 0, 1))
        for u, v in ((a, b), (b, a)):  # spandrels
            p.pipe(curve([u + up * 2.05, u.lerp(v, .10) + up * 2.42, u.lerp(v, .46) + up * 2.70], 2), .02, FE * 1.2, 4)
            c = u.lerp(v, .13) + up * 2.62
            side = (v - u).normalized()
            p.pipe([c + side * .08 * math.cos(t) + up * .08 * math.sin(t) for t in (j / 6 * math.tau for j in range(7))], .012, FE * 1.5, 3)
        if k in (4, 5, 6): continue  # the open side, toward -Y
        p.pipe([a + up * .98, b + up * .98], .028, FE * 1.2, 5); p.pipe([a + up * .16, b + up * .16], .016, FE, 4); p.pipe([a + up * .8, b + up * .8], .012, FE, 3)
        for j in range(1, 9):
            q = a.lerp(b, j / 9); p.pipe([q + up * .16, q + up * .96], .011, FE, 3)
            if j % 2 == 0:
                side = (b - a).normalized()
                p.pipe([q + side * .07 * math.cos(t) + up * (.5 + .13 * math.sin(t)) for t in (i / 6 * math.tau for i in range(7))], .010, FE * 1.5, 3)
    with p.moved((0, 0, 4.8)): p.turn([(.2, 0), (.26, .05, 1.4), (.08, .12), (.06, .2), (.13, .32, 1.3), (.05, .44), (.02, .5), (0, .8)], FE * 1.5, 8)
    p.pipe([(0, 0, 3.7), (0, 0, 3.0)], .012, FE, 3); lantern(p, 0, 0, 2.38, 1.0)
    return p.build(.6, .28, blotch=.35, lamps=[((0, 0, 2.3), WARM, 1.6, 3.2)])


def bench():
    p = Court('bench')
    p.sweep(rect(1.8, .52), [(-.03, .40, .5), (0, .42, .9), (.02, .46, 1.3), (0, .50, 1.4)], LIME, cap=1.25)
    for w in (-1, 1):
        with p.moved((w * .62 - .07, 0, 0), (90, 0, 90)): p.plate([(-.24, 0), (.24, 0), (.24, .08), (.13, .16), (.12, .28), (.22, .41), (-.22, .41), (-.12, .28), (-.13, .16), (-.24, .08)], .14, LIME * .9, True)
    with p.wall((0, .26, 0)):  # an arched back, cracked across
        back = [(-.9, .5), (.9, .5), (.9, .78), (.72, .84), (.6, .98), (.3, 1.06), (0, 1.1), (-.3, 1.06), (-.6, .98), (-.72, .84), (-.9, .78)]
        p.plate(back, .11, LIME, True)
        p.sweep([(x * .86, .56 + (y - .5) * .8) for x, y in back], [(0, .11), (-.015, .13, 1.4), (-.05, .112, .6)], LIME, cap=.95)
        with p.moved((0, 0, .1)): keyhole(p, 0, .82, .55)
    return p.build(.35, .2, blotch=.35, moss=.4, streak=.4)


def urn():
    r, p = random.Random(12), Court('urn')
    p.sweep(rect(.56, .56), [(.06, 0), (.06, .1, 1.2), (0, .16, 1.4), (0, .58), (.05, .64, 1.3), (.05, .7, 1.4)], LIME * .85, cap=.9)
    p.turn([(.17, .7), (.17, .75, 1.3), (.07, .82), (.08, .9, 1.3), (.24, 1.02), (.33, 1.22, 1.2), (.30, 1.34), (.36, 1.42, 1.5), (.33, 1.46, 1.4), (.27, 1.40, .5)], LIME, 12, flute=.05)
    p.face([(.29 * math.cos(a), .29 * math.sin(a), 1.39) for a in (k / 8 * math.tau for k in range(8))], BARK * .4, False)
    for w in (-1, 1): p.pipe(curve([(w * .3, 0, 1.12), (w * .46, 0, 1.2), (w * .42, 0, 1.38), (w * .32, 0, 1.36)], 2), .026, LIME, 4)
    for k in range(9):
        a, h, o = k * 2.4, r.uniform(.35, .95), r.uniform(.12, .42)
        c, s = math.cos(a), math.sin(a)
        tip = (o * 1.5 * c, o * 1.5 * s, 1.4 + h * .8)
        p.pipe([(.08 * c, .08 * s, 1.38), (o * .7 * c, o * .7 * s, 1.4 + h * .8), (o * 1.15 * c, o * 1.15 * s, 1.4 + h), tip], lambda t: .017 * (1 - .8 * t), DEAD * .5, 3)
        for j in range(2): p.leaf((o * c * (1 + .3 * j), o * s * (1 + .3 * j), 1.4 + h * (.98 - .12 * j)), (c, s, .4), r.uniform(.06, .1), DEAD * r.uniform(.5, 1.2), r.uniform(0, 6))
    return p.build(.3, .25, blotch=.35, moss=.5, streak=.3)


def well():
    p = Court('well')
    ring = lambda r, n: [(r * math.cos(a), r * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    r = random.Random(4)
    for j in range(4):
        for k in range(12):
            a, b = (k + .5 * (j % 2)) / 12 * math.tau + .015, (k + 1 + .5 * (j % 2)) / 12 * math.tau - .015
            z0, z1, t, q = .19 * j, .19 * j + .175, GRANITE * r.uniform(.6, 1.2), .86 + r.uniform(-.02, .03)
            spot = lambda t_, q_, z_: (q_ * math.cos(t_), q_ * math.sin(t_), z_)
            p.face([spot(a, q, z0), spot(b, q, z0), spot(b, q, z1), spot(a, q, z1)], [t * .7, t * .7, t * 1.2, t * 1.2])
    p.turn([(.82, 0, .3), (.82, .74, .3)], GRANITE, 12)
    p.sweep(ring(.80, 12), [(.12, .74, .7), (.14, .78, 1.2), (.12, .86, 1.4), (-.16, .86, 1.3), (-.18, .8, .8), (-.18, .2, .25)], GRANITE)
    p.mat = 'water'; p.face([(x, y, .3) for x, y in ring(.63, 12)], MURK * .7, False); p.mat = 'stone'
    for w in (-1, 1):
        p.box((.12, .12, 2.1), (w * .95, 0, 1.05), PLANK, 'BTD'[1:])
        p.pipe([(w * .95, 0, 1.6), (w * .7, 0, 2.05)], .035, PLANK, 4)
        for i in range(6):  # shingles
            for j in range(3):
                x, up = -1.2 + i * .4 + .05 * (j % 2), 2.02 + j * .17
                y0, y1 = w * (.66 - j * .22), w * (.40 - j * .22 + .0)
                t = SLATE * r.uniform(.6, 1.3)
                q = [(x, y0, up - .01), (x + .385, y0, up), (x + .385, y1, up + .2), (x, y1, up + .19)]
                p.face(q if w < 0 else q[::-1], [t * 1.2, t * 1.2, t * .7, t * .7])
                if j == 0: p.face([(a, b * .98, c - .03) for a, b, c in (q[::-1] if w < 0 else q)], PLANK * .5)
        tri = [(w * 1.18, -.62, 2.02), (w * 1.18, .62, 2.02), (w * 1.18, 0, 2.5)]
        p.face(tri if w > 0 else tri[::-1], PLANK * 1.2);
    p.pipe([(-1.05, 0, 1.55), (1.15, 0, 1.55), (1.15, 0, 1.3), (1.32, 0, 1.3)], .025, FE, 5)
    with p.moved((-.3, 0, 1.55), (0, 90, 0)): p.turn([(.09, 0), (.09, .5)], DEAD * .7, 7)
    p.pipe([(.1, -.08, 1.5), (.1, -.08, 1.12)], .01, DEAD, 3)
    with p.moved((.1, -.08, .9)): p.turn([(0, 0), (.09, 0), (.12, .2, 1.3), (.1, .2, .3), (.08, .05, .2)], FE * 1.3, 8)
    return p.build(.4, .22, blotch=.35, moss=.6)


def railing():
    """2.2 m of spearhead railing, pushed over by roots."""
    r, p = random.Random(3), Court('railing', 'iron')
    with p.moved(rot=(9, 0, 0)):
        for z in (.2, .92): p.pipe([(-1.1, 0, z + .03), (-.3, 0, z), (.5, .02, z - .03), (1.1, 0, z + .02)], .018, FE, 4)
        for k in range(12):
            if k == 8: continue
            x, bend = -1.05 + k * .19, r.uniform(-.03, .03) + (.13 if k in (5, 6) else 0)
            p.pipe([(x, 0, 0), (x + bend * .3, 0, .6), (x + bend, 0, 1.1)], .013, FE, 4)
            c = x + bend
            for q in ([(c - .035, 0, 1.12), (c, -.012, 1.05), (c + .035, 0, 1.12), (c, 0, 1.28)], [(c + .035, 0, 1.12), (c, .012, 1.05), (c - .035, 0, 1.12), (c, 0, 1.28)]): p.face(q, FE * 1.6, False)
        for x in (-1.1, 1.1):
            with p.moved((x, 0, 0)): p.turn([(.035, 0), (.03, 1.2), (.055, 1.24, 1.5), (.03, 1.3), (0, 1.42)], FE, 5)
    return p.build(.25, .4, blotch=.5)


def tuft():
    r, p = random.Random(6), Court('tuft')
    for k in range(11):
        a, h, o = k * 2.4, r.uniform(.16, .4), r.uniform(.05, .22)
        c, s, t = math.cos(a), math.sin(a), (HEDGE * 1.3 if k % 4 else DEAD * .45) * r.uniform(.7, 1.3)
        x, y = .09 * c * (k % 4), .09 * s * (k % 4)
        q = [(x - .022 * s, y + .022 * c, 0), (x + .022 * s, y - .022 * c, 0), (x + o * c, y + o * s, h)]
        p.face(q, [t * .3, t * .3, t * 1.3], False); p.face(q[::-1], [t * .3, t * .3, t * 1.3], False)
    return p.build(.1, .6, blotch=.1)


def litter():
    r, p = random.Random(16), Court('leaves')
    for _ in range(46):
        a, q = r.uniform(0, 6.3), abs(r.gauss(0, .75))
        p.leaf((q * math.cos(a) * 1.3, q * math.sin(a), .036 + r.uniform(0, .012)), (r.uniform(-.25, .25), r.uniform(-.25, .25), 1), r.uniform(.05, .1), (DEAD if r.random() < .6 else rgb('#5a3524')) * r.uniform(.6, 1.5), r.uniform(0, 6.3))
    return p.build(.1, .8, blotch=.1)


# ---------------------------------------------------------------- sky and ground (both in room coordinates)
MOON = Vector((4.6, 30.0, 12.95))
EYE = Vector((0, 8, 1.7))


def sky():
    p = Court('sky', 'glow-sky')
    axis = lambda a, b, n: [a + .02, a + .05, a + .6] + [a + .6 + (b - a - 1.2) * k / n for k in range(1, n)] + [b - .6, b - .05, b - .02]
    xs, ys = axis(-15, 15, 27), axis(0, 38, 34)
    n, m = len(xs), len(ys)
    toward = (MOON - EYE).normalized()
    def colour(q):
        d = (q - EYE).normalized()
        w = Vector((d.x * 2.4, d.y * 1.6, d.z * 3.4))
        w += Vector((noise.noise(w * 1.7), noise.noise(w * 1.7 + Vector((7, 0, 0))), 0)) * .45
        thick = max(0, min(1, .5 + .85 * noise.fractal(w * 1.5 + Vector((3.3, 1, 0)), 1.0, 2.0, 5)))
        near = math.exp(-(d.angle(toward) / .30) ** 2)
        rim = math.exp(-((thick - .48) / .15) ** 2)
        base = np.array([.007, .011, .024]) * (1 - thick) + np.array([.030, .038, .058]) * thick
        return base * (.7 + 1.0 * noise.noise(w * 4) * .5) + np.array([.018, .024, .036]) * rim + np.array([.30, .37, .50]) * near * (.18 + .75 * (1 - thick) + .5 * rim)
    ids = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            z = (12.0, 13.3, 13.85, 13.96)[min(i, n - 1 - i, j, m - 1 - j, 3)]
            ids[i, j] = p.add([(x, y, z)], [np.clip(colour(Vector((x, y, z))), 0, 1)], False)
    for i in range(n - 1):
        for j in range(m - 1): p.tie((ids[i, j], ids[i, j + 1], ids[i + 1, j + 1], ids[i + 1, j]))
    look = (EYE - MOON).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    with Within(p, Matrix.Translation(MOON) @ look):
        p.mat = 'glow-moon'
        p.face([(.62 * math.cos(a), .62 * math.sin(a), 0) for a in (k / 28 * math.tau for k in range(28))], LIME, False)
        p.mat = 'glow-sky'
        for x, y, z, w, h, s in ((-.25, -.5, .06, .95, .34, 3), (.3, .02, .05, .72, .07, 5), (-.3, .3, .05, .5, .05, 9)):  # cloud across its face, in the colours of the sky around it
            r, k = random.Random(s), 22
            edge = [(x + w * math.cos(a) * (1 + .08 * r.uniform(-1, 1)), y + h * math.sin(a) * r.uniform(.6, 1.25)) for a in (i / k * math.tau for i in range(k))]
            first = p.add([(a, b, z) for a, b in edge], [np.clip(colour(MOON + (look.to_3x3() @ Vector((a, b, z)))) * (1.15 if b > y else .95), 0, 1) for a, b in edge], False)
            c = p.add([(x, y - h * .1, z)], [np.clip(colour(MOON) * .62, 0, 1)], False)
            for i in range(k): p.tie((first + i, first + (i + 1) % k, c))
    return Piece.build(p, .1)


def way(x, d):
    """Where flagstones lie: 1 on the lamp-lit way, less on the side paths, 0 on the grass."""
    r = math.hypot(x - FC[0], d - FC[1])
    if 3.0 < r < 6.35: return 1.0
    if abs(x) < 1.75 and (d < 13.5 or d > 24.5): return 1.0
    if abs(d - 19) < 1.15 and 6 < abs(x) < 8.7: return .92
    if (1.7 < d < 3.3 or 34.7 < d < 36.3) and abs(x) < 12.6: return .72
    if 12.2 < abs(x) < 13.9 and 2 < d < 36: return .5
    return 0.0


def ground(solid, glows):
    p = Court('ground')
    nx, ny = 38, 48
    def shade(x, d):
        """Dark at the foot of things, warm under the lamps."""
        near = min((math.hypot(max(b['minX'] - x, 0, x - b['maxX']), max(b['minZ'] + d, 0, -d - b['maxZ'])) for b in solid), default=9)
        dark = .42 + .58 * min(1, near / .8) ** .7
        warm = sum(max(0, 1 - math.hypot(x - a, d - b) / 3.4) ** 2 for a, b in glows)
        return dark, warm
    ids = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, d = -15 + 30 * i / nx, 38 * j / ny
            q = Vector((x, d, 0))
            g, w = .5 + .5 * noise.fractal(q * .45, 1, 2, 4), way(x, d)
            t = MOSS * .75 * g + rgb('#3f3a26') * .6 * (1 - g)
            t = t * (1 - .6 * w) + rgb('#2a2620') * .6 * w
            dark, warm = shade(x, d)
            ids.append(p.add([(x, d, 0)], [np.clip(t * (dark * (1 + .5 * noise.noise(q * 2.3))) * (1 + warm * WARM * 1.4), 0, 1)], False))
    for i in range(nx):
        for j in range(ny): a = i * (ny + 1) + j; p.tie((ids[a], ids[a + ny + 1], ids[a + ny + 2], ids[a + 1]))
    r = random.Random(21)
    def slab(corners):
        cx, cd = sum(c[0] for c in corners) / 4, sum(c[1] for c in corners) / 4
        if abs(cx) > 14.3 or not .15 < cd < 37.85 or min(math.hypot(a + 10, b - 19) for a, b in corners) < 2.5: return
        dark, warm = shade(cx, cd)
        t = SLATE * r.uniform(.62, 1.25)
        if r.random() < .16: t = t * .6 + MOSS * .5
        t = np.clip(t * dark * (1 + warm * WARM * 1.2), 0, 1)
        z = r.uniform(.016, .027)
        p.face([(a, b, z + r.uniform(-.003, .003)) for a, b in corners], [t * r.uniform(.75, 1.2) for _ in corners], False)
    p.mat = 'wet'
    wob = lambda s=.035: r.uniform(-s, s)
    d = .12
    while d < 37.9:
        deep, x = r.uniform(.5, .78), -14.2 + r.uniform(0, .4)
        while x < 14.3:
            wide = r.uniform(.55, 1.05)
            cx, cd = x + wide / 2, d + deep / 2
            w = way(cx, cd)
            if w and math.hypot(cx, cd - 19) > 6.45 and r.random() < w * (.97 if abs(cx) < 1.4 else .86): slab([(x + .02 + wob(), d + .02 + wob()), (x + wide - .02 + wob(), d + .02 + wob()), (x + wide - .02 + wob(), d + deep - .02 + wob()), (x + .02 + wob(), d + deep - .02 + wob())])
            x += wide
        d += deep
    for i, (r0, r1) in enumerate(((3.12, 3.7), (3.7, 4.35), (4.35, 5.0), (5.0, 5.7), (5.7, 6.4))):
        n = round(math.tau * (r0 + r1) / 2 / .84)
        for k in range(n):
            if i == 4 and r.random() < .18: continue
            a, b = (k + .5 * (i % 2)) / n * math.tau + .006, (k + 1 + .5 * (i % 2)) / n * math.tau - .006
            slab([(q * math.cos(t), 19 - q * math.sin(t)) for q, t in ((r0 + .02 + wob(.02), a), (r1 - .02 + wob(.02), a), (r1 - .02 + wob(.02), b), (r0 + .02 + wob(.02), b))][::-1])
    p.mat = 'water'
    for x, d, s in ((1.0, 6.4, .75), (-1.1, 9.7, .5), (-4.7, 17.3, .85), (3.6, 23.3, .8), (.7, 28.6, .9), (-.9, 32.4, .55), (4.9, 19.6, .6), (7.9, 2.6, .7), (-7.4, 35.4, .8), (12.9, 11.5, .7), (-5.0, 9.0, .6), (-12.9, 32.5, .8)):
        edge = [(s * r.uniform(.72, 1.15) * math.cos(a) * 1.3, s * r.uniform(.72, 1.1) * math.sin(a)) for a in (k / 14 * math.tau for k in range(14))]
        first = p.add([(x + a, d + b, .029) for a, b in edge], [GLASS * .55] * 14, False); c = p.add([(x, d, .029)], [GLASS * 1.25], False)
        for i in range(14): p.tie((first + i, first + (i + 1) % 14, c))
        for _ in range(2):  # rain rings
            u, v, q = x + r.uniform(-.4, .4) * s, d + r.uniform(-.4, .4) * s, r.uniform(.08, .2)
            for i in range(8):
                a, b = i / 8 * math.tau, (i + 1) / 8 * math.tau
                p.face([(u + e * math.cos(t), v + e * math.sin(t), .0305) for e, t in ((q, a), (q, b), (q * .86, b), (q * .86, a))], GLASS * 2.6, False)
    p.mat = 'stone'
    for x, d in ((1.9, 14.0), (-13.4, 21.8)):  # iron drains
        p.face([(x - .3, d - .3, .031), (x + .3, d - .3, .031), (x + .3, d + .3, .031), (x - .3, d + .3, .031)], FE * 1.3, False)
        for k in range(5): p.face([(x - .23 + k * .1, d - .22, .0325), (x - .18 + k * .1, d - .22, .0325), (x - .18 + k * .1, d + .22, .0325), (x - .23 + k * .1, d + .22, .0325)], rgb('#030405'), False)
    obj = Piece.build(p, .1)
    flip = [f.index for f in obj.data.polygons if f.normal.z < 0]
    assert not flip, f'{len(flip)} ground faces look down'
    return obj


# ---------------------------------------------------------------- the plan, in game coordinates (d = distance from the entrance)
def slices(r, half, a0, a1, n):
    """Boxes along an arc, in the local frame of a piece (x, front z)."""
    out = []
    for k in range(n):
        ts = [math.radians(a0 + (a1 - a0) * (k + u) / n) for u in (0, .5, 1)]
        pts = [(q * math.cos(t), -q * math.sin(t)) for q in (r - half, r + half) for t in ts]
        xs, zs = zip(*pts); out.append((min(xs), max(xs), min(zs), max(zs)))
    return out


rail = lambda k: [(x - .07, x + .07, -y - .07, -y + .07) for t in ((0, .25, .5, .75) if k in (0, 2) else (0,)) for a in [math.radians(22.5 + 45 * k)] for b in [math.radians(67.5 + 45 * k)] for x, y in [(2.35 * (math.cos(a) * (1 - t) + math.cos(b) * t), 2.35 * (math.sin(a) * (1 - t) + math.sin(b) * t))]]
FEET = {'fountain': [(-3.05, 3.05, -.9, .9), (-2.8, 2.8, -1.7, -.9), (-2.8, 2.8, .9, 1.7), (-2.15, 2.15, -2.45, -1.7), (-2.15, 2.15, 1.7, 2.45), (-1.2, 1.2, -3.05, -2.45), (-1.2, 1.2, 2.45, 3.05)],
        'hedge_low': [(-1.5, 1.5, -.45, .45)], 'hedge_tall': [(-1.5, 1.5, -.45, .45)], 'hedge_ring': slices(7.0, .42, 24, 66, 7), 'topiary': [(-.42, .42, -.42, .42)],
        'tree_a': [(-.4, .4, -.4, .4)], 'tree_b': [(-.4, .4, -.4, .4)], 'lamp': [(-.2, .2, -.2, .2)], 'bench': [(-.92, .92, -.28, .28)], 'urn': [(-.36, .36, -.36, .36)], 'well': [(-1.02, 1.02, -.92, .92)],
        'fallen': [(-2.4, -1.05, -1.05, .35), (-1.05, 1.0, -.6, .5), (1.2, 1.9, .3, .95)], 'railing': [(-1.12, 1.12, -.25, .06)],
        'porch': [(-1.55, -1.35, 2.1, 2.3), (1.35, 1.55, 2.1, 2.3)],
        'pavilion': [b for k in (0, 1, 2, 3, 7) for b in rail(k)] + [b for k in (4, 5, 6) for b in rail(k)[:1]] + [(-2.24, -2.10, -.9, .9), (2.10, 2.24, -.9, .9), (-.9, .9, -2.24, -2.10)]}


def plan():
    placed, solid, owner = [], [], []

    def put(piece, x, d, turn=0, y=0.0):
        a = math.radians(turn)
        placed.append({'piece': piece, 'x': round(x, 3), 'y': y, 'z': round(-d, 3), 'rotY': round(a, 5)})
        for x0, x1, z0, z1 in FEET.get(piece, ()):
            spots = [(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)]
            xs, zs = zip(*spots)
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)}); owner.append(len(placed))

    for box in ((-15, -14.5, -38, 0), (14.5, 15, -38, 0), (-14.5, -1.8, -.5, 0), (1.8, 14.5, -.5, 0), (-14.5, -1.8, -38, -37.5), (1.8, 14.5, -38, -37.5)):
        solid.append(dict(zip(('minX', 'maxX', 'minZ', 'maxZ'), box))); owner.append(0)

    side = lambda s, k: {'L': (-15, 1.9 + 3.8 * k, 90), 'R': (15, 1.9 + 3.8 * k, -90), 'N': (k, 38, 0), 'S': (k, 0, 180)}[s]
    ends = (-13.1, -9.3, -5.5, 5.5, 9.3, 13.1)
    for s, ks in (('L', range(10)), ('R', range(10)), ('N', ends), ('S', ends)):
        for k in ks: put('bay', *side(s, k))
    put('doorbay', 0, 38); put('doorbay', 0, 0, 180)
    for s, k, row in (('L', 1, 1), ('L', 4, 2), ('L', 7, 1), ('L', 8, 0), ('R', 0, 2), ('R', 3, 1), ('R', 5, 1), ('R', 8, 2), ('N', -5.5, 2), ('N', 0, 1), ('N', 9.3, 1), ('S', -5.5, 1), ('S', 9.3, 2), ('S', 2.6, 1), ('R', 4, 0)): put('lit', *side(s, k), ROWS[row])
    for s, k, row in (('N', 5.5, 1), ('L', 5, 1), ('S', -9.3, 2)): put('lit_figure', *side(s, k), ROWS[row])
    for s, k in (('N', 0), ('S', 0), ('L', 5), ('R', 3), ('N', 9.3)): put('balcony', *side(s, k))
    for s, k in (('L', 0), ('L', 6), ('R', 8), ('N', 5.5), ('S', -9.3)): put('ivy_a', *side(s, k))
    for s, k in (('L', 8), ('R', 2), ('R', 5), ('N', -13.1), ('S', 5.5)): put('ivy_b', *side(s, k))
    for s, k in (('L', 1.5), ('L', 4.5), ('L', 8.5), ('R', 3.5), ('R', 7.5), ('N', -7.4), ('N', 11.2), ('S', 7.4), ('S', -7.4)): put('drainpipe', *side(s, k))
    for s, k in (('L', 1.5), ('L', 5), ('L', 8), ('R', 1), ('R', 4.5), ('R', 8), ('N', -9.3), ('N', 9.3), ('S', -11), ('S', 9.3)): put('chimney', *side(s, k))
    wardrobes, dressers = [], []
    for s, k, kind in (('L', 2, wardrobes), ('R', 6, wardrobes), ('N', -9.3, wardrobes), ('R', 1, dressers)):
        x, d, turn = side(s, k); put('porch', x, d, turn)
        a, out = math.radians(turn), 1.24 if kind is wardrobes else 1.1
        kind.append({'x': round(x + math.sin(a) * out, 3), 'z': round(-d + math.cos(a) * out, 3), 'rotY': round(a, 5)})

    put('ground', 0, 0); put('sky', 0, 0)
    put('fountain', *FC); put('statue', *FC, 0, 2.1)
    for k in range(4): put('hedge_ring', *FC, 90 * k)
    # The lamp-lit way.
    for w in (-1, 1):
        for d in (5.62, 8.62, 29.38, 32.38): put('hedge_low', w * 2.65, d, 90)
        for d in (3.74, 34.26): put('lamp', w * 2.65, d, 90)
        for d in (.94, 37.06): put('urn', w * 2.75, d)
        for v in (-1, 1): put('lamp', w * 4.1, 19 + v * 4.1, 45 * w * v)
    # Garden rooms.
    put('hedge_tall', -6.9, 7.0); put('hedge_tall', -9.9, 7.0); put('hedge_tall', -9.6, 13.2); put('bench', -8.4, 7.92, 180); put('tree_a', -6.4, 11.2, 40)
    put('hedge_tall', 6.9, 5.6, 90); put('hedge_tall', 9.2, 9.6); put('well', 10.6, 12.6, 25 * 0); put('tree_b', 6.6, 10.9, 200)
    put('pavilion', -10.0, 19, 90); dressers.append({'x': -11.3, 'z': -19.0, 'rotY': round(math.pi / 2, 5)})
    put('fallen', 10.4, 18.2, 0); put('tree_a', 11.8, 21.4, 180); put('bench', 8.6, 21.9, 0); put('railing', 8.7, 16.2, 0); put('railing', 10.98, 16.3, 180)
    put('hedge_tall', -6.9, 31.0); put('hedge_tall', -9.9, 31.0); put('hedge_tall', -9.6, 24.8); put('tree_b', -6.8, 27.6, 80); put('bench', -8.4, 30.08, 0)
    put('hedge_tall', 7.0, 31.6, 90); put('hedge_tall', 10.0, 28.4); put('tree_a', 10.8, 31.6, 140); put('railing', 9.4, 34.0, 90)
    for x, d, turn in ((-5.6, 4.1, 150), (11.25, 9.6, 180), (-11.8, 28.2, 60), (6.0, 27.0, 300), (11.6, 34.6, -45), (-5.9, 32.0, 0)): put('topiary', x, d, turn)
    lamps = [(-12.05, 4.4), (8.0, 14.6), (-12.05, 34.2), (12.0, 30.3)]
    for x, d in lamps: put('lamp', x, d)
    r = random.Random(33)
    boxes = solid + [box_of(s, 1.0, .65) for s in wardrobes] + [box_of(s, 1.1, .53) for s in dressers]
    n = 0
    while n < 150:  # grass along the feet of things, not on the paths
        x, d = r.uniform(-14.2, 14.2), r.uniform(.8, 37.2)
        near = float(clearance(x, -d, boxes))
        if .05 < near < .5 and way(x, d) < .6 and math.hypot(x + 10, d - 19) > 2.6 and (abs(x) > 2 or 4 < d < 34): put('tuft', x, d, r.randrange(0, 360, 15)); n += 1
    for x, d, t in ((-2.0, 7.4, 0), (1.7, 11.0, 90), (-5.6, 15.4, 30), (5.2, 21.6, 70), (-6.4, 12.4, 200), (7.4, 11.8, 10), (12.0, 22.2, 60), (-1.6, 26.4, 0), (1.9, 31.2, 100), (-7.4, 28.8, 40), (10.4, 32.9, 0), (-12.9, 12.4, 90), (12.4, 27.6, 0), (-8.0, 3.0, 0)): put('leaves', x, d, t)
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (0, 3.6, 3.3, '#ffb060', 1.3, 15), (-4.1, 14.9, 3.1, '#ffb060', 1.2, 14), (4.1, 14.9, 3.1, '#ffb060', 1.2, 14), (-4.1, 23.1, 3.1, '#ffb060', 1.2, 14), (4.1, 23.1, 3.1, '#ffb060', 1.2, 14),
        (0, 34.4, 3.3, '#ffb060', 1.4, 15), (-10.0, 19, 2.3, '#ffa850', 1.0, 11), (3, 20, 11.8, '#8fa9ff', 1.0, 34))]
    glows = [(p['x'], -p['z']) for p in placed if p['piece'] == 'lamp'] + [(-10.0, 19)] + [(w * 3.4, d) for w in (-1, 1) for d in (.9, 37.1)]
    return placed, solid, owner, boxes, wardrobes, dressers, lights, glows


def check(placed, solid, owner, boxes, wardrobes, dressers, lights):
    room = grid(boxes)
    free = room >= .4
    seen = flood(free, cell(0, -1))
    def reached(x, z, map_=None):
        i, j = cell(x, z)
        return bool((seen if map_ is None else map_)[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(w['x'] + math.sin(w['rotY']) * 1.25, w['z'] + math.cos(w['rotY']) * 1.25) for w in wardrobes + dressers]
    report = {'exit reached': reached(0, -37), 'wardrobe and dresser fronts reached': f'{sum(reached(*f) for f in fronts)}/{len(fronts)}'}
    ways = {}
    xs = np.arange(-W / 2, W / 2 + .01, STEP)
    ds = np.arange(0, L + .01, STEP)
    for name, keep in (('left', xs < 0), ('right', xs > 0)):
        only = free.copy(); only[np.ix_(~keep, (ds > 13) & (ds < 25))] = False
        only[np.ix_(np.abs(xs) > 6.4, (ds > 13) & (ds < 25))] = False  # stay on the ring
        ways[name] = reached(0, -37, flood(only, cell(0, -1)))
    report['ways round the fountain'] = ways
    # The lamp-lit way must keep 2.2 m: entrance, ring, exit with 1.1 m to each side (less half a grid step).
    wide = flood(room >= .99, cell(0, -2))
    report['exit by 2.2 m wide paths'] = bool(wide[cell(0, -36)])
    spots = np.argwhere(wide)
    away, at = max((float(np.hypot(*(spots - c).T).min()) * STEP, spot_of(c)) for c in np.argwhere(seen)[::3])
    report['farthest from a 2.2 m path'] = (round(away, 2), at)
    # Dead ends: block a 1.6 m disc anywhere, and see how deep the part is that is cut off.
    small = seen[::2, ::2]
    cells = [tuple(c) for c in np.argwhere(small)]
    worst = (0, None)
    for c in cells[::4]:
        i, j = np.ogrid[:small.shape[0], :small.shape[1]]
        disc = np.hypot(i - c[0], j - c[1]) * .5 <= 1.3
        start_at = (30, 2) if not disc[30, 2] else (30, 74)
        rest = flood(small & ~disc, start_at)
        lost = np.argwhere(small & ~disc & ~rest)
        if len(lost):
            deep = float(np.hypot(*(lost - np.array(c)).T).max()) * .5
            if deep > worst[0]: worst = (deep, (round(c[0] * .5 - 15, 1), c[1] * .5))
    report['deepest dead end m'] = (round(worst[0], 2), worst[1])
    report['unreached free cells'] = int((free & ~seen).sum())
    report['colliders in the doorways'] = sum(b['minX'] < 1.8 and b['maxX'] > -1.8 and (b['maxZ'] > -4 or b['minZ'] < -34) for b in boxes)
    ids = owner + [-1 - i for i in range(len(boxes) - len(owner))]
    clash = [(a, b) for i, a in enumerate(boxes) for j, b in enumerate(boxes) if j > i and ids[i] != ids[j] and min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .02 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .02]
    report['footprints overlapping'] = len(clash)
    print('CHECK', json.dumps(report))
    good = report['exit reached'] and all(ways.values()) and all(reached(*f) for f in fronts) and report['exit by 2.2 m wide paths'] and worst[0] <= 5 and not report['colliders in the doorways'] and not clash
    for f in fronts:
        if not reached(*f): print('NOT REACHED', f)
    for pair in clash[:8]: print('CLASH', pair)
    return good


def unlit(path_, name):
    """Marks one material as unlit (KHR_materials_unlit), so the sky shows its painted colours and no lamp lights it."""
    raw = open(path_, 'rb').read()
    size = struct.unpack('<I', raw[12:16])[0]
    head = json.loads(raw[20:20 + size])
    for m in head['materials']:
        if m['name'] == name:
            m.pop('emissiveFactor', None)
            m['pbrMetallicRoughness'] = {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 1}
            m['extensions'] = {'KHR_materials_unlit': {}}
    head['extensionsUsed'] = sorted(set(head.get('extensionsUsed', [])) | {'KHR_materials_unlit'})
    text = json.dumps(head, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    rest = raw[20 + size:]
    with open(path_, 'wb') as f: f.write(raw[:8] + struct.pack('<I', 20 + len(text) + len(rest)) + struct.pack('<I', len(text)) + raw[16:20] + text + rest)


def main():
    start(90)
    placed, solid, owner, boxes, wardrobes, dressers, lights, glows = plan()
    os.makedirs(ROOMS, exist_ok=True)
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'lights': lights}
    good = check(placed, solid, owner, boxes, wardrobes, dressers, lights)
    white = '#ffffff'
    global MATS
    MATS = lib.MATS = {'stone': material('stone', white, .85), 'wet': material('wet', white, .3), 'water': material('water', white, .08), 'iron': material('iron', white, .42, .35),
                       'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070'), 'glow-window': material('glow-window', '#a8642c', .6, emit='#a86a30'),
                       'glow-sky': material('glow-sky', white, 1.0, emit='#0c1220'), 'glow-moon': material('glow-moon', '#c8d6ee', .6, emit='#a9bce0')}
    pieces = [facade('bay', 1.9, [0]), facade('doorbay', 3.6, [-2.6, 0, 2.6], True), lit('lit'), lit('lit_figure', True), ivy('ivy_a', 4, 9.6), ivy('ivy_b', 15, 6.4), drain(), balcony(), chimney(), porch(),
              fountain(), statue(), fallen(), hedge('hedge_low', 3.0, .9, 1.35, 1), hedge('hedge_tall', 3.0, .9, 2.2, 2), hedge('hedge_ring', 5.13, .84, 1.7, 3, 7.0), topiary(), tree('tree_a', 11, 6.6, .22), tree('tree_b', 27, 5.6, -.3),
              lamp(), pavilion(), bench(), urn(), well(), railing(), tuft(), litter(), sky(), ground(solid, glows)]
    for obj in list(bpy.data.objects):
        if obj not in pieces: bpy.data.objects.remove(obj)
    out = os.path.join(tempfile.gettempdir(), 'courtyard-new.glb')  # moved into place once everything is valid
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    unlit(out, 'glow-sky')
    slim(out)
    names = {o.name for o in pieces}
    used = [s['piece'] for s in placed]
    print('CHECK names: missing in the GLB', sorted(set(used) - names) or 'none', '| never placed', sorted(names - set(used)) or 'none')
    total = calls = 0
    for obj in pieces:
        tris, mats, n = sum(len(f.vertices) - 2 for f in obj.data.polygons), [m.name for m in obj.data.materials], used.count(obj.name)
        total += n * tris; calls += len(mats) if n else 0
        far = max(obj.data.vertices, key=lambda v: abs(v.co.x))
        if obj.name == 'bay' and abs(far.co.x) > 1.901: print('BAY TOO WIDE at', tuple(round(v, 3) for v in far.co))
        print(f'PIECE {obj.name}: {len(obj.data.vertices)} points, {tris} triangles x {n} = {tris * n}, {"+".join(mats)}')
    print(f'TOTAL {total} triangles, {calls} draw calls, {os.path.getsize(out) / 1e6:.3f} MB')
    # Everything in its place: bounds, door zones, meshes running into each other.
    by_name, shells, outside, zone = {o.name: o for o in pieces}, [], [], []
    for i, s in enumerate(placed):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data)
        obj.location, obj.rotation_euler = (s['x'], -s['z'], s['y']), (0, 0, s['rotY'])
        bpy.context.scene.collection.objects.link(obj)
        m = Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')
        pts = [m @ v.co for v in obj.data.vertices]
        low, high = Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))
        if low.x < -15.001 or high.x > 15.001 or low.y < -.001 or high.y > 38.001 or low.z < -.13 or high.z > 14.001: outside.append((s['piece'], [round(v, 2) for v in (*low, *high)]))
        if s['piece'] in ('ground', 'sky', 'tuft', 'leaves', 'bay', 'lit', 'lit_figure'): continue
        inside = [q for q in pts if abs(q.x) < 1.8 and (q.y < 4 or q.y > 34) and q.z < 3.0]
        if s['piece'] == 'doorbay': inside = [q for q in pts if abs(q.x) < 1.6 and q.z < 4.1 and .301 < min(q.y, 38 - q.y)]
        if inside: zone.append((s['piece'], len(inside)))
        mid = sum(pts, Vector()) / len(pts)
        shells.append((s, BVHTree.FromPolygons([q + (mid - q).normalized() * .012 for q in pts], [tuple(f.vertices) for f in obj.data.polygons]), low, high))
    hits = {}
    for i, (a, ta, la, ha) in enumerate(shells):
        for b, tb, lb, hb in shells[i + 1:]:
            if all(la[k] < hb[k] and lb[k] < ha[k] for k in range(3)) and ta.overlap(tb): hits.setdefault(' / '.join(sorted((a['piece'], b['piece']))), []).append((a['x'], a['z'], b['x'], b['z']))
    print('CHECK outside the room:', outside or 'none'); print('CHECK in the door zones:', zone or 'none')
    print('CHECK touching meshes:', {k: (len(v), v[:3]) for k, v in hits.items()} or 'none')
    size = os.path.getsize(out)
    if not good or outside or zone or set(used) - names or total > 130000 or calls > 45 or size > 1.35e6: raise SystemExit(f'NOT WRITTEN: plan {good}, outside {len(outside)}, zone {len(zone)}, {total} triangles, {calls} calls, {size} bytes')
    shutil.move(out, os.path.join(ROOMS, 'courtyard.glb'))
    with open(os.path.join(ROOMS, 'courtyard-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    print('WRITTEN')
    for obj in pieces: bpy.data.objects.remove(obj)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'courtyard.blend'), compress=True)


if __name__ == '__main__':
    main()
