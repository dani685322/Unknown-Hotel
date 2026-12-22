"""Kit of parts for the Waterworks, the pumping galleries under the hotel: glazed brick, riveted iron, copper gone green.

    blender --background --factory-startup --threads 4 --python blender/works_kit.py

Writes src/assets/rooms/works.glb, checks it, dresses two sample halls in scenes/works-kit.blend and takes the pictures.
SHOTS=entrance,left picks pictures (names in SHOTS_, SHOTS=none for none). Original designs, the same joiner as hall_kit.py.

GAME axes: x right, y up, z out of the wall into the room. Every part is modelled where it stands (see CELLAR_BRIEF.md).
The water once stood 2.1 m high down here: everything below that line is slimier, and the line itself is chalk.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import service_kit as service
import hall_kit as hall
from service_kit import *
from hall_parts import lathe_, shifted

GLB = hall.GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'works.glb')
G1, G2, G3, SOOT, JOINT = rgb('#33594a'), rgb('#1c3a31'), rgb('#46786a'), rgb('#141f1b'), rgb('#0e1513')
GREENI, REDI, BLACKI, RUST = rgb('#284a3b'), rgb('#6c2f20'), rgb('#2a3230'), rgb('#80462a')
VERD, COPPER, LIME, MOSS = rgb('#467c6d'), rgb('#96583a'), rgb('#b4b79c'), rgb('#56752c')
CLAY, OXBLOOD, WATER, GLINT, BRASS = rgb('#9a6a4a'), rgb('#6e2a22'), rgb('#0b1b19'), rgb('#3f7467'), GOLD * .9
TIDE = 2.1
NONE = (0, 0, 0)


# ---------------------------------------------------------------- helpers
def bolt(p, at, rot, r, tone, long=1.0): service.bolt(p, at, rot, r, tone * .74, long)


def streak(p, x, top, low, w, tone, z=.004):
    """Something has run down here for years; it fades out toward its tip."""
    m = (top + low) / 2 + (top - low) * .15; p.face([(x, low, z), (x + w * .45, m, z), (x + w, top, z), (x - w, top, z), (x - w * .5, m, z)], [tone * .22, tone * .62, tone, tone, tone * .62], False)


def scale_(p, x, top, low, wide, tone, z, n=5):
    """A beard of limescale: runs of different length side by side."""
    for k in range(n):
        u = (k + rng.uniform(.2, .8)) / n * 2 - 1; long = (top - low) * (1 - .5 * u * u) * rng.uniform(.55, 1.0); w, t, a = wide / n * rng.uniform(.28, .75), tone * rng.uniform(.5, .95), top - rng.uniform(0, .06)
        p.face([(x + u * wide, a - long, z + .0006 * k), (x + u * wide + w * .5, a - long * .45, z + .0006 * k), (x + u * wide + w, a, z + .0006 * k), (x + u * wide - w * .8, a, z + .0006 * k), (x + u * wide - w * .5, a - long * .6, z + .0006 * k)], [t * .2, t * .75, t * .45, t * .45, t * .7], False)


def knit(obj):
    """Shares corners once more, with a wider angle than hall_kit does: the file has to stay small."""
    old = obj.data; n = len(old.vertices); co, no, col, mat = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4), np.zeros(n, int)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col); co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    spots, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        near = spots.setdefault((*np.round(co[v] * 2000).astype(int).tolist(), int(mat[v])), [])
        for w in near:
            if no[v] @ no[w] > .695 and np.abs(col[v, :3] - col[w, :3]).max() < .015 + .34 * col[w, :3].max(): back[v] = back[w]; break
        else: near.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for f in old.polygons:
        loop = [int(back[i]) for i in f.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index)
    mesh = bpy.data.meshes.new(obj.name); mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer
    obj.data = mesh; bpy.data.meshes.remove(old); return obj


def slime(tone, y):
    """What stood under water is darker and greener; along the old water line hangs a rim of chalk."""
    if y < TIDE: tone = blend(tone * .86, rgb('#24452c'), .28 * min(1, (TIDE - y) * 1.5))
    return blend(tone, LIME, .30 * math.exp(-((y - TIDE) / .06) ** 2))


def rusty(tone, x, y, z=0, much=.3): return blend(tone, RUST, much * (.4 + 2.2 * fuzz(x * 1.7 + z, y * 1.7 - z, 5)))


def runs(p, profile, x0, x1, tone, n=4, ends=''):
    """A moulding made of plates: each has its own shade."""
    for k in range(n): p.run(profile, x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n, tone * rng.uniform(.82, 1.18), ('L' if k == 0 and 'L' in ends else '') + ('R' if k == n - 1 and 'R' in ends else ''))


def rivets(p, spots, z, r, tone, rot=NONE):
    for x, y in spots: bolt(p, (x, y, z), rot, r, tone)


def icicle(p, x, y, z, long, r, tone=LIME):
    q = r * 1.35; e = p.add([(x - q, y, z), (x, y, z + q), (x + q, y, z), (x, y, z - q), (x, y - long, z)], [tone * t for t in (.7, .85, .7, .6, 1.6)])
    for i in range(4): p.tie((e + (i + 1) % 4, e + i, e + 4))


def tuft(p, x, y, z, r, tone=MOSS):
    a, tone = rng.uniform(0, 6), tone * rng.uniform(.6, 1.2); e = p.add([(x + r * 1.1 * math.cos(a + i * math.tau / 5), y - r * .1, z - r * 1.1 * math.sin(a + i * math.tau / 5)) for i in range(5)] + [(x, y + r * .55, z)], [tone * .5] * 5 + [tone * 1.4])
    for i in range(5): p.tie((e + i, e + (i + 1) % 5, e + 5))


def handwheel(p, at, rot, r, tone=REDI, stem=.08, n=12, spokes=5, mat=None):
    keep = p.mat; p.mat = mat or keep
    with p.moved(at, rot):
        w = r * .12 + .004; e = p.add([((r + w * math.cos(b)) * math.cos(a), (r + w * math.cos(b)) * math.sin(a), stem + w * math.sin(b)) for a in (k / n * math.tau for k in range(n)) for b in (math.radians(-30), math.radians(90), math.radians(210))], [tone * t for _ in range(n) for t in (.9, 1.5, .9)])
        for k in range(n):
            for i in range(3): j, m = (k + 1) % n, (i + 1) % 3; p.tie((e + k * 3 + i, e + j * 3 + i, e + j * 3 + m, e + k * 3 + m))
        for k in range(spokes): a = k / spokes * math.tau + .3; p.pipe([(0, 0, stem - .01), (r * math.cos(a), r * math.sin(a), stem)], r * .07 + .003, tone * .9, 3)
        p.turn([(r * .14 + .006, 0), (r * .14 + .006, stem + .012, 1.3), (0, stem + .024, 1.6)], BRASS if mat is None else tone * 1.3, 6)
    p.mat = keep


def dial(p, at, r, needle, rot=NONE, n=16, ticks=9, face=CREAM * 1.35, rim=BRASS, mat='brass'):
    """A pressure gauge: the scale runs from lower left over the top to lower right; below there are no figures."""
    keep = p.mat
    with p.moved(at, rot):
        p.mat = mat; p.turn([(r * 1.16, 0, .7), (r * 1.18, r * .26, 1.1), (r * 1.02, r * .32, 1.7), (r * .95, r * .20, .6)], rim, n)
        p.mat = 'walnut'; Z = r * .20
        mid = p.add([(0, 0, Z)], [face * 1.1], False); edge = p.add(disc(r * .97, n, 0, 0, Z), [face * (.62 + .2 * math.sin(k * 1.3)) for k in range(n)], False)
        for k in range(n): p.tie((mid, edge + k, edge + (k + 1) % n))
        def mark(a, r0, r1, w, z, tone, w1=None):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); v = w if w1 is None else w1
            p.face([(c * r0 + s * w, s * r0 - c * w, z), (c * r1 + s * v, s * r1 - c * v, z), (c * r1 - s * v, s * r1 + c * v, z), (c * r0 - s * w, s * r0 + c * w, z)], tone, False)
        for k in range(ticks): q = k / (ticks - 1); mark(220 - 260 * q, r * (.66 if k % 2 == 0 else .74), r * .88, r * (.035 if q < .7 else .06), Z + .001, BLACK if q < .7 else RED * 1.5)
        mark(needle, -r * .22, r * .80, r * .06, Z + .004, BLACK, r * .012)
        if n > 12: p.stud(0, 0, Z + .003, r * .10, rim, .6)
    p.mat = keep


def lie(p, x, y, z0, z1, r, tone, sides=8):
    """A pipe out of the wall toward the viewer."""
    p.pipe([(x, y, z0), (x, y, z1)], r, tone, sides)


def joint(p, at, rot, r, tone, sides=9, wide=.055, bolts=0, fat_=1.36):
    """Two flanges screwed together."""
    sleeve(p, at, rot, r, wide, tone, sides, fat_)
    if bolts:
        with p.moved(at, rot):
            for k in range(bolts): a = (k + .5) / bolts * math.tau; q = r * (1 + fat_) / 2; bolt(p, (q * math.cos(a), q * math.sin(a), wide / 2), NONE, r * .10, tone * 1.5)


def around(cx, cy, rx, ry, a0, a1, n): return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def soft_rect(w, h, x, y, r, n=3):
    """A rectangle with round corners, counter-clockwise."""
    a, b = w / 2 - r, h / 2 - r
    return [q for sx, sy, t in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for q in around(x + sx * a, y + sy * b, r, r, t, t + 90, n)]


def pool(p, x, z, rx, rz, y, tone=WATER, n=16, seed=0.0, mat='brass'):
    """A film of dark water on the floor with a pale rim."""
    keep = p.mat; p.mat = mat
    ring = lambda q, h, t: p.add([(x + q * rx * (1 + .16 * math.sin(3 * a + seed) + .07 * math.sin(5 * a)) * math.cos(a), h, z - q * rz * (1 + .15 * math.cos(2 * a + seed)) * math.sin(a)) for a in (k / n * math.tau for k in range(n))], [t] * n, False)
    a, b, c = ring(1, .001, GLINT * .55), ring(.90, y, tone * 1.5), p.add([(x, y + .0005, z)], [tone], False)
    for k in range(n): j = (k + 1) % n; p.tie((a + k, a + j, b + j, b + k)); p.tie((c, b + k, b + j))
    p.mat = keep


# ---------------------------------------------------------------- walls
def panel(worn=False):
    p = Kit('panel_worn' if worn else 'panel', 5 if worn else 3)
    h, w, Z, gap = .142, .375, .040, .006
    burst = [(-.62, 1.02, .50, .30), (.95, 1.92, .44, .46), (-.98, 2.52, .30, .22)] if worn else []
    lost = {(3, 2), (4, 2), (10, 6), (11, 7), (10, 7)} if worn else set()
    def bare(x, y): return any(((x - a) / r) ** 2 + ((y - b) / s) ** 2 < 1 + .9 * fuzz(x * 4, y * 6, 3) for a, b, r, s in burst)
    quad(p, -1.5, 1.5, 0, 1.75, .010, JOINT); quad(p, -1.5, 1.5, 1.75, 3.60, .010, JOINT)
    rows = [.26] + [.686 + k * h for k in range(4)] + [1.47 + k * h for k in range(8)] + [2.76 + k * h for k in range(5)]
    for j, y in enumerate(rows):
        off = .5 * (j % 2)
        for i in range(-1, 8):
            a, b = max(-1.5, -1.5 + (i + off) * w), min(1.5, -1.5 + (i + 1 + off) * w)
            if b - a < .05: continue
            x, m = (a + b) / 2, y + h / 2
            if (j, i) in lost: continue
            tone = blend(G2, G1, .30 + 1.5 * fuzz(x * .9, m * 1.1, 2)) * rng.uniform(.75, 1.2); k = rng.random()
            if k < .07: tone = G3 * rng.uniform(.55, .8)
            elif k < .12: tone = SOOT * 1.6
            if y > 2.7 and (x / 1.2) ** 2 + ((m - 2.78) / .50) ** 2 < 1: tone = tone * .55
            if y < 1.3: tone = blend(tone, MOSS * .62, 2.4 * fuzz(x * 1.1, m * 1.4, 12) * (1.4 - y))
            lo, hi = (slime(tone * q, v) for q, v in ((.70, y), (1.35, y + h)))
            q = [(a + gap, y + gap), (b - gap, y + gap), (b - gap, y + h - gap), (a + gap, y + h - gap)]
            if bare(x, m):  # the glaze has burst off: rough clay, a step lower
                p.mat = 'walnut'; c = CLAY * rng.uniform(.40, .80); p.face([(u, v, Z - .014) for u, v in q], [c * .7, c * .8, c * 1.25, c * 1.1])
            elif worn and rng.random() < .05 or not worn and rng.random() < .03:  # a corner is gone
                n = rng.randrange(4); u, v = rng.uniform(.05, .12), rng.uniform(.04, .08); sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[n]; o = q[n]
                cut = [(o[0], o[1] + sy * v), (o[0] + sx * u, o[1])]; cut = cut if n % 2 == 0 else cut[::-1]
                p.mat = 'brass'; line = q[:n] + cut + q[n + 1:]; p.face([(c_, d, Z) for c_, d in line], [lo if d < m else hi for c_, d in line]); p.mat = 'walnut'; p.face([(*cut[0], Z - .012), (*o, Z - .012), (*cut[1], Z - .012)], CLAY * .7, False)
            else: p.mat = 'brass'; p.face([(u, v, Z) for u, v in q], [lo, lo * 1.1, hi, hi * .9])
    # blind arch of two colours of brick under the pipes
    p.mat = 'brass'; n = 13
    inner, outer = around(0, 2.78, 1.16, .46, 0, 180, n), around(0, 2.78, 1.36, .64, 0, 180, n)
    for k in range(n):
        if worn and k in (3, 4): continue
        a, b, c, d = inner[k], outer[k], outer[k + 1], inner[k + 1]; mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        q = [(mx + (u - mx) * .95, my + (v - my) * .97) for u, v in (a, b, c, d)]; t = (OXBLOOD * .85 if k % 2 == 0 else G1 * 1.05) * rng.uniform(.75, 1.15)
        p.face([(u, v, .095) for u, v in q], [t * .8, t * 1.2, t * 1.25, t * .8]); p.face([(*q[3], .095), (*q[3], .03), (*q[0], .03), (*q[0], .095)][::-1], t * .5)
    p.mat = 'walnut'
    runs(p, [(.105, 0), (.105, .160, 1.0), (.085, .195, 1.7), (.040, .245, 1.1)], -1.5, 1.5, BLACKI * 1.1, 3)
    girdle = [(.040, 1.255, .6), (.088, 1.262, .7), (.098, 1.280, 1.5), (.098, 1.440, 1.0), (.088, 1.456, 1.7), (.040, 1.468, 1.2)]
    runs(p, girdle, -1.5, 1.5, REDI, 3)
    for k in range(10): bolt(p, (-1.35 + k * .30, 1.36, .098), NONE, .025, REDI * 1.35)
    for x in (-.5, .5): quad(p, x - .055, x + .055, 1.285, 1.435, .104, REDI * .75)
    runs(p, [(.040, 2.612, .6), (.100, 2.625, .7), (.125, 2.660, 1.4), (.125, 2.715, 1.1), (.110, 2.735, 1.7), (.040, 2.760, 1.3)], -1.5, 1.5, GREENI, 3)
    # the fat pipe, half sunk into the wall
    y, fx = .53, .62
    def half_pipe(x0, x1, ry, rz, tone, m=5, shut=False):
        xs = [x0, x1] if shut or x1 - x0 < .5 else [x0, (x0 + x1) / 2 - .1, x1]
        rows_ = [[(x, y + ry * math.sin(a), rz * math.cos(a)) for x in xs] for a in (-PI / 2 + PI * k / m for k in range(m + 1))]
        p.grid(rows_, lambda i, j: blend(tone * (.35, .60, .85, 1.05, 1.35, 1.1)[i], RUST * .8, .9 * abs(fuzz(xs[j] * 2.3, i * .9, 7))))
        if shut:
            for q, s in ((0, -1), (1, 1)): p.face([r[-q] for r in rows_][::s], tone * 1.1)
    for a, b in ((-1.5, -.45), (-.45, .56), (.68, 1.5)): half_pipe(a, b, .125, .096, VERD * rng.uniform(.65, .85))
    for x in (fx - .032, fx + .032): half_pipe(x - .025, x + .025, .158, .1185, (RUST if worn else VERD) * .9, shut=True)
    half_pipe(-.99, -.91, .134, .103, REDI, shut=True)
    if worn:
        crust = LIME * .9
        for a, b, r in ((.55, .655, .048), (.67, .645, .052), (.60, .245, .050), (.74, .245, .042)): tuft(p, a, b, .118 - r * 1.1, r, crust * 1.3)
        for a, long in ((.52, .20), (.60, .27), (.68, .33), (.77, .22)): icicle(p, a, .43, .070, long, .017)
        scale_(p, .66, .175, .06, .24, LIME * .75, .1062, 4); scale_(p, .95, 1.80, 1.48, .30, LIME * .5, .0415, 3)
        for a, low, t in ((-1.05, .72, RUST), (.15, .80, RUST)): streak(p, a, 1.262, low, .030, t * .55, .0415)
        for a, long in ((-.35, .16), (-.28, .28), (.86, .13)): icicle(p, a, 2.62, .10, long, .014)
        for a, b, r in ((-.70, .235, .10), (-.52, .225, .07), (-.86, .22, .06), (1.18, .235, .08), (.05, 1.47, .06)): tuft(p, a, b, .066, min(r, .046))
    else:
        for a, low, t in ((-.86, 1.70, LIME * .45), (.38, .74, RUST * .6), (1.16, 1.86, LIME * .4)): streak(p, a, 2.62 if low > 1.4 else 1.262, low, .022, t, .0415)
        for a, long in ((.30, .10), (.36, .17)): icicle(p, a, 2.62, .10, long, .012)
        for a in (-1.12, .95): tuft(p, a, .235, .070, .045)
    return p.done(.30, .30, dirt=.7)


def post():
    p = Kit('post', 4); q, D = .272, .135
    for y0, y1, a, b in ((0, 1.05, .55, .75), (1.05, 2.05, .75, .8), (2.05, 2.15, 0, 0), (2.15, 3.4, .95, .85), (3.4, 4.8, .75, .55)):
        a, b = (rusty(slime(GREENI * k, y), y, k, 1, .16) for k, y in ((a, y0), (b, y1))) if a else (slime(GREENI * .8, TIDE),) * 2
        p.face([(-q, y0, D), (q, y0, D), (q, y1, D), (-q, y1, D)], [a, a, b, b])
        for s in (-1, 1): p.face([(s * q, y0, D), (s * q, y0, 0), (s * q, y1, 0), (s * q, y1, D)][::s], [a * .9, a * .9, b * .9, b * .9][::s])
    for k in range(8):
        for s in (-1, 1): bolt(p, (s * .222, .47 + k * .50, D), NONE, .024, GREENI * 1.2)
    p.wrap([(0, 0), (0, .165, .9), (-.018, .195, 1.7), (-.030, .215, 1.2)], .548, .292, BLACKI * 1.1, top=1.1)
    n = 12
    def half(profile, tone, flute=0.0):
        rows = [[((r * (1 - flute * (k % 2))) * math.sin(a), y, .128 + r * (1 - flute * (k % 2)) * math.cos(a)) for k, a in ((k, -PI / 2 + PI * k / n) for k in range(n + 1))] for r, y, *_ in profile]
        p.grid(rows, lambda i, j: slime(tone * (profile[i][2] if len(profile[i]) > 2 else 1) * (1 - 3 * flute * (j % 2)), profile[i][1]))
    half([(.155, .215, .8), (.168, .235, 1.4), (.168, .275, 1.1), (.140, .300, .7)], REDI)
    half([(.142, .30, .8), (.165, .46, 1.1), (.160, .78, 1.2), (.128, .90, 1.0)], GREENI * 1.15, .14)
    half([(.125, .89, .7), (.158, .915, 1.5), (.158, .965, 1.2), (.112, .990, 1.0)], REDI)
    half([(.112, .98), (.108, 1.8, 1.05), (.104, 2.46, 1.1)], GREENI * 1.1)
    half([(.108, 1.62, .7), (.130, 1.655, 1.5), (.108, 1.69, .9)], REDI)
    # a plate the wall lamp can sit on (y 2.75, z .262)
    p.sweep(rect(.27, .50, 0, 2.75), [(0, D), (0, .245), (-.014, .262, 1.6)], BLACKI * 1.4, cap=1.0)
    # the bracket that carries the pipes
    side = [(D, 3.02), (.20, 3.03), (.255, 3.075), (.265, 3.15), (.290, 3.225), (.350, 3.275), (.415, 3.29), (.445, 3.325), (.445, 3.41), (D, 3.41)]; w = .060
    for s in (-1, 1): p.face([(s * w, y, z) for z, y in side][::-s], REDI * .95)
    for (z0, y0), (z1, y1) in zip(side[:8], side[1:9]): p.face([(-w, y0, z0), (w, y0, z0), (w, y1, z1), (-w, y1, z1)], REDI * 1.35)
    for s in (-1, 1):
        with p.moved((s * w, 3.335, .335), (0, 90 * s, 0)): p.turn([(.062, 0, .7), (.052, .012, 1.5), (.030, .012, .6), (0, .018, 1.6)], REDI * 1.2, 8)
        q0 = [(s * .27, 3.41, D), (s * w, 3.12, D), (s * w, 3.41, D)]; p.face([(x, y, D + .02) for x, y, _ in q0][::s], GREENI * 1.3)
    p.block(.50, .030, .445, 0, 3.425, .2225, REDI * 1.1, 'B')
    for cy, cz, r in ((3.68, .265, .197), (4.35, .215, .158)): p.pipe([(0, cy + r * math.sin(a), cz + r * math.cos(a)) for a in (math.radians(-100 + 200 * k / 6) for k in range(7))], .017, BLACKI * 1.9, 3)
    # the hotel's crest: these are the same people's pipes
    keyhole(p, 0, 1.36, .230, .42, BRASS)
    icicle(p, .20, 3.41, .30, .19, .014); icicle(p, -.21, 3.41, .24, .12, .012)
    for x in (-.17, .19): tuft(p, x, .205, .24, .045)
    return p.done(.30, .30, dirt=.7)


def cornice():
    """Three mains side by side on iron hangers; repeats without a seam."""
    p = Kit('cornice', 5); X = 1.625
    A, B, C = (3.68, .265, .182), (4.03, .150, .100), (4.35, .215, .142)
    def main_(spec, tone, n, cuts):
        y, z, r = spec; xs = [-X, *cuts, X]; p.pipe([(x, y, z) for x in xs], r, tone, n)
    main_(A, GREENI * 1.1, 10, (-.55, .55)); main_(B, VERD * .75, 7, (0,)); main_(C, REDI * .9, 8, (0,))
    for x in (.262, .322): sleeve(p, (x, A[0], A[1]), SIDE, A[2], .048, GREENI * 1.2, 10, 1.26)
    for k in range(5): a = math.radians(-70 + k * 50); bolt(p, (.350, A[0] + .205 * math.sin(a), A[1] + .205 * math.cos(a)), SIDE, .017, GREENI * 2)
    for x in (-.40, -.352): sleeve(p, (x, C[0], C[1]), SIDE, C[2], .040, REDI, 9, 1.26)
    sleeve(p, (.95, B[0], B[1]), SIDE, B[2], .16, COPPER, 7, 1.25)
    handwheel(p, (.95, B[0] + .02, B[1] + .10), (20, 0, 0), .105, REDI * 1.3, .10, 10, 4)
    for x in (-.8125, .8125):
        p.block(.055, 1.36, .014, x, 4.12, .482, BLACKI * 1.7, 'BTD')
        for y in (3.468, 3.905, 4.182): p.block(.050, .030, .475, x, y, .2375, BLACKI * 1.5, 'BTF')
        for y in (3.468, 3.905, 4.182): bolt(p, (x, y, .489), NONE, .020, BLACKI * 2.6)
    for x, long in ((.292, .15), (.33, .09), (-1.17, .06), (-.8, .08), (.245, .06)): icicle(p, x, 3.475, .27, min(.07, long), .013)
    for x, low, w, t in ((.90, 3.405, .05, VERD * .5), (-.45, 3.41, .04, RUST * .6)): streak(p, x, 3.95, low, w, t, .004)
    return seam(p.done(.30, .30, dirt=.8), X)


def beam():
    """A riveted lattice girder. Its lower flange hangs at 3.74 m."""
    p = Kit('beam', 6); X, Y0, Y1, n = 5.25, 3.86, 4.62, 14
    low = [(.215, 3.740, .7), (.215, 3.768, 1.6), (.085, 3.776, 1.1), (.075, 3.88, 1.3), (.050, 3.885, 1.6)]
    line = [(-z, y, low[min(k + 1, len(low) - 1)][2]) for k, (z, y, t) in enumerate(low)][::-1] + low
    def tone(x, y, z): return rusty(REDI, x, y * 2, z, .55)
    m = 7
    for i in range(m):
        a, b = -X + 2 * X * i / m, -X + 2 * X * (i + 1) / m
        for (z0, y0, _), (z1, y1, t) in zip(line, line[1:]): q = [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]; p.face(q, [tone(*c) * t for c in q])
    for s in (-1, 1):
        for i in range(2):
            a, b = -X + X * i, X * i
            q = [(a, 4.56, s * .065), (b, 4.56, s * .065), (b, 4.80, s * .065), (a, 4.80, s * .065)]; p.face(q[::s], REDI * .9)
            q = [(a, 4.60, s * .065), (b, 4.60, s * .065), (b, 4.60, s * .215), (a, 4.60, s * .215)]; p.face(q[::s], REDI * .7)
    wide, step = .042, 2 * X / n
    for i in range(n):
        a, b = -X + i * step, -X + (i + 1) * step
        for lean, z in ((1, .030), (-1, -.030)):
            u, v = (a, b) if lean > 0 else (b, a); long = math.hypot(b - a, Y1 - Y0); ox, oy = (Y1 - Y0) / long * wide, -lean * (b - a) / long * wide
            q = [(u + ox, Y0 + oy), (v + ox, Y1 + oy), (v - ox, Y1 - oy), (u - ox, Y0 - oy)]
            for f in (1, -1): line_ = [(x, y, z + f * .014) for x, y in q]; p.face(line_[::f], [tone(*c) * (1.15 if f == lean else .85) for c in line_[::f]])
            under = (0, 1) if lean > 0 else (3, 2)
            (x0, y0), (x1, y1) = q[under[0]], q[under[1]]; f = [(x0, y0, z - .014), (x1, y1, z - .014), (x1, y1, z + .014), (x0, y0, z + .014)]; p.face(f if lean > 0 else f[::-1], REDI * .6)
        for f in (1, -1): bolt(p, ((a + b) / 2, (Y0 + Y1) / 2, f * .044), NONE if f > 0 else BACK, .026, REDI * 1.5)
    for k in range(15):
        x = -X + (k + .5) * 2 * X / 15
        for s in (-1, 1): bolt(p, (x, 3.740, s * .150), DOWN, .021, REDI * 1.5)
    for x, z, long in ((-3.1, .16, .06), (-2.9, -.12, .09), (1.7, .1, .05), (3.65, -.17, .08), (3.8, .15, .05), (.5, -.15, .06)): icicle(p, x, 3.75, z, long * .5, .011)
    return p.done(.35, .32, dirt=.8)


def ceiling():
    """Arched corrugated iron from girder to girder, 4.42 m at its feet and 4.75 m at its crown."""
    p = Kit('ceiling', 8); X, c, foot, rise, waves, m = 5.25, 1.52, 4.42, .32, 28, 5
    R = (c * c + rise * rise) / (2 * rise); a0 = math.asin(c / R); mid = foot + rise - R
    iron = rgb('#41574d')
    drips = [(-4.3, .3, .25), (-2.2, -.5, .35), (.9, .4, .30), (2.5, -.2, .22), (4.4, .1, .30)]
    def tone(x, z, k):
        t = blend(iron, RUST, -.10 + 1.5 * fuzz(x * .55, z * .5, 6)) * (1.35 if k % 2 else .60)
        for dx, dz, r in drips: t = blend(t, LIME * .8, .8 * max(0, 1 - ((x - dx) / r) ** 2 - ((z - dz) / 1.3) ** 2))
        return t * (1.05 - .22 * abs(z))
    rows = []
    for j in range(m + 1):
        a = -a0 + 2 * a0 * j / m; row = []
        for k in range(2 * waves + 1): r = R + (.028 if k % 2 == 0 else -.028); row.append((-X + k * X / waves, mid + r * math.cos(a), r * math.sin(a)))
        rows.append(row)
    p.grid(rows, lambda j, k: tone(rows[j][k][0], rows[j][k][2], k))
    for s in (-1, 1):
        z0, z1 = sorted((s * 1.50, s * 1.8)); y0, y1 = (4.40, 4.415)[::s]; p.face([(-X, y0, z0), (X, y0, z0), (X, y1, z1), (-X, y1, z1)], SOOT * 1.3)
    for x in (-3.5, 0, 3.5): p.pipe([(x, 4.40, -1.55), (x, 4.40, 1.55)], .016, BLACKI * 1.6, 3)
    for dx, dz, r in drips:
        for k in range(4): x, z = dx + rng.uniform(-r, r) * .7, dz + rng.uniform(-.6, .6); icicle(p, x, 4.73 - .13 * z * z, z, rng.uniform(.08, .30), .017)
    return p.done(.5, .45, dirt=.6)


# ---------------------------------------------------------------- walls across the hall
def plates(p, x0, x1, ys, F, tone, cols=1, studs=4):
    """Riveted iron plates, each with its own shade."""
    for i in range(cols):
        a, b = x0 + (x1 - x0) * i / cols, x0 + (x1 - x0) * (i + 1) / cols
        for y0, y1 in zip(ys, ys[1:]):
            k = rng.uniform(.78, 1.12); t = slime(tone, (y0 + y1) / 2) * k; c = [(a + .007, y0 + .007), (b - .007, y0 + .007), (b - .007, y1 - .007), (a + .007, y1 - .007)]
            p.face([(x, y, F + .014) for x, y in c], [rusty(slime(tone * k * q, y), x, y, F, .42) for (x, y), q in zip(c, (1.05, 1.2, 1.95, 1.7))])
            for k in range(studs):
                x = a + (k + .5) * (b - a) / studs
                bolt(p, (x, y1 - .07, F + .014), NONE, .028, GREENI * 2.1)


def around_hole(p, edge, F, profile, tone, bolts, z, r, closed=False, out=.12):
    p.sweep(edge, shifted_up(profile, F), tone, closed)
    pts = [Vector(q) for q in edge] + ([Vector(edge[0])] if closed else []); total = sum((b - a).length for a, b in zip(pts, pts[1:])); want = [(k + .5) * total / bolts for k in range(bolts)]; run_ = 0
    for a, b in zip(pts, pts[1:]):
        long = (b - a).length
        while want and want[0] <= run_ + long:
            q = a.lerp(b, (want.pop(0) - run_) / long); u = (b - a).normalized(); bolt(p, (q.x + u.y * out, q.y - u.x * out, z), NONE, r, tone * 1.6)
        run_ += long


def shifted_up(profile, F): return [(o, F + z, *t) for o, z, *t in profile]


def divider():
    p = Kit('divider', 101); A, TOP, R, F, X = 2.38, 3.72, .85, .17, 5.25
    arcs = around(A - R, TOP - R, R, R, 0, 90, 5); top = arcs + [(-x, y) for x, y in arcs[::-1]]; edge = [(A, 0)] + top + [(-A, 0)]
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            for s in (-1, 1):
                x0, x1 = sorted((s * A, s * X)); quad(p, x0, x1, 0, TOP - R, F, SOOT * 1.4); quad(p, x0, x1, TOP - R, 4.8, F, SOOT * 1.4)
                a, b = sorted((s * 2.98, s * X)); plates(p, a, b, (.26, 1.28, 2.44, 3.60, 4.74), F, GREENI, 2, 2)
                p.block(.09, 4.48, .05, s * 4.115, 2.50, F + .035, REDI * .8, 'BTD')
                if s > 0:  # how high the water has stood: the red line is over your head, the other one is newer
                    for k in range(12): quad(p, 3.05, 3.05 + (.20 if k % 4 == 0 else .10), .40 + k * .17 - .010, .40 + k * .17 + .010, F + .0155, CREAM * .75, False)
                    quad(p, 3.05, 3.62, 2.10, 2.135, F + .0155, RED * 1.7, False); quad(p, 3.05, 3.90, 3.30, 3.325, F + .0155, CREAM, False)
                a, b = sorted((s * 2.70, s * X)); runs(p, [(F + .10, 0), (F + .10, .17), (F + .07, .21, 1.7), (F, .25, 1.2)], a, b, BLACKI * 1.1, 2)
                p.run([(F, 2.36, .6), (F + .07, 2.37, .7), (F + .08, 2.39, 1.5), (F + .08, 2.49, 1.0), (F + .07, 2.51, 1.7), (F, 2.52, 1.2)], a, b, REDI)
                for k in range(7): bolt(p, (s * (2.95 + k * .34), 2.44, F + .08), NONE, .026, REDI * 1.5)
                # the slot the gate comes down in, with the rack it is wound up by
                for x, t in ((2.80, 1.0), (2.56, 1.15)): p.block(.055, 4.8, .15, s * x, 2.4, F + .075, GREENI * t, 'BTD')
                for k in range(7): p.block(.15, .20, .05, s * 2.68, .52 + k * .47, F + .03, RUST * (.55 if k % 4 else .9), 'BLRD')
                p.pipe([(s * 5.0, .2, F + .06), (s * 5.0, 2.30, F + .06)], .045, VERD * .9, 6)
            for (a, b), (c, d) in zip(top, top[1:]): p.face([(a, b, F), (a, 4.8, F), (c, 4.8, F), (c, d, F)], SOOT * 1.5)
            around_hole(p, edge, F, [(.17, 0), (.17, .07, 1.0), (.155, .085, 1.6), (.035, .085, 1.0), (0, .055, 1.5), (0, -.03, .7)], REDI * .95, 20, F + .085, .026, out=.095)
            # the lock gate, wound up over your head
            y0, y1, g, G = 3.70, 4.66, F + .055, F + .115
            quad(p, -2.52, 0, y0, y1, G, GREENI * .8); quad(p, 0, 2.52, y0, y1, G, GREENI * .95)
            p.face([(-2.52, y0, 0), (2.52, y0, 0), (2.52, y0, G), (-2.52, y0, G)], BLACKI * .5)
            p.run([(G, y0 - .02, .6), (G + .055, y0 - .02, .6), (G + .055, y0 + .10, 1.0), (G, y0 + .13, 1.5)], -2.52, 2.52, rgb('#3a2c1e') * 1.1)
            p.run([(G, 4.52, .6), (G + .05, 4.53, .7), (G + .05, 4.62, 1.1), (G, 4.66, 1.6)], -2.52, 2.52, REDI)
            for k in range(8): x = -2.24 + k * .64; p.block(.085, .72, .055, x, 4.175, G + .0275, REDI * rng.uniform(.8, 1.1), 'BTD'); rivets(p, [(x, 3.95), (x, 4.42)], G + .055, .024, REDI * 1.5)
            for k in range(3): p.stud(-.62 + k * .62, 4.18, G, .05, BRASS * .7, .5)
            for k in range(8): x = -2.25 + k * .62 + rng.uniform(-.1, .1); icicle(p, x, 3.69, G + .02, rng.uniform(.03, .085), .013, LIME if k % 3 else MOSS * .8)
            quad(p, -X, X, 4.70, 4.80, F + .02, BLACKI)
    for (a, b), (c, d) in zip(edge, edge[1:]): p.face([(a, b, F), (c, d, F), (c, d, -F), (a, b, -F)], [slime(BLACKI * 1.3, q) for q in (b, d, d, b)])
    return p.done(.45, .30, dirt=.8)


def divider_b():
    p = Kit('divider_b', 102); M, TOP, R, F, X = 1.74, 3.70, .62, .17, 5.25; C, sw, y0, y1, r = 3.52, .80, .50, 3.02, .34
    arcs = around(M - R, TOP - R, R, R, 0, 90, 4); top = arcs + [(-x, y) for x, y in arcs[::-1]]; edge = [(M, 0)] + top + [(-M, 0)]
    hole = lambda c: soft_rect(2 * sw, y1 - y0, c, (y0 + y1) / 2, r, 2)
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            g = -1 if turn else 1
            for s in (-1, 1):
                c = s * C; span = lambda a, b: sorted((s * a, s * b)); back = SOOT * 1.6
                for a, b, u, v in ((M, C - sw, 0, TOP - R), (C + sw, X, 0, 4.8), (C - sw, C + sw, 0, y0), (C - sw, C + sw, y1, 4.8)): quad(p, *span(a, b), u, v, F, back)
                quad(p, *span(M, C - sw), TOP - R, 4.8, F, back)
                line = hole(c)
                for k in range(4): e = line[3 * k:3 * k + 3]; corner = (c + (sw if k < 2 else -sw), y0 if k in (0, 3) else y1); p.face([(*corner, F)] + [(*q, F) for q in e[::-1]], back)
                around_hole(p, line, F, [(.15, 0), (.145, .085, 1.0), (.02, .085, 1.1), (0, .06, 1.6), (0, -.02, .6)], REDI, 12, F + .085, .026, True, .085)
                plates(p, *span(C + sw + .20, X), (.26, 1.80, 3.40), F, GREENI, 1, 2)
                plates(p, *span(M + .20, X), (3.50, 4.72), F, GREENI, 3, 2)
                p.run([(F + .10, 0), (F + .10, .17), (F + .07, .21, 1.7), (F, .25, 1.2)], *span(M + .18, X), BLACKI * 1.1)
                # tall pipe between the openings
                p.pipe([(s * 2.32, .2, F + .07), (s * 2.32, 3.42, F + .07)], .070, VERD * .85, 7)
                joint(p, (s * 2.32, 2.2, F + .07), UP, .070, VERD * .9, 7, .06, 0, 1.3)
                if s * g > 0: handwheel(p, (s * 2.32, 1.36, F + .10), NONE, .12, REDI * 1.3, .06, 10, 4)
                if s * g < 0:  # a hatch, screwed shut
                    p.sweep(soft_rect(2 * sw - .03, y1 - y0 - .03, c, (y0 + y1) / 2, r, 2), [(0, F - .05), (-.03, F - .03, 1.5), (-.10, F - .03, 1.0), (-.13, F - .06, .7)], GREENI * 1.1, cap=.95)
                    for k in range(6):
                        a = (k + .5) / 6 * math.tau; q = (c + .62 * math.cos(a), (y0 + y1) / 2 + 1.02 * math.sin(a))
                        with p.moved((*q, F - .06), (0, 0, math.degrees(a))): p.block(.24, .06, .06, .09, 0, .05, BLACKI * 1.8, 'BD')
                    handwheel(p, (c, 1.55, F - .06), NONE, .27, REDI * 1.4, .13, 12, 5)
                    p.sweep([(a, b) for a, b, _ in disc(.15, 11, c, 2.32)], [(.045, F - .06), (.025, F - .02, 1.4), (0, F - .05, .8)], BRASS, cap=False); p.face(disc(.15, 11, c, 2.32, F - .052), [WATER * (1.2 + .9 * math.sin(k / 11 * math.tau)) for k in range(11)], False); p.mat = 'walnut'
                    scale_(p, c, 1.28, y0 + .16, .40, LIME * .5, F - .058, 5)
    for (a, b), (c, d) in zip(edge, edge[1:]): p.face([(a, b, F), (c, d, F), (c, d, -F), (a, b, -F)], [slime(BLACKI * 1.3, q) for q in (b, d, d, b)])
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)): around_hole(p, edge, F, [(.17, 0), (.165, .10, 1.0), (.03, .10, 1.1), (0, .07, 1.6), (0, -.02, .6)], GREENI * 1.35, 16, F + .10, .028, out=.095)
    line = hole(C)  # the grating: you can look through and not get through
    for a, b in zip(line, line[1:] + line[:1]): p.face([(*b, F), (*a, F), (*a, -F), (*b, -F)][::-1], BLACKI)
    for k in range(7):
        x = C - .66 + k * .22; pts = [(x, y0, 0), (x, y1, 0)]
        if k in (3, 4): d = -.09 if k == 3 else .10; pts = [(x, y0, 0), (x + d * .3, 1.2, .02), (x + d, 1.65, .05), (x + d * .4, 2.1, .02), (x, y1, 0)]   # two have been pushed apart
        p.pipe(pts, .025, BLACKI * 2.0, 4)
    for y in (.95, 2.55):
        for z in (1, -1): p.face([(C - sw, y - .035, z * .034), (C + sw, y - .035, z * .034), (C + sw, y + .035, z * .034), (C - sw, y + .035, z * .034)][::z], REDI)
        for e in (1, -1): p.face([(C - sw, y + e * .035, .034), (C + sw, y + e * .035, .034), (C + sw, y + e * .035, -.034), (C - sw, y + e * .035, -.034)][::e], REDI * (1.3 if e > 0 else .6))
    for z in (-1, 1): quad_turn(p, z, M)
    return p.done(.45, .30, dirt=.8)


def quad_turn(p, z, M):
    """The blank strip over the middle opening, on both faces: a brass-edged plate with the hotel's crest."""
    with p.moved(rot=(0, 0 if z > 0 else 180, 0)):
        R, TOP, F = .62, 3.70, .17; arcs = around(M - R, TOP - R, R, R, 0, 90, 4); top = arcs + [(-x, y) for x, y in arcs[::-1]]
        for (a, b), (c, d) in zip(top, top[1:]): p.face([(a, b, F), (a, 4.8, F), (c, 4.8, F), (c, d, F)], SOOT * 1.6)
        plates(p, -1.55, 1.55, (3.90, 4.72), F, GREENI, 2, 3); keyhole(p, 0, 4.30, F + .016, 1.15, BRASS)
        for k in range(5): icicle(p, -1.0 + k * .5, 3.70, .12, .035 + .012 * (k % 3), .012)


