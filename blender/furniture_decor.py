"""Hotel lamps and decor: nine original Victorian pieces in one GLB. Vertex colours only, no textures.

    blender --background --factory-startup --python blender/furniture_decor.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from wood_tools import *

ROOT = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-decor.glb')
SHEET = os.path.join(ROOT, 'pictures', 'furniture-decor.png')
start(41)
SATIN = material('decor-satin', '#ffffff', 0.5)
CLOTH = material('decor-cloth', '#ffffff', 0.95)
BRASS = material('decor-brass', '#ffffff', 0.36, 0.75)
CRYSTAL = material('decor-crystal', '#ffffff', 0.08, 0.15)
LEAF = material('decor-leaf', '#ffffff', 0.75)
LEAF.use_backface_culling = False
FLAME = material('glow-flame', '#ffcf80', 0.5, emit='#ffb850')
SHADE = material('glow-shade', '#e8a55c', 0.7, emit='#d88438')
GOLD, OLD, WALNUT, EBONY, WINE = '#d9a64e', '#a87a35', '#6a3a20', '#2c1812', '#7a1424'
parts = []


# ---------------------------------------------------------------- helpers
def tint(obj, color, wear=0.22, grain=(9, 9, 9), dust=0.0):
    base = srgb(color)
    mat = obj.data.materials[0]
    if mat is SATIN and grain == WOOD['grain']:   # wood: see wood_tools.py
        age(obj, KINDS.get(color, 'mahogany'), 2, dust=0.40)
        parts.append(obj)
        return obj
    if mat is BRASS:
        brassy(obj)
        if color == OLD:
            paint(obj, lambda co, n: (0.72, 0.70, 0.66))
        parts.append(obj)
        return obj
    if mat is CLOTH:   # velvet: dark in the folds, bald where people have sat for a hundred years
        bends, off = curvature(obj), Vector((random.random() * 20, 0, 0))
        out = []
        for v, bend in zip(obj.data.vertices, bends):
            q, n = v.co, v.normal
            k = 0.74 + 0.36 * noise.noise(q * 6 + off) + 0.20 * noise.noise(q * 17 + off)
            k *= 1 + (0.40 * min(1, bend) if bend > 0 else 0.75 * max(-1, bend))
            c = tuple(max(0.004, b * k) for b in base)
            rubbed = max(math.exp(-((q.y + 0.38) / 0.13) ** 2 - ((q.z - 0.66) / 0.10) ** 2), 0.8 * math.exp(-((q.x - 0.03) / 0.19) ** 2 - ((q.y + 0.20) / 0.20) ** 2 - ((q.z - 0.53) / 0.06) ** 2), 0.75 * math.exp(-(q.x / 0.17) ** 2 - ((q.z - 1.16) / 0.13) ** 2) * (q.y < 0.33))
            rubbed *= max(0, 0.55 + 1.1 * noise.noise(q * 11 + off))
            c = mix(c, srgb('#8d664a'), min(0.75, rubbed))
            out.append(mix(c, DUST, 0.10 * max(0, n.z)))
        colour(obj, out)
        parts.append(obj)
        return obj

    def shade(co, n):
        k = 1 + wear * (noise.noise(Vector((co.x * grain[0], co.y * grain[1], co.z * grain[2]))) * 1.6 - 0.15)
        up = dust * max(0, n.z)
        c = tuple(max(0, c * k * (1 - up) + d * up) for c, d in zip(base, (0.30, 0.25, 0.19)))
        if mat is LEAF:   # leaves that have begun to dry
            c = mix(c, srgb('#6e4a22'), max(0, min(0.85, 0.1 + 1.6 * noise.noise(co * 7))))
        return c
    paint(obj, shade)
    parts.append(obj)
    return obj


WOOD = dict(wear=0.45, grain=(16, 16, 2.2), dust=0.12)
KINDS = {EBONY: 'black', '#5b301b': 'mahogany_dark', '#8a5230': 'gilt'}
# The boards of furniture_wood.py (the file up to its build steps), for the flat faces.
CARPENTRY = {'__file__': os.path.join(HERE, 'furniture_wood.py'), '__name__': 'carpentry'}
with open(CARPENTRY['__file__'], encoding='utf8') as wood_file:
    exec(compile(wood_file.read().split('\nstart(41)')[0], 'furniture_wood.py', 'exec'), CARPENTRY)


def joiner(name, *args, kind='mahogany', **kw):
    """board, panel, stain, sliver ... in GAME axes, in the satin material of this file."""
    CARPENTRY['TIMBER']['decor-satin'] = kind
    CARPENTRY[name](SATIN, *args, **kw)
    parts.extend(CARPENTRY['take']())



def turned(mat, profile, color, sides=16, loc=(0, 0, 0), rot=(0, 0, 0), **kw):
    return tint(lathe('p', mat, profile, sides, loc, rot), color, **kw)


def rod(mat, points, radius, color, sides=6, steps=4, smooth=True, closed=False, **kw):
    return tint(tube('p', mat, curve(points, steps) if smooth and not closed else points, radius, sides, closed), color, **kw)


def block(mat, size, loc, color, bevel=0.012, rot=(0, 0, 0), segments=1, **kw):
    obj = box('p', mat, size, loc, rot, bevel, segments)
    if mat is SATIN:
        kind, tone, off = KINDS.get(color, 'mahogany'), random.uniform(-0.2, 0.1) + (0.35 if min(size) < 0.036 else 0), Vector((random.random() * 40, 0, 0))
        parts.append(colour(obj, [grainy(kind, tone + 0.55 * noise.noise(Vector((v.co.x * 5, v.co.y * 5, v.co.z * 9)) + off)) for v in obj.data.vertices]))
        return obj
    return tint(obj, color, **kw)


def pillow(mat, size, loc, color, cuts=4, power=5, rot=(0, 0, 0), puff=0.0, **kw):
    """A stuffed cushion: rounded block whose large faces swell."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        n = sum(abs(c) ** power for c in v.co) ** (1 / power)
        v.co /= n
        v.co.z *= 1 + puff * (1 - v.co.x ** 2) * (1 - v.co.y ** 2)
    return tint(place(add('p', bm, mat), loc, rot, tuple(s / 2 for s in size)), color, **kw)


def slab(mat, outline, rings, to, color, smooth=True, **kw):
    """Outline swept through [(scale, depth)], capped both ends. `to(a, b, depth)` gives the position."""
    bm = bmesh.new()
    ca, cb = (sum(p[i] for p in outline) / len(outline) for i in (0, 1))
    loops = [[bm.verts.new(to(ca + (a - ca) * s, cb + (b - cb) * s, d)) for a, b in outline] for s, d in rings]
    n = len(outline)
    for low, high in zip(loops, loops[1:]):
        for i in range(n):
            bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]))
    for loop, (s, d) in ((loops[0], rings[0]), (loops[-1], rings[-1])):
        mid = bm.verts.new(to(ca, cb, d))
        for i in range(n):
            bm.faces.new((loop[i], loop[(i + 1) % n], mid))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return tint(add('p', bm, mat, smooth), color, **kw)


def gems(mat, items, color, sides=4, belly=0.68, smooth=False):
    """Cut drops hanging from each point: (position, radius, height)."""
    bm = bmesh.new()
    for i, (p, r, h) in enumerate(items):
        p = Vector(p)
        top, low = bm.verts.new(p), bm.verts.new(p - Vector((0, 0, h)))
        ring = [bm.verts.new(p + Vector((math.cos(a + i) * r, math.sin(a + i) * r, -h * belly))) for a in (k / sides * math.tau for k in range(sides))]
        for k in range(sides):
            bm.faces.new((ring[k], ring[(k + 1) % sides], top))
            bm.faces.new((ring[(k + 1) % sides], ring[k], low))
    return tint(add('p', bm, mat, smooth), color, wear=0.5, grain=(60, 60, 60))


def swag(a, b, sag, count, r):
    a, b = Vector(a), Vector(b)
    return [(a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t) - r)), r, 2 * r) for t in ((i + 0.5) / count for i in range(count))]


def around(count, r, z, turn=0.0):
    return [Vector((math.cos(a) * r, math.sin(a) * r, z)) for a in ((i / count) * math.tau + turn for i in range(count))]


def spin(points, angle):
    turn = Matrix.Rotation(angle, 3, 'Z')
    return [turn @ Vector(p) for p in points]


def lampshade(profile, sides, flute, waves, loc=(0, 0, 0), steps=1):
    """Pleated shade with an inner wall; the hem dips in scallops."""
    inner = [(r - 0.006, z) for r, z in reversed(profile[::2])]
    if steps > 1:
        profile = [(q.x, q.y) for q in curve([(r, z, 0) for r, z in profile], steps)]
    obj = lathe('p', SHADE, profile + inner, sides)
    low, high = profile[0][1], profile[-1][1]
    for v in obj.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        k = 1 - (v.co.z - low) / (high - low)
        wave = abs(math.cos(a * waves / 2))
        v.co.x *= 1 + flute * (wave - 1) * (0.4 + 0.6 * k)
        v.co.y *= 1 + flute * (wave - 1) * (0.4 + 0.6 * k)
        v.co.z -= 0.0 if k < 0.85 else 0.05 * (high - low) * (0.5 - wave)
    obj.data.transform(Matrix.Translation(loc))
    obj.data.update()
    return tint(obj, '#ffffff', wear=0.15)


def flower_of(outline_fn, count):
    return [outline_fn(i / count * math.tau) for i in range(count)]


def close(name, extra=None):
    """Shades everything made since the last call and puts it under one named node."""
    global parts
    swing = extra or []
    bake_ao(parts, rays=16, reach=0.35, floor=0.16)
    node = pivot(name, (0, 0, 0), [p for p in parts if p not in swing])
    if swing:
        pivot('pendulum', (0, -0.15, 1.4), swing, node)
    parts = []
    return node


# ---------------------------------------------------------------- pieces
def chandelier():
    turned(BRASS, [(0, -.135), (.018, -.13), (.022, -.105), (.05, -.095), (.062, -.07), (.105, -.045), (.125, -.02), (.125, -.006), (.115, 0), (0, 0)], OLD, 14)
    for i in range(4):
        rod(BRASS, [Vector((math.cos(a) * .020 * (i % 2 == 0), math.cos(a) * .020 * (i % 2), -.155 - i * .044 + math.sin(a) * .030)) for a in (k / 9 * math.tau for k in range(9))], .0058, GOLD, 4, closed=True)
    turned(BRASS, [(0, -1.165), (.03, -1.155), (.05, -1.13), (.035, -1.10), (.06, -1.075), (.13, -1.03), (.155, -.985), (.15, -.965), (.07, -.945), (.045, -.90), (.09, -.865), (.10, -.83), (.085, -.80), (.035, -.775), (.028, -.72), (.05, -.67), (.068, -.60),
                   (.055, -.53), (.025, -.485), (.045, -.465), (.085, -.45), (.09, -.435), (.03, -.42), (.018, -.37), (.02, -.335), (0, -.325)], GOLD, 16)
    rod(BRASS, around(20, .17, -.445), .009, OLD, 4, closed=True)
    drops, beads = [], []
    for i in range(8):
        a = i / 8 * math.tau + math.pi / 8
        rod(BRASS, spin([(.07, 0, -.84), (.17, 0, -.80), (.33, 0, -.95), (.52, 0, -.97), (.64, 0, -.87), (.655, 0, -.775)], a), lambda t: .0175 - .006 * t + .005 * math.exp(-((t - .5) / .05) ** 2), GOLD, 5, 3)
        rod(BRASS, spin([(.36, 0, -.955), (.40, 0, -.86), (.48, 0, -.835), (.515, 0, -.885), (.47, 0, -.915), (.448, 0, -.885)], a), lambda t: .0095 - .005 * t, OLD, 4, 2)
        rod(BRASS, spin([(.055, 0, -.455), (.12, 0, -.40), (.18, 0, -.41), (.19, 0, -.455), (.155, 0, -.46)], a), lambda t: .008 - .003 * t, GOLD, 3, 2)
        p = spin([(.655, 0, 0)], a)[0]
        turned(BRASS, [(.012, -.80), (.03, -.785), (.072, -.768), (.078, -.755), (.05, -.762), (.026, -.755), (.027, -.725), (.0, -.725)], GOLD, 8, p)
        turned(CRYSTAL, [(.0175, -.755), (.0165, -.66), (.012, -.652), (0, -.652)], '#e9d9b4', 6, p)
        tint(lathe('p', FLAME, [(.004, -.655), (.0165, -.628), (.019, -.608), (.013, -.578), (.005, -.553), (0, -.538)], 6, p), '#ffffff', 0)
        for k in range(4):
            q = p + Vector((math.cos(k * 1.571 + a) * .07, math.sin(k * 1.571 + a) * .07, -.762))
            drops.append((q, .011, .062))
        drops.append((p + Vector((0, 0, -.80)), .015, .10))
        nxt = spin([(.655, 0, 0)], a + math.tau / 8)[0]
        beads += swag(p + Vector((0, 0, -.77)), nxt + Vector((0, 0, -.77)), .10, 9, .0105)
        drops.append(((p + nxt) / 2 + Vector((0, 0, -.875)), .014, .085))
        beads += swag(spin([(.17, 0, -.45)], a)[0], p + Vector((0, 0, -.765)), .115, 11, .0095)
    drops += [(q, .012, .075) for q in around(14, .15, -.985)] + [(q, .010, .055) for q in around(12, .17, -.45, .2)] + [(q, .009, .05) for q in around(8, .05, -1.12)]
    drops.append(((0, 0, -1.155), .026, .095))
    gems(CRYSTAL, drops, '#dfeaf0', 4)
    gems(CRYSTAL, beads, '#e6eef0', 3, .5)
    for p in parts:  # spread to full width
        place(p, scale=(1.07, 1.07, 1))
    close('chandelier')