# ---------------------------------------------------------------- the pipe rack
def screen():
    """Eleven pipes in a row, tall at the wall and lower at the end. They have mouths, like the pipes of an organ."""
    p = Kit('screen', 103); n = 11
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            g = -1 if turn else 1
            a, b = sorted((0, g * 3.02)); p.run([(.20, 0), (.20, .10, 1.0), (.17, .13, 1.6), (0, .14, 1.2)], a, b, BLACKI * 1.2)
            for y, t in ((1.06, REDI), (1.98, REDI)): p.run([(.10, y - .045, .6), (.125, y - .04, .8), (.125, y + .04, 1.1), (.10, y + .045, 1.6), (.0, y + .046, 1.2)], a, b, t)
            for k in range(6): bolt(p, (g * (.33 + k * .53), 1.06 if k % 2 else 1.98, .125), NONE, .028, REDI * 1.6)
    p.pipe([(0, .36, 0), (1.5, .36, 0), (3.02, .36, 0)], .165, GREENI * 1.1, 9)
    for x in (1.52,): joint(p, (x, .36, 0), SIDE, .165, GREENI * 1.2, 9, .08, 0, 1.24)
    for k in range(n):
        x, t = .20 + k * .265, k / (n - 1); r = (.098, .072)[k % 2] * (1 - .12 * t); high = 4.62 - 2.05 * (t * t * (3 - 2 * t)) - (.22 if k % 2 else 0); tone = (VERD * .92, REDI, GREENI * 1.25, VERD * .75)[(k * 3) % 4]
        with p.stand(x, 0, 0): p.turn([(r * 1.35, .47, .7), (r, .57, 1.5), (r, 1.15, .75), (r, 2.10, 1.0), (r, high - .10, .95), (r * 1.25, high - .08, 1.5), (r * 1.15, high, 1.4)], tone, 8); p.face(disc(r * 1.15, 8, 0, 0, high), BLACK, False)
        for z, rot in ((1, 0), (-1, 180)):
            with p.moved((x, 0, 0), (0, rot, 0)):  # the mouth: a black slot under a lip
                q = r * .62; e = r * .84
                p.face([(-q, 1.50, e), (q, 1.50, e), (q, 1.585, e + .012), (-q, 1.585, e + .012)], BLACK * .25, False)
                p.face([(-q, 1.585, e + .012), (q, 1.585, e + .012), (0, 1.80, r + .004)], tone * 1.5); p.face([(-q * 1.1, 1.455, r * .82), (q * 1.1, 1.455, r * .82), (q, 1.50, r * .98), (-q, 1.50, r * .98)], tone * 1.6)
    for k in range(4):
        x = .73 + k * .53
        for z, rot in ((1, 0), (-1, 180)):
            if (k + (z > 0)) % 2: handwheel(p, (x, .80, z * .06), (0, rot, 0), .115, REDI * 1.35, .115, 10, 4)
    for z, rot in ((1, 0), (-1, 180)): dial(p, (1.525, 2.28, z * .075), .115, -90, (0, rot, 0), 11, 5, mat='walnut')
    # the wall end and the last post
    p.block(.10, 4.8, .34, .05, 2.4, 0, GREENI, 'LTD')
    for z in (1, -1): rivets(p, [(.05, .5 + .5 * k) for k in range(9)], z * .17, .022, GREENI * 1.5, NONE if z > 0 else BACK)
    with p.stand(3.12, 0, 0):
        p.sweep(rect(.34, .40), [(0, 0), (0, .16), (-.03, .20, 1.6)], BLACKI * 1.2, cap=1.1)
        p.turn([(.13, .19), (.14, .24, 1.5), (.10, .30, .8), (.085, .92, 1.2), (.115, .96, 1.5), (.080, 1.03, .9), (.075, 2.16, 1.1), (.115, 2.24, 1.5), (.115, 2.30, 1.3), (.05, 2.33), (.11, 2.46, 1.3), (.06, 2.58, 1.3), (0, 2.61, 1.5)], GREENI * 1.25, 8)
    for x, long in ((.6, .14), (1.4, .10), (2.2, .17), (2.45, .08)): icicle(p, x, 1.94, .115, long, .013); icicle(p, x + .2, 1.94, -.115, long, .013)
    for x, z in ((.5, .19), (1.8, .185), (2.6, .19), (.9, -.19), (2.1, -.19)): tuft(p, x, .14, z * .9, .05)
    return p.done(.4, .30, dirt=.8)


def column():
    p = Kit('column', 104); n = 16
    slim = lambda t: lambda a, y: slime(t, y)
    with p.stand():
        p.sweep([(.495 * math.cos(a), .495 * math.sin(a)) for a in ((k + .5) / 8 * math.tau for k in range(8))], [(0, 0), (0, .15), (-.03, .19, 1.7)], BLACKI * 1.1, cap=1.2)
        p.turn([(.40, .19, .8), (.425, .225, 1.5), (.425, .27, 1.2), (.35, .31, .8)], REDI, n)
    def flutes(profile, tone, f, m=20):
        rows = [[(r * (1 - f * (k % 2)) * math.sin(k / m * math.tau), y, r * (1 - f * (k % 2)) * math.cos(k / m * math.tau)) for k in range(m + 1)] for r, y, *_ in profile]
        p.grid(rows, lambda i, j: slime(tone * (profile[i][2] if len(profile[i]) > 2 else 1) * (.62 if j % 2 else 1.25), profile[i][1]))
    flutes([(.33, .31, .8), (.36, .55, 1.1), (.34, .98, 1.2), (.27, 1.16, 1.0)], GREENI * 1.1, .11)
    lathe_(p, [(.26, 1.15, .7), (.315, 1.18, 1.5), (.315, 1.25, 1.1), (.26, 1.29, 1.4)], slim(REDI * 1.05), n)
    flutes([(.245, 1.28, .8), (.240, 2.04, 1.0), (.238, 2.16, 1.0), (.215, 3.56, 1.0)], GREENI * 1.1, .10)
    p.mat = 'brass'; lathe_(p, [(.215, 3.53, .7), (.262, 3.57, 1.5), (.215, 3.62, .9)], BRASS * .9, n); lathe_(p, [(.25, 2.40, .7), (.262, 2.42, 1.5), (.262, 2.50, 1.1), (.24, 2.52, 1.4)], BRASS * .7, n)
    for t in (0, 180):
        with p.moved(rot=(0, t, 0)): keyhole(p, 0, 2.46, .258, .75, BRASS)
    p.mat = 'walnut'
    lathe_(p, [(.205, 3.60, .6), (.200, 4.00, .7), (.225, 4.20, .8), (.36, 4.34, 1.1)], REDI * .8, n)
    for k in range(8):
        with p.moved(rot=(0, k * 45, 0)): p.leaf(0, 3.61, .212, .22, .66, .27 if k % 2 else .19, VERD * (1.6 if k % 2 else 1.2))
    with p.stand():
        p.sweep(rect(.80, .80), [(-.10, 4.31, .6), (0, 4.335, .7), (.06, 4.40, 1.5), (.06, 4.46, 1.2), (.02, 4.50, 1.6), (-.10, 4.51, 1.2)], GREENI * 1.1); p.sweep(rect(.66, .66), [(0, 4.50), (0, 4.80)], BLACKI * 1.2)
    for t in (0, 90, 180, 270):
        with p.moved(rot=(0, t, 0)): rivets(p, [(0, 4.65)], .33, .034, BLACKI * 2.4)
    for a, long in ((20, .14), (32, .08), (200, .12), (150, .06)): icicle(p, .40 * math.sin(math.radians(a)), 4.35, .40 * math.cos(math.radians(a)), long, .013)
    for a in (40, 170, 285): tuft(p, .42 * math.sin(math.radians(a)), .185, .42 * math.cos(math.radians(a)), .055)
    return p.done(.4, .30, dirt=.8)