def sconce():
    def cartouche(a):
        c, s = math.cos(a), math.sin(a)
        r = 1 + .10 * math.cos(4 * a) + .05 * math.cos(8 * a)
        return (.095 * c * r, .245 * s * r / 1.02)
    out = flower_of(cartouche, 24)
    top = max(b for a, b in out)
    out = [(a, b * .275 / top) for a, b in out]
    front = lambda a, b, d: (a, -d, b)
    slab(BRASS, out, [(1, 0), (1, .010), (.93, .018), (.84, .012), (.74, .014), (.62, .030), (.35, .040)], front, OLD)
    turned(BRASS, [(.05, 0), (.052, .012), (.035, .022), (.022, .034), (0, .04)], GOLD, 10, (0, -.034, -.06), (90, 0, 0))
    rod(BRASS, [(0, -.05, -.06), (0, -.12, -.055), (0, -.175, -.13), (0, -.245, -.125), (0, -.25, -.03), (0, -.24, .03)], lambda t: .013 - .004 * t + .006 * math.exp(-((t - .4) / .05) ** 2), GOLD, 6, 4)
    rod(BRASS, [(0, -.165, -.12), (0, -.13, -.18), (0, -.085, -.17), (0, -.085, -.13), (0, -.112, -.125)], lambda t: .009 - .005 * t, OLD, 6, 4)
    for s in (-1, 1):
        rod(BRASS, [(0, -.03, .02), (s * .035, -.045, .09), (s * .075, -.03, .13), (s * .085, -.03, .09), (s * .06, -.035, .08)], lambda t: .009 - .005 * t, GOLD, 5, 3)
        rod(BRASS, [(0, -.03, -.13), (s * .035, -.035, -.17), (s * .065, -.028, -.20), (s * .04, -.03, -.215)], lambda t: .007 - .003 * t, GOLD, 5, 3)
    turned(BRASS, [(0, -.035), (.012, -.025), (.007, -.008), (.02, .005), (.014, .02), (.035, .035), (.058, .055), (.062, .072), (.05, .076), (0, .07)], GOLD, 12, (0, -.24, 0))
    lampshade([(.045, .068), (.078, .09), (.098, .13), (.092, .175), (.078, .21), (.088, .245), (.108, .27)], 24, .10, 8, (0, -.24, 0), 2)
    rod(BRASS, [p + Vector((0, -.24, 0)) for p in around(12, .072, .069)], .005, OLD, 4, closed=True)
    gems(CRYSTAL, [(p + Vector((0, -.24, 0)), .008, .048) for p in around(8, .06, .058)] + [((0, -.24, -.03), .013, .07)], '#dfeaf0', 5)
    close('sconce')