# ---------------------------------------------------------------- floor
def ground(p, x0, x1, z0, z1, h, tone, ao=False): p.face([(x0, h, z1), (x1, h, z1), (x1, h, z0), (x0, h, z0)], tone, ao)


def seam_z(obj, at):
    """Both ends of the grating get the same colours."""
    col = obj.data.color_attributes['Col'].data; ends = {}
    for v in obj.data.vertices:
        if abs(abs(v.co.y) - at) < 1e-4: ends.setdefault((round(v.co.x, 3), round(v.co.z, 4)), []).append(v.index)
    for both in ends.values():
        mean = np.mean([col[i].color[:3] for i in both], 0)
        for i in both: col[i].color = (*mean, 1)
    return obj


def track():
    """Chequer plates to walk on, gratings on both sides, black water under them."""
    p = Kit('track', 41); X, Z, y, P = 1.4, 1.625, .024, .50; bar = BLACKI * 1.9
    p.mat = 'brass'
    for s in (-1, 1):
        a, b = sorted((s * P, s * 1.32)); m = 5
        p.grid([[(a, .003, z), (b, .003, z)] for z in (Z - 2 * Z * k / m for k in range(m + 1))], lambda i, j: WATER * (1.0 + .5 * math.sin(i * 2 * PI / m + j)), False)
        for k in range(9):
            x, z, long, w = s * rng.uniform(P + .08, 1.24), rng.uniform(-1.45, 1.45), rng.uniform(.10, .26), rng.uniform(.012, .030); x0, x1 = max(P + .02, abs(x) - long / 2), min(1.30, abs(x) + long / 2); x0, x1 = sorted((s * x0, s * x1))
            p.face([(x0, .0042, z), ((x0 + x1) / 2, .0042, z + w), (x1, .0042, z + .3 * w), ((x0 + x1) / 2 + .02, .0042, z - w * .5)], GLINT * rng.uniform(.6, 1.5), False)
    p.mat = 'walnut'
    n = 24
    for k in range(n):
        z = -Z + (k + .5) * 2 * Z / n; t = bar * rng.uniform(.7, 1.15); ground(p, -1.32, 1.32, z - .014, z + .014, y - .0015, t)
        p.face([(-1.32, .006, z + .017), (1.32, .006, z + .017), (1.32, y - .0015, z + .014), (-1.32, y - .0015, z + .014)], t * .35, False)
    for s in (-1, 1):
        for x in (.77, 1.05): ground(p, s * x - .013, s * x + .013, -Z, Z, y + .001, bar)
        a, b = sorted((s * 1.30, s * 1.388)); ground(p, a, b, -Z, Z, y + .002, REDI * .75)
        q = [(s * 1.4, 0, Z), (s * 1.4, 0, -Z), (s * 1.388, y + .002, -Z), (s * 1.388, y + .002, Z)]; p.face(q[::s], REDI * .5, False)
    for i, (z0, z1) in enumerate(((-Z + .007, -.007), (.007, Z - .007))):
        t = BLACKI * (1.15, 1.35)[i]; e = .012
        ground(p, -P, P, *((-Z, -Z + .02) if i == 0 else (Z - .02, Z)), y - .0008, BLACK * .3); ground(p, -P, P, *((-.02, 0) if i == 0 else (0, .02)), y - .0008, BLACK * .3); a = [(-P, z1), (P, z1), (P, z0), (-P, z0)]; b = [(-P + e, z1 - e), (P - e, z1 - e), (P - e, z0 + e), (-P + e, z0 + e)]
        for k in range(4): j = (k + 1) % 4; p.face([(a[k][0], y - .0006, a[k][1]), (a[j][0], y - .0006, a[j][1]), (b[j][0], y, b[j][1]), (b[k][0], y, b[k][1])], t * .7, False)
        m = 3
        p.grid([[(u, y, z1 - e - (z1 - z0 - 2 * e) * k / m) for u in (-P + e, 0, P - e)] for k in range(m + 1)], lambda r, c: t * (1.25 if c == 1 else .8) * rng.uniform(.9, 1.1), False)
        for r in range(8):
            for c in range(5):
                x, z = -.36 + c * .18, z0 + .11 + r * (z1 - z0 - .22) / 7; u, v = (.050, .012) if (r + c) % 2 else (.012, .050)
                p.face([(x, y + .0045, z + v), (x + u, y + .0045, z), (x, y + .0045, z - v), (x - u, y + .0045, z)], t * 1.75, False)
        for sx in (-1, 1):
            for z in (z0 + .06, z1 - .06): p.face([(sx * .455 + .018 * math.cos(q), y + .004, z - .018 * math.sin(q)) for q in (k / 6 * math.tau for k in range(6))], REDI * 1.1, False)
    return seam_z(p.done(.1, 1, dirt=.4), Z)


# ---------------------------------------------------------------- lamps
def lamp_hang():
    p = Kit('lamp_hang', 13); E = rgb('#1f6b4c')
    with p.stand():
        p.turn([(.030, 4.02), (.030, 4.66), (.10, 4.72, 1.4), (.10, 4.80, 1.2)], BLACKI * 1.8, 7)
        p.mat = 'brass'
        p.turn([(.374, 3.655, .8), (.385, 3.672, 1.9), (.300, 3.765, 1.0), (.150, 3.875, 1.25), (.085, 3.915, 1.4), (.085, 3.99, 1.0), (.030, 4.04, 1.4)], E, 16)
        p.turn([(.09, 3.90, .8), (.150, 3.865, 1.0), (.300, 3.755, 1.0), (.374, 3.657, .9)], rgb('#c9d2b8') * 1.3, 16)
        p.turn([(.062, 3.74, .8), (.062, 3.90, 1.0)], BRASS, 8)
        for k in range(3):
            a = k * PI / 3; c, s = math.cos(a), math.sin(a)
            p.pipe([(q * c, q * s, z) for q, z in ((.095, 3.78), (.118, 3.62), (.105, 3.47), (.045, 3.378), (-.045, 3.378), (-.105, 3.47), (-.118, 3.62), (-.095, 3.78))], .0068, BRASS * .8, 3)
        for z, r in ((3.56, .116),): ring = [(r * math.cos(a), r * math.sin(a), z) for a in (k / 10 * math.tau for k in range(10))]; p.pipe(ring + ring[:2], .0065, BRASS * .8, 3)
        p.mat = 'glow-lamp'; p.turn([(0, 3.425), (.040, 3.435), (.074, 3.50), (.070, 3.57), (.040, 3.66), (.036, 3.76)], PAGE, 10)
    return p.done(.15, .45, [((0, 3.52, 0), np.array([1.2, 1.35, 1.05]), 1.6, .60)], dirt=.4)


def lamp_wall():
    p = Kit('lamp_wall', 14); ring = lambda w, h, n=14, z=0: [(w * math.cos(a), h * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    p.sweep(ring(.150, .225), [(0, 0), (0, .030, .9), (-.012, .042, 1.6), (-.040, .045, 1.1), (-.046, .070, 1.0), (-.054, .078, 1.6), (-.066, .060, .7)], GREENI * 1.2)
    for a in (45, 135, 225, 315): bolt(p, (.128 * math.cos(math.radians(a)), .196 * math.sin(math.radians(a)), .042), NONE, .014, BRASS * 1.2)
    p.sweep(rect(.10, .05, 0, .222), [(0, 0), (0, .060), (-.01, .07, 1.5)], BLACKI * 1.5, cap=1.1)
    p.mat = 'brass'; bar = BRASS * .75
    for x in (-.045, .045): p.pipe([(x, y, z) for y, z in ((-.170, .065), (-.158, .130), (-.105, .195), (0, .222), (.105, .195), (.158, .130), (.170, .065))], .0085, bar, 3)
    for y in (-.075, .075): p.pipe([(x, y, z) for x, z in ((-.098, .065), (-.088, .135), (-.045, .200), (.045, .200), (.088, .135), (.098, .065))], .0085, bar, 3)
    p.mat = 'glow-lamp'; p.sweep(ring(.086, .158, 12), [(0, .055), (-.004, .110), (-.024, .155), (-.055, .180)], PAGE, cap=1)
    return p.done(.12, .45, [((0, 0, .15), np.array([1.2, 1.35, 1.05]), 1.4, .32)], dirt=.4)


# ---------------------------------------------------------------- doors
def frame(p, tone, w=.54, h=2.50):
    """Iron casing 1.5 wide and 2.9 high, 0.19 deep; the leaf lies at z = 0.125."""
    p.sweep([(w, 0), (w, h), (-w, h), (-w, 0)], [(.205, 0), (.205, .150), (.190, .165, 1.6), (.045, .165, 1.0), (.040, .185, 1.2), (.025, .190, 1.6), (0, .185, 1.2), (0, .10, .5)], tone, False)
    p.wrap([(0, h + .200), (0, 2.80, 1.0), (.012, 2.815, .8), (.018, 2.86, 1.4), (-.02, 2.90, 1.6)], 1.45, .165, tone * 1.05, top=1.1)
    for s in (-1, 1): rivets(p, [(s * (w + .115), .20 + k * .36) for k in range(7)], .165, .024, tone * 1.5)
    rivets(p, [(-.50 + k * .25, h + .115) for k in range(5)], .165, .024, tone * 1.5)
    p.face([(-w, .010, .19), (w, .010, .19), (w, .035, .125), (-w, .035, .125)], BLACKI * 1.6)


def door_a():
    """Watertight: a hand wheel, six dogs, and somebody has painted it red."""
    p = Kit('door_a', 11); frame(p, GREENI * .95); t = REDI * 1.05; F = .125
    quad(p, -.54, .54, 0, 2.5, .110, BLACK * .3)
    p.sweep(soft_rect(1.03, 2.42, 0, 1.265, .16, 2), [(0, .110), (0, F, 1.0), (-.015, F + .012, 1.6), (-.085, F + .012, 1.05), (-.10, F, .7)], t, cap=False)
    line = lambda x, y: slime(rusty(t, x, y, 0, .4), y)
    for y0, y1 in ((.16, .80), (.80, 1.70), (1.70, 2.37)): q = [(-.42, y0), (.42, y0), (.42, y1), (-.42, y1)]; p.face([(x, y, F) for x, y in q], [line(x, y) for x, y in q])
    for y in (.80, 1.72): p.run([(F, y - .055, .6), (F + .014, y - .050, .8), (F + .014, y + .050, 1.1), (F, y + .055, 1.7)], -.42, .42, t * .85); rivets(p, [(-.34 + k * .17, y) for k in range(5)], F + .014, .020, t * 1.5)
    for s in (-1, 1): rivets(p, [(s * .467, .36 + k * .45) for k in range(5)], F + .012, .017, t * 1.4)
    handwheel(p, (0, 1.26, F), NONE, .235, BLACKI * 2.0, .048, 14, 6)
    for y in (.52, 1.26, 2.0):
        for s in (-1, 1):
            with p.moved((s * .47, y, F + .010), (0, 0, s * (12 if y > 1 else -8))): p.block(.20, .050, .045, 0, 0, .022, BLACKI * 2, 'B')
    p.mat = 'brass'; p.sweep([(a, b) for a, b, _ in disc(.100, 14, 0, 2.05)], [(.040, F), (.036, F + .020, 1.2), (.010, F + .028, 1.6), (0, F + .006, .7)], BRASS); p.face(disc(.100, 14, 0, 2.05, F + .005), [blend(WATER * .7, GLINT * .5, .5 + .5 * math.sin(k / 14 * math.tau)) for k in range(14)], False)
    p.sweep(notched(.20, .10, 0, 1.94 - 1.50, .016), [(0, F), (-.003, F + .008, 1.3)], CREAM * .9, cap=1); p.mat = 'walnut'
    for x, w in ((-.30, .03), (.12, .022), (.34, .03)): streak(p, x, .74, .20, w, RUST * .5, F + .001)
    return p.done(.28, .30, dirt=.8)


def door_b():
    """Plates and bars. It is held shut from this side, and it leaks from the other."""
    p = Kit('door_b', 12); frame(p, REDI * .9); F = .125; t = GREENI * 1.15
    quad(p, -.54, .54, 0, 2.5, .110, BLACK * .3)
    for i in (0, 1):
        x0, x1 = (-.53, -.004) if i == 0 else (.004, .53)
        for y0, y1 in ((.04, .86), (.87, 1.68), (1.69, 2.49)):
            tone = [slime(rusty(t * rng.uniform(.85, 1.1), x, y, 0, .4), y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; p.face([(x0, y0, F), (x1, y0, F), (x1, y1, F), (x0, y1, F)], tone)
            rivets(p, [(x, y) for x in (x0 + .05, x1 - .05) for y in (y0 + .09, y1 - .09)], F, .020, t * 1.5)
    for y in (.62, 1.90):  # two bars in cleats
        p.sweep(rect(1.02, .11, 0, y), [(0, F + .012), (0, F + .045, .9), (-.008, F + .052, 1.6)], RUST * .75, cap=1.0)
        for x in (-.33, .33): p.block(.075, .19, .072, x, y, F + .036, BLACKI * 1.9, 'B'); rivets(p, [(x, y - .075), (x, y + .075)], F + .072, .015, BLACKI * 3)
    # chain and padlock with the hotel's keyhole
    chain(p, [(-.33, 1.72, F + .050), (-.17, 1.42, F + .055), (0, 1.32, F + .055), (.17, 1.42, F + .055), (.33, 1.72, F + .050)], .052, BLACKI * 2.6)
    p.mat = 'brass'; p.pipe([(-.045, 1.24, F + .035), (-.045, 1.30, F + .035), (0, 1.335, F + .035), (.045, 1.30, F + .035), (.045, 1.24, F + .035)], .010, IRON * 3, 4); p.sweep(notched(.15, .16, 0, 1.17, .025), [(0, F), (0, F + .050), (-.012, F + .060, 1.5)], BRASS, cap=1); p.mat = 'walnut'
    p.face([(-.012, 1.13, F + .061), (.012, 1.13, F + .061), (.006, 1.165, F + .061), (.014, 1.19, F + .061), (0, 1.205, F + .061), (-.014, 1.19, F + .061), (-.006, 1.165, F + .061)], BLACK, False)
    # limescale out of the middle gap
    scale_(p, 0, 1.06, .72, .06, LIME * .8, F + .002, 3); scale_(p, -.01, .56, .05, .15, LIME * .8, F + .002, 6)
    for x, y, r in ((0, .30, .05), (-.05, .16, .06), (.05, .12, .055)): p.globe(x, y, F, r * .7, LIME * .8, 6, 2, 1.2)
    pool(p, 0, .155, .30, .040, .004, n=10)
    return p.done(.28, .30, dirt=.8)


def chain(p, path, size, tone):
    pts = [Vector(q) for q in path]; total = sum((b - a).length for a, b in zip(pts, pts[1:])); n = round(total / (size * 1.45)); at, k = 0, 0
    for a, b in zip(pts, pts[1:]):
        long = (b - a).length
        while k < n and (k + .5) * total / n <= at + long:
            q = a.lerp(b, ((k + .5) * total / n - at) / long); u = (b - a).normalized(); v = Vector((-u.y, u.x, 0)) if k % 2 else Vector((0, 0, 1)); s, w = size, size * .38
            n_ = u.cross(v).normalized() * w * .45; e = p.add([q + v * w, q + n_, q - v * w, q - n_, q - u * s, q + u * s], [tone * t for t in (1.0, 1.5, .8, .6, .7, 1.2)])   # links, as drops with an edge
            for i in range(4): j = (i + 1) % 4; p.tie((e + i, e + j, e + 5)); p.tie((e + j, e + i, e + 4))
            k += 1
        at += long


def door_open():
    """Runs on a rail. It has been pushed aside by the width of a shoulder, and the floor in the gap is wet."""
    p = Kit('door_open', 13); t = GREENI; F = .150
    p.sweep([(.42, 0), (.42, 2.42), (-.56, 2.42), (-.56, 0)], [(.175, 0), (.175, .125), (.160, .137, 1.6), (.02, .137, 1.0), (0, .130, 1.4), (0, .05, .4)], REDI * .8, False)
    for (a, b, u) in ((-.56, .42, 1),):
        p.face([(a, 0, .121), (b, 0, .121), (b, 2.42, .121), (a, 2.42, .121)], BLACK * .10, False)
        for k, (x, w) in enumerate(((-.52, .012), (-.42, .008))): quad(p, x, x + w, 0, 2.42, .122, WATER * (1.1 - .3 * k), False)      # something upright in the dark, a pipe perhaps
        for k in range(5): quad(p, -.54, -.33 - .02 * k, .10 + .085 * k, .118 + .085 * k, .1225, WATER * (1.6 - .25 * k), False)   # steps, going down
    # rail and the wheels
    p.run([(.0, 2.60, .6), (.165, 2.60, .6), (.172, 2.615, 1.5), (.172, 2.675, 1.0), (.0, 2.70, 1.6)], -.75, .75, BLACKI * 1.7, 'LR'); p.wrap([(0, 2.76), (0, 2.88, 1.0), (-.02, 2.90, 1.6)], 1.40, .14, REDI * .9, top=1)
    x0, x1 = -.28, .74; c = (x0 + x1) / 2
    for x in (x0 + .18, x1 - .18):
        with p.moved((x, 2.715, .150)): p.turn([(.082, 0), (.082, .016, 1.0), (.060, .024, 1.6), (.050, .016, .8), (.016, .020), (0, .036, 1.6)], BLACKI * 2.4, 10)
        p.block(.060, .34, .018, x, 2.56, .184, REDI * 1.2, 'B')
    # leaf
    p.sweep(rect(x1 - x0, 2.42, c, 1.235), [(0, .137), (0, F + .010, .9), (-.012, F + .020, 1.7), (-.095, F + .020, 1.05), (-.105, F, .7)], t * 1.05)
    for y0, y1 in ((.12, .85), (.85, 1.60), (1.60, 2.35)): q = [(x0 + .1, y0), (x1 - .1, y0), (x1 - .1, y1), (x0 + .1, y1)]; p.face([(x, y, F) for x, y in q], [slime(rusty(t, x, y, 1, .5), y) for x, y in q])
    for (a, b), (d, e) in (((x0 + .11, .16), (x1 - .11, 2.30)),):  # a brace from corner to corner
        L_ = math.hypot(d - a, e - b); ox, oy = (e - b) / L_ * .045, -(d - a) / L_ * .045
        q = [(a + ox, b + oy), (d + ox, e + oy), (d - ox, e - oy), (a - ox, b - oy)]; p.sweep(q, [(0, F), (0, F + .014, .9), (-.008, F + .018, 1.6)], t * 1.2, cap=1.0)
    for s in (0, 1): rivets(p, [((x0 + .05, x1 - .05)[s], .20 + k * .34) for k in range(7)], F + .020, .018, t * 1.6)
    p.pipe([(x0 + .14, .98, F), (x0 + .14, .99, F + .042), (x0 + .14, 1.27, F + .042), (x0 + .14, 1.28, F)], .013, BRASS, 5); p.mat = 'walnut'
    pool(p, -.40, .155, .15, .042, .004, n=10, mat='walnut')
    # wet marks on the edge of the leaf, where one would take hold of it: too many for one hand
    for k in range(7): quad(p, x0 + .012, x0 + .080 - .006 * abs(k - 3), 1.33 + k * .034, 1.352 + k * .034, F + .0208, WATER * 1.6, False)
    return p.done(.28, .30, dirt=.8)


# ---------------------------------------------------------------- the hatch and the big pieces
def opening():
    """An inspection hatch into the main. The water behind it is dark. Somebody has laid a hand on the glass, on that side."""
    p = Kit('opening', 21); cy, r, n, G = 1.86, .56, 20, .128
    p.sweep(notched(1.54, 1.60, 0, cy, .16), [(0, 0), (0, .122), (-.014, .136, 1.6)], GREENI * .95, cap=False)
    ring = [(r * 1.18 * math.cos(a), cy + r * 1.18 * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    out = notched(1.512, 1.572, 0, cy, .16)
    turns = sorted([(math.atan2(y - cy, x) % math.tau, (x, y)) for x, y in out]); m = len(turns)
    for (a0, u), (a1, v) in zip(turns, turns[1:] + turns[:1]):  # plate between its edge and the ring
        a1 = a1 if a1 > a0 else a1 + math.tau; part = [ring[k % n] for k in range(2 * n) if a0 < k / n * math.tau < a1]
        e = lambda a: (r * 1.18 * math.cos(a), cy + r * 1.18 * math.sin(a))
        p.face([(x, y, .136) for x, y in [u, v, e(a1)] + part[::-1] + [e(a0)]], rusty(GREENI * .95, u[0], u[1], 3, .4))
    rivets(p, [(sx * x, cy + sy * y) for sx in (-1, 1) for sy in (-1, 1) for x, y in ((.70, .36), (.36, .73))], .136, .024, GREENI * 1.6)
    p.mat = 'brass'; line = [(r * math.cos(a), cy + r * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    p.sweep(line, [(.118, .130), (.108, .172, 1.2), (.030, .176, 1.1), (.008, .160, 1.6), (0, G, .5)], BRASS * .7)
    def murk(x, y): d = math.hypot(x, y - cy) / r; return blend(WATER * .55, rgb('#2c6257'), .55 * max(0, (y - cy) / r + .15) * (1.1 - d) + .16 * fuzz(x * 3, y * 3, 9) + .10)
    rows = [[(q * r * math.cos(a), cy + q * r * math.sin(a)) for a in (k / n * math.tau for k in range(n))] for q in (1, .66, .33)]
    first = [p.add([(x, y, G) for x, y in row], [murk(x, y) * (.5 if i == 0 else 1) for x, y in row], False) for i, row in enumerate(rows)]; mid = p.add([(0, cy, G)], [murk(0, cy)], False)
    for a, b in zip(first, first[1:]):
        for k in range(n): j = (k + 1) % n; p.tie((a + k, a + j, b + j, b + k))
    for k in range(n): p.tie((mid, first[-1] + k, first[-1] + (k + 1) % n))
    # the hand: palm, four fingers, thumb; only just paler than the water
    hx, hy, pale = .13, cy - .10, rgb('#284c44') * .92
    p.face([(hx + a, hy + b, G + .0015) for a, b in ((-.045, -.070), (.030, -.075), (.055, -.030), (.055, .025), (.025, .042), (-.035, .040), (-.058, .010))], [pale * .7, pale * .7, pale, pale * 1.1, pale, pale, pale], False)
    for a, long, off in ((108, .100, -.040), (95, .122, -.013), (84, .115, .016), (70, .088, .044), (160, .085, -.058)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); bx, by = hx + off, hy + (.052 if a != 160 else -.012)
        p.face([(bx + c * u + s * w, by + s * u - c * w, G + .0015) for u, w in ((0, .012), (long * .85, .013), (long, .005), (long, -.005), (long * .85, -.013), (0, -.012))], [pale * .7, pale * 1.3, pale * 1.4, pale * 1.4, pale * 1.3, pale * .7], False)
    for k in range(5): x, y = -.28 + .05 * math.sin(k * 2.1), cy - .30 + k * .085; p.stud(x, y, G, .008 + .003 * (k % 3), GLINT * 1.3, .5)
    p.mat = 'walnut'
    for k in range(6):  # wing nuts round the rim
        a = (k + .5) / 6 * math.tau
        with p.moved(((r + .062) * math.cos(a), cy + (r + .062) * math.sin(a), .170), (0, 0, math.degrees(a) + (20 if k % 3 else -35))): p.block(.095, .026, .024, 0, 0, .014, BLACKI * 2.4, 'B')
    scale_(p, -.47, 1.34, 1.07, .17, LIME * .8, .138, 5)
    for x, long in ((-.60, .20), (-.52, .34), (-.42, .25), (-.33, .13)): icicle(p, x, 1.075, .10, long, .016)
    # overflow above, drain below
    p.pipe([(.42, 2.64, .10), (.42, 2.96, .10), (.42, 3.04, .07), (.42, 3.06, 0)], .045, VERD * .9, 7)
    p.pipe([(.30, 1.08, .10), (.30, .74, .10), (.30, .66, .08), (.30, .65, 0)], .050, VERD * .8, 7); joint(p, (.30, .98, .10), UP, .050, VERD, 7, .05); handwheel(p, (.30, .84, .125), NONE, .085, REDI * 1.3, .05, 9, 4)
    dial(p, (-.36, 2.86, .115), .105, -90, NONE, 12, 5); p.pipe([(-.36, 2.66, .07), (-.36, 2.86, .07)], .022, BRASS * .8, 5)
    return p.done(.25, .30, dirt=.7)


def flywheel(p, x, y, z, r, tone, n=18):
    with p.moved((x, y, z), (0, 90, 0)):
        w = .055; prof = [(r - .075, -w, .6), (r - .008, -w, 1.0), (r, 0, 1.4), (r - .008, w, 1.2), (r - .075, w, 1.0), (r - .075, -w, .5)]
        p.turn(prof, tone, n)
        for k in range(6):
            a = k / 6 * math.tau + .2; p.pipe([(0, 0, 0), (r * .5 * math.cos(a + .12), r * .5 * math.sin(a + .12), 0), ((r - .06) * math.cos(a), (r - .06) * math.sin(a), 0)], lambda t: .036 - .010 * t, tone * .95, 3)
        p.turn([(0, -.09, 1.4), (.085, -.08, 1.4), (.085, .08, 1.1), (0, .09, 1.6)], tone * 1.1, 9)


def centre():
    """A squat pump with two flywheels. The brass oiler is still full."""
    p = Kit('centre', 50); R = REDI * 1.05
    with p.stand():
        p.sweep(rect(1.84, 3.16), [(0, 0), (0, .07, .9), (-.02, .09, 1.6), (-.07, .09, 1.1)], rgb('#3a4643'), cap=.8)
        for s in (-1, 1): p.sweep(rect(.17, 2.60, s * .33, .10), [(0, .09), (0, .21), (-.012, .225, 1.6)], GREENI, cap=1.1)
        for s in (-1, 1):
            for v in (-1.0, 1.2): bolt(p, (s * .33, v + .1, .225), NONE, .028, GREENI * 1.9)
    axle_y, axle_z = .500, .82
    for s in (-1, 1): flywheel(p, s * .72, axle_y, axle_z, .468, R)
    p.pipe([(-.82, axle_y, axle_z), (.82, axle_y, axle_z)], .042, BLACKI * 2.6, 8)
    for s in (-1, 1):  # bearings
        with p.moved((s * .33, 0, axle_z)): p.sweep([(-.10, .20), (.10, .20), (.10, .44), (.085, .56), (-.085, .56), (-.10, .44)], [(0, -.11, .7), (0, .10), (-.012, .11, 1.6)], GREENI * 1.2, cap=1.1)
        p.mat = 'brass'; spindle(p, s * .33, .555, axle_z, [(.022, 0), (.022, .03, .8), (.045, .04, 1.3), (.045, .09, 1.1), (.018, .11, 1.5), (0, .115)], BRASS, 8); p.mat = 'walnut'
    # crank between the bearings, rod, crosshead
    p.pipe([(-.10, axle_y, axle_z), (-.10, axle_y + .14, axle_z + .08), (.10, axle_y + .14, axle_z + .08), (.10, axle_y, axle_z)], .042, BLACKI * 2.4, 5)
    p.pipe([(0, axle_y + .14, axle_z + .08), (0, .50, .22), (0, .48, .06)], .034, BRASS * .55 + BLACKI * .5, 6); p.block(.24, .20, .20, 0, .46, .06, BLACKI * 2.0, 'D')
    p.pipe([(0, .47, .0), (0, .47, -.34)], .030, ZINC * .9, 6)
    # the cylinder, lying along the bed, lagged with laths under brass hoops
    with p.moved((0, .47, -.82)):
        p.turn([(0, -.56, .8), (.29, -.56, .8), (.31, -.54, 1.5), (.31, -.47, 1.0), (.262, -.465, .7), (.262, .435, 1.0), (.31, .44, 1.4), (.31, .51, 1.0), (.29, .53, 1.5), (.09, .53, 1.1), (.09, .58, 1.3), (.04, .60, 1.4)], GREENI * 1.15, 14)
        p.mat = 'brass'
        for z in (-.22, .20): p.turn([(.262, z - .028), (.274, z - .018, 1.4), (.274, z + .018, 1.0), (.262, z + .028, 1.4)], BRASS * .8, 14)
        p.mat = 'walnut'
        for f, z in ((NONE, .53),):
            for k in range(6): a = (k + .5) / 6 * math.tau; bolt(p, (.235 * math.cos(a), .235 * math.sin(a), z), f, .024, GREENI * 2)
    for z in (-1.12, -.52): p.block(.46, .16, .14, 0, .28, z, GREENI * .9, 'TD')
    # valve chest on top with the oiler and a governor's wheel
    p.block(.30, .13, .50, 0, .765, -.82, R * .95, 'D')
    p.mat = 'brass'; spindle(p, 0, .83, -.70, [(.028, 0), (.020, .025, .8), (.060, .040, 1.2), (.066, .085, 1.0), (.050, .110, 1.4), (.016, .122, .8), (.022, .140, 1.5), (0, .150, 1.4)], BRASS * 1.15, 10); p.mat = 'walnut'
    dial(p, (0, .885, -.94), .070, -90, (-35, 180, 0), 12, 5); lie(p, 0, .85, -.96, -.90, .02, BRASS * .8, 5)
    # suction and delivery: pipes bend down into the floor on both sides
    for s, t in ((-1, VERD), (1, COPPER * .9)):
        p.pipe([(s * .22, .50, -1.12), (s * .50, .50, -1.12), (s * .62, .46, -1.12), (s * .67, .36, -1.12), (s * .67, .10, -1.12)], .088, t * .9, 8)
        joint(p, (s * .46, .50, -1.12), SIDE, .088, t, 8, .06, 0, 1.4)
        handwheel(p, (s * .56, .56, -1.12), (-90, 0, 0), .135, REDI * 1.35, .12, 10, 4)
    # a railing chain is long gone; an oil can stayed behind, and oil under the crank
    p.mat = 'brass'; spindle(p, .56, .09, .10, [(.070, 0, .7), (.074, .02, 1.3), (.074, .09, 1.0), (.020, .155, 1.3), (.014, .17, .9), (.005, .30, 1.4)], BRASS * .7, 9); p.mat = 'walnut'
    p.pipe([(.625, .115, .10), (.665, .13, .10), (.660, .19, .10), (.60, .20, .10)], .007, BRASS * .7, 4)
    p.mat = 'brass'; p.face([(.0 + .22 * math.cos(a) * (1 + .2 * math.sin(3 * a)), .093, .55 - .30 * math.sin(a)) for a in (k / 12 * math.tau for k in range(12))], BLACK * .6, False); p.mat = 'walnut'
    return p.done(.35, .28, dirt=.8)


def hearth():
    """The pressure tank that rules a wall: one white eye as big as a face, one small red one."""
    p = Kit('hearth', 51); cz, sq, rx = .07, .70, .82; t = GREENI * 1.0
    with p.stand(0, 0, .39): p.sweep(rect(2.94, .78), [(0, 0), (0, .15, .9), (-.02, .18, 1.6)], rgb('#3a4643'), cap=.9)
    old = p.at; p.at = p.at @ Matrix.Translation((0, 0, cz)) @ Matrix.Diagonal((1, 1, sq, 1))
    shade = lambda a, y: slime(rusty(t, a * .8, y, 2, .45), y)
    lathe_(p, [(.70, .18, .8), (.86, .26, 1.4), (.86, .40, 1.1), (rx, .43, .7), (rx, 1.10), (rx, 1.72, 1.05), (rx, 2.10), (rx, 2.62, 1.1), (.79, 2.90, 1.15), (.68, 3.14, 1.25), (.46, 3.32, 1.35), (.24, 3.40, 1.2)], shade, 24, True)
    for y in (.72, 1.42, 2.66): lathe_(p, [(rx, y - .075, .6), (rx + .022, y - .065, .8), (rx + .022, y + .065, 1.1), (rx, y + .075, 1.7)], lambda a, q: slime(REDI, q), 24, True)
    lathe_(p, [(.25, 3.39, .7), (.31, 3.41, 1.4), (.31, 3.48, 1.1), (.20, 3.50, 1.5), (.20, 4.80, 1.0)], REDI, 16, True)
    lathe_(p, [(.20, 4.05, .7), (.29, 4.06, 1.5), (.29, 4.16, 1.1), (.20, 4.18, 1.5)], REDI * .9, 16, True)
    p.at = old
    def skin(a, r=rx): return (r * math.sin(a), cz + sq * r * math.cos(a))
    for y in (.72, 1.42, 2.66):
        for k in range(11):
            a = math.radians(-85 + k * 17)
            if y == .72 and abs(k - 5) < 2: continue
            x, z = skin(a, rx + .022); bolt(p, (x, y, z), (0, math.degrees(math.atan2(math.sin(a) * sq, math.cos(a))), 0), .026, REDI * 1.6)
    F = cz + sq * rx
    # the big gauge; its needle has gone past the last mark and hangs
    p.pipe([(0, 2.07, F - .10), (0, 2.07, F + .03)], .10, BRASS * .7, 8); dial(p, (0, 2.07, F + .005), .325, -62, NONE, 22, 13, CREAM * 1.45, BRASS * 1.05)
    # the sight glass
    p.mat = 'brass'; p.sweep([(a, b) for a, b, _ in disc(.068, 14, 0, 1.18)], [(.050, F - .03), (.048, F + .030, 1.0), (.034, F + .044, 1.6), (.006, F + .040, 1.2), (0, F + .020, .6)], BRASS)
    p.mat = 'glow-red'; p.face(disc(.070, 14, 0, 1.18, F + .021), STONE, False); p.mat = 'walnut'
    # manhole
    p.sweep([(a, b) for a, b in around(0, .72, .27, .20, 0, 342, 19)], [(0, F - .05), (0, F + .035), (-.02, F + .048, 1.6), (-.055, F + .046, 1.0), (-.065, F + .032, .7)], BLACKI * 1.8, cap=.9)
    p.block(.62, .060, .040, 0, .72, F + .065, REDI * 1.2, 'B'); p.stud(0, .72, F + .084, .036, BRASS, .5)
    for k in range(6): a = math.radians(30 + 60 * k); bolt(p, (.235 * math.cos(a), .72 + .170 * math.sin(a), F + .046), NONE, .019, BLACKI * 3)
    # mains to both sides
    for s, tone in ((-1, VERD * .9), (1, REDI * 1.0)):
        x, z, r = s * 1.24, .25, .135
        p.pipe([(x, .17, z), (x, 2.0, z), (x, 4.80, z)], r, tone, 9)
        joint(p, (x, 1.95, z), UP, r, tone * 1.05, 9, .08, 0, 1.36)
        for y in (.98, 2.98): p.pipe([(s * .60, y, z), (x, y, z)], .080, tone, 7)
        joint(p, (s * .98, .98, z), SIDE, .080, tone * 1.05, 7, .06, 0, 1.4)
        handwheel(p, (x, 1.42, z + .11), NONE, .185, REDI * 1.4 if s < 0 else BLACKI * 2.4, .13, 12, 5)
        for k in range(3): icicle(p, s * (.90 + .06 * k), 2.91, z + .02, .10 + .07 * k, .014)
        p.block(.36, .05, .30, x, 3.10, .15, BLACKI * 1.6, 'B')
    # safety valve with its lever and weight
    p.mat = 'brass'; spindle(p, .42, 3.20, .30, [(.055, 0), (.040, .10, 1.1), (.060, .12, 1.4), (.060, .19, 1.1), (.018, .21, 1.5), (.018, .27)], BRASS, 9); p.pipe([(.30, 3.44, .30), (.86, 3.50, .30)], .013, BRASS, 4); p.mat = 'walnut'; spindle(p, .84, 3.36, .30, [(.07, 0, .8), (.07, .11, 1.1), (.02, .13, 1.6)], BLACKI * 2, 9)
    for x, top, low, w in ((-.10, 1.62, 1.48, .02), (.30, 1.34, .84, .035), (-.42, 2.58, 2.0, .03)): z = cz + sq * math.sqrt(rx * rx - x * x) + .004; streak(p, x, top, low, w, LIME * .55, z)
    pool(p, .55, .58, .30, .14, .183, n=12)
    return p.done(.45, .28, [((0, 1.18, F + .14), np.array([1.7, .28, .10]), 1.3, .55)], dirt=.8)


def debris():
    """Shards of glaze in a puddle, a few rivets, and a room key with a napkin that came down with the water."""
    p = Kit('debris', 62); pool(p, 0, 0, .52, .44, .006, WATER * 1.3, 20, 1.0); pool(p, .46, .40, .12, .10, .005, WATER * 1.3, 9, 2.0)
    for k in range(8):
        s = rng.uniform(.050, .10) if k > 2 else .11; a, q = rng.uniform(0, math.tau), rng.uniform(.10, .48); x, z = q * math.cos(a), q * math.sin(a); n, h = rng.randint(4, 5), rng.uniform(.014, .034); tone = (G1, G2 * 1.4, G3 * .8, CLAY * .7, OXBLOOD)[k % 5]
        ring = [(s * rng.uniform(.7, 1.05) * math.cos(b), s * rng.uniform(.5, .9) * math.sin(b)) for b in (i / n * math.tau for i in range(n))]
        with p.stand(x, .002, z, (rng.uniform(-3, 3), rng.uniform(0, 360), 0)): p.mat = 'walnut'; p.sweep(ring, [(.004, 0, .6), (0, h * .8, 1.0)], CLAY * .7); p.mat = 'brass'; p.sweep(ring, [(0, h * .8), (-.004, h, 1.5)], tone, cap=1.1); p.mat = 'walnut'
    for x, z, a in ((-.42, .30, 20), (.36, -.36, 70)):
        with p.moved((x, .016, z), (0, a, 0)), p.moved(rot=SIDE): p.turn([(0, -.055, 1.2), (.026, -.050, 1.5), (.026, -.030, 1.0), (.013, -.028, .8), (.013, .05, 1.1), (0, .052, 1.5)], RUST * .8, 6)
    with p.moved((-.10, .010, .20), (-90, 0, 0)), p.moved(rot=(0, 0, 25)):  # napkin, wet through
        p.grid([[(-.15 + .075 * i, -.12 + .08 * j, .004 + .014 * abs(math.sin(i * 1.7 + j * 1.1))) for i in range(5)] for j in range(4)], lambda j, i: SHEET * (.75 + .30 * ((i + j) % 2)), False); p.mat = 'brass'
        keyhole(p, .075, .060, .017, .20, WINE * 1.6); p.mat = 'walnut'
    p.mat = 'brass'
    with p.moved((.20, .012, .06), (-90, 40, 0)): p.face([(a * 1.15, b * 1.15, .001) for a, b in service.wash.kit.KEY], BRASS * 1.2, False)
    with p.moved((.26, .012, .16), (-90, 10, 0)): p.sweep(notched(.090, .060, 0, 0, .012), [(0, 0), (-.003, .006, 1.4)], BRASS * 1.1, cap=1.1)
    p.mat = 'walnut'
    return p.done(.12, .5, dirt=.5)


# ---------------------------------------------------------------- eight things along the walls
def tank():
    p = Kit('tank', 31); c, r = .45, .40; t = REDI * .95
    shade = lambda a, y: slime(rusty(t, a, y, 4, .5), y)
    for a in (45, 135, 225, 315): x, z = .33 * math.sin(math.radians(a)), c + .33 * math.cos(math.radians(a)); p.block(.08, .40, .08, x, .20, z, BLACKI * 1.6, 'T'); p.block(.15, .025, .15, x, .0125, z, BLACKI * 1.4, 'D')
    lathe_(p, [(.05, .27, .4), (.26, .28, .5), (.37, .34, .7), (r, .42, .9), (r, 1.08), (r, 1.78, 1.05), (.385, 1.98, 1.2), (.30, 2.12, 1.4), (.12, 2.19, 1.3)], shade, 18, False, 0, c)
    for y in (.50, 1.14, 1.80): lathe_(p, [(r, y - .055, .6), (r + .018, y - .045, .8), (r + .018, y + .045, 1.1), (r, y + .055, 1.7)], lambda a, q: slime(BLACKI * 1.6, q), 18, False, 0, c)
    for y in (.50, 1.14, 1.80):
        for k in range(7): a = math.radians(-93 + 31 * k); bolt(p, ((r + .018) * math.sin(a), y, c + (r + .018) * math.cos(a)), (0, math.degrees(a), 0), .021, BLACKI * 3)
    dial(p, (0, 1.50, c + r - .015), .125, -90, NONE, 16, 9); lie(p, 0, 1.50, c + r - .06, c + r, .05, BRASS * .7, 6)
    # water glass between two cocks
    p.mat = 'brass'
    for y in (.68, 1.00): lie(p, .20, y, c + .30, c + .40, .016, BRASS, 5); p.globe(.20, y, c + .400, .026, BRASS, 6, 3)
    p.pipe([(.20, .68, c + .40), (.20, .82, c + .40)], .013, WATER * 2, 6); p.pipe([(.20, .82, c + .40), (.20, 1.0, c + .40)], .013, rgb('#a9c2b4'), 6); p.mat = 'walnut'
    # tap with a long beard
    p.pipe([(-.14, .66, c + .33), (-.14, .66, c + .42), (-.14, .60, c + .43)], .028, BRASS * .7, 6); handwheel(p, (-.14, .69, c + .395), UP, .055, REDI * 1.4, .05, 8, 3)
    for k in range(3): icicle(p, -.14 + .018 * (k - 1), .60, c + .425 - .01 * k, .10 + .09 * (k == 1), .012)
    p.pipe([(0, 2.17, c), (0, 2.42, c), (0, 2.54, c - .06), (0, 2.58, c - .18), (0, 2.58, 0)], .070, VERD * .9, 9); joint(p, (0, 2.27, c), UP, .070, VERD, 9, .06, 0, 1.45)
    pool(p, -.16, c + .36, .16, .075, .004, n=10)
    return p.done(.35, .28, dirt=.8)


def valve_stand():
    """Three wheels on a manifold. The middle one is chained; the chain has been worn bright."""
    p = Kit('valve_stand', 32); y, z = .62, .22
    p.pipe([(-.98, y, z), (0, y, z), (.98, y, z)], .125, GREENI * 1.2, 10)
    for s in (-1, 1): p.pipe([(s * .97, y, z), (s * 1.08, y - .02, z), (s * 1.14, y - .10, z), (s * 1.15, .02, z)], .105, GREENI * 1.1, 8); joint(p, (s * .93, y, z), SIDE, .125, GREENI * 1.3, 10, .07, 0, 1.36)
    for x, r, tone, m in ((-.60, .215, REDI * 1.35, 12), (0, .285, BRASS * .8, 14), (.60, .215, VERD * 1.05, 12)):
        with p.stand(x, 0, z): p.turn([(.115, .70, .8), (.125, .76, 1.5), (.075, .80, .9), (.085, .98, 1.1), (.110, 1.03, 1.5), (.060, 1.12, 1.4), (0, 1.18)], REDI * .9, 9)
        p.pipe([(x, 1.00, z), (x, 1.00, z + .15)], .040, BLACKI * 2, 7); handwheel(p, (x, 1.00, z + .13), NONE, r, tone, .13, m, 6, 'brass' if x == 0 else None)
        p.block(.16, .50, .10, x, .25, z, BLACKI * 1.4, 'BTD'); p.block(.26, .03, .30, x, .015, z, BLACKI * 1.5, 'BD')
    chain(p, [(-.20, .80, z + .27), (-.08, .66, z + .24), (.05, .60, z + .24), (.17, .67, z + .24), (.24, .84, z + .27)], .052, ZINC)
    for x in (-.30, .30): lie(p, x, 1.36, .04, .20, .02, BRASS, 5); dial(p, (x, 1.36, .19), .085, -90, NONE, 11, 5); p.pipe([(x, .72, z), (x, 1.10, z - .03), (x, 1.36, .12)], .018, COPPER, 5)
    p.pipe([(-.60, 1.16, z), (-.60, 1.62, z - .02), (-.60, 1.72, .10), (-.60, 1.73, 0)], .042, VERD, 7); p.pipe([(.60, 1.16, z), (.60, 1.82, z - .02), (.60, 1.92, .10), (.60, 1.93, 0)], .042, COPPER, 7)
    for x, long in ((-.35, .12), (-.31, .20), (.42, .09), (.80, .15)): icicle(p, x, y - .115, z + .03, long, .013)
    return p.done(.32, .28, dirt=.8)


def pump_small():
    """A donkey pump for one man, or for whoever comes: the lever is up."""
    p = Kit('pump_small', 33); c = .34; t = GREENI * 1.25
    with p.stand(0, 0, c):
        p.sweep(rect(.78, .62), [(0, 0), (0, .05, .9), (-.02, .07, 1.6)], rgb('#3a4643'), cap=1.0)
        for sx in (-1, 1):
            for sy in (-1, 1): bolt(p, (sx * .31, sy * .23, .07), NONE, .026, BLACKI * 3)
    with p.stand(-.13, 0, c): p.turn([(.17, .07, .8), (.18, .11, 1.5), (.12, .15, .8), (.135, .22, 1.1), (.135, .62, 1.0), (.17, .64, 1.4), (.17, .70, 1.1), (.145, .72, 1.5), (.12, .86, 1.2), (.05, .94, 1.4), (.045, 1.00), (0, 1.00)], t, 14)
    with p.stand(.21, 0, c): p.turn([(.11, .07, .8), (.12, .10, 1.5), (.085, .13, .8), (.085, .50, 1.0), (.105, .52, 1.4), (.16, .60, 1.1), (.175, .78, 1.1), (.15, .94, 1.3), (.07, 1.02, 1.4), (0, 1.03)], VERD * .95, 14)   # the air vessel, a copper pear
    p.pipe([(-.02, .32, c), (.16, .32, c)], .055, t, 8); joint(p, (.07, .32, c), SIDE, .055, t, 8, .05, 0, 1.5)
    # spout to the front, dripping
    p.pipe([(-.13, .52, c + .10), (-.13, .52, c + .22), (-.13, .49, c + .27), (-.13, .42, c + .285)], .045, BRASS * .75, 8); icicle(p, -.13, .42, c + .285, .10, .013); icicle(p, -.145, .42, c + .275, .06, .011)
    # beam, rod and grip
    p.pipe([(-.13, .98, c), (-.13, 1.22, c)], .022, ZINC, 6); p.block(.06, .55, .09, -.40, .98, c, t * .9, 'D'); p.block(.12, .72, .14, -.40, .42, c, t * .85, 'TD')
    p.pipe([(-.40, 1.20, c + .001), (-.13, 1.25, c + .001), (.20, 1.42, c + .001), (.44, 1.60, c + .001)], lambda q: .034 - .012 * q, REDI * 1.25, 6)
    for x, y in ((-.40, 1.20), (-.13, 1.25)): p.pipe([(x, y, c - .07), (x, y, c + .07)], .024, BRASS, 6)
    p.pipe([(.44, 1.60, c - .16), (.44, 1.60, c + .16)], .022, PINE, 6)
    p.pipe([(-.13, .20, c - .10), (-.13, .20, .06), (-.13, .20, 0)], .05, BLACKI * 1.8, 7)
    dial(p, (.21, .74, c + .165), .070, -90, NONE, 12, 5)
    pool(p, -.13, c + .31, .22, .055, .004, n=10)
    for x, z in ((-.36, c + .28), (.33, c + .26), (.30, c - .2)): tuft(p, x, .068, z, .045)
    return p.done(.32, .28, dirt=.8)


def tool_bench():
    p = Kit('tool_bench', 34); W_, D, top = 2.4, .66, .90; wood = rgb('#54402c')
    for x in (-1.04, 1.04):  # cast legs in the shape of an A
        for z in (.10, .60): p.pipe([(x, .0, z + (.05 if z > .3 else -.02)), (x, .45, z - (.04 if z > .3 else -.06)), (x, top - .07, z)], .036, GREENI * 1.2, 5)
        p.block(.05, .06, .50, x, .32, .35, GREENI, 'FB'); p.block(.06, .05, .60, x, top - .085, .34, GREENI, 'FB')
    for k in range(3): z0 = .02 + k * .218; p.block(W_, .06, .212, 0, top - .03, z0 + .106, wood * rng.uniform(.85, 1.2), 'D' + ('B' if k == 0 else ''))
    p.face([(-W_ / 2, top - .06, .02), (W_ / 2, top - .06, .02), (W_ / 2, top - .06, .674), (-W_ / 2, top - .06, .674)], wood * .4)
    p.block(1.96, .03, .46, 0, .335, .35, wood * .8, '')
    # vice
    vx, vz = .66, .50; v = BLACKI * 2.0
    p.block(.18, .05, .20, vx, top + .025, vz, v, 'D'); p.block(.13, .10, .13, vx, top + .10, vz - .01, v, 'D')
    for z, t in ((vz - .055, 1.0), (vz + .075, 1.15)): p.block(.24, .075, .055, vx, top + .19, z, v * t, 'D'); p.block(.25, .025, .020, vx, top + .235, z + (.018 if z < vz else -.018), ZINC, 'D')
    p.pipe([(vx, top + .12, vz + .05), (vx, top + .12, vz + .155)], .030, v, 6); p.pipe([(vx - .10, top + .16, vz + .155), (vx + .10, top + .08, vz + .155)], .010, ZINC, 5)
    with p.moved((vx, top + .27, vz + .010), (0, 0, 8)): p.pipe([(-.02, -.06, 0), (0, .16, 0)], .022, COPPER, 7)
    # board with the wrenches, from large to small; the largest is not there
    p.sweep(rect(2.2, .72, 0, 1.52), [(0, 0), (0, .125), (-.012, .137, 1.5)], wood * .9, cap=.95)
    def wrench(x, y, z, s, tone, turn=0, flat_=False):
        with p.moved((x, y, z), (0, 0, turn)):
            pts = [(-.020, -.24), (.020, -.24), (.016, .12), (.055, .17), (.055, .26), (.022, .23), (.022, .19), (-.022, .19), (-.022, .23), (-.055, .26), (-.055, .17), (-.016, .12)]
            p.face([(a * s, b * s, .010 * (not flat_)) for a, b in pts], [tone * (.8 + .5 * (a > 0)) for a, b in pts] if not flat_ else tone, False)
    for k, s in enumerate((1.12, 1.0, .88, .78, .68, .58)):
        x = -.90 + k * .235 - .012 * k * k
        if k == 1: wrench(x, 1.50, .1385, s, wood * .35, 0, True)   # only its shape is left on the board
        else: wrench(x, 1.50, .137, s, ZINC * .75 if k % 2 else BLACKI * 2.4)
        p.mat = 'walnut'; p.stud(x, 1.50 + .20 * s, .138, .012, BRASS, 1.6)
    # a coil of wire, a tin funnel
    for k in range(2): ring = [(.62 + (.12 - .015 * k) * math.cos(a), 1.55 + (.13 - .015 * k) * math.sin(a), .150 + .012 * k) for a in (i / 12 * math.tau for i in range(12))]; p.pipe(ring + ring[:2], .010, COPPER * 1.1, 3)
    p.mat = 'brass'
    with p.stand(.92, 1.40, .20): p.turn([(.012, 0), (.018, .10), (.075, .20, 1.2), (.080, .21, 1.6), (.070, .20, .5), (.012, .10, .2)], ZINC * .9, 10)
    # the enamel mug, half full of something black
    mx, mz = -.12, .46
    spindle(p, mx, top, mz, [(.046, 0, .7), (.050, .010, 1.1), (.050, .100, 1.2), (.053, .106, .5), (.046, .104, 1.2), (.044, .07, .6), (0, .07, .2)], rgb('#c4cdbb') * 1.1, 12)
    p.pipe([(mx + .048, top + .085, mz), (mx + .088, top + .078, mz), (mx + .085, top + .035, mz), (mx + .048, top + .025, mz)], .008, rgb('#2a5a78'), 4)
    p.mat = 'walnut'
    with p.stand(-.52, top, .34, (0, 9, 0)): p.sweep(rect(.42, .22), [(0, 0, .7), (0, .13, 1.0), (-.006, .14, 1.6)], GREENI * 1.3, cap=1.05); p.pipe([(-.10, 0, .14), (-.09, 0, .19), (.09, 0, .19), (.10, 0, .14)], .010, BLACKI * 2.5, 4)
    with p.moved((.22, top + .004, .42), (-90, 0, 0)): wrench(0, 0, 0, .95, BLACKI * 2.6, 64)
    for k, (x, z) in enumerate(((.13, .22), (.98, .28))): spindle(p, x, top, z, [(.026, 0), (.026, .022, 1.3), (0, .024, .5)], ZINC * (.8, 1.0)[k % 2], 6)
    # below: elbows and a length of pipe
    p.pipe([(-.90, .42, .30), (.30, .42, .30)], .060, VERD * .85, 8); p.pipe([(-.85, .42, .46), (.05, .42, .46)], .050, RUST * .8, 7); joint(p, (-.80, .42, .30), SIDE, .060, VERD, 8, .06)
    p.pipe([(.55, .36, .34), (.55, .52, .34), (.60, .62, .34), (.72, .64, .34)], .070, BLACKI * 1.7, 8); joint(p, (.55, .39, .34), UP, .070, BLACKI * 1.8, 8, .06); joint(p, (.72, .64, .34), SIDE, .070, BLACKI * 1.8, 8, .06)
    return p.done(.30, .28, dirt=.7)


def drum(p, tone, r=.29, h=.86, sides=14):
    """Stands in the frame it is called in, third axis up."""
    p.turn([(r * 1.03, 0, .8), (r * 1.02, .035, 1.4), (r, h * .33 - .025, .85), (r * 1.045, h * .33, 1.5), (r, h * .33 + .025, .8), (r, h * .67 - .025, .95), (r * 1.045, h * .67, 1.5), (r, h * .67 + .025, .8), (r * 1.02, h - .035, 1.1), (r * 1.02, h, 1.7), (r * .94, h - .022, .5)], tone, sides)
    p.face([(r * .93 * math.cos(a), r * .93 * math.sin(a), h - .022) for a in (k / sides * math.tau for k in range(sides))], tone * 1.05)
    p.turn([(.050, h - .022), (.045, h + .004, 1.5), (0, h + .006, 1.2)], BLACKI * 2, 8)


def barrel_drum():
    p = Kit('barrel_drum', 35)
    with p.stand(-.42, 0, .34, (0, 25, 0)): drum(p, REDI * .95)
    with p.stand(.14, 0, .30, (0, -10, 0)): drum(p, GREENI * 1.15)
    # the third lies in front of the wall on two wedges and drips
    with p.moved((.86, .31, .06)): drum(p, VERD * .75, .29, .72)
    for x in (.62, 1.10): p.face([(x - .06, 0, .74), (x + .06, 0, .74), (x + (.03 if x < .8 else -.03), .09, .74)], rgb('#54402c')); p.block(.12, .012, .60, x, .006, .44, rgb('#54402c'), 'BD')
    p.pipe([(.86, .13, .74), (.86, .13, .80), (.86, .10, .815)], .020, BRASS * .7, 6); icicle(p, .86, .10, .815, .05, .012, BLACKI)
    # white cross somebody painted, and a rag
    with p.moved((-.42, .60, .34), (0, 8, 0)):
        for a in (40, -40):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); p.face([(c * u - s * w, s * u + c * w, .302) for u, w in ((-.12, -.014), (.12, -.014), (.12, .014), (-.12, .014))], CREAM * 1.1, False)
    p.grid([[(.02 + .06 * i, y + .010 * math.sin(i * 2), z + .012 * math.cos(i * 2.2)) for i in range(5)] for y, z in ((.52, .612), (.70, .608), (.862, .595), (.872, .54), (.866, .36))], lambda j, i: rgb('#7d7a5c') * (.7 + .35 * (i % 2)))
    pool(p, .84, .74, .34, .15, .005, BLACK * 1.2, 14, .6)
    for x, z in ((-.68, .50), (.42, .52)): tuft(p, x, .012, z, .05)
    return p.done(.30, .28, dirt=.8)


def gauge_board():
    """Eight dials for eight halls. All eight needles point straight down, where there is no scale."""
    p = Kit('gauge_board', 36); B = .13
    p.sweep(rect(1.94, 1.10, 0, 1.70), [(0, 0), (0, .115), (-.015, B, 1.6), (-.055, B, 1.1), (-.065, B - .008, .6)], rgb('#4a3626') * 1.2, cap=False)
    quad(p, -.91, .91, 1.21, 2.19, B - .008, rgb('#26332e'))
    for i in range(4):
        for j in range(2):
            x, y = -.675 + i * .45, 1.95 - j * .47; dial(p, (x, y, B - .008), .150, -90 + (0, 1.5, -1, 0, 1, 0, -2, 0)[i + 4 * j], NONE, 12, 7)
            p.mat = 'brass'; p.sweep(rect(.16, .042, x, y - .212), [(0, B - .008), (-.003, B, 1.4)], BRASS * .8, cap=1); p.mat = 'walnut'
    for x in (-.90, .90): rivets(p, [(x, 1.24), (x, 2.16)], B, .020, BRASS)
    for i in range(4): x = -.675 + i * .45; p.pipe([(x, 1.17, .07), (x, 1.02 - .035 * i, .07), (x + .05, .98 - .035 * i, .07), (1.02 - .05 * i, .98 - .035 * i, .07), (1.07 - .05 * i, .94 - .035 * i, .07), (1.07 - .05 * i, .74, .07), (1.07 - .05 * i, .70, 0)], .014, COPPER if i % 2 else VERD, 3)
    p.wrap([(0, 2.25), (.02, 2.262, .8), (.030, 2.29, 1.5), (-.02, 2.31, 1.4)], 1.94, .12, rgb('#4a3626') * 1.3, top=1.1)
    # a tin shade with nothing in it, over the board
    p.pipe([(0, 2.30, .03), (0, 2.46, .03), (0, 2.50, .10), (0, 2.47, .17)], .011, BLACKI * 2.4, 5)
    with p.moved((0, 2.44, .185), (28, 0, 0)), p.stand(): p.turn([(.10, -.055, 1.4), (.045, .015, 1.0), (.018, .03, 1.3)], GREENI * 1.5, 10); p.turn([(.040, .012, .6), (.098, -.054, .9)], CREAM, 10)
    return p.done(.22, .32, dirt=.6)


def hose_reel():
    p = Kit('hose_reel', 37); cy, r = 1.52, .46; canvas = rgb('#9b8c66')
    p.sweep(notched(.34, 1.18, 0, 1.52, .05), [(0, 0), (0, .035), (-.01, .045, 1.5)], GREENI * 1.1, cap=1); rivets(p, [(sx * .125, 1.52 + sy * .52) for sx in (-1, 1) for sy in (-1, 1)], .045, .020, BRASS)
    with p.moved((0, cy, 0)):
        p.turn([(.055, .04), (.055, .28, 1.2), (.030, .295, 1.5), (0, .297, 1.4)], BRASS * .8, 9)
        for z, f in ((.095, 1), (.235, 1)):  # the two rims of the reel
            ring = [(r * math.cos(a), r * math.sin(a), z) for a in (k / 16 * math.tau for k in range(16))]; p.pipe(ring + ring[:2], .019, REDI * 1.4, 3)
            for k in range(6): a = k / 6 * math.tau + .25; p.pipe([(.04 * math.cos(a), .04 * math.sin(a), z), (r * math.cos(a), r * math.sin(a), z)], .013, REDI * 1.2, 3)
        # flat hose in layers: rings with a groove between them
        prof = []
        for k in range(4): q = .195 + k * .058; prof += [(q, .222, .35), (q + .029, .232, 1.35)]
        p.turn([(b, z, t) for b, z, t in prof[::-1]] + [(.19, .20, .5)], canvas, 18); p.turn([(.41, .105, .7), (.422, .165, 1.1), (.405, .224, 1.3)], canvas * .9, 18)
    # the loose end, with its brass nozzle, hangs below and is wet
    p.pipe([(-.405, cy + .02, .165), (-.425, 1.20, .175), (-.40, .92, .18), (-.31, .80, .185), (-.215, .86, .185), (-.20, 1.00, .19)], .026, canvas * 1.05, 6)
    with p.stand(-.20, 1.00, .19, (0, 0, -4)): p.turn([(.030, -.02, .8), (.036, 0, 1.4), (.030, .03, .9), (.020, .20, 1.2), (.026, .21, 1.6), (.026, .24, 1.3), (.012, .24, .3)], BRASS, 9)
    p.mat = 'walnut'
    # hydrant beside it
    p.pipe([(.34, .72, 0), (.34, .72, .13), (.34, .80, .16), (.34, .93, .16)], .042, REDI * 1.1, 8); joint(p, (.34, .90, .16), UP, .042, REDI * 1.1, 8, .05); p.pipe([(.34, .92, .16), (.34, 1.00, .16), (.30, 1.05, .16), (.10, 1.10, .165)], .026, canvas, 6); handwheel(p, (.34, .72, .13), NONE, .085, BRASS, .055, 10, 4)
    for x, long in ((-.31, .10), (-.335, .05)): icicle(p, x, .785, .185, long, .010, WATER * 3)
    return p.done(.26, .30, dirt=.7)


def ladder_iron():
    """Rungs up to a hatch that has been shut from this side. The lowest rungs are missing."""
    p = Kit('ladder_iron', 38); t = BLACKI * 2.0; Z = .215
    for s in (-1, 1):
        p.pipe([(s * .24, .30, Z), (s * .24, 1.3, Z), (s * .24, 2.44, Z), (s * .24, 2.50, .16), (s * .24, 2.52, 0)], .024, t, 5)
        for y in (.42, 1.45): p.block(.05, .04, .215, s * .24, y, .1075, t * .9, 'BF'); p.stud(s * .24, y, Z + .02, .024, t * 1.6, .6)
    for k in range(9):
        y = .42 + k * .245
        if k in (0,): p.pipe([(-.24, y, Z), (-.13, y - .005, Z), (-.10, y - .05, Z + .01)], .015, RUST, 5); continue
        sag = -.02 if k in (4, 5) else 0; p.pipe([(-.24, y, Z), (0, y + sag, Z), (.24, y, Z)], .017, (RUST * .9 if k % 3 == 0 else t * 1.1), 4)
    cy = 2.93; r = .37
    p.sweep(rect(.98, .82, 0, cy), [(0, 0), (0, .100), (-.014, .115, 1.6)], REDI * .9, cap=.95); rivets(p, [(sx * .43, cy + sy * .35) for sx in (-1, 1) for sy in (-1, 0, 1)], .115, .022, REDI * 1.6)
    p.sweep([(a, b) for a, b, _ in disc(r, 18, 0, cy)], [(0, .115), (0, .160), (-.018, .175, 1.6), (-.070, .172, 1.1), (-.085, .155, .7)], GREENI * 1.3, cap=1.0)
    for x in (-.20, .20): p.block(.10, .16, .05, x, cy + r - .02, .165, BLACKI * 1.8, 'B')
    handwheel(p, (0, cy, .155), NONE, .175, REDI * 1.4, .095, 14, 5)
    with p.moved((0, cy - .285, .172), (0, 0, 3)): p.block(.98, .062, .040, 0, 0, .020, RUST * .9, 'B')      # a bar across, on two hooks
    for x in (-.40, .40): p.pipe([(x, cy - .20, .115), (x, cy - .33, .125), (x, cy - .345, .20), (x, cy - .27, .232)], .013, t, 4)
    for x, long in ((-.12, .15), (-.06, .26), (.02, .12), (.30, .10)): icicle(p, x, cy - .40, .10, long, .014)
    # four wet fingers' marks on the plate below the hatch
    for k in range(4): x = -.33 + k * .028; p.face([(x, cy - .30 - .004 * k, .1165), (x + .018, cy - .30, .1165), (x + .016, cy - .20 + .01 * (k % 2), .1165), (x + .003, cy - .20 + .01 * (k % 2), .1165)], WATER * 1.5, False)
    return p.done(.26, .30, dirt=.8)


# ---------------------------------------------------------------- export and checks
SPEC = {  # x0, x1, y0, y1, z0, z1 as agreed; the snap clamps a hair and tells about more
    'panel': (-1.5, 1.5, 0, 4.8, 0, .35), 'panel_worn': (-1.5, 1.5, 0, 4.8, 0, .35), 'post': (-.28, .28, 0, 4.8, 0, .45), 'cornice': (-1.625, 1.625, 3.4, 4.8, 0, .5), 'beam': (-5.25, 5.25, 3.7, 4.8, -.25, .25), 'ceiling': (-5.25, 5.25, 3.9, 4.8, -1.8, 1.8),
    'divider': (-5.25, 5.25, 0, 4.8, -.35, .35), 'divider_b': (-5.25, 5.25, 0, 4.8, -.35, .35), 'screen': (0, 3.3, 0, 4.8, -.25, .25), 'column': (-.48, .48, 0, 4.8, -.48, .48), 'track': (-1.4, 1.4, 0, .03, -1.625, 1.625), 'lamp_hang': (-.4, .4, 3.3, 4.8, -.4, .4), 'lamp_wall': (-.25, .25, -.25, .25, 0, .3),
    'door_a': (-.75, .75, 0, 2.9, 0, .2), 'door_b': (-.75, .75, 0, 2.9, 0, .2), 'door_open': (-.75, .75, 0, 2.9, 0, .2), 'opening': (-.8, .8, .6, 3.2, 0, .2), 'centre': (-.95, .95, 0, 1.0, -1.6, 1.6), 'hearth': (-1.5, 1.5, 0, 4.8, 0, .8), 'debris': (-.62, .62, 0, .05, -.62, .62),
    'tank': (-1.3, 1.3, 0, 4.8, 0, .9), 'valve_stand': (-1.3, 1.3, 0, 4.8, 0, .6), 'pump_small': (-1.3, 1.3, 0, 4.8, 0, .9), 'tool_bench': (-1.3, 1.3, 0, 4.8, 0, .7), 'barrel_drum': (-1.3, 1.3, 0, 4.8, 0, .9), 'gauge_board': (-1.3, 1.3, 0, 4.8, 0, .3), 'hose_reel': (-1.3, 1.3, 0, 4.8, 0, .32), 'ladder_iron': (-1.3, 1.3, 0, 4.8, 0, .3)}
NAMES = list(SPEC)
MAKERS = [panel, lambda: panel(True), post, cornice, beam, ceiling, divider, divider_b, screen, column, track, lamp_hang, lamp_wall, door_a, door_b, door_open, opening, centre, hearth, debris, tank, valve_stand, pump_small, tool_bench, barrel_drum, gauge_board, hose_reel, ladder_iron]
MOST = {**{n: 1800 for n in NAMES}, **{n: 700 for n in ('panel', 'panel_worn', 'post', 'cornice', 'beam', 'ceiling')}, **{n: 3000 for n in ('divider', 'divider_b', 'screen', 'column', 'centre', 'hearth')}}
CENTRED = ('beam', 'ceiling', 'divider', 'divider_b', 'screen', 'column', 'track', 'lamp_hang', 'centre', 'debris')
SOLID = ('tank', 'valve_stand', 'pump_small', 'tool_bench', 'barrel_drum', 'hearth', 'hose_reel', 'ladder_iron', 'gauge_board', 'lamp_wall', 'opening', 'post', 'cornice')


def snap(obj):
    x0, x1, y0, y1, z0, z1 = SPEC[obj.name]; far, where = 0, None
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.z, -v.co.y; a, b, c = min(x1, max(x0, x)), min(y1, max(y0, y)), min(z1, max(z0, z)); off = max(abs(a - x), abs(b - y), abs(c - z))
        if off > far: far, where = off, (round(x, 2), round(y, 2), round(z, 2))
        v.co = (a, -c, b)
    obj.data.update()
    if far > .004: print(f'CHECK {obj.name}: pushed in by {far:.3f} m at {where}')


def inspect(count):
    raw, head, data = hall.read(GLB); print('CHECK head of the file', len(json.dumps(head)), 'bytes; vertices of parts', {n['name']: sum(head['accessors'][q['attributes']['POSITION']]['count'] for q in head['meshes'][n['mesh']]['primitives']) for n in head['nodes']}); bad, mats = [], [m['name'] for m in head['materials']]; tri = {}
    if len(raw) > 1.1e6: bad.append('file over 1.1 MB')
    if len(mats) > 4: bad.append('more than 4 materials')
    for node in head['nodes']:
        prims = head['meshes'][node['mesh']]['primitives']; tri[node['name']] = np.concatenate([data(q['attributes']['POSITION'])[data(q['indices']).ravel().astype(int)].reshape(-1, 3, 3).astype(float) for q in prims])
    fine = {n: np.concatenate([t[:, 0] * a + t[:, 1] * b + t[:, 2] * (1 - a - b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1 - a, 9)]) for n, t in tri.items()}
    for n, t in tri.items():
        lo, hi, s = t.min((0, 1)), t.max((0, 1)), SPEC[n]
        if any(lo[k] < s[2 * k] - 1e-4 or hi[k] > s[2 * k + 1] + 1e-4 for k in range(3)): bad.append(n + ' leaves its box')
        q = fine[n]; q = q[(q[:, 1] < 1.9)]
        if len(q) and hi[1] > .1 and n not in ('lamp_wall',): print('  FOOT %-12s x %.2f..%.2f  z %.2f..%.2f  y from %.2f' % (n, q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max(), q[:, 1].min()))
    for n, top, deep in (('panel', 2.6, .12), ('panel_worn', 2.6, .12), ('post', 2.0, .30)):
        d = fine[n][fine[n][:, 1] < top - .01][:, 2].max(); print(f'CHECK {n}: {d:.3f} deep below {top} m')
        if d > deep + .0005: bad.append(f'{n} too deep below {top}')
    for n, half in (('divider', 2.3), ('divider_b', 1.7)):
        v = fine[n]; body = v[(v[:, 1] > .2) & (v[:, 1] < 1.9)]; free = np.abs(body[:, 0]).min(); low = v[np.abs(v[:, 0]) < half - .75][:, 1].min(); corner = v[np.abs(v[:, 0]) < half - .02][:, 1].min()
        print(f'CHECK {n}: free |x| < {free:.3f} below 1.9 m, lowest thing over the middle {low:.3f}, in the round corners {corner:.3f}; solid x {body[:, 0].min():.2f}..{-free:.2f} and {free:.2f}..{body[:, 0].max():.2f}, z {body[:, 2].min():.2f}..{body[:, 2].max():.2f}')
        if free < half - .001 or low < 3.6: bad.append(n + ' narrows the way')
    v = fine['screen']; v = v[(v[:, 1] > .2) & (v[:, 1] < 1.9)]; print(f'CHECK screen: solid x {v[:, 0].min():.2f}..{v[:, 0].max():.2f}, z {v[:, 2].min():.2f}..{v[:, 2].max():.2f} between y .2 and 1.9')
    for n, axis, at in (('cornice', 0, 1.625), ('beam', 0, 5.25), ('ceiling', 0, 5.25), ('track', 2, 1.625)):
        prims = head['meshes'][next(q['mesh'] for q in head['nodes'] if q['name'] == n)]['primitives']; pos, col = [np.concatenate([data(q['attributes'][k]).astype(float)[:, :3] for q in prims]) for k in ('POSITION', 'COLOR_0')]; rest = [k for k in range(3) if k != axis]
        a, b = ((pos[m][:, rest], col[m]) for m in (np.abs(pos[:, axis] - s * at) < 1e-4 for s in (-1, 1)))
        far = max(float(np.linalg.norm(u[:, None] - w[None], axis=2).min(1).max()) for u, w in ((a[0], b[0]), (b[0], a[0]))); near = np.linalg.norm(a[0][:, None] - b[0][None], axis=2).argmin(1); step = float(np.abs(a[1] - b[1][near]).max()) / (65535 if col.max() > 300 else 255 if col.max() > 1 else 1)
        print(f'CHECK joint of {n}: {len(a[0])} and {len(b[0])} points, ends match within {far * 1000:.2f} mm, largest colour step {step:.3f}')
        if far > (.035 if n == 'beam' else .001) or (n in ('cornice', 'track') and step > .02): bad.append(n + ' has a seam')
    print('CHECK own problems:', bad or 'none')


# ---------------------------------------------------------------- two sample halls
GREEN_LIGHT = '#cfe8c0'
W, L = 10.5, 22.75
THINGS = {-1: {0: 'tool_bench', 1: 'door_a', 2: 'opening', 3: 'tank', 4: 'gauge_board', 5: 'door_open', 6: 'valve_stand'}, 1: {0: 'valve_stand', 1: 'ladder_iron', 2: 'door_b', 3: 'hearth', 4: 'barrel_drum', 5: 'hose_reel', 6: 'pump_small'}}
STAND = ('tank', 'valve_stand', 'pump_small', 'tool_bench', 'barrel_drum')


def plan(w, l, things, extras=(), lamps=(1, 3, 5)):
    out, n = [], round(l / 3.25); pitch = l / n; borders, middles = [-pitch * (i + 1) for i in range(n - 1)], [-pitch * (i + .5) for i in range(n)]
    for side, turn in ((-1, 90), (1, -90)):
        x = side * w / 2
        for k, z in enumerate(middles):
            out += [('panel_worn' if (k * 2 + (side > 0) * 3) % 5 == 1 else 'panel', x, z, turn, (pitch - .24) / 3, 1, 0), ('cornice', x, z, turn, (pitch + .02) / 3.25, 1, 0)]
            name = things.get(side, {}).get(k)
            if name: out.append((name, x - side * (.10 if name in STAND else .02 if name != 'hearth' else .0), z, turn, 1, 1, 0))
        for i, z in enumerate([*borders, -.28, -l + .28]):
            out.append(('post', x, z, turn, 1, 1, 0))
            if i < len(borders) and i % 2 == (side > 0): out.append(('lamp_wall', x - side * .262, z, turn, 1, 1, 2.75))
    for z in borders: out.append(('beam', 0, z, 0, w / 10.5, 1, 0))
    for z in middles: out += [('ceiling', 0, z, 0, w / 10.5, (pitch - .02) / 3.6, 0), ('track', 0, z, 0, 1, pitch / 3.25, 0)]
    for z, turn in ((-l, 0), (0, 180)):
        for s in (-1, 1): out += [('panel', s * (w / 4 + .76), z, turn, (w / 2 - 1.52) / 3, 1, 0), ('cornice', s * w / 4, z, turn, (w / 2 + .02) / 3.25, 1, 0)]
    for k in lamps: out.append(('lamp_hang', 0, middles[k], 0, 1, 1, 0))
    return out + list(extras)


def scenes(count):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 5 if mat.name == 'glow-lamp' else 2.4; continue
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, floor, roof = plain('wall', '#1f2f2a', .5), plain('floor', '#27302e', .35), plain('roof', '#141b19', .9)
    a, b = group('hall'), group('hall with dividers')
    plan_a = plan(W, L, THINGS, [('centre', -3.0, -11.4, 0, 1, 1, 0), ('debris', 2.6, -8.0, 30, 1, 1, 0), ('debris', -2.7, -17.4, 200, 1, 1, 0)])
    things_b = {-1: {0: 'pump_small', 2: 'door_b', 3: 'hose_reel', 4: 'opening', 6: 'tank'}, 1: {1: 'gauge_board', 2: 'tool_bench', 4: 'hearth', 5: 'door_a', 6: 'ladder_iron'}}
    plan_b = plan(13.0, L, things_b, [('divider', 0, -6.5, 0, 13 / 10.5, 1, 0), ('divider_b', 0, -13.0, 0, 13 / 10.5, 1, 0)] + [('column', s * 3.5, z, 0, 1, 1, 0) for s in (-1, 1) for z in (-16.25, -3.25)] + [('screen', -6.5, -9.75, 0, 1, 1, 0), ('screen', 6.5, -9.75, 180, 1, 1, 0)], (1, 3, 5))
    for g, used, w, x0 in ((a, plan_a, W, 0), (b, plan_b, 13.0, 40)):
        before = set(g.objects); shell_of_room(g, w, L, wall, floor, roof)
        for o in set(g.objects) - before: o.location.x = x0
        for name, x, z, turn, sx, sz, y in used: put(name, x0 + x, z, turn, sx, y, g).scale.y = sz
        kinds = {n for n, *_ in used}; print(f'CHECK {g.name}: {len(used)} placements, {sum(count[n][0] for n, *_ in used)} triangles, {sum(count[k][1] for k in kinds)} draw calls if every part is instanced ({len(kinds)} parts)')
        for name, x, z, turn, sx, sz, y in used:
            if name == 'lamp_hang': light(g, x0 + x, 3.36, z, 300, GREEN_LIGHT, .12)
            if name == 'lamp_wall': light(g, x0 + x - math.copysign(.34, x), 2.72, z, 55, GREEN_LIGHT, .08)
        light(g, x0, 3.0, -1.2, 60, GREEN_LIGHT, .3, False); light(g, x0, 2.6, -L + 1.5, 60, GREEN_LIGHT, .3, False)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-wood.glb')); fresh = [o for o in bpy.data.objects if o not in before]; keep = []
    for o in fresh:
        top = o
        while top.parent: top = top.parent
        if o.type == 'MESH' and top.name.split('.')[0] in ('doorframe', 'doorleaf'):
            for m in o.data.materials:
                if not any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in m.node_tree.nodes): q = m.node_tree.nodes.new('ShaderNodeVertexColor'); q.layer_name = o.data.color_attributes[0].name; m.node_tree.links.new(q.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            keep.append((o.data, o.matrix_world.copy()))
    for o in fresh: bpy.data.objects.remove(o)
    for g, x0 in ((a, 0), (b, 40)):
        for z, turn in ((-L + .14, 0), (-.14, 180)):
            for d, m in keep: o = bpy.data.objects.new('game_door', d); o.matrix_world = Matrix.Translation((x0, -z, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ m; g.objects.link(o)
    show, studio = group('pieces'), group('studio lamps')
    shelf = [[('tank', 1.3), ('valve_stand', 2.7), ('pump_small', 1.3), ('tool_bench', 2.7), ('barrel_drum', 2.4), ('gauge_board', 2.3), ('hose_reel', 1.3), ('ladder_iron', 1.3)],
             [('panel', 3.2), ('panel_worn', 3.2), ('post', .8), ('door_a', 1.7), ('door_b', 1.7), ('door_open', 1.7), ('opening', 1.8), ('hearth', 3.2), ('column', 1.2)], [('divider', 11), ('divider_b', 11)], [('screen', 3.6), ('cornice', 3.5), ('centre', 3.6), ('lamp_wall', .8), ('lamp_hang', 1.1), ('track', 3.2), ('debris', 1.5)]]
    for row, y in zip(shelf, (0, 5, 11, 17)):
        x = 90 - sum(w for _, w in row) / 2
        for name, w in row:
            o = put(name, x + (w / 2 if name != 'screen' else .1), 0, {'centre': 62}.get(name, 0), 1, y + {'lamp_wall': 2.0, 'lamp_hang': -1.8, 'cornice': -1.6}.get(name, 0), show); x += w
            if name in ('track', 'debris'): o.rotation_euler, o.location.z = (math.radians(68), 0, 0), y + 1.8
    for y in (2, 7, 13, 19):
        for x in (82, 90, 98): light(studio, x, y + 2, 7, 700, '#eef3e0', .4, False)
    for name in NAMES: bpy.data.objects.remove(bpy.data.objects[name])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .30, .26, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .42
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12; scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
    return scene, cam, {'hall': a, 'dividers': b, 'pieces': show, 'studio': studio}


ONE, TWO, ALL = ('hall',), ('dividers',), ('pieces', 'studio')
SHOTS_ = {
    'entrance': (ONE, (0, 1.7, -.9), (0, 1.95, -12), 68, 1280, 720), 'left': (ONE, (1.6, 1.7, -8.6), (-5.2, 1.6, -11.6), 66, 1280, 720), 'right': (ONE, (-1.6, 1.7, -7.6), (5.2, 1.8, -10.6), 66, 1280, 720), 'up': (ONE, (-1.0, 1.7, -4.2), (2.2, 4.3, -9.4), 66, 1280, 720), 'back': (ONE, (.6, 1.7, -21.6), (-.6, 1.8, -10), 68, 1280, 720),
    'dividers': (TWO, (40.4, 1.7, -.9), (40, 2.0, -12), 68, 1280, 720), 'middle': (TWO, (41.2, 1.7, -7.6), (38.6, 1.9, -13), 68, 1280, 720), 'columns': (TWO, (38.6, 1.7, -21.0), (41.4, 2.1, -13), 68, 1280, 720),
    'things': (ALL, (90, 1.6, 17), (90, 1.45, 0), 11.6, 2600, 540), 'walls': (ALL, (90, 7.3, 18), (90, 7.35, 0), 16.0, 2600, 720), 'large': (ALL, (90, 13.3, 20), (90, 13.4, 0), 15.6, 2600, 660), 'rest': (ALL, (90, 19.4, 18), (90, 19.3, 0), 16.0, 2600, 760)}


def pictures(scene, cam, groups):
    def aim_at(at, aim): cam.location = (at[0], -at[2], at[1]); cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    for name in os.environ.get('SHOTS', ','.join(SHOTS_)).split(','):
        if name not in SHOTS_: continue
        rooms, at, aim, angle, wide, high = SHOTS_[name]
        for key, g in groups.items(): g.hide_render = key not in rooms
        aim_at(at, aim); cam.data.angle = math.radians(angle); scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'works-{name}.png'); bpy.ops.render.render(write_still=True)
    for g in groups.values(): g.hide_render = False
    aim_at(*SHOTS_['entrance'][1:3]); cam.data.angle = math.radians(68)


def main():
    start(7); white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .58), 'brass': material('brass', white, .26, .25), 'glow-lamp': material('glow-lamp', '#e6f2d6', .5, emit=GREEN_LIGHT), 'glow-red': material('glow-red', '#5a120a', .5, emit='#c02a12')}
    hall.NAMES, hall.LIMITS, hall.CENTRED, hall.SOLID = NAMES, MOST, CENTRED, SOLID
    for make in MAKERS: snap(knit(make()))
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    count = hall.check(); inspect(count)
    if os.environ.get('SHOTS') == 'none': return
    got = scenes(count); os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); pictures(*got)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'works-kit.blend'), compress=True)


if __name__ == '__main__':
    main()