def armchair():
    cloth = dict(wear=0.28, grain=(7, 7, 7), dust=.05)
    # Apron, seat cushion and its piping. The seat still keeps the shape of the last guest.
    pillow(CLOTH, (.80, .74, .20), (0, -.03, .315), WINE, 2, 9, **cloth)
    seat = pillow(CLOTH, (.63, .70, .17), (0, -.095, .455), '#8a1a2b', 6, 6, puff=.35, **cloth)
    for v in seat.data.vertices:
        if v.co.z > .47:
            v.co.z -= .052 * math.exp(-((v.co.x - .03) / .17) ** 2 - ((v.co.y + .10) / .19) ** 2) - .010 * math.exp(-((v.co.x + .22) / .07) ** 2)
    joiner('board', .125, .098, .006, .215, .335, .4035, 'x', 0, 2, 2, 0, '', kind='raw', tilt=7)
    colour(parts[-1], [mix(srgb('#4d5a45'), srgb('#74765a'), .5 + noise.noise(v.co * 40)) for v in parts[-1].data.vertices])
    for k in range(10):   # its stitches
        side, t = k % 4, (k // 4 - 1) * .038
        x, z = ((t, .047), (t, -.047), (.060, t * .8), (-.060, t * .8))[side]
        joiner('sliver', .215 + x, .335 + z + x * .12, .4075, .017, 90 * (side > 1) + 7, .0035, 0, .9, kind='raw')
    for z in (.41, .498):
        rod(CLOTH, [(-.29, .1, z), (-.30, -.36, z), (-.27, -.435, z), (0, -.448, z), (.27, -.435, z), (.30, -.36, z), (.29, .1, z)], .006, '#c08a4a', 4, 2)

    # The buttoned back: diamond tufts pressed into an arched, raked cushion.
    nu, nv = 24, 20
    bm = bmesh.new()

    def spot(u, v, side):
        x = (u - .5) * .66
        z = .44 + v * (.91 - .13 * abs(2 * u - 1) ** 2.4)
        rim = min(1, 8 * min(u, 1 - u, v, 1 - v)) ** .5
        lean = .20 + .13 * v ** 1.2
        if side:
            return Vector((x, lean + .10 + .05 * rim * (1 - v * .4), z))
        a, b = x / .165 + (z - .72) / .20, x / .165 - (z - .72) / .20
        tuft = (abs(math.sin(math.pi * a / 2)) * abs(math.sin(math.pi * b / 2))) ** .55
        inside = min(1, 5 * min(u, 1 - u, (1 - v), v + .1))
        return Vector((x, lean + .06 - rim * .075 - (tuft - .5) * .095 * inside, z))
    grids = [[[bm.verts.new(spot(i / nu, j / nv, 0)) for i in range(nu + 1)] for j in range(nv + 1)]]
    bu = nu
    grids.append([[bm.verts.new(spot(i / bu, j / 3, 1)) for i in range(bu + 1)] for j in range(4)])
    g, h = grids
    for grid in grids:
        for low, high in zip(grid, grid[1:]):
            for i in range(nu):
                bm.faces.new((low[i], low[i + 1], high[i + 1], high[i]))
    for i in range(nu):
        bm.faces.new((g[-1][i], g[-1][i + 1], h[-1][i + 1], h[-1][i]))
        bm.faces.new((g[0][i], g[0][i + 1], h[0][i + 1], h[0][i]))
    for i in (0, nu):
        strip = [row[i] for row in g]
        bm.faces.new(strip + [row[i] for row in reversed(h)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tint(add('p', bm, CLOTH), '#8a1a2b', **cloth)
    for m in range(-3, 4):
        for n in range(-4, 5):
            x, z = (m + n) * .165, (m - n) * .20 + .72
            if abs(x) < .28 and .60 < z < 1.24:
                v = (z - .44) / .91
                turned(BRASS, [(.014, 0), (.011, .008), (0, .012)], GOLD, 5, (x, .20 + .13 * v ** 1.2 + .06 - .075 + .022, z), (90, 0, 0))
    rod(SATIN, [(-.34, .27, 1.10), (-.31, .285, 1.235), (-.17, .30, 1.325), (0, .305, 1.337), (.17, .30, 1.325), (.31, .285, 1.235), (.34, .27, 1.10)], .013, WALNUT, 6, 4, **WOOD)
    # Shell crest in the middle of the top rail.
    for k in range(-2, 3):
        rod(SATIN, [(0, .285, 1.295), (k * .022, .272, 1.325), (k * .036, .275, 1.345 - abs(k) * .012)], lambda t: .006 + .006 * t, '#8a5230', 5, 2, **WOOD)

    for s in (-1, 1):
        wing = [(.36, .60), (.14, .60), (-.06, .64), (-.16, .76), (-.17, .90), (-.12, 1.02), (-.06, 1.12), (0, 1.21), (.12, 1.28), (.28, 1.29), (.38, 1.26), (.39, .95)]
        slab(CLOTH, wing, [(.80, -.050), (.94, -.040), (1, -.015), (1, .015), (.94, .040), (.80, .050), (.4, .056)], lambda a, b, d, s=s: (s * (.355 + .05 * max(0, .2 - a)) + s * d, a, b), WINE, **cloth)
        pillow(CLOTH, (.13, .74, .36), (s * .385, -.03, .43), WINE, 3, 6, **cloth)
        rod(CLOTH, [(s * .385, .33, .66), (s * .39, .1, .645), (s * .395, -.2, .635), (s * .395, -.41, .63)], lambda t: .070 + .012 * t, '#83182a', 10, 2, **cloth)
        turned(SATIN, [(.075, 0), (.078, .012), (.062, .022), (.055, .014), (.036, .016), (.028, .030), (0, .036)], WALNUT, 11, (s * .395, -.405, .63), (90, 0, 0), **WOOD)
        rod(SATIN, [(s * .40, -.41, .56), (s * .385, -.425, .46), (s * .365, -.42, .34), (s * .36, -.41, .24)], lambda t: .026 - .006 * math.sin(t * 3.1), WALNUT, 6, 3, **WOOD)
        turned(SATIN, [(.016, 0), (.026, .008), (.028, .03), (.018, .045), (.030, .075), (.038, .11), (.030, .15), (.020, .165), (.040, .185), (.042, .235), (0, .235)], WALNUT, 10, (s * .345, -.375, 0), **WOOD)
        turned(BRASS, [(.022, 0), (.030, .004), (.031, .028), (.024, .034)], OLD, 8, (s * .345, -.375, 0))
        rod(SATIN, [(s * .32, .28, .25), (s * .325, .32, .12), (s * .33, .40, .014)], lambda t: .032 - .012 * t, WALNUT, 6, 3, **WOOD)
    rod(SATIN, [(-.34, -.405, .235), (-.17, -.412, .222), (0, -.415, .20), (.17, -.412, .222), (.34, -.405, .235)], lambda t: .017 + .010 * math.exp(-((t - .5) / .1) ** 2), WALNUT, 6, 3, **WOOD)
    gems(BRASS, [((x * .034, -.406, .272), .008, .014) for x in range(-9, 10) if x not in (-4, 3)], GOLD, 4, .5, True)
    for k in range(5):   # horsehair coming out of the left arm
        a = k * 1.3
        rod(CLOTH, [(-.395 + .012 * math.cos(a), -.300 + k * .012, .690), (-.395 + .030 * math.cos(a), -.300 + k * .014, .722 + .008 * (k % 2)), (-.395 + .048 * math.cos(a + .6), -.292 + k * .015, .712)], lambda t: .0075 * (1 - .75 * t), '#b9a37c', 4, 1)
    joiner('sliver', -.395, 0, 0, .12, 0, .026, 0, -1.0, kind='black')
    parts[-1].data.transform(Matrix.Translation((0, -.275, .7175)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
    close('armchair')


def sidetable():
    top = turned(SATIN, [(0, .612), (.29, .614), (.325, .622), (.345, .615), (.372, .628), (.38, .643), (.378, .657), (.368, .665), (.352, .6655), (.338, .6655), (.300, .6645)], '#7a4526', 32, **WOOD)

    def inlay(p, n):
        r, a = math.hypot(p.x, p.y), math.atan2(p.y, p.x)
        return (1.35, 1.15, .80) if p.z > .664 and .33 < r < .356 else 1   # a thin light band let in along the edge
    paint(top, inlay)
    CARPENTRY['TIMBER']['decor-satin'] = 'mahogany'
    dice = random.getstate()   # the pieces that follow keep their own chance
    R, cuts = .331, [-90 + 18 * k + (random.uniform(-4, 4) if 0 < k < 10 else 0) for k in range(11)]
    points, tones, faces = CARPENTRY['grid']('mahogany', [R * math.sin(math.radians(q)) for q in cuts], [2 * k / 6 - 1 for k in range(7)], 0.0, False, 1, None, .30, -.12)
    points = [(u * math.sqrt(max(0, R * R - v * v)), .6662, -v) for u, v, _ in points]
    calm = grainy('mahogany', -.15)
    tones = [mix(c, calm, .65) if k < 14 or k >= len(tones) - 14 else c for k, c in enumerate(tones)]   # the two narrow slips at the rim
    colour(CARPENTRY['mesh'](points, faces, SATIN, angle=None), [mix(c, DUST, .12) for c in tones])
    parts.extend(CARPENTRY['take']())
    random.setstate(dice)
    turned(SATIN, [(0, .125), (.03, .13), (.045, .15), (.03, .17), (.05, .19), (.062, .23), (.052, .27), (.028, .31), (.024, .34), (.04, .355), (.026, .37), (.024, .43), (.034, .50), (.05, .54), (.034, .555), (.075, .585), (.13, .61), (.13, .615)], WALNUT, 12, **WOOD)
    turned(BRASS, [(.043, .347), (.047, .355), (.043, .363)], GOLD, 12)
    for i in range(3):
        a = i / 3 * math.tau - math.pi / 2
        rod(SATIN, spin([(.03, 0, .21), (.11, 0, .215), (.19, 0, .13), (.245, 0, .045), (.30, 0, .022)], a), lambda t: .027 - .012 * t + .008 * math.exp(-((t - .28) / .12) ** 2), WALNUT, 7, 3, **WOOD)
        turned(BRASS, [(.018, 0), (.032, .006), (.036, .02), (.026, .036), (0, .043)], OLD, 9, spin([(.31, 0, 0)], a)[0])
        rod(SATIN, spin([(.13, 0, .19), (.14, 0, .245), (.105, 0, .265), (.09, 0, .24)], a), lambda t: .010 - .005 * t, WALNUT, 5, 3, **WOOD)
    gems(SATIN, [(p, .015, .036) for p in around(24, .335, .637)], WALNUT, 4, .6, True)
    joiner('stain', -.13, .6672, .15, .036, 0.95, 14)
    joiner('stain', -.16, .6674, .11, .036, -0.9, 14)
    close('sidetable')


def clock():
    W = dict(WOOD)
    for size, z, bev in (((.76, .50, .07), .035, .012), ((.72, .47, .035), .0875, .012), ((.68, .43, .31), .26, .010), ((.72, .47, .03), .43, .010), ((.69, .44, .025), .4575, .008)):
        block(SATIN, size, (0, 0, z), WALNUT, bev, **W)
    joiner('board', .66, .30, .02, 0, .26, .207, 'x', 0, 4, 4, 0, '', tone=.1)
    for s in (-1, 1):   # sides of the plinth, the trunk and the hood
        joiner('board', .41, .30, .02, s * .332, .26, 0, 'x', 90 * s, 3, 3, 0, '')
        joiner('board', .36, 1.15, .02, s * .3215, 1.05, 0, 'y', 90 * s, 4, 4, 0, '', knot=(.05 * s, .2))
        joiner('panel', .24, .86, s * .331, 1.05, 0, 90 * s, 0, .35, strips=4, rows=3, kind='mahogany_dark', tone=.2)
        joiner('board', .39, .50, .02, s * .302, 1.92, 0, 'y', 90 * s, 3, 3, 0, '')
    joiner('board', .61, .51, .02, 0, 1.92, .1908, 'y', 0, 5, 2, 0, '', kind='mahogany_dark', tone=.15)
    front = lambda y: (lambda a, b, d: (a, y - d, b))
    lozenge = flower_of(lambda a: (.25 * math.cos(a) * (1 + .12 * math.cos(4 * a)), .10 * math.sin(a) * (1 + .12 * math.cos(4 * a)) + .26), 18)
    slab(SATIN, lozenge, [(1, -.01), (1, .010), (.92, .016), (.86, .006), (.7, .010), (.3, .020)], front(-.215), '#7d4627', **W)
    turned(BRASS, [(.03, 0), (.026, .01), (.012, .014), (0, .02)], GOLD, 10, (0, -.232, .26), (90, 0, 0))
    # Trunk: open front, dark inside, so the pendulum shows.
    block(SATIN, (.60, .03, 1.16), (0, .17, 1.05), EBONY, 0, **W)
    for s in (-1, 1):
        block(SATIN, (.035, .37, 1.16), (s * .3125, 0, 1.05), WALNUT, .005, **W)
        turned(SATIN, [(.026, .47), (.026, .50), (.017, .515), (.024, .54), (.019, .58), (.017, .95), (.022, .99), (.022, 1.03), (.017, 1.07), (.015, 1.46), (.024, 1.50), (.017, 1.52), (.026, 1.545), (.026, 1.60)], WALNUT, 8, (s * .302, -.195, 0), **W)
        turned(BRASS, [(.024, .985), (.027, 1.01), (.024, 1.035)], GOLD, 8, (s * .302, -.195, 0))
        turned(BRASS, [(0, .78), (.03, .785), (.034, .80), (.034, .98), (.028, 1.0), (.006, 1.015), (.004, 1.60)], OLD, 8, (s * .13, .03, 0))
    arch = [(.27 * math.cos(a), 1.40 + .13 * math.sin(a)) for a in (i / 12 * math.pi for i in range(13))]
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in ((x, -.205, z), (x, -.205, 1.62), (x, -.175, 1.62), (x, -.175, z))] for x, z in arch]
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tint(add('p', bm, SATIN, False), WALNUT, **W)
    rod(BRASS, [(x, -.207, z) for x, z in arch], .007, GOLD, 5, 1)
    block(SATIN, (.59, .34, .004), (0, 0, .4715), EBONY, 0, **W)   # the dark floor of the case
    # Hood, cornice and swan-neck pediment.
    for size, z in (((.70, .43, .03), 1.625), ((.74, .47, .025), 1.652), ((.62, .40, .52), 1.92), ((.70, .45, .03), 2.185), ((.745, .485, .03), 2.215), ((.72, .465, .02), 2.24)):
        block(SATIN, size, (0, .0, z), WALNUT, .009, **W)
    tymp = [(-.33, 2.24), (.33, 2.24), (.32, 2.27), (.24, 2.30), (.14, 2.37), (.07, 2.36), (0, 2.31), (-.07, 2.36), (-.14, 2.37), (-.24, 2.30), (-.32, 2.27)]
    slab(SATIN, tymp, [(1, -.03), (1, .0)], front(-.185), '#5b301b', False, **W)
    finial = [(.02, 0), (.034, .008), (.034, .03), (.014, .042), (.012, .055), (.034, .085), (.036, .11), (.018, .14), (.010, .15), (.014, .165), (.006, .19), (0, .215)]
    turned(BRASS, finial, GOLD, 8, (0, -.19, 2.285))
    for s in (-1, 1):
        turned(BRASS, [(r * .85, z * .75) for r, z in finial], GOLD, 7, (s * .325, -.18, 2.25))
        rod(SATIN, [(s * .355, -.20, 2.262), (s * .26, -.205, 2.285), (s * .17, -.205, 2.365), (s * .10, -.205, 2.41), (s * .055, -.205, 2.385), (s * .075, -.205, 2.355)], lambda t: .021 - .006 * t, WALNUT, 6, 3, **W)
        turned(BRASS, [(.028, 0), (.026, .012), (.012, .016), (0, .026)], GOLD, 10, (s * .082, -.215, 2.378), (90, 0, 0))
        turned(SATIN, [(.032, 1.665), (.032, 1.69), (.020, 1.70), (.026, 1.73), (.021, 1.76), (.018, 2.08), (.026, 2.10), (.019, 2.115), (.032, 2.14), (.032, 2.17)], WALNUT, 8, (s * .325, -.195, 0), **W)
        turned(BRASS, [(.022, 1.75), (.025, 1.762), (.022, 1.775)], GOLD, 8, (s * .325, -.195, 0))
    # Dial.
    dial = turned(SATIN, [(.236, 0), (.236, .012), (.222, .016), (.205, .016), (.14, .016), (.132, .016), (.05, .016), (0, .016)], '#e8d8b0', 28, (0, -.2, 1.92), (90, 0, 0), wear=.25)
    paint(dial, lambda p, n: (lambda r: .55 if r > .215 else .92 if r > .15 else .72 if r > .135 else 1)(math.hypot(p.x, p.z - 1.92)))
    rod(BRASS, [(p.x, -.215, 1.92 + p.y) for p in around(28, .236, 0)], .013, GOLD, 5, closed=True)
    rod(BRASS, [(p.x, -.216, 1.92 + p.y) for p in around(28, .137, 0)], .003, OLD, 3, closed=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            slab(BRASS, flower_of(lambda a: (sx * .245 + .038 * math.cos(a) * (1 + .35 * math.cos(3 * a)), 1.92 + sz * .195 + .038 * math.sin(a) * (1 + .35 * math.cos(3 * a))), 12), [(1, 0), (.8, .008), (.3, .012)], front(-.199), GOLD)
    bm = bmesh.new()

    def mark(hour, x0, r0, x1, r1, w):
        a = math.pi / 2 - hour / 12 * math.tau
        out, side = Vector((math.cos(a), 0, math.sin(a))), Vector((math.sin(a), 0, -math.cos(a)))
        p, q = out * r0 + side * x0, out * r1 + side * x1
        wide = side * w / 2
        base = Vector((0, -.2195, 1.92))
        bm.faces.new([bm.verts.new(base + v) for v in (p - wide, p + wide, q + wide, q - wide)])
    for hour, text in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        widths = {'I': .011, 'V': .024, 'X': .024}
        x = -sum(widths[c] for c in text) / 2
        for c in text:
            m = x + widths[c] / 2
            if c == 'I':
                mark(hour, m, .152, m, .196, .0052)
            elif c == 'V':
                mark(hour, m, .152, m - .009, .196, .0060)
                mark(hour, m, .152, m + .009, .196, .0034)
            else:
                mark(hour, m + .009, .152, m - .009, .196, .0060)
                mark(hour, m - .009, .152, m + .009, .196, .0034)
            x += widths[c]
    for k in range(60):
        mark(k / 5, 0, .201, 0, .2085 if k % 5 else .213, .0022 if k % 5 else .005)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    tint(add('p', bm, SATIN, False), '#120c0a', 0)
    for hour, length, w, y in ((11.86, .115, .013, -.226), (10.3, .185, .009, -.231)):
        a = math.pi / 2 - hour / 12 * math.tau
        out, side = Vector((math.cos(a), 0, math.sin(a))), Vector((math.sin(a), 0, -math.cos(a)))
        shape = [(-.035, .4), (-.02, .6), (0, .5), (length * .55, .35), (length * .66, 1.5), (length * .76, .5), (length, .05)]
        hand = [(side * w * k + out * t) for t, k in shape] + [(-side * w * k + out * t) for t, k in reversed(shape)]
        slab(SATIN, [(v.x, 1.92 + v.z) for v in hand], [(1, 0), (1, .003)], front(y), '#15100f', False, wear=0)
    turned(BRASS, [(.014, 0), (.012, .008), (0, .012)], GOLD, 10, (0, -.224, 1.92), (90, 0, 0))
    for x, y, long, lean in ((.105, 1.835, .13, 38), (.135, 1.865, .07, 75), (.070, 1.775, .06, 12)):   # the enamel has cracked
        joiner('sliver', x, y, .2192, long, lean, .0032, 0, -1.0, kind='black')
    # What the pendulum hangs from: a thin steel spring out of the works and the pin it swings on.
    dice = random.getstate()
    rod(BRASS, [(0, -.15, 1.40), (0, -.15, 1.61)], .0042, OLD, 5, 1)
    turned(BRASS, [(0, -.015), (.0125, -.008), (.0125, .008), (0, .015)], OLD, 8, (0, -.15, 1.405))
    random.setstate(dice)
    # Pendulum, modelled in place; its node is the hinge.
    swing = [rod(BRASS, [(0, -.15, 1.41), (0, -.15, .70)], .0065, GOLD, 6, 1),
             turned(BRASS, [(0, -.014), (.05, -.012), (.078, -.004), (.082, 0), (.078, .004), (.066, .008), (.060, .006), (.03, .014), (0, .017)], GOLD, 16, (0, -.15, .625), (90, 0, 0)),
             gems(BRASS, [((0, -.15, .55), .011, .045)], GOLD, 5, .4, True),
             turned(BRASS, [(.006, -.05), (.018, -.02), (.02, 0), (.012, .02), (.006, .04)], OLD, 8, (0, -.15, .76))]
    swing += [rod(BRASS, [(s * .006, -.15, .92), (s * .05, -.15, .87), (s * .045, -.15, .80), (0, -.15, .74)], .0045, OLD, 4, 3) for s in (-1, 1)]
    close('clock', swing)


def fringe(count, r, z, length, color, scallop=0.0, waves=8, flute=0.0):
    items = []
    for i in range(count):
        a = i / count * math.tau
        wave = abs(math.cos(a * waves / 2))
        rr = r * (1 + flute * (wave - 1))
        items.append(((math.cos(a) * rr, math.sin(a) * rr, z - scallop * (0.5 - wave)), .0085, length))
    return gems(SATIN, items, color, 3, .8, True)


def floorlamp():
    turned(SATIN, [(0, 0), (.16, 0), (.175, .012), (.17, .035), (.135, .05), (.13, .065), (.075, .085), (.05, .11), (.06, .135), (.035, .16), (.03, .19), (.045, .205), (.045, .22), (.0, .225)], WALNUT, 14, **WOOD)
    turned(BRASS, [(.133, .05), (.139, .057), (.133, .064)], GOLD, 14)
    for i in range(4):
        turned(BRASS, [(.014, -.0), (.026, .004), (.026, .022), (.012, .034)], OLD, 7, spin([(.155, 0, 0)], i * math.pi / 2 + .785)[0])
    for s in (0, math.pi):  # barley twist
        rod(SATIN, [(math.cos(t * 26 + s) * .0145, math.sin(t * 26 + s) * .0145, .215 + t * .83) for t in (k / 24 for k in range(25))], .0165, WALNUT, 5, smooth=False, **WOOD)
    turned(SATIN, [(.03, 1.03), (.046, 1.045), (.046, 1.06), (.024, 1.075), (.036, 1.12), (.046, 1.17), (.034, 1.22), (.018, 1.26), (.03, 1.275), (.016, 1.29), (.015, 1.42)], WALNUT, 12, **WOOD)
    turned(BRASS, [(.017, 1.42), (.03, 1.43), (.024, 1.45), (.011, 1.47), (.009, 1.90), (.02, 1.905), (.012, 1.92), (.016, 1.932), (.0, 1.95)], GOLD, 8)
    prof = [(.285, 1.53), (.272, 1.57), (.235, 1.64), (.18, 1.72), (.13, 1.80), (.105, 1.865), (.115, 1.905)]
    lampshade(prof, 24, .07, 8)
    rod(SATIN, [(p.x, p.y, 1.905) for p in around(12, .113, 0)], .007, WINE, 4, closed=True)
    fringe(48, .284, 1.545, .10, '#b8843c', .02, 8, .07)
    for s in (-1, 1):
        rod(BRASS, [(0, 0, 1.455), (s * .05, 0, 1.44), (s * .085, 0, 1.47), (s * .08, 0, 1.51)], lambda t: .008 - .003 * t, GOLD, 5, 3)
    close('floorlamp')


def plant():
    turned(CRYSTAL, [(0, 0), (.115, 0), (.125, .012), (.115, .03), (.12, .045), (.155, .11), (.172, .18), (.168, .235), (.15, .27), (.155, .285), (.18, .295), (.182, .315), (.165, .318), (.15, .29), (.0, .285)], '#1f5a55', 18, wear=.5, grain=(10, 10, 14))
    paint(parts[-1], lambda p, n: (.35, .22, .14) if p.z > .28 and math.hypot(p.x, p.y) < .155 else (2.4, 1.7, .8) if .285 < p.z < .32 or p.z < .02 else 1)
    slab(CRYSTAL, flower_of(lambda a: (.05 * math.cos(a) * (1 + .3 * math.cos(5 * a)), .17 + .05 * math.sin(a) * (1 + .3 * math.cos(5 * a))), 15), [(1, 0), (.8, .010), (.3, .014)], lambda a, b, d: (a, -.158 - d, b), '#c9a45a')
    for i in range(13):
        a = i * 2.39996
        tall = 1 - i / 13
        reach, high = .14 + .19 * (1 - tall) + random.uniform(-.02, .02), .52 + .56 * tall ** .8
        path = curve(spin([(.02, 0, .27), (.05 + reach * .15, 0, .27 + (high - .27) * .55), (.03 + reach * .55, 0, high - .015), (reach + .02, 0, high - .06 - .16 * (1 - tall))], a), 4)
        stem = '#5b6b2c' if i % 4 else '#7a6530'
        rod(LEAF, path, lambda t: .0065 - .005 * t, stem, 3, smooth=False)
        bm = bmesh.new()
        n = len(path)
        for k in range(9):
            t = .36 + .64 * k / 8
            j = min(n - 2, int(t * (n - 1)))
            p = path[j].lerp(path[j + 1], t * (n - 1) - j)
            along = (path[j + 1] - path[j]).normalized()
            side = along.cross(Vector((0, 0, 1))).normalized()
            size = .155 * math.sin(math.pi * (.22 + .70 * (t - .36) / .64)) * random.uniform(.85, 1.1)
            for s in (-1, 1):
                aim = (side * s * .85 + along * .62 + Vector((0, 0, .10))).normalized()
                wide = along * size * .11
                mid = p + aim * size * .5 + Vector((0, 0, .010))
                tip = p + aim * size - Vector((0, 0, size * .38))
                q, l, r, e = (bm.verts.new(c) for c in (p, mid - wide, mid + wide, tip))
                ridge = bm.verts.new(mid + Vector((0, 0, .008)))
                for tri in ((q, l, ridge), (q, ridge, r), (l, e, ridge), (ridge, e, r)):
                    f = bm.faces.new(tri)
                    f.normal_update()
                    if f.normal.z < 0:
                        f.normal_flip()
        leaves = tint(add('p', bm, LEAF), ('#3f6b2a', '#4c7a30', '#35602c', '#6f7a34')[i % 4], wear=.35, grain=(12, 12, 12))
        for v in leaves.data.vertices:  # keep inside the 0.76 m square
            v.co.x, v.co.y = max(-.375, min(.375, v.co.x)), max(-.375, min(.375, v.co.y))
    close('plant')


def vase():
    turned(CRYSTAL, [(0, 0), (.055, 0), (.066, .008), (.058, .022), (.045, .035), (.06, .06), (.098, .12), (.115, .18), (.108, .235), (.075, .285), (.046, .32), (.040, .355), (.05, .385), (.07, .40), (.068, .406), (.045, .39), (.034, .36), (0, .33)], '#e6dcc4', 24, wear=.2)

    def glaze(p, n):
        a = math.atan2(p.y, p.x)
        if .055 < p.z < .30:
            rib = round(a / math.tau * 24) % 3 == 0
            return (.10, .16, .38) if rib or abs(p.z - .235) < .004 else (.9, .92, 1)
        return (.75, .55, .25) if p.z > .39 or p.z < .012 else (.12, .18, .40) if p.z < .05 or p.z > .34 else 1
    paint(parts[-1], glaze)
    for s in (-1, 1):
        rod(CRYSTAL, [(s * .045, 0, .355), (s * .10, 0, .375), (s * .135, 0, .315), (s * .115, 0, .245), (s * .098, 0, .24)], lambda t: .009 - .003 * t, '#b58a3c', 5, 2)
    for i in range(15):
        a, lean = i * 2.39996, .05 + .115 * ((i * 7) % 15) / 15
        high = .92 - .30 * (lean - .05) / .115 - .05 * (i % 3)
        tip = Vector((math.cos(a) * lean * 1.25, math.sin(a) * lean * 1.25, high))
        path = [(math.cos(a) * .008, math.sin(a) * .008, .34), (math.cos(a) * .028, math.sin(a) * .028, .42), tip * .62 + Vector((0, 0, .22)), tip]
        path[2].z = .42 + (high - .42) * .55
        rod(LEAF, path, .0028, '#8a7442', 3, 1)
        tilt = (0, 14 + lean * 160, math.degrees(a))
        kind = i % 3
        if kind == 0:  # withered rose, three layers of petals
            for k, (r, h) in enumerate(((.036, .030), (.022, .038))):
                obj = lathe('p', LEAF, [(.004, 0), (r * .8, h * .35), (r, h * .8), (r * .86, h)], 7)
                for n, v in enumerate(obj.data.vertices):
                    v.co *= 1 + .16 * math.sin(n * 2.1 + k)
                tint(place(obj, tip - Vector((0, 0, .012)), tilt), ('#6d2b2c', '#8a3a36', '#5a2024')[k], .4, (40, 40, 40))
        elif kind == 1:  # feathery grass plume
            turned(LEAF, [(.003, -.05), (.014, -.02), (.017, .01), (.011, .045), (0, .08)], '#c9ac74', 6, tip, tilt, wear=.6, grain=(90, 90, 60))
            gems(LEAF, [(tip + Vector((random.uniform(-.018, .018), random.uniform(-.018, .018), random.uniform(-.02, .05))), .005, .03) for _ in range(5)], '#d8bd86', 3, .5)
        else:  # poppy pod
            turned(LEAF, [(.003, -.012), (.013, 0), (.019, .016), (.015, .031), (.021, .036), (.019, .041), (0, .039)], '#8d7f58', 8, tip, tilt, wear=.4)
    zs = [v.co.z for p in parts for v in p.data.vertices]
    k = (.95 - .42) / (max(zs) - .42)
    for p in parts:
        for v in p.data.vertices:
            if v.co.z > .42:
                v.co.z = .42 + (v.co.z - .42) * k
    close('vase')


def tablelamp():
    turned(BRASS, [(0, 0), (.082, 0), (.09, .008), (.085, .022), (.06, .03), (.048, .042), (.03, .048), (0, .05)], GOLD, 20)
    body = turned(CRYSTAL, [(.028, .046), (.04, .056), (.062, .085), (.072, .12), (.066, .155), (.045, .185), (.028, .205), (.022, .22)], '#6e1a26', 20, wear=.3)
    paint(body, lambda p, n: (2.1, 2.6, 1.2) if abs(p.z - .12) < .01 and round(math.atan2(p.y, p.x) / math.tau * 20) % 2 else 1)
    turned(BRASS, [(.022, .216), (.034, .222), (.034, .232), (.018, .24), (.012, .265), (.018, .28), (.010, .295), (.007, .31), (.006, .568), (.014, .572), (.009, .58), (.012, .588), (0, .60)], GOLD, 10)
    for s in (-1, 1):
        rod(BRASS, [(s * .03, 0, .215), (s * .075, 0, .22), (s * .098, 0, .175), (s * .085, 0, .125), (s * .07, 0, .115)], lambda t: .0075 - .003 * t, OLD, 6, 3)
    lampshade([(.155, .335), (.152, .36), (.135, .41), (.105, .46), (.075, .505), (.058, .54), (.066, .565)], 24, .08, 8, steps=2)
    rod(BRASS, [(p.x, p.y, .565) for p in around(16, .064, 0)], .004, OLD, 4, closed=True)
    gems(CRYSTAL, [(p, .0062, .036) for p in around(32, .150, .345)], '#c8894a', 4, .7)
    close('tablelamp')


for make in (chandelier, sconce, armchair, sidetable, clock, floorlamp, plant, vase, tablelamp):
    make()

# ---------------------------------------------------------------- export and checks
bpy.context.view_layer.update()
NAMES = ('chandelier', 'sconce', 'armchair', 'sidetable', 'clock', 'floorlamp', 'plant', 'vase', 'tablelamp')
for obj in bpy.data.objects:
    if 'hinge' in obj:
        del obj['hinge']
    if obj.type == 'MESH':  # bytes instead of floats keep the file small
        mesh = obj.data
        mesh.color_attributes.active_color = mesh.color_attributes['Col']
for path in (OUT, SHEET, os.path.join(HERE, 'scenes', 'x')):
    os.makedirs(os.path.dirname(path), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True,
                          export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
pack(OUT)

# ---------------------------------------------------------------- side by side scene and picture sheet
spots = dict(chandelier=(0, 2.45), sconce=(1.15, 1.6), armchair=(2.0, 0), sidetable=(2.95, 0), clock=(3.8, 0), floorlamp=(4.6, 0), plant=(5.3, 0), vase=(5.9, 0), tablelamp=(6.3, 0))
for name, (x, z) in spots.items():
    bpy.data.objects[name].location = (x, 0, z)
for mat in bpy.data.materials:
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    mix, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    mix.inputs[6].default_value = shader.inputs['Base Color'].default_value
    col.layer_name = 'Col'
    links.new(col.outputs['Color'], mix.inputs[7])
    links.new(mix.outputs[2], shader.inputs['Base Color'])
scene = bpy.context.scene
world = bpy.data.worlds.new('world')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.045, .04, .045, 1)
scene.world = world
for loc, color, power in (((-2.0, -3.5, 3.2), '#ffd2a0', 260), ((3.2, -3.5, 3.0), '#ffd2a0', 260), ((7.5, -3.0, 2.6), '#ffd2a0', 200), ((1.5, 2.5, 3.0), '#8fa4ff', 160), ((6, 2.5, 3.0), '#8fa4ff', 160)):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color, data.energy, data.shadow_soft_size = srgb(color), power, .3
    lamp = bpy.data.objects.new('lamp', data)
    lamp.location = loc
    scene.collection.objects.link(lamp)
camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
camera.data.lens = 70
scene.collection.objects.link(camera)
scene.camera = camera
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 12
S = 380
scene.render.resolution_x = scene.render.resolution_y = S
bpy.context.view_layer.update()
tiles = []
for name in (*NAMES, 'dial'):
    root = bpy.data.objects['clock' if name == 'dial' else name]
    mine = [o for o in root.children_recursive if o.type == 'MESH']
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in mine
    corners = [o.matrix_world @ Vector(c) for o in mine for c in o.bound_box]
    low, high = Vector(map(min, zip(*corners))), Vector(map(max, zip(*corners)))
    mid, reach = (low + high) / 2, (high - low).length / 2
    if name == 'dial':
        mid, reach = Vector((mid.x, mid.y, 2.0)), .55
    a, b = math.radians({'dial': 12, 'chandelier': 10}.get(name, 28)), math.radians(-6 if name == 'chandelier' else 10)
    away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    camera.location = mid + away * reach * 4.3
    camera.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
    shot = os.path.join(ROOT, 'pictures', f'_decor_{name}.png')
    scene.render.filepath = shot
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(shot)
    pixels = np.empty(S * S * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    tiles.append(pixels.reshape(S, S, 4))
    bpy.data.images.remove(image)
    os.remove(shot)
sheet = np.concatenate([np.concatenate(tiles[5:], axis=1), np.concatenate(tiles[:5], axis=1)], axis=0)
out = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0])
out.pixels.foreach_set(sheet.ravel())
out.filepath_raw, out.file_format = SHEET, 'PNG'
out.save()
bpy.data.images.remove(out)
for o in bpy.data.objects:
    o.hide_render = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'furniture-decor.blend'), compress=True)
print('DONE')
