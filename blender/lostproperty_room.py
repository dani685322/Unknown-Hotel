"""Lost Property, door 52: the one safe room of the run, where players spend their gold. Run with

    blender --background --factory-startup --threads 4 --python blender/lostproperty_room.py

Same conventions as library.py, whose piece builder and flood fill are reused: pieces are modelled at the origin (metres,
Z up, front toward -Y = +Z in the game). Everything in here belonged to somebody who never came back for it. By the way out
stand four pigeonholes of new wood: empty, lined, and their tickets already hang there.
"""
import json
import os
import shutil
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *
import dining_room as dr
import bedrooms_room as br
import kitchen_room as ki
from exit_room import sheet
from seek_hall import weld

W, L, H = lib.W, lib.L, lib.H = 16.0, 18.0, 5.2
STEP = lib.STEP = .25
PI = math.pi
disc, quad, smooth, fuzz, cushion, round_off, spin = dr.disc, dr.quad, br.smooth, br.fuzz, br.cushion, br.round_off, br.spin
F = .26                  # face of the walls before the boundary
WOOD, DARK, EDGE, BLACK = rgb('#6a3b24'), rgb('#40261a'), rgb('#9a6238'), rgb('#120d0a')
BRASS, CREAM, PAPER, WINE, BAIZE = rgb('#c89a48'), rgb('#c4b189'), rgb('#d9c9a0'), rgb('#70202a'), rgb('#1f5a3c')
IRON, LEATHER, SKIN, GREEN, PLASTER = rgb('#2b2725'), rgb('#6a3f24'), rgb('#c79a78'), rgb('#1d4a34'), rgb('#9a8358')
CLOTH = [rgb(c) for c in ('#7a2028', '#24504a', '#8a642c', '#41395c', '#8f5c38', '#53623a', '#2f4666', '#978563', '#632e42', '#ad7638', '#6e6c62', '#3f2d24')]
WARM = np.array([1.5, .95, .45])
# The bedrooms' wall pieces, in this room's height and colours.
br.H, br.CORN, br.F = H, 4.62, F
br.PAPER, br.SPRIG, br.WOOD, br.DARK, br.EDGE, br.PLASTER, br.BRASS, br.TEAL, br.CREAM = rgb('#8a6630'), rgb('#5c2f1e'), WOOD, DARK, EDGE, PLASTER, BRASS, rgb('#7a3b22'), CREAM
DRAFT = os.path.normpath(os.path.join(HERE, '..', '..', 'lostproperty-draft'))
BAD = br.BAD
must = br.must


def done(p, reach=.45, floor=.28, lamps=(), grime=.7, stand=True, plain=False, tiny=.003):
    if plain: p.mats = ['walnut' if m in ('silver', 'brass') else m for m in p.mats]
    p.mats = [{'silver': 'brass', 'glow-flame': 'glow-lamp'}.get(m, m) for m in p.mats]
    if stand: p.points = [Vector((q.x, q.y, max(0, q.z))) for q in p.points]
    return soften(weld(p.build(reach, floor, lamps), grime, .40), tiny)


def soften(obj, tiny, area=.010, bend=.45, same=.55):
    """Shares the corners of small faces that bend by less than 63 degrees, of tiny ones by up to 100: little things need no hard edges, and the file stays small."""
    old, n = obj.data, len(obj.data.vertices); co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col); co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4)
    big, mat = np.zeros(n), np.zeros(n, int)
    for q in old.polygons:
        for v in q.vertices: big[v], mat[v] = max(big[v], q.area), q.material_index
    groups, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        near = groups.setdefault((*np.round(co[v] * 2000).astype(int).tolist(), int(mat[v])), [])
        for w in near:
            if big[v] < area and big[w] < area and no[v] @ no[w] > (-.2 if max(big[v], big[w]) < tiny else bend) and np.abs(col[v, :3] - col[w, :3]).max() < .004 + same * col[w, :3].max(): back[v] = back[w]; break
        else: near.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for q in old.polygons:
        loop = [int(back[i]) for i in q.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(q.material_index)
    mesh = bpy.data.meshes.new(old.name + 's'); mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer; obj.data = mesh; bpy.data.meshes.remove(old)
    return obj


# ---------------------------------------------------------------- lost things. Each stands at the origin and looks to -Y
GLOVE = [(-.050, 0), (-.052, -.085), (-.072, -.125), (-.118, -.180), (-.110, -.206), (-.072, -.182), (-.080, -.276), (-.056, -.284), (-.044, -.200), (-.036, -.306), (-.008, -.310), (-.002, -.202), (.012, -.296), (.037, -.292), (.036, -.198), (.054, -.258), (.076, -.252), (.070, -.120), (.052, -.085), (.050, 0)]


def glove(p, tone, s=1.0, back=False, thick=.022):
    """Hangs from (0, 0) in wall coordinates, its fingers down."""
    n = len(GLOVE); ring = [(x * s, y * s) for x, y in GLOVE[::-1]]; up = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) > 0; ring = ring if up else ring[::-1]
    a = p.add([(x, y, 0) for x, y in ring], [tone * .7] * n); b = p.add([(x, y, thick) for x, y in ring], [tone * (1.0 + .35 * (k % 3 == 1)) for k in range(n)])
    for k in range(n): j = (k + 1) % n; p.tie((a + k, a + j, b + j, b + k))
    p.tie(range(b, b + n))
    if back: p.tie(reversed(range(a, a + n)))
    p.face([(-.056 * s, -.03 * s, thick + .002), (.056 * s, -.03 * s, thick + .002), (.056 * s, .012 * s, thick + .002), (-.056 * s, .012 * s, thick + .002)], tone * 1.7)


def shoe(p, tone, boot=False):
    rows = []
    for y, w, h in ((.125, .030, .075), (.07, .037, .098), (.0, .034, .078), (-.07, .044, .052), (-.12, .037, .040), (-.15, .012, .018)):
        rows.append(p.add([(-w * math.cos(a), y, .006 + h * math.sin(a)) for a in (k / 4 * PI for k in range(5))], [tone * (.7 if k in (0, 4) else 1.2) for k in range(5)]))
    for a, b in zip(rows, rows[1:]):
        for k in range(4): p.tie((a + k, b + k, b + k + 1, a + k + 1))
    p.tie(range(rows[0], rows[0] + 5), False)
    if boot:
        with p.moved((0, .075, .07)): p.turn([(.036, 0), (.040, .10, 1), (.044, .17, 1.4), (0, .15, .3)], tone, 6)
    else: p.face([(-.022, .045, .1055), (.022, .045, .1055), (.020, .110, .096), (-.020, .110, .096)], BLACK, False)


def shoes(p, r):
    t, b = r.choice(CLOTH + [IRON, LEATHER, LEATHER]) * .9, r.random() < .5
    for s in (-1, 1):
        with p.moved((s * .062, r.uniform(-.02, .03), 0), (0, 0, s * r.uniform(-4, 12))): shoe(p, t, b)


def gloves(p, r):
    t = r.choice(CLOTH)
    for k, s in enumerate((-1, 1)):
        with p.moved((s * .07, .02 - .05 * k, .30), (-14, 0, 0)), p.wall((0, 0, 0)): glove(p, t * (1 - .15 * k), .92)


def hat(p, kind, tone, n=10):
    p.turn({'bowler': [(.145, 0, .7), (.152, .014, 1.5), (.104, .012, .7), (.102, .06, 1), (.080, .105, 1.2), (0, .125, 1.3)],
            'top': [(.140, 0, .7), (.150, .014, 1.5), (.098, .012, .6), (.092, .15, 1), (.104, .185, 1.4), (0, .185, 1.1)],
            'lady': [(.185, .02, .7), (.190, .03, 1.5), (.095, .020, .8), (.090, .07, 1), (.060, .095, 1.2), (0, .10, 1.2)]}[kind], tone, n)
    p.turn([(.1045, .014), (.103, .042)], WINE * 1.2 if kind != 'bowler' else BLACK, n)
    if kind == 'lady':
        with p.moved((.07, -.075, .035)): p.turn([(.038, 0), (.030, .035, 1.5), (0, .03, .7)], CREAM, 6)


def hats(p, r):
    with p.moved((0, 0, 0), (0, 0, r.uniform(0, 90))): hat(p, r.choice(('bowler', 'top', 'lady')), r.choice(CLOTH) * .8, 9)


def doll(p, r, s=1.0):
    """Sits, and looks at you."""
    t, h = r.choice(CLOTH), rgb(r.choice(('#2a1a12', '#8a5a24', '#5a2a16'))); face = rgb('#d8b898')
    with p.moved((0, .03, 0), (0, 0, r.uniform(-14, 14))), dr.scaled(p, s):
        p.turn([(.100, 0, .7), (.088, .05, 1.1), (.040, .14, 1.3), (.022, .165, 1.4)], t * 1.2, 7)
        with p.moved((0, 0, .160)): p.turn([(.018, 0, .8), (.050, .025), (.058, .06, 1.1), (.046, .098, 1.1), (0, .115, 1)], face, 8)
        with p.moved((0, .012, .172), (-16, 0, 0)): p.turn([(.050, .025, .6), (.066, .055), (.055, .100, 1.3), (0, .122, 1.6)], h, 8)
        with p.wall((0, -.0555, .220)):
            for x in (-.020, .020): p.face([(x - .010, -.004, .002), (x + .010, -.004, .002), (x + .008, .012, 0), (x - .008, .012, 0)], BLACK, False)
            p.face([(-.008, -.030, -.004), (.008, -.030, -.004), (0, -.023, -.002)], WINE * 1.6, False)
        for x in (-1, 1):
            p.pipe([(x * .035, .0, .145), (x * .085, -.035, .10), (x * .072, -.085, .065)], .013, face, 3)
            p.pipe([(x * .035, -.07, .022), (x * .045, -.165, .022), (x * .046, -.172, .055)], .016, IRON if x else t, 4)


def teddy(p, r, s=1.0):
    t = rgb('#9a6a34') * r.uniform(.8, 1.2)
    with p.moved((0, .03, 0), (0, 0, r.uniform(-16, 16))), dr.scaled(p, s):
        p.turn([(0, 0, .5), (.078, .03, .8), (.086, .08, 1), (.050, .15, 1.2)], t, 7)
        with p.moved((0, -.006, .135)): p.turn([(.030, 0, .8), (.066, .035, 1), (.064, .075, 1.1), (.030, .108, 1.2), (0, .112, 1.2)], t, 7)
        for x in (-1, 1):
            with p.moved((x * .050, 0, .225), (0, x * 30, 0)): p.turn([(.024, -.01, .7), (.026, .012, 1.2), (0, .028, 1.3)], t, 5)
            p.pipe([(x * .055, -.01, .13), (x * .100, -.05, .085), (x * .085, -.09, .06)], lambda q: .024, t, 4); p.pipe([(x * .045, -.04, .030), (x * .075, -.14, .034), (x * .076, -.150, .036)], lambda q: .030, t * .9, 5)
            p.face([(x * .024 - .007, -.0615, .205), (x * .024 + .007, -.0615, .205), (x * .024 + .006, -.060, .219), (x * .024 - .006, -.060, .219)], BLACK, False)
        with p.moved((0, -.058, .186), (90, 0, 0)): p.turn([(.026, -.01, 1.3), (.018, .016, 1.5), (0, .02, .3)], t, 5)


def key_(p, x, y, z, turn, s, tone=BRASS):
    """Flat, hanging down from its bow, in wall coordinates."""
    with p.moved((x, y, z), (0, 0, turn)):
        p.face([(.030 * s * math.cos(a), -.03 * s + .030 * s * math.sin(a), 0) for a in (k / 7 * math.tau for k in range(7))], tone * 1.2, False)
        p.face([(.014 * s * math.cos(a), -.03 * s + .014 * s * math.sin(a), .002) for a in (k / 5 * math.tau for k in range(5))], BLACK, False)
        p.face([(-.006 * s, -.16 * s, 0), (.006 * s, -.16 * s, 0), (.006 * s, -.055 * s, 0), (-.006 * s, -.055 * s, 0)], tone, False)
        p.face([(.005 * s, -.155 * s, 0), (.034 * s, -.155 * s, 0), (.034 * s, -.115 * s, 0), (.005 * s, -.115 * s, 0)], tone, False)


def keys(p, r):
    with p.wall((0, .02, 0)):
        p.box((.30, .33, .02), (0, .165, .0), WINE * .8, 'B')
        for k in range(6): key_(p, -.09 + .09 * (k % 3), .31 - .155 * (k // 3), .018, r.uniform(-9, 9), r.uniform(.85, 1.0), BRASS * r.uniform(.6, 1.2))


def specs(p, r):
    p.box((.24, .16, .10), (0, .03, .05), r.choice(CLOTH) * .8, 'D')
    for k, (y, z, turn) in enumerate(((-.055, .012, 0), (.0, .112, -6))):
        with p.moved((.01 * k, y, z), (-22, 0, turn)), p.wall((0, 0, 0)):
            t = (BRASS, IRON, LEATHER)[(k + r.randint(0, 2)) % 3]
            for s in (-1, 1):
                o, i = [[(s * .058 + q * math.cos(a), .042 + q * .9 * math.sin(a), .003) for a in (j / 8 * math.tau for j in range(8))] for q in (.050, .040)]
                for j in range(8): n = (j + 1) % 8; p.face([o[j], o[n], i[n], i[j]], t * 1.3, False)
                p.face(i, rgb('#7f9aa0') * (.8 + .4 * (s > 0)), False)
            p.face([(-.012, .046, .003), (.012, .046, .003), (.012, .056, .003), (-.012, .056, .003)], t * 1.3, False)


def musicbox_(p, r):
    t = r.choice(CLOTH[:7]); p.sweep(rect(.24, .17), [(.006, 0, .8), (.006, .014, 1.3), (0, .018), (0, .10), (-.012, .104, 1.5), (-.014, .080, .5)], t, cap=.5)
    with p.moved((0, .085, .10), (78, 0, 0)): p.box((.24, .17, .016), (0, .085, 0), t, ''); quad(p, -.10, .10, .015, .155, .010, CREAM * 1.1)
    p.turn([(.016, .08), (.026, .125, 1.4), (.008, .15), (.008, .19), (.016, .205, 1.3), (0, .225)], CREAM * 1.2, 5); p.pipe([(.12, 0, .05), (.150, 0, .05), (.150, 0, .085)], .006, BRASS, 3)


def book(p, x, y, z, turn, w, d, h, tone):
    """Lying flat, its back to the front."""
    with p.moved((x, y, z), (0, 0, turn)): p.box((w, d, h), (0, 0, h / 2), tone, 'DLR'); [p.face([(s * w / 2, -s * d / 2, 0), (s * w / 2, s * d / 2, 0), (s * w / 2, s * d / 2, h), (s * w / 2, -s * d / 2, h)], PAPER * .9) for s in (-1, 1)]


def books_(p, r):
    z = 0
    for k in range(r.randint(3, 5)): h = r.uniform(.035, .06); book(p, r.uniform(-.02, .02), r.uniform(-.02, .02), z, r.uniform(-14, 14), .25, .18, h, r.choice(CLOTH)); z += h


def vase(p, r):
    t = r.choice((rgb('#3a5f7a'), CREAM, WINE, GREEN * 1.6)); p.turn([(.045, 0, .8), (.050, .015, 1.3), (.085, .11, 1.1), (.075, .19, 1), (.030, .25, .9), (.045, .29, 1.5), (.030, .285, .4), (0, .2, .1)], t, 9)
    p.turn([(.0868, .105), (.0862, .125, 1.2)], BRASS, 9)


def little_clock(p, r):
    with p.wall((0, -.02, 0)):
        p.sweep(arch(.24, .27, 0, .02, 8), [(0, -.09), (0, .03, 1.1), (-.015, .045, 1.5), (-.03, .03, .8)], WOOD * 1.2, cap=1.0); p.box((.29, .025, .16), (0, .012, -.03), EDGE, 'BD'); dial(p, 0, .165, .032, .072, r.uniform(0, 12), 4)


def bag(p, w, d, h, tone, straps=True):
    """A suitcase lying flat, its handle to the front."""
    s = h * .58
    p.sweep(rect(w, d), [(0, 0, .75), (0, h - .016, 1.05), (-.018, h, 1.5)], tone, cap=1.15)
    p.sweep([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2)], [(.0015, s - .004), (.0015, s + .004)], tone * .22, False)
    if straps:
        for x in (-w * .28, w * .28):
            p.sweep([(x - .019, -d / 2 - .002), (x + .019, -d / 2 - .002)], [(.003, .0, .8), (.003, h - .01, 1), (-.012, h + .004, 1.4), (-d + .01, h + .004, 1)], EDGE * .7, False); p.face([(x - .022, -d / 2 - .007, s - .02), (x + .022, -d / 2 - .007, s - .02), (x + .022, -d / 2 - .007, s + .025), (x - .022, -d / 2 - .007, s + .025)], BRASS)
    for x in (-1, 1): p.face([(x * w / 2, -d / 2 - .002, h - .05), (x * w / 2, -d / 2 - .002, h - .012), (x * (w / 2 - .055), -d / 2 - .002, h - .012), (x * (w / 2 - .055), -d / 2 - .002, h - .04)][::x], BRASS * .7)
    p.pipe([(-.07, -d / 2, s - .02), (-.055, -d / 2 - .034, s - .024), (.055, -d / 2 - .034, s - .024), (.07, -d / 2, s - .02)], .010, tone * .5, 4)


def small_bag(p, r):
    with p.moved((0, .0, 0), (0, 0, r.uniform(-10, 10))): bag(p, .29, .24, .12, r.choice(CLOTH)); p.points = p.points
    with p.moved((.01, .01, .125), (0, 0, r.uniform(-16, 16))): bag(p, .22, .18, .09, r.choice(CLOTH), False)


def scarf(p, r):
    """Folded, one end hanging out over the shelf."""
    t, u = r.choice(CLOTH), r.choice(CLOTH)
    for k in range(3): p.sweep(rect(.27 - .01 * k, .22, .01 * (k % 2), .02), [(-.01, .045 * k, .6), (.006, .045 * k + .022, 1.1), (-.01, .045 * k + .045, 1.2)], u if k == 1 else t, cap=1.1)
    path = [(-.08, .136), (-.175, .128), (-.202, .05), (-.205, -.10), (-.202, -.19)]
    for i, ((a, b), (c, d)) in enumerate(zip(path, path[1:])): p.face([(-.03, c, d), (.09, c, d), (.09, a, b), (-.03, a, b)], u if i % 2 else t * 1.3)


def teeth(p, r):
    p.turn([(.055, 0, .8), (.062, .13, 1.3), (.058, .128, .7), (.056, .09, .8), (0, .09, 1)], rgb('#7f9a98'), 9)
    with p.wall((0, -.060, 0)):
        for y, k in ((.052, 1), (.030, -1)):
            p.face([(x, y + k * v, .004) for x, v in ((-.032, 0), (.032, 0), (.028, .012), (-.028, .012))][::k], SKIN * 1.1, False)
            for j in range(5): x = -.026 + j * .0105; p.face([(x, y - .004, .006), (x + .009, y - .004, .006), (x + .009, y + .006, .006), (x, y + .006, .006)], PAPER * 1.3, False)
    with p.moved((.11, .04, 0)): p.turn([(.03, 0), (.034, .02, 1.2), (.034, .05), (0, .06, 1.3)], r.choice(CLOTH), 7)


def boat_(p, r):
    hull = [(-.14, 0), (-.05, -.045), (.08, -.04), (.15, 0), (.08, .04), (-.05, .045)]
    p.sweep(hull, [(-.03, .0, .6), (.0, .055, 1.2), (-.012, .056, 1.4), (-.018, .04, .5)], r.choice(CLOTH) * 1.3, cap=.7)
    p.pipe([(0, 0, .04), (0, 0, .30)], .006, EDGE, 3)
    for w in (0, 1): q = [(.012, 0, .07), (.125, 0, .08), (.012, 0, .29)]; p.face(q[::-1] if w else q, PAPER * 1.1); q = [(-.012, 0, .07), (-.012, 0, .25), (-.10, 0, .08)]; p.face(q[::-1] if w else q, PAPER)


def camera(p, r):
    p.box((.17, .07, .15), (0, .06, .10), DARK * 1.2, ''); p.sweep(rect(.12, .12, 0, 0), [(0, 0)], DARK, True)
    with p.wall((0, .025, .10)): p.sweep(rect(.12, .11), [(0, 0, .6), (-.012, .02, 1.2), (-.006, .035, .5), (-.018, .055, 1.2), (-.012, .07, .5), (-.024, .09, 1.2)], LEATHER, cap=.7); p.moved
    with p.moved((0, -.065, .10), (90, 0, 0)): p.turn([(.032, 0, .8), (.034, .03, 1.5), (.026, .03, .8), (.020, .012, .3), (0, .012, .2)], BRASS, 9)
    p.box((.20, .10, .025), (0, .05, .0125), EDGE, 'D')


def lantern(p, r):
    p.turn([(.070, 0, .7), (.075, .03, 1.3), (.045, .04), (.052, .06, 1), (.058, .12, 1.3), (.045, .18, 1), (.060, .19, 1.4), (.030, .24, 1), (0, .25)], IRON * 2.4, 8); p.turn([(.0535, .065, 1), (.0595, .12, 1.4), (.0465, .175, 1)], rgb('#a08a50'), 8)
    p.pipe([(-.07, 0, .10), (-.085, 0, .24), (0, 0, .315), (.085, 0, .24), (.07, 0, .10)], .005, IRON * 2, 3)


def binoculars(p, r):
    with p.moved((0, .05, .16), (68, 0, 12)):
        for x in (-.045, .045):
            with p.moved((x, 0, 0)): p.turn([(.024, -.08, 1.2), (.024, -.03, .9), (.036, .05, 1), (.040, .10, 1.4), (.032, .10, .7), (0, .09, .5)], IRON * 1.3, 7)
        p.box((.05, .02, .05), (0, 0, 0), BRASS, '')
    p.box((.20, .15, .09), (0, .05, .045), LEATHER, 'D')


def letters(p, r):
    z = 0
    for k in range(3):
        with p.moved((r.uniform(-.02, .02), .02, z), (0, 0, r.uniform(-15, 15))): p.box((.23, .15, .055), (0, 0, .0275), PAPER * r.uniform(.65, .95), 'DB'); p.box((.02, .154, .058), (0, 0, .029), WINE * 1.2, 'DLRB')
        z += .057


def horse(p, r):
    t = r.choice((WINE * 1.3, CREAM, rgb('#7a4a2a')))
    p.box((.24, .09, .018), (0, 0, .045), GREEN * 1.5, '')
    for x in (-.085, .085):
        with p.moved((x, -.052, .035), (90, 0, 0)): p.turn([(.034, -.10, .8), (.034, .008, 1.3), (0, .010, .8)], BRASS, 7)
    with p.wall((0, -.022, .0)): p.plate([(-.10, .055), (-.075, .055), (-.07, .13), (.055, .13), (.06, .055), (.085, .055), (.09, .15), (.105, .20), (.145, .195), (.155, .215), (.125, .255), (.10, .275), (.075, .25), (.04, .19), (-.07, .19), (-.115, .16)], .044, t); p.face([(.045, .20, .046), (.085, .262, .046), (.10, .275, .046), (.085, .20, .046)], BLACK, False); p.box((.05, .07, .048), (-.01, .165, .024), WINE if t is not WINE else BRASS, 'B')


def handbag(p, r):
    t = r.choice(CLOTH); p.sweep(rect(.24, .10, 0, .02), [(-.02, 0, .6), (.012, .05, 1), (.004, .13, 1.1), (-.03, .175, 1.2), (-.036, .185, 1.4)], t, cap=1.1)
    p.pipe([(-.07, .02, .17), (-.06, .02, .27), (0, .02, .30), (.06, .02, .27), (.07, .02, .17)], .008, t * .6, 4); p.box((.036, .02, .024), (0, -.022, .178), BRASS * 1.2, 'B')


def bottles(p, r):
    for x, y, s in ((-.08, .03, 1), (.02, -.03, .8), (.095, .04, .9)):
        with p.moved((x, y, 0)): t = r.choice((GREEN * 1.8, rgb('#5a3a1a'), rgb('#4a6a86'), CREAM * .8)); p.turn([(.032 * s, 0, .8), (.036 * s, .14 * s, 1.2), (.012, .20 * s, 1), (.012, .25 * s, 1.1), (.018, .26 * s, 1.5), (0, .285 * s, 1.2)], t, 6)


def cane(p, r):
    """Rolled umbrellas laid across the box."""
    for k in range(3):
        with p.moved((-.13 + .02 * k, .10 - .055 * k, .045 + .05 * k), (0, 74 - 5 * k, 6 * k - 6)): umbrella(p, r.choice(CLOTH), .40, 5, r)


def mask(p, r):
    """A smiling theatre mask on a block."""
    p.box((.16, .12, .05), (0, .04, .025), WOOD, 'D')
    with p.moved((0, -.0, .19), (-10, 0, 0)), p.wall((0, 0, 0)):
        q = round_off([(-.085, .09), (-.09, -.01), (-.055, -.095), (0, -.125), (.055, -.095), (.09, -.01), (.085, .09), (0, .125)], 2); cushion(p, q, [(0, -.03, .6), (0, 0, 1), (-.03, .025, 1.2)], CREAM * 1.15)
        for s in (-1, 1): p.face([(s * x, y, .027) for x, y in ((.016, .022), (.036, .012), (.054, .030), (.036, .042))][::s], BLACK, False)
        p.face([(-.048, -.035, .027), (-.02, -.068, .027), (.02, -.068, .027), (.048, -.035, .027), (.018, -.052, .027), (-.018, -.052, .027)], BLACK, False)


THINGS = [gloves, specs, doll, keys, shoes, musicbox_, hats, books_, teddy, vase, little_clock, small_bag, scarf, teeth, boat_, camera, lantern, binoculars, letters, horse, handbag, bottles, cane, mask]


def umbrella(p, tone, tall=.86, n=5, r=None):
    """Furled, standing on its tip along +Z; the crook on top."""
    s = tall / .86
    p.turn([(.008, 0, 1.4), (.012, .10 * s, .7), (.034, .46 * s, 1.0), (.020, .60 * s, 1.35), (.009, .62 * s, .6)], tone, n, flute=.12)
    top = tall; h = LEATHER if tone.mean() > .06 else EDGE; a = (r or random).uniform(0, 360)
    with p.moved((0, 0, 0), (0, 0, a)): p.pipe([(0, 0, .60 * s), (0, 0, top - .05), (.018, 0, top - .008), (.052, 0, top - .004), (.070, 0, top - .05)], .0095, h * 1.2, 3)


# ---------------------------------------------------------------- the shell
def bay(name='bay', holes=(), seed=2):
    p = Piece(name); br.dado(p, -1.5, 1.5); br.cornice(p, -1.5, 1.5); br.paper(p, -1.5, 1.5, holes, seed)
    return p


def windowbay():
    """The one window: rain runs down it."""
    p = bay('windowbay', [(-.95, .95, 1.1, 2.75, .95)], 5); br.window(p); r = random.Random(6)
    with p.wall():
        p.mat = 'glow-rain'
        for k in range(32):
            x, y, long = r.uniform(-.90, .90), r.uniform(1.5, 3.55), r.uniform(.10, .55); top = 2.75 + math.sqrt(max(0, .90 - x * x)) if y > 2.75 else 9
            y = min(y, top - .02); low = max(1.13, y - long); lean = r.uniform(-.02, .02); w = r.uniform(.004, .009)
            p.face([(x + lean - w, low, -.121), (x + lean + w, low, -.121), (x, y, -.121)], CREAM, False)
            p.face([(x + lean + a * .010, low + b * .016, -.120) for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0))], CREAM, False)
        p.mat = 'walnut'
        br.curtain(p, -1.30, -.78, .03, 3.93, 5, 3, rgb('#2f5140'), .18); br.curtain(p, .78, 1.30, .03, 3.93, 5, 4, rgb('#2f5140'), .18)
        p.box((2.3, .05, .10), (0, 1.155, .05), EDGE, 'BD')
    with p.moved((.40, -.075, 1.18), (0, 0, -90)): shoe(p, WINE * 1.4)
    return done(p, lamps=[((0, -.5, 2.4), np.array([.5, .8, 1.5]), .7, 1.8)], grime=0, plain=True)


def doorwall():
    p = Piece('doorwall')
    with p.moved((0, -F, 0)):
        br.cornice(p, -1.74, 1.74); br.paper(p, -1.74, 1.74, [(-1.2, 1.2, 0, 3.5, 0)], 7)
        with p.wall():
            for s in (-1, 1):
                a, b = sorted((s * 1.2, s * 1.74)); quad(p, a, b, 0, br.RAIL, 0, DARK)
                p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], DARK)
            p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)
    return done(p, grime=0)


def trodden(x, d):
    """How worn the floor is: from door to door, along the counter, round the armchairs to the stove."""
    way = 0
    for ax, ad, bx, bd, w in ((0, 0, .4, 5, 1.0), (.4, 5, 2.2, 9, 1.0), (2.2, 9, .4, 13, 1.0), (.4, 13, 0, 18, 1.0), (.2, 4, .2, 14, .9), (0, 5, -4.9, 6.3, .6), (-4.9, 6.3, -5.3, 9, .6), (-5.3, 9, -4.9, 11.8, .6), (-4.9, 11.8, 0, 13.4, .6)):
        t = min(1, max(0, ((x - ax) * (bx - ax) + (d - ad) * (bd - ad)) / ((bx - ax) ** 2 + (bd - ad) ** 2))); way = max(way, smooth(1.5 - math.hypot(x - ax - t * (bx - ax), d - ad - t * (bd - ad)) / w) * w)
    return way


def floor():
    p = Piece('floor'); r = random.Random(3); w = .4; quad(p, -8, 8, -9, 9, .002, BLACK * .8, False)
    for i in range(40):
        x, y = -8 + i * w, -9 - r.uniform(0, 2.4)
        while y < 9:
            long = r.uniform(3.2, 5.2); a, b = max(-9, y), min(9, y + long); t = rgb('#6e4526') * r.uniform(.66, 1.12); n = max(1, round((b - a) / 2.3)) if b - a > .05 else 0
            for k in range(n):
                u, v = a + (b - a) * k / n + (.004 if not k else 0), a + (b - a) * (k + 1) / n - (.004 if k == n - 1 else 0)
                shade = lambda q, s: t * (.62 + .55 * trodden(q, s + 9) + .30 * fuzz(q * .7, s * .7, 8)) + CREAM * .05 * trodden(q, s + 9)
                p.face([(x + .005, u, .009), (x + w - .005, u, .009), (x + w - .005, v, .009), (x + .005, v, .009)], [shade(x, u), shade(x + w, u), shade(x + w, v), shade(x, v)], False)
            y += long
    sewn(p, r); return done(p, .1, 1, grime=.3)


def sewn(p, r):
    """The way from door to door: one long carpet, sewn together from rugs that nobody came back for."""
    kinds = [('#6d2a24', '#b08a4a', 'star'), ('#2f4a4c', '#a8956a', 'bars'), ('#7a5a2c', '#5a2420', 'chain'), ('#4a2c44', '#b08a4a', 'star'), ('#445232', '#a8956a', 'chain'), ('#7a3a26', '#2c3f4a', 'bars'), ('#2c3a56', '#b08a4a', 'star'), ('#6d2430', '#a8956a', 'chain'), ('#58492e', '#7a2a22', 'star')]
    y, k = -8.45, 0
    while y < 8.3:
        long = min(8.45 - y, r.uniform(1.55, 2.25)); long = 8.45 - y if 8.45 - y - long < 1.2 else long; w = r.uniform(1.62, 1.88); a, b, kind = kinds[k % 9]; a, b = rgb(a) * .92, rgb(b) * .8
        with p.moved((r.uniform(-.06, .06), y + long / 2, .001 * (k % 2)), (0, 0, r.uniform(-1.6, 1.6))):
            p.sweep(rect(w, long), [(0, .009, .5), (0, .013, .8), (-.055, .013, .8), (-.056, .0132, 0), (-.057, .0134, 0)], a, cap=False); p.sweep(rect(w - .114, long - .114), [(0, .0135), (-.05, .0135)], b, cap=False); p.face([(q, s, .0135) for q, s in rect(w - .214, long - .214)], a * 1.15)
            u, v = w / 2 - .16, long / 2 - .16
            if kind == 'star':
                for s, t in ((1, b * .8), (.62, a * .7)): p.face([(s * u * .92 * math.cos(q) * (1 - .22 * (j % 2)), s * v * .92 * math.sin(q) * (1 - .22 * (j % 2)), .0165 - .001 * s) for j, q in ((j, j / 16 * math.tau) for j in range(16))], t, False)
            if kind == 'bars':
                for j in range(5): s = -v + (j + .5) * 2 * v / 5; quad(p, -u, u, s - .055, s + .055, .0145, b if j % 2 else a * .55, False)
            if kind == 'chain':
                for j in range(3):
                    s = -v + (j + .5) * 2 * v / 3
                    for q, t in ((1, b * .9), (.55, a * .6)): p.face([(-u * .8 * q, s, .0155 - .001 * q), (0, s - v / 3.2 * q, .0155 - .001 * q), (u * .8 * q, s, .0155 - .001 * q), (0, s + v / 3.2 * q, .0155 - .001 * q)], t, False)
            for s in (-1, 1):  # big stitches where one ends and the next begins
                for j in range(5): x = -w / 2 + (j + .5) * w / 5; quad(p, x - .010, x + .010, s * long / 2 - .045, s * long / 2 + .045, .0175, CREAM * .8, False) if s > 0 else None
        y += long; k += 1


BEAM = 4.88  # underside of the beams, which lie across the room every three metres


def ceiling():
    """Three metres of it, half a beam at either end. Origin on the floor, so its plaster is at the top."""
    p = Piece('ceiling')
    with p.moved((0, 0, H - .006), (180, 0, 0)):
        sheet(p, -8, 8, -1.5, 1.5, 0, 16, 3, lambda x, y: PLASTER * (.92 - .45 * smooth(.42 + 1.5 * fuzz(x * .45, y * .6, 6)) - .25 * smooth(abs(y) - .8)))
    for turn in (0, 180):
        with p.moved(rot=(0, 0, turn)):
            p.sweep([(8, 1.5), (-8, 1.5)][::-1], [(0, BEAM, .8), (.10, BEAM, .9), (.13, BEAM + .03, 1.5), (.13, H - .10, .9), (.16, H - .08, 1.4), (.19, H - .01, 1.1)], WOOD, False)
            for x in (-5.2, -1.75, 1.75, 5.2): p.face([(x - .06, 1.39, BEAM - .002), (x, 1.34, BEAM - .002), (x + .06, 1.39, BEAM - .002), (x, 1.44, BEAM - .002)][::-1], BRASS * .6, False)
            for x in (-7.74, 7.74):  # brackets under the ends of the beams
                s = 1 if x < 0 else -1
                with p.moved((x, 1.5, 0), (90, 0, 0)): q = [(0, BEAM), (0, BEAM - .62), (s * .05, BEAM - .60), (s * .11, BEAM - .40), (s * .30, BEAM - .20), (s * .52, BEAM - .12), (s * .55, BEAM)]; p.plate(q, .10, WOOD * 1.1)
    for x in (-3.5, 0, 3.5): p.box((.12, 2.72, .09), (x, 0, H - .05), WOOD * .85, 'TFB')
    return done(p, .5, .35, grime=0, stand=False)


# ---------------------------------------------------------------- pigeonholes
UNIT, ROW, FOOTH, DEEP = 1.5, .40, .36, .42


def holes():
    """1.5 m of the wall behind the counter: four wide, ten high, drawers below, a crown above. Origin on the wall."""
    p = Piece('holes'); c = UNIT / 4; top = FOOTH + 10 * ROW; r = random.Random(2); back, front = -.03, -DEEP
    lit, dim = WOOD * 1.05, DARK * .42
    p.face([(-.75, back, FOOTH), (.75, back, FOOTH), (.75, back, top), (-.75, back, top)], DARK * .55, False)
    for k in range(5):
        x, e = -.75 + k * c, .012
        for s in (-1, 1):
            if (k, s) in ((0, -1), (4, 1)): continue
            q = [(x + s * e, front, FOOTH), (x + s * e, back, FOOTH), (x + s * e, back, top), (x + s * e, front, top)]; p.face(q[::-1] if s < 0 else q, [lit, dim, dim, lit][::-1] if s < 0 else [lit, dim, dim, lit], False)
        a, b = max(-.75, x - e), min(.75, x + e); p.face([(a, front, FOOTH), (b, front, FOOTH), (b, front, top), (a, front, top)], EDGE * .9)
    for k in range(11):
        z, e = FOOTH + k * ROW, .013
        p.face([(-.75, front - .006, z - e), (.75, front - .006, z - e), (.75, front - .006, z + e), (-.75, front - .006, z + e)], EDGE * 1.15, False)
        if k < 10: p.face([(-.75, front - .006, z + e), (.75, front - .006, z + e), (.75, back, z + e), (-.75, back, z + e)], [lit * 1.2, lit * 1.2, dim, dim], False)
        if k: p.face([(-.75, back, z - e), (.75, back, z - e), (.75, front - .006, z - e), (-.75, front - .006, z - e)], [dim * .6, dim * .6, lit * .6, lit * .6], False)
    with p.wall((0, front - .008, 0)):
        for i in range(4):  # a claim ticket on a thread at every hole
            for j in range(10):
                x, z, a = -.75 + (i + .5) * c + r.uniform(-.08, .08), FOOTH + j * ROW - .002, r.uniform(-.25, .25); t = PAPER * r.uniform(.55, 1.05) if r.random() < .8 else rgb('#b06a4a') * r.uniform(.6, 1); s, q = math.sin(a), math.cos(a)
                at = lambda u, v: (x + u * q + v * s, z + v * q - u * s, .006 + .004 * j % .01)
                p.face([at(-.020, -.085), at(.020, -.085), at(.020, -.030), at(0, -.016), at(-.020, -.030)], t, False)
    p.sweep([(-.75, front), (.75, front)], [(.03, 0), (.03, .05), (.01, .07, 1.4), (0, .08), (0, FOOTH - .03), (.02, FOOTH - .015, 1.5), (-.02, FOOTH - .010, 1.3)], WOOD, False)
    for s in (-1, 1): q = [(s * .75, 0, 0), (s * .75, front, 0), (s * .75, front, H - .004), (s * .75, 0, H - .004)]; p.face(q[::-1] if s > 0 else q, [WOOD * .5, WOOD, WOOD, WOOD * .5][::-1] if s > 0 else [WOOD * .5, WOOD, WOOD, WOOD * .5])
    with p.wall((0, front, 0)):
        for i in range(4): x = -.75 + (i + .5) * c; p.sweep(rect(.33, .22, x, .205), [(0, 0), (-.012, .018, 1.4), (-.035, .006, .8)], WOOD, cap=1.2); p.box((.07, .022, .02), (x, .205, .016), BRASS, 'B')
    p.sweep([(-.75, front), (.75, front)], [(.0, top, .8), (.03, top + .03, 1.5), (.03, top + .20, .9), (.06, top + .23, 1.4), (.10, top + .34, .9), (.15, top + .38, 1.5), (.15, top + .44, 1.2), (.0, top + .46, 1.1), (.0, H - .004, .7)], WOOD, False)
    with p.wall((0, front - .03, 0)):
        for i in range(8): x = -.75 + (i + .5) * UNIT / 8; p.box((.10, .10, .025), (x, top + .115, .0), EDGE, 'BT')
        with p.moved((0, 0, .10)): keyhole(p, 0, top + .46, .8)
    return done(p, .3, .4, grime=.4)


def lost(name, seed):
    """What lies in twenty of the holes."""
    p = Piece(name); r = random.Random(seed); bag_ = []; c = UNIT / 4
    for k in range(20):
        if not bag_: bag_ = THINGS[:]; r.shuffle(bag_)
        i, j = k % 4, k // 4
        thing = bag_.pop(); s = {small_bag: 1.0, keys: 1.05, vase: 1.12, mask: 1.08, scarf: 1.05, lantern: 1.05, hats: 1.05, boat_: 1.08, cane: 1.0, books_: 1.1, horse: 1.1, gloves: 1.08}.get(thing, 1.2)
        with p.moved((-.75 + (i + .5) * c, -.235, .0145 + j * ROW)), dr.scaled(p, s): thing(p, r)
    p.tones = [np.minimum(t * 1.3, 1) for t in p.tones]; return done(p, .3, .5, grime=.2, tiny=.0055)


# ---------------------------------------------------------------- the counter. Its own frame: customers at -Y, the wall at YW
CX, CD = 3.3, 9.0                       # middle of its front in the room
R, HALF, RC = 7.4, math.radians(42), .85
TOP, YW = 1.04, 8 - F - CX


def arc_(t): return R * math.sin(t), R - R * math.cos(t)


def counter_path(n=20, m=5):
    right = [arc_(HALF * k / (n // 2)) for k in range(n // 2 + 1)]; ex, ey = right[-1]; cx, cy = ex - RC * math.sin(HALF), ey + RC * math.cos(HALF)
    right += [(cx + RC * math.sin(f), cy - RC * math.cos(f)) for f in (HALF + (PI / 2 - HALF) * k / m for k in range(1, m + 1))] + [(cx + RC, YW)]
    return [(-x, y) for x, y in right[:0:-1]] + right


END = counter_path()[-1][0]             # half the counter's length, along the wall


def on(s, out=0.0):
    """A place on the counter, `s` metres along its front from the middle (+ is toward the entrance), `out` toward the customer: x, y, turn."""
    t = s / R; x, y = arc_(t); return x + out * math.sin(t), y - out * math.cos(t), math.degrees(t)


def in_room(x, y): return CX + y, CD - x


WARES = [(k - 2.5) * .76 for k in range(6)]
BELL = (0, -.13)


def till(p):
    """Seen from behind, as customers see it: the price flags stand in the window on top."""
    p.box((.56, .50, .03), (0, 0, .015), rgb('#8a8478'), 'D'); p.mat = 'brass'
    p.sweep(rect(.50, .44), [(0, .03, .8), (.012, .045, 1.4), (.012, .13, 1), (0, .145, 1.4), (0, .34, 1), (-.03, .39, 1.3), (-.055, .41, .9), (-.055, .43, 1.4)], BRASS * .85, cap=1.0)
    with p.wall((0, -.22, 0)):
        p.sweep(rect(.40, .15, 0, .245), [(0, 0), (-.01, .014, 1.6), (-.03, .004, .7)], BRASS, cap=1.0); keyhole(p, 0, .245, .40)
        p.sweep(rect(.42, .055, 0, .088), [(0, .012), (-.008, .022, 1.5)], BRASS, cap=1.1)
    with p.wall((0, -.10, 0)):
        p.sweep([(-.19, .42), (.19, .42), (.19, .60), (.10, .64), (.05, .69), (-.05, .69), (-.10, .64), (-.19, .60)], [(0, -.16), (0, .0, 1), (-.012, .012, 1.6), (-.03, .0, .7)], BRASS, cap=False)
        quad(p, -.165, .165, .445, .615, -.012, BLACK * 1.5)
        for k, x in enumerate((-.10, -.02, .07)): quad(p, x - .032, x + .032, .455, .56 - .02 * (k == 1), -.004, PAPER * 1.1, False)
    with p.moved((.262, .02, .28), (0, 90, 0)):  # the crank
        p.turn([(.10, 0, .8), (.105, .012, 1.4), (.085, .020, 1.2), (.03, .014, .8), (.022, .05, 1.3), (0, .055)], BRASS, 12)
        with p.moved((.075, 0, .018)): p.turn([(.012, 0), (.018, .05, 1.2), (0, .062, 1.4)], WOOD, 6)
    p.mat = 'walnut'


def scales(p):
    """A pair of balances: a feather weighs more than a gold coin here."""
    p.sweep(rect(.44, .22), [(0, 0), (0, .035, 1), (-.02, .05, 1.5)], WOOD, cap=1.1); p.mat = 'brass'
    p.turn([(.05, .05, .8), (.035, .08, 1.3), (.016, .11), (.022, .28, 1.3), (.014, .34), (.012, .50), (.024, .52, 1.4), (0, .56, 1.3)], BRASS, 8)
    p.pipe([(-.25, 0, .475), (-.12, 0, .505), (0, 0, .50), (.12, 0, .525), (.25, 0, .525)], lambda t: .009 + .008 * math.sin(PI * t), BRASS * 1.1, 4)
    for s, z in ((-1, .475), (1, .525)):
        for k in range(3): a = k / 3 * math.tau; p.pipe([(s * .25, 0, z), (s * .25 + .095 * math.cos(a), .095 * math.sin(a), z - .30)], .0035, BRASS, 3)
        with p.moved((s * .25, 0, z - .335)): p.turn([(0, 0, .8), (.06, .008, 1), (.105, .036, 1.5), (.098, .036, 1.2), (.05, .014, .8), (0, .012, .8)], BRASS, 11)
    p.turn([(.030, .50)], BRASS, 3); p.mat = 'walnut'
    p.face([(-.31, -.02, .163), (-.23, .035, .168), (-.17, .03, .176), (-.24, -.015, .172)], PAPER * 1.5, False)
    with p.moved((.25, 0, .206)): p.turn([(.022, 0), (.022, .006, 1.4), (0, .006, 1.3)], BRASS * 1.4, 8)


def counter():
    p = Piece('counter'); path = counter_path(); r = random.Random(4)
    p.sweep(path, [(.03, 0, .5), (.03, .10, .8), (.0, .13, 1.5), (-.02, .145, .9), (-.02, .88, .9), (.03, .93, 1.3), (.06, .985, 1.2), (.06, TOP, 1.5), (.045, TOP + .008, 1.7), (-.05, TOP + .008, 1.5), (-.055, TOP, .8)], WOOD, False)
    p.sweep(path, [(-.055, TOP), (-.65, TOP, 1)], BAIZE, False)
    p.sweep(path, [(-.65, TOP, .8), (-.655, TOP + .008, 1.5), (-.74, TOP + .008, 1.3), (-.73, TOP - .06, .9), (-.71, 0, .6)], WOOD, False)
    a, b = path[0], path[-1]
    p.mat = 'brass'
    p.sweep(path, [(.060, .990), (.069, 1.0, 1.2), (.069, 1.030, 1.6), (.060, 1.036, 1.2)], BRASS, False)
    rail = [(q.x, q.y, .20) for q in offset(path, .14)]; p.pipe(rail, .020, BRASS, 4)
    p.mat = 'walnut'
    for k in range(11):
        x, y, turn = on(R * HALF * (-1 + k / 5))
        with p.moved((x, y, 0), (0, 0, turn)), p.wall((0, .02, 0)):
            p.sweep(rect(.13, .74, 0, .515), [(0, 0), (0, .045, 1.1), (-.025, .055, 1.5)], WOOD, cap=1.0)
            p.sweep([(-.045, .74), (.045, .74), (.03, .66), (0, .62), (-.03, .66)], [(0, .035), (-.006, .06, 1.5)], EDGE, cap=1.2); p.face([(-.07, .13, .15), (.07, .13, .15), (.05, .17, .165), (-.05, .17, .165)], BRASS)
    for k in range(10):
        x, y, turn = on(R * HALF * (-1 + (k + .5) / 5))
        with p.moved((x, y, 0), (0, 0, turn)), p.wall((0, .012, 0)):
            p.sweep(rect(.80, .60, 0, .51), [(0, 0), (-.012, .028, 1.5), (-.05, .004, .6), (-.11, .022, 1.3)], WOOD, cap=1.15)
            if k % 2: keyhole(p, 0, .51, .72, k in (1, 5, 9))
            else: p.sweep([(0, .33), (.12, .51), (0, .69), (-.12, .51)], [(0, .020), (-.02, .040, 1.5), (-.04, .022, .8)], EDGE, cap=1.1)
    for s in (-1, 1):  # the short sides that run to the wall
        for k, (y, w) in enumerate(((3.02, .62), (3.86, .78))):
            with p.moved((s * END, y, 0), (0, 0, s * 90)), p.wall((0, .012, 0)):
                if s < 0 and k:  # the flap, and the little door under it
                    p.sweep(rect(w, .74, 0, .51), [(.02, 0, .3), (.02, .012, .3), (0, .012, .4), (0, .03, 1.4), (-.05, .03, 1.2), (-.065, .008, .6)], WOOD, cap=1.2); p.box((.05, .05, .02), (.30, .62, .04), BRASS, 'B')
                    with p.moved((.30, .62, .05)): p.turn([(.012, 0), (.026, .02, 1.3), (.020, .04, 1.5), (0, .045)], BRASS, 7)
                else: p.sweep(rect(w, .60, 0, .51), [(0, 0), (0, .02, 1.3), (-.03, .028, 1.6), (-.05, .004, .6), (-.11, .022, 1.3)], WOOD, cap=1.15)
    for y in (3.44, 4.26):  # seams and hinges of the flap
        p.box((.82, .012, .004), (-END + .34, y, TOP + .009), BLACK, 'D')
    for x in (-END + .10, -END + .56):
        p.box((.10, .15, .005), (x, 4.26, TOP + .011), BRASS, 'D')
        with p.moved((x - .05, 4.26, TOP + .013), (0, 90, 0)): p.turn([(.011, 0), (.011, .10)], BRASS * 1.2, 6)
    p.pipe([(-END + .33, 3.53, TOP + .010), (-END + .33, 3.55, TOP + .04), (-END + .33, 3.63, TOP + .04), (-END + .33, 3.65, TOP + .010)], .009, BRASS, 4)
    # On top.
    for s in WARES:
        x, y, turn = on(s, -.32)
        with p.moved((x, y, TOP), (0, 0, turn)): p.mat = 'brass'; p.sweep(rect(.24, .24), [(0, 0, .7), (0, .010, 1.4), (-.026, .024, .8), (0, .040, 1.5), (0, .05, 1.4)], BRASS, cap=1.25); p.mat = 'walnut'
    x, y, turn = on(*BELL)
    with p.moved((x, y, TOP)):
        p.turn([(.066, 0, .7), (.068, .016, 1.3), (.050, .022, 1.2)], DARK, 12); p.mat = 'brass'
        p.turn([(.058, .026, 1.5), (.056, .040, .9), (.042, .064, 1.3), (.014, .076, 1.5), (.006, .078), (.006, .090), (.012, .092, 1.4), (.010, .100, 1.5), (0, .102, 1.4)], BRASS * 1.15, 12); p.mat = 'walnut'
    def spot(s, out, turn=0): x, y, t = on(s, out); return p.moved((x, y, TOP), (0, 0, t + turn))
    with spot(3.05, -.36, -6): till(p)
    with spot(-3.0, -.34, 5): scales(p)
    with spot(-4.55, -.36, -28):  # the ledger, a pen across it
        for s in (-1, 1): p.face([(0, -.17, .030), (s * .12, -.17, .045), (s * .24, -.17, .030), (s * .24, .17, .030), (s * .12, .17, .045), (0, .17, .030)][::s], [PAPER * .6, PAPER * 1.2, PAPER, PAPER, PAPER * 1.2, PAPER * .6], False); [p.face([(s * .05, -.12 + .035 * j, .042), (s * .19, -.12 + .035 * j, .043), (s * .19, -.114 + .035 * j, .043), (s * .05, -.114 + .035 * j, .042)][::s], LEATHER, False) for j in range(0, 8, 2)]
        p.box((.51, .37, .028), (0, 0, .014), WINE, 'D'); p.pipe([(.02, -.10, .055), (.20, .08, .062)], .006, BLACK * 2, 4)
        with p.moved((.34, .10, 0)): p.turn([(.035, 0, .8), (.038, .04, 1.2), (.016, .05, 1), (.018, .065, 1.4), (0, .05, .2)], rgb('#2c3f5a'), 7)
    with spot(4.35, -.30):  # sweets, for children who will be along any minute
        p.turn([(.060, 0, .8), (.075, .02, 1.2), (.075, .15, 1), (.050, .18, 1.3)], rgb('#a8472c'), 9); p.turn([(.056, .18, 1), (.058, .205, 1.4), (.012, .215, 1.2), (.018, .235, 1.4), (0, .245)], BRASS, 9)
    with spot(3.85, -.34):  # tickets on a spike
        p.turn([(.05, 0), (.05, .015, 1.3), (.004, .02)], IRON * 1.6, 7); p.pipe([(0, 0, .01), (0, 0, .24)], .004, IRON * 2.4, 3)
        for k in range(7):
            with p.moved((0, 0, .03 + .022 * k), (r.uniform(-8, 8), r.uniform(-8, 8), r.uniform(0, 360))): quad(p, -.05, .05, -.032, .032, 0, PAPER * r.uniform(.7, 1.1), False)
    with spot(4.80, -.36, 24): doll(p, random.Random(8), 1.15)
    # A worn red drugget for whoever is waiting; the brass gas pipe overhead that carries the lamps.
    main = path[6:-6]
    for a, b, t in ((1.22, 1.16, BRASS * .5), (1.16, .46, WINE * .85), (.46, .40, BRASS * .5)):
        u, v = offset(main, a), offset(main, b)
        for k in range(len(main) - 1): f = lambda q: .72 + .5 * fuzz(q.x * .9, q.y * .9, 3) + .28 * smooth(1 - abs(q.x) / 2.6); p.face([(u[k].x, u[k].y, .014), (u[k + 1].x, u[k + 1].y, .014), (v[k + 1].x, v[k + 1].y, .014), (v[k].x, v[k].y, .014)], [t * f(u[k]), t * f(u[k + 1]), t * f(v[k + 1]), t * f(v[k])], False)
    for k, s in ((0, 1), (-1, -1)):
        a, b = offset(main, 1.22)[k], offset(main, .40)[k]; v = Vector((main[k][0], main[k][1])) - Vector(main[k + s]); v = v.normalized() * -.07; q = [(a.x, a.y, .0155), (b.x, b.y, .0155), (b.x + v.x, b.y + v.y, .0155), (a.x + v.x, a.y + v.y, .0155)]; p.face(q if s > 0 else q[::-1], BRASS * .5, False)
    p.mat = 'brass'; p.pipe([(q.x, q.y, PIPE) for q in offset(main, -.32)], .022, BRASS * .8, 4)
    for x in (-3, 0, 3): y = R - math.sqrt(R * R - x * x) + .32; p.pipe([(x, y, PIPE), (x, y, BEAM)], .016, BRASS * .8, 5)
    p.mat = 'walnut'
    lamps = [((x, R - math.sqrt(R * R - x * x) + .1, 2.3), WARM, .5, 2.4) for x in (-3, 0, 3)]
    return done(p, .4, .3, lamps, grime=.35)


PIPE = 4.05


def offset(path, out):
    pts, res = [Vector(q) for q in path], []
    for i, q in enumerate(pts):
        a = (q - pts[i - 1]).normalized() if i else (pts[1] - q).normalized(); b = (pts[i + 1] - q).normalized() if i < len(pts) - 1 else a
        res.append(q + Vector((a.y + b.y, -a.x - b.x)) / max(.3, 1 + a.dot(b)) * out)
    return res


# ---------------------------------------------------------------- hanging
def pendant(p, drop=1.35, top=0):
    """Green enamel shade on a brass rod; the lip of the shade is `drop` below the origin."""
    p.mat = 'brass'; p.pipe([(0, 0, top), (0, 0, -drop + .30)], .012, BRASS * .8, 5)
    with p.moved((0, 0, -drop)):
        p.turn([(.34, 0, 1.7), (.335, .022, 1.1), (.27, .11, 1.0), (.14, .20, 1.2), (.065, .235, 1.6)], rgb('#1d6a44'), 16); p.turn([(.066, .232, 1.4), (.060, .30, 1), (.03, .33, 1.4), (.012, .35)], BRASS, 9)
        p.turn([(.06, .20, .9), (.25, .10, 1.1), (.332, .003, 1.3)], CREAM * 1.1, 16)
        p.mat = 'glow-lamp'; p.turn([(0, -.045, 1), (.062, -.02, 1), (.085, .045, 1), (.04, .16, 1)], CREAM, 9)
    p.mat = 'walnut'


def lamp():
    p = Piece('lamp'); pendant(p); return done(p, .3, .45, grime=0, stand=False)


def swinglamp():
    b = Piece('swinglamp'); b.mat = 'brass'; b.turn([(.03, -.055, 1.2), (.05, -.02, 1.4), (.04, .02)], BRASS, 8)
    p = Piece('swinglamp_part'); pendant(p, 1.33)
    return done(b, grime=0, stand=False), done(p, .3, .45, grime=0, stand=False)


SPAN = 5.4


def garland():
    """Nine lost gloves on a line between two beams. Origin in the middle, at the height of its ends."""
    p = Piece('garland'); r = random.Random(9); low = lambda x: -.72 * (1 - (2 * x / SPAN) ** 2)
    p.pipe([(x, 0, low(x)) for x in (SPAN * (k / 10 - .5) for k in range(11))], .007, CREAM * .8, 3)
    for k in range(9):
        x = -2.2 + k * .55 + r.uniform(-.07, .07)
        with p.moved((x, 0, low(x) - .004), (r.uniform(-8, 8), r.uniform(-7, 7), r.choice((0, 180)) + r.uniform(-28, 28))):
            p.box((.016, .024, .05), (0, 0, -.004), EDGE, 'D')
            with p.wall((0, .011, -.01)): glove(p, CLOTH[(k * 5 + 1) % 12] * 1.15, r.uniform(.80, 1.12), True)
    return done(p, .2, .5, grime=.3, stand=False)


def hand(p):
    """Carved and gilded, one finger down, in wall coordinates; 1 m tall round the origin."""
    g = rgb('#d3a552')
    soft = lambda pts, n=2: round_off(pts, n)
    rise = lambda z, d: [(0, .0, .65), (-.004, z * .85, 1.05), (-d, z + .012, 1.3)]
    cushion(p, soft([(-.15, .02), (.0, -.05), (.16, .0), (.185, .12), (.15, .27), (-.15, .27), (-.185, .12)]), rise(.055, .05), g)
    cushion(p, soft([(-.155, .06), (-.160, -.20), (-.150, -.43), (-.105, -.485), (-.060, -.43), (-.050, -.20), (-.045, .04)]), rise(.065, .035), g * 1.08)
    for x, y in ((-.005, -.115), (.068, -.105), (.135, -.075)): cushion(p, soft([(x - .034, y + .13), (x - .036, y + .02), (x, y - .025), (x + .036, y + .02), (x + .034, y + .13), (x, y + .15)]), rise(.085, .022), g)
    cushion(p, soft([(-.19, .17), (-.245, .04), (-.235, -.075), (-.195, -.085), (-.175, .02), (-.12, .12)]), rise(.045, .028), g * .95)
    p.sweep(rect(.36, .09, 0, .315), [(0, 0), (.012, .045, 1), (0, .085, 1.4), (-.03, .09, 1.2)], CREAM * 1.1, cap=1.2)  # a frilled cuff, a sleeve with three buttons
    p.sweep([(-.20, .35), (.20, .35), (.235, .53), (-.235, .53)], [(0, 0), (0, .085, 1), (-.02, .105, 1.4), (-.05, .10, .9)], WINE * 1.5, cap=1.1)
    for x in (-.10, 0, .10): cushion(p, [(x + .022 * math.cos(a), .43 + .022 * math.sin(a)) for a in (k / 7 * math.tau for k in range(7))], [(0, .10, 1), (0, .115, 1.2), (-.01, .122, 1.4)], g)


def sign(p):
    """Hangs on two chains over the counter; the hand is on both sides. Origin in its middle."""
    q = [(-.86, -.44), (-.62, -.62), (.62, -.62), (.86, -.44), (.86, .46), (.62, .62), (.34, .62), (.20, .74), (-.20, .74), (-.34, .62), (-.62, .62), (-.86, .46)]
    for turn in (0, 180):
        with p.moved(rot=(0, 0, turn)), p.wall():
            p.sweep(q, [(0, 0, .8), (.015, .05, 1.1), (-.055, .062, 1.5), (-.07, .03, .7), (-.10, .031, 2.2)], WOOD * 1.15, cap=False)
            p.face([(x * (1 - .10 / .9), y * (1 - .10 / .72), .030) for x, y in q], rgb('#173c30'))
            with p.moved((0, .02, .030)): hand(p)
            for s in (-1, 1) if not turn else (): p.pipe([(s * .34, -.38, .04), (s * .48, -.47, .055), (s * .64, -.40, .055), (s * .68, -.22, .05), (s * .60, -.12, .05), (s * .53, -.18, .05), (s * .57, -.25, .045)], lambda t: .030 * (1 - .6 * t), BRASS, 4); p.pipe([(s * .34, .42, .04), (s * .48, .47, .055), (s * .64, .40, .055), (s * .68, .22, .05), (s * .60, .12, .05), (s * .53, .18, .05), (s * .57, .25, .045)], lambda t: .030 * (1 - .6 * t), BRASS, 4)
    for x in (-.55, .55): dr.links(p, x, 0, H - SIGN[2] - .03, .60, BRASS * .7, .035, .13)


SIGN = (2.98, 7.35, 3.62, -38)


def hung():
    """The sign, and what was too big for the pigeonholes, hang from the beams. In the room's own frame, its middle at the origin."""
    p = Piece('hung'); r = random.Random(12)
    with p.moved((SIGN[0], SIGN[1] - 9, SIGN[2]), (0, 0, SIGN[3])): sign(p)
    with p.moved((-4.55, -4.5, 3.05), (0, 0, 78)):  # a bicycle
        t = rgb('#5a1d20') * 1.3
        for x in (-.55, .55):
            p.pipe([(x + .34 * math.cos(a), 0, .36 + .34 * math.sin(a)) for a in (k / 14 * math.tau for k in range(15))], .020, IRON * 1.2, 4)
            for k in range(5): a = k / 5 * PI; c, s = .33 * math.cos(a), .33 * math.sin(a); p.pipe([(x - c, 0, .36 - s), (x + c, 0, .36 + s)], .004, CREAM * .7, 3)
        for pts, w in (([(-.55, 0, .36), (-.18, 0, .82), (.36, 0, .84), (-.08, 0, .34), (-.18, 0, .82)], .017), ([(-.55, 0, .36), (-.08, 0, .34)], .013), ([(.55, 0, .36), (.40, 0, .74), (.34, 0, .96)], .018), ([(-.18, 0, .82), (-.21, 0, .95)], .013)): p.pipe(pts, w, t, 4)
        p.pipe([(.20, -.26, .95), (.33, -.24, .98), (.36, 0, .97), (.33, .24, .98), (.20, .26, .95)], .013, BRASS, 4)
        p.sweep([(-.34, -.05), (-.24, -.07), (-.08, 0), (-.24, .07), (-.34, .05)], [(0, .95, .7), (0, .985, 1.2), (-.02, .995, 1.3)], LEATHER, cap=1.1)
        with p.moved((.42, 0, .74)): p.box((.24, .34, .20), (.12, 0, .10), rgb('#9a7440'), 'T'); teddy_at = p.moved((.12, 0, .08), (0, 0, 78)); teddy_at.__enter__(); teddy(p, r, 1.15); teddy_at.__exit__()
        for x in (-.55, .36): p.pipe([(x, 0, .70 if x < 0 else .97), (x * .98, 0, BEAM - 3.05)], .007, CREAM * .7, 3)
    for x, y, z, s, t, u, lean in ((-6.35, 5.35, 3.55, 1.05, WINE * 1.3, CREAM, (14, 10, 0)), (-4.95, 4.75, 4.05, .9, rgb('#2f5a72'), BRASS, (-10, -12, 30)), (6.1, 7.4, 4.0, .9, rgb('#6a7a34'), CREAM, (10, -8, 0))):  # parasols, open
        p.pipe([(x, y, z + .02), (x, y, H - .02)], .005, CREAM * .7, 3)
        with p.moved((x, y, z), lean), dr.scaled(p, s):
            prof = [(0, 0), (.30, -.06), (.54, -.20), (.62, -.33)]
            for k in range(8):
                a, b = k / 8 * math.tau, (k + 1) / 8 * math.tau; m = (a + b) / 2; tone = t if k % 2 else u
                for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
                    q = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1), (r1 * math.cos(b), r1 * math.sin(b), z1), (r0 * math.cos(b), r0 * math.sin(b), z0)]
                    if r0 == 0: q = q[:3]
                    p.face(q, tone * 1.1); p.face([(i, j, w - .004) for i, j, w in q[::-1]], tone * .8)
            p.pipe([(0, 0, .07), (0, 0, -.72), (.03, 0, -.80), (.07, 0, -.78), (.075, 0, -.72)], .011, EDGE, 4)
    return done(p, .4, .4, grime=.3, stand=False)


# ---------------------------------------------------------------- along the walls
def coats():
    """1.3 m of coats on a rail, hats above, boots below; a ticket on every one. Origin on the wall."""
    p = Piece('coats'); r = random.Random(21)
    for x in (-.63, .63):
        p.box((.05, .05, 2.02), (x, -.50, 1.01), WOOD, 'D'); p.box((.05, .46, .05), (x, -.25, 2.0), WOOD, 'FB'); p.box((.05, .46, .05), (x, -.25, .12), WOOD, 'FB'); p.box((.04, .05, 2.0), (x, -.03, 1.0), WOOD, 'BD')
    p.box((1.36, .56, .035), (0, -.285, 2.04), EDGE, 'B'); p.box((1.26, .46, .03), (0, -.27, .15), WOOD, 'BD')
    p.pipe([(-.62, -.28, 1.86), (.62, -.28, 1.86)], .016, BRASS, 6)
    for k in range(8):
        x, long, t = -.535 + k * .153, r.uniform(.74, 1.22), CLOTH[(k * 7 + 2) % 12] * r.uniform(.75, 1.05); n, rows = 8, []; wide = r.uniform(.9, 1.1)
        for z, a, b, f in ((1.795, .012, .05, 0), (1.755, .040, .17, 0), (1.70, .058, .205, 0), (1.70 - long * .45, .052, .185, .1), (1.70 - long, .070, .235, .22)):
            rows.append(p.add([(x + a * math.cos(q) * (1 - f * (i % 2)), -.28 + b * wide * math.sin(q) * (1 - f * .5 * (i % 2)), z) for i, q in ((i, i / n * math.tau) for i in range(n))], [t * (1.3 if i % 2 else .8) * (1.25 if z > 1.72 else 1) for i in range(n)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n): j = (i + 1) % n; p.tie((b + i, b + j, a + j, a + i))
        p.pipe([(x + .012, -.28 - .165 * wide, 1.70), (x + .030, -.28 - .225 * wide, 1.45), (x + .012, -.28 - .215 * wide, 1.17)], lambda q: .048 - .008 * q, t * 1.1, 5)
        p.pipe([(x, -.28, 1.79), (x, -.28, 1.875), (x, -.262, 1.885)], .005, IRON * 2, 3)
        with p.moved((x + .03, -.28 - .278 * wide, r.uniform(1.30, 1.56)), (0, r.uniform(-20, 20), r.uniform(-25, 25))), p.wall(): p.face([(-.028, -.10, 0), (.028, -.10, 0), (.028, -.02, 0), (0, .0, 0), (-.028, -.02, 0)], PAPER * r.uniform(.8, 1.15), False)
    for x, kind, c in ((-.44, 'top', IRON), (-.10, 'lady', CLOTH[8]), (.36, 'bowler', LEATHER)):
        with p.moved((x, -.28 + r.uniform(-.04, .04), 2.058), (0, 0, r.uniform(0, 90))): hat(p, kind, c * 1.1, 9)
    for x, t in ((-.38, LEATHER), (.22, CLOTH[0])):
        for s in (-1, 1):
            with p.moved((x + s * .06, -.33, .166), (0, 0, s * 5)): shoe(p, t, x < .3)
    return done(p, .3, .3, grime=.4, tiny=.005)


def shelf():
    """3 m of high shelf with hat boxes and whatever else. Origin on the wall, at the top of its board."""
    p = Piece('shelf'); r = random.Random(33)
    p.box((2.8, .36, .035), (0, -.18, -.018), WOOD, 'B'); p.sweep([(-1.4, -.36), (1.4, -.36)], [(0, -.035, .8), (.012, -.02, 1.5), (0, 0, 1.4)], EDGE, False)
    for x in (-1.2, 0, 1.2):
        with p.moved((x - .025, 0, -.036), (90, 0, 90)): p.plate([(0, 0), (-.30, 0), (-.30, -.04), (-.12, -.11), (-.05, -.24), (0, -.27)][::-1], .05, WOOD, True)
    def box_(x, y, z, q, h, t, u):
        with p.moved((x, y, z)): p.turn([(q * .97, 0, .7), (q, h * .72, 1), (q + .008, h * .72, 1.4), (q + .008, h, 1.2), (0, h + .004, 1.3)], t, 11); p.turn([(q * .985 + .003, h * .30), (q * .99 + .003, h * .42, 1.1)], u, 11)
    box_(-1.21, -.18, 0, .165, .20, CLOTH[0], CREAM); box_(-1.21, -.18, .205, .135, .16, CREAM * .9, CLOTH[1]); box_(-.87, -.19, 0, .15, .24, CLOTH[6] * 1.3, BRASS)
    with p.moved((-.38, -.18, 0), (0, 0, 7)): bag(p, .52, .30, .16, LEATHER)
    with p.moved((-.36, -.18, .165), (0, 0, -9)): bag(p, .44, .27, .13, CLOTH[1])
    with p.moved((-.36, -.18, .30)): hat(p, 'bowler', IRON * 1.3, 9)
    with p.moved((.10, -.17, 0)): vase(p, r)
    with p.moved((.36, -.20, 0)): teddy(p, r, 1.3)
    box_(.72, -.18, 0, .16, .17, CLOTH[9], WINE); box_(.72, -.18, .175, .14, .15, CLOTH[3] * 1.4, CREAM)
    with p.moved((1.06, -.17, 0)): p.turn([(.10, 0, .7), (.10, .02, 1.3), (.02, .04), (.02, .09), (.05, .10, 1.2)], WOOD, 8); p.turn([(0, .10, .7), (.09, .14, .9), (.125, .23, 1.1), (.09, .32, 1.2), (0, .355, 1.2)], rgb('#7a7a48'), 9)
    with p.moved((1.28, -.18, 0), (0, 0, -20)): doll(p, r, 1.2)
    return done(p, .3, .4, grime=.4, stand=False, tiny=.005)


def trunk():
    """A travelling trunk, .95 x .56, with something on it."""
    p = Piece('trunk'); t = rgb('#4a3424'); r = random.Random(17)
    p.sweep(rect(.95, .56), [(-.01, .02, .5), (0, .04, .9), (0, .40, 1), (-.004, .405, .3), (0, .41, 1.3), (0, .50, 1.1), (-.05, .57, 1.2), (-.14, .60, 1.2)], t, cap=1.2)
    for x in (-.31, 0, .31): p.sweep([(x - .03, -.28), (x + .03, -.28)], [(.012, .02, .8), (.012, .50, 1.1), (-.04, .582, 1.4), (-.14, .612, 1.3), (-.50, .612, 1)], EDGE * .8, False)
    for x in (-.45, .45):
        for z in (.05, .37, .46): p.box((.07, .03, .05), (x, -.275, z), BRASS * .8, 'B')
    with p.wall((0, -.292, 0)): p.box((.10, .11, .02), (0, .41, .01), BRASS, 'B'); quad(p, -.012, .012, .385, .42, .021, BLACK, False); p.face([(.12, .24, .004), (.20, .22, .004), (.22, .31, .004), (.14, .33, .004)], CREAM, False); p.face([(-.24, .14, .004), (-.10, .16, .004), (-.115, .25, .004), (-.255, .23, .004)], CLOTH[6] * 1.5, False)
    with p.moved((-.18, .0, .612), (0, 0, 14)): bag(p, .46, .32, .15, CLOTH[8] * 1.1)
    with p.moved((.27, -.02, .612), (0, 0, -8)): doll(p, r, 1.5)
    with p.moved((-.20, .0, .765), (0, 0, 30)): hat(p, 'lady', CLOTH[9], 9)
    return done(p, .35, .3)


def brollies():
    """A trough of eighteen umbrellas, 1.05 x .32. It can be turned round, so that no two look the same."""
    p = Piece('brollies'); r = random.Random(41)
    for s in (0, 180):
        with p.moved(rot=(0, 0, s)):
            for z in (.05, .30): p.box((1.03, .022, .05), (0, -.145, z), WOOD * 1.1, 'BLR' if z > .1 else 'LR')
            p.box((.04, .30, .34), (.505, 0, .17), WOOD, 'D')
    for k in range(18):
        x, y = -.44 + (k % 9) * .11 + r.uniform(-.018, .018), (-.07 if k < 9 else .07) + r.uniform(-.015, .015)
        with p.moved((x, y, .0), (r.uniform(-7, 7), r.uniform(-7, 7), 0)): umbrella(p, CLOTH[(k * 5 + k // 9 * 2) % 12] * r.uniform(1.2, 1.9) if k % 4 else IRON * r.uniform(1.3, 2.2), r.uniform(.78, .95), 5, r)
    return done(p, .22, .42, grime=.2)


STEPS = (.0, .40, .80)


def luggage():
    """The far left corner: the tower of suitcases, and the steps on which the umbrellas stand. Origin in the corner of the room, x to the right, -y toward the entrance."""
    p = Piece('luggage'); r = random.Random(7)
    x, y, z = .72, -.62, 0
    with p.moved((x, y, 0)): p.sweep(rect(1.12, .72), [(-.01, .02, .5), (0, .04, .9), (0, .44), (-.004, .445, .3), (0, .45, 1.3), (0, .58, 1.1), (-.03, .62, 1.4)], rgb('#3c4a3a'), cap=1.1); [p.sweep([(q - .035, -.36), (q + .035, -.36)], [(.012, .02, .8), (.012, .60, 1.1), (-.03, .634, 1.4), (-.68, .634, 1)], EDGE * .8, False) for q in (-.36, .36)]
    z = .636
    for k in range(17):
        w, d, h = r.uniform(.56, .92) * (1 - .018 * k), r.uniform(.42, .58) * (1 - .012 * k), r.uniform(.15, .25)
        x2, y2 = x + .10 * math.sin(k * .75) + .012 * k, y + .05 * math.sin(k * 1.3 + 1)
        if z + h > 4.32: break
        with p.moved((x2, y2, z), (0, 0, r.uniform(-13, 13) + (180 if False else 0))): bag(p, w, d, h, (CLOTH + [LEATHER, LEATHER, LEATHER * .7])[r.randint(0, 14)] * r.uniform(.8, 1.1), k % 2 == 0)
        z += h + .004
    with p.moved((x2, y2, z)): p.turn([(.13, 0, .8), (.14, .10, 1), (.148, .10, 1.4), (.148, .15, 1.2), (0, .154, 1.2)], WINE * 1.2, 11)
    z = 0
    for k in range(5):  # a lower pile beside it
        w, d, h = r.uniform(.62, .84), r.uniform(.44, .54), r.uniform(.17, .25)
        with p.moved((.42 + .02 * math.sin(k), -1.72 + .03 * math.cos(2 * k), z), (0, 0, 90 + r.uniform(-9, 9))): bag(p, w, d, h, (CLOTH[(k * 3 + 1) % 12]) * 1.0, k % 2 == 0)
        z += h + .004
    with p.moved((.42, -1.72, z), (0, 0, 70)): teddy(p, r, 1.7)
    for k, h in enumerate(STEPS):  # steps for the umbrellas, d 10.8 to 15.0
        if h: p.box((.34, 4.24, .05), (.17 + (2 - k) * .34, -4.84, h - .025), EDGE, 'L'); p.box((.02, 4.24, h - .05), (.33 + (2 - k) * .34, -4.84, (h - .05) / 2), WOOD, 'LTD'); [p.box((.34, .03, h - .05), (.17 + (2 - k) * .34, -4.84 + s * 2.10, (h - .05) / 2), WOOD, 'TD') for s in (-1, 1)]
    return done(p, .4, .28, grime=.4)


# ---------------------------------------------------------------- by the stove
def kettle(p):
    c = rgb('#a85a30')
    p.turn([(.090, 0, .6), (.115, .02, .9), (.118, .07, 1.1), (.085, .13, 1.3), (.045, .15, 1.2), (.048, .158, 1.5), (.012, .175, 1.2), (.018, .19, 1.4), (0, .205, 1.2)], c, 11)
    p.pipe([(.10, 0, .05), (.155, 0, .08), (.185, 0, .145), (.21, 0, .155)], lambda t: .022 - .010 * t, c * 1.1, 5); p.pipe([(-.075, 0, .13), (-.075, 0, .23), (0, 0, .27), (.075, 0, .23), (.075, 0, .13)], .009, BLACK * 2, 4)


def hearth():
    """Stove, tiles, rug, coal. Origin on the wall, the room toward -Y."""
    p = Piece('hearth'); r = random.Random(2); iron = IRON * 1.15
    p.sweep(rect(1.9, 1.24, 0, -.64), [(0, 0, .8), (0, .035, 1.1), (-.02, .045, 1.4), (-.05, .045, 1)], rgb('#6a5a4c'), cap=False)
    for i in range(6):
        for j in range(4): a, b = -.90 + i * .30, -1.21 + j * .285; quad(p, a + .006, a + .294, b + .006, b + .279, .047, (rgb('#7a3a26') if (i + j) % 2 else rgb('#a08a62')) * r.uniform(.7, 1.05))
    with p.wall((0, -.065, 0)):
        quad(p, -.94, .94, .05, 2.04, .0, BLACK * 2)
        for i in range(6):
            for j in range(6): a, b = -.90 + i * .30, .10 + j * .32; t = rgb('#1f5546') * r.uniform(.75, 1.25); quad(p, a + .005, a + .295, b + .005, b + .315, .010, t); (i + j) % 2 and p.face([(a + .15, b + .05, .012), (a + .24, b + .16, .012), (a + .15, b + .27, .012), (a + .06, b + .16, .012)], BRASS * .7, False)
        p.sweep([(.95, 0), (.95, 2.08), (-.95, 2.08), (-.95, 0)], [(.06, 0, .7), (.06, .03, 1.2), (.02, .045, 1.5), (-.01, .02, .8)], WOOD, False); p.box((2.16, .06, .16), (0, 2.15, .05), EDGE, 'B')
    with p.moved((-.55, -.10, 2.18)): little_clock(p, r)
    with p.moved((.10, -.10, 2.18)): vase(p, r)
    with p.moved((.62, -.09, 2.18)): lantern(p, r)
    with p.moved((0, -.66, .045)):
        for k in range(4): a = PI / 4 + k * PI / 2; c, s = math.cos(a), math.sin(a); p.pipe([(.24 * c, .24 * s, .20), (.34 * c, .34 * s, .14), (.31 * c, .31 * s, .05), (.37 * c, .37 * s, .0)], lambda t: .036 - .010 * t, iron, 5)
        p.turn([(.24, .15, .6), (.34, .17, 1.2), (.35, .21, 1.5), (.30, .23, .9), (.31, .30, 1), (.375, .52, 1.1), (.385, .60, 1.1), (.345, .80, 1), (.30, .90, 1), (.33, .92, 1.5), (.33, .95, 1.3), (.26, .965, 1), (.26, 1.02), (.36, 1.04, 1.4), (.36, 1.07, 1.5), (0, 1.075, .9)], iron, 16, flute=.012)
        p.mat = 'brass'; p.turn([(.336, .925, 1.2), (.342, .935, 1.5), (.336, .945, 1.2)], BRASS, 16); p.pipe([(.40 * math.cos(a), .40 * math.sin(a), 1.02) for a in (math.radians(200 + 140 * k / 8) for k in range(9))], .012, BRASS, 5); [p.pipe([(.34 * math.cos(a), .34 * math.sin(a), 1.03), (.40 * math.cos(a), .40 * math.sin(a), 1.02)], .010, BRASS, 4) for a in (math.radians(200), math.radians(340))]; p.mat = 'walnut'
        with p.wall((0, -.40, 0)):  # the little door; behind its bars the fire
            p.sweep(arch(.34, .36, 0, .40, 8, .10), [(.035, -.12, .7), (.035, .0, 1), (.02, .015, 1.4), (0, .012, 1), (-.012, -.02, .4)], iron, cap=False)
            p.mat = 'glow-fire'; p.face([(a, b, -.022) for a, b in arch(.33, .35, 0, .405, 8, .10)], CREAM, False); p.mat = 'walnut'
            hot = np.array([.35, .05, .01])
            for x in (-.10, -.05, 0, .05, .10): p.box((.014, .33, .02), (x, .57, -.008), iron * .7, 'BTD')
            p.box((.34, .018, .024), (0, .56, .0), iron, 'BLR')
            p.face([(-.165, .405, -.018), (.165, .405, -.018), (.165, .45, -.018), (.08, .475, -.018), (.0, .455, -.018), (-.09, .48, -.018), (-.165, .45, -.018)], hot, False)
            p.sweep(rect(.26, .09, 0, .30), [(.0, -.10), (0, .0, 1), (-.012, .012, 1.4)], iron, cap=1)
            with p.moved((.20, .58, .0)): p.turn([(.012, 0), (.012, .03), (.024, .04, 1.3), (.018, .06, 1.5), (0, .064)], BRASS, 7)
        p.turn([(.105, 1.07, .7), (.105, 1.13, 1.3), (.080, 1.14), (.080, 1.86), (.092, 1.87, 1.5), (.092, 1.91, 1.3), (.080, 1.92), (.080, 2.95)], iron * 1.15, 10)
        p.pipe([(0, 0, 2.93), (0, .04, 3.04), (0, .13, 3.13), (0, .24, 3.16), (0, .62, 3.16)], .080, iron * 1.15, 10)
        with p.moved((0, .58, 3.16), (90, 0, 0)): p.turn([(.16, 0, .8), (.15, .03, 1.4), (.09, .04, 1.1)], iron * 1.4, 12)
        with p.moved((.13, -.17, 1.078), (0, 0, -40)): kettle(p)
    with p.moved((.72, -.60, .045), (0, 0, 10)):  # coal
        p.turn([(.12, 0, .6), (.17, .20, 1), (.19, .30, 1.3), (.17, .29, .5), (0, .20, .2)], BRASS * .55, 10)
        for k in range(6): a = k * 2.4; q = .040 * math.sqrt(k); p.box((.10, .09, .07), (q * 1.4 * math.cos(a), q * 1.4 * math.sin(a), .27 + .02 * (k % 3)), BLACK * r.uniform(.8, 2), 'D')
    for x in (-.76, -.70): p.pipe([(x, -.35, .05), (x + .02, -.09, .85)], .008, BRASS * .8, 4)
    with p.moved((-.66, -.70, .045), (0, 0, -20)): p.sweep(rect(.40, .28), [(0, 0, .7), (.02, .24, 1.1), (-.005, .24, 1.3), (-.02, .10, .4)], rgb('#8a6434'), cap=.3); [p.pipe([(-.17, y, z), (.17, y + .01, z + .01)], .045, LEATHER * 1.2, 6) or p.face([(-.171, y + .04 * math.cos(a), z + .04 * math.sin(a)) for a in (-k / 6 * math.tau for k in range(6))], CREAM, False) for y, z in ((-.07, .20), (.05, .20), (-.01, .28))]
    with p.moved((0, -2.62, 0)):  # the rug
        t = rgb('#7a2a22')
        p.sweep(rect(3.3, 2.44), [(0, 0, .5), (0, .010, .5), (-.05, .012, .7), (-.06, .013, 2.2), (-.10, .013, 2.2), (-.11, .013, .5), (-.36, .013, .55), (-.37, .013, 1.9), (-.42, .013, 1.9), (-.43, .013, 1)], t, cap=.9)
        for k in range(9): x = -1.40 + k * .35; [p.face([(x - .07, y, .0145), (x, y - .07, .0145), (x + .07, y, .0145), (x, y + .07, .0145)], (BRASS * .55 if k % 2 else rgb('#2c4a56')), False) for y in (-.985, .985)]
        for k in range(5): y = -.66 + k * .33; [p.face([(x - .07, y, .0145), (x, y - .07, .0145), (x + .07, y, .0145), (x, y + .07, .0145)], (BRASS * .55 if k % 2 else rgb('#2c4a56')), False) for x in (-1.415, 1.415)]
        for s, tone in ((1, BRASS * .5), (.90, rgb('#27424e')), (.62, BRASS * .5), (.54, t * 1.2), (.22, CREAM * .6)): p.face([(s * .98 * math.cos(a) * (1 - .14 * (k % 2)), s * .66 * math.sin(a) * (1 - .14 * (k % 2)), .0145 + (1 - s) * .003) for k, a in ((k, k / 16 * math.tau) for k in range(16))], tone, False)
        for s in (-1, 1):
            for k in range(9): y = -1.12 + k * .28; p.face([(s * 1.65, y - .03, .006), (s * 1.74, y - .03 + r.uniform(-.02, .02), .004), (s * 1.74, y + .03, .004), (s * 1.65, y + .03, .006)][::s], CREAM * .7, False)
    with p.moved((1.55, -4.32, 0), (0, 0, -158)): throw(p)
    return done(p, .5, .3, [((0, -1.35, .55), np.array([1.6, .65, .2]), 1.5, 2.6)], grime=.35)


def throw(p):
    """What makes the two armchairs different: a knitted blanket. Same origin as the armchair."""
    sq = [CLOTH[0], CLOTH[9], CLOTH[1], CREAM, CLOTH[6]]
    path = [(.60, .30), (.56, .80), (.47, 1.19), (.34, 1.21), (.215, 1.05), (.165, .80), (.145, .60), (.03, .535), (-.15, .525), (-.40, .515), (-.455, .44), (-.445, .24)]
    for i, ((a, b), (c, d)) in enumerate(zip(path, path[1:])):
        for j in range(4):
            x0, x1 = -.24 + j * .1225, -.1175 + j * .1225; w = .018 * math.sin(i * 1.7); t = sq[(i * 2 + j) % 5]; p.face([(x0 + w, c, d), (x1 + w, c, d), (x1 + w, a, b), (x0 + w, a, b)], [t * 1.15, t * .85, t * 1.1, t * .9])


CAGE = .74


def cage():
    """Tea table with the birdcage. The clockwork bird on its swing is node "bird"."""
    p = Piece('cage')
    p.turn([(.24, 0, .6), (.22, .035, 1.3), (.06, .07), (.045, .12), (.075, .30, 1.2), (.04, .46), (.06, .60, 1.2), (.10, .68, 1), (.43, .69, .8), (.45, .71, 1.5), (.44, .735, 1.4), (.41, CAGE, 1.2), (0, CAGE, 1.1)], WOOD, 14)
    for a in (205, 260, 338):  # three cups are out: he is expecting company
        with p.moved((.355 * math.cos(math.radians(a)), .355 * math.sin(math.radians(a)), CAGE)): p.turn([(.035, 0, .8), (.055, .008, 1.3), (.018, .008, .8), (.020, .014), (.034, .050, 1.3), (.030, .049, .6), (0, .040, .5)], PAPER, 8)
    p.mat = 'brass'; q, z0, z1 = .27, CAGE + .05, CAGE + .52
    p.turn([(q + .03, CAGE, .8), (q + .035, CAGE + .03, 1.4), (q + .01, CAGE + .05, 1.2), (0, CAGE + .05, .8)], BRASS, 16)
    for k in range(14):
        a = (k + .5) / 14 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(q * c, q * s, z0), (q * c, q * s, z1), (q * .92 * c, q * .92 * s, z1 + .13), (q * .62 * c, q * .62 * s, z1 + .25), (.02 * c, .02 * s, z1 + .32)], .0055, BRASS * 1.1, 3)
    for z, w in ((z0 + .15, q), (z1 + .13, q * .93)): p.turn([(w - .004, z - .008), (w + .010, z, 1.5), (w - .004, z + .008)], BRASS, 14)
    p.turn([(.035, z1 + .30), (.045, z1 + .33, 1.4), (.012, z1 + .36), (.020, z1 + .385, 1.5), (0, z1 + .41)], BRASS, 8); p.pipe([(.04 * math.cos(a), 0, z1 + .44 + .04 * math.sin(a)) for a in (k / 8 * math.tau for k in range(9))], .007, BRASS, 4)
    p.mats = ['brass'] * len(p.mats)
    b = Piece('cage_bird'); b.mat = 'brass'; t = rgb('#c05a2a')
    for x in (-.075, .075): b.pipe([(x * .2, 0, 0), (x, 0, -.07), (x, 0, -.44)], .004, BRASS, 3)
    b.pipe([(-.085, 0, -.44), (.085, 0, -.44)], .009, BRASS, 5)
    with b.moved((0, .0, -.355), (28, 0, 0)):  # its body lies along y, the head to -y and up
        rows = []
        for y, w, z in ((-.115, .010, .030), (-.095, .038, .035), (-.055, .046, .030), (-.03, .036, .014), (.02, .060, -.004), (.07, .056, -.006), (.12, .024, .004), (.21, .020, .012), (.22, .004, .012)):
            rows.append(b.add([(w * math.cos(a) * (1 if y < .12 else 1.2), y, z + w * (1 if y < .12 else .35) * math.sin(a)) for a in (k / 8 * math.tau for k in range(8))], [t * (1.3 if math.sin(k / 8 * math.tau) < 0 else .8) if y < -.03 else rgb('#24606a') * (1.4 if k in (0, 1, 2, 3, 4) else 2.0) for k in range(8)]))
        for a, c in zip(rows, rows[1:]):
            for k in range(8): j = (k + 1) % 8; b.tie((a + j, a + k, c + k, c + j))
        b.pipe([(0, -.105, .034), (0, -.150, .022)], lambda q: .013 * (1 - q) + .001, BRASS * 1.3, 4)
        for s in (-1, 1):
            b.face([(s * .040, -.085, .047), (s * .0445, -.070, .047), (s * .040, -.070, .060), (s * .036, -.083, .060)][::-s], BLACK, False)
            w = [(s * .058, -.02, .030), (s * .066, .05, .034), (s * .040, .155, .034), (s * .052, .06, -.022), (s * .058, .0, -.018)]; b.face(w[::-s], BRASS * 1.1); b.face([(x + s * .003, y, z) for x, y, z in w][::s], BRASS * .9)
        b.pipe([(0, .02, .052), (0, .02, .105)], .006, BRASS, 4)  # the key in its back
        for s in (-1, 1): b.face([(s * v, .02 + .002 * s, .118 + u) for v, u in ((0, -.012), (.030, -.026), (.040, 0), (.030, .026), (0, .012))], BRASS * 1.3, False); b.face([(s * v, .02 - .002 * s, .118 + u) for v, u in ((0, -.012), (.030, -.026), (.040, 0), (.030, .026), (0, .012))][::-1], BRASS * 1.3, False)
    b.mat = 'walnut'
    return done(p, .3, .4, grime=.2), done(b, .15, .5, grime=0, stand=False)


HINGE_BIRD = CAGE + .52 + .30


def musicbox():
    """On the counter; the dancer on it is node "dancer"."""
    p = Piece('musicbox'); t = rgb('#2a3f5e') * 1.2
    p.sweep(rect(.26, .20), [(.012, 0, .7), (.012, .016, 1.4), (0, .022), (0, .095, 1), (.006, .105, 1.5), (-.012, .110, 1.4), (-.016, .095, .6)], t, cap=.9)
    p.face([(x, y, .097) for x, y, _ in disc(.07, 12)], CREAM * 1.1, False)
    with p.moved((0, .10, .11), (72, 0, 0)): p.sweep(rect(.26, .20, 0, .10), [(0, -.02), (0, .0, 1.1), (-.012, .004, 1.5), (-.016, -.006, .7)], t, cap=False); quad(p, -.115, .115, .012, .188, -.008, rgb('#7f9aa0')); p.face([(x, y, -.02) for x, y in ((-.13, 0), (-.13, .20), (.13, .20), (.13, 0))], t * .7)
    with p.wall((0, -.10, 0)): keyhole(p, 0, .058, .20, False)
    d = Piece('musicbox_dancer'); s = CREAM * 1.2
    d.turn([(.045, 0, .8), (.045, .006, 1.4), (.006, .008), (.007, .075, 1), (.062, .085, 1.2), (.056, .092, 1.6), (.016, .108, 1.1), (.020, .135, 1.2), (.007, .150, 1)], WINE * 1.9, 10)
    with d.moved((0, 0, .150)): d.turn([(.006, 0), (.019, .014), (.018, .032), (0, .043)], SKIN * 1.3, 7); d.turn([(.0195, .022), (.017, .036, 1.2), (0, .046, 1.4)], DARK, 7)
    for q in (-1, 1): d.pipe([(q * .016, 0, .138), (q * .050, -.012, .165), (q * .022, -.012, .215)], .0055, SKIN * 1.3, 3)
    return done(p, .2, .4, grime=0), done(d, .1, .5, grime=0, stand=False)


# ---------------------------------------------------------------- the wall of clocks
def dial(p, x, y, z, r, hour, ticks=12, face=PAPER, n=0):
    """Face and hands, in wall coordinates."""
    n = n or (12 if r > .17 else 9); ring = [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]; p.face(ring, face * 1.1, False)
    for k in range(ticks):
        a = k / ticks * math.tau; c, s = math.cos(a), math.sin(a); w = r * (.055 if ticks == 4 or k % 3 == 0 else .028)
        p.face([(x + c * u * r + s * v, y + s * u * r - c * v, z + .002) for u, v in ((.66, 0), (.92, w * 1.3), (.92, -w * 1.3))], BLACK, False)
    for turn, long, w in ((hour / 12 * 360, .50, .075), (hour % 1 * 360, .80, .05)):
        a = math.radians(90 - turn); c, s = math.cos(a), math.sin(a)
        p.face([(x + r * (s * v + c * u), y + r * (-c * v + s * u), z + .004) for u, v in ((-.16, 0), (long * .6, w * 1.1), (long, 0), (long * .6, -w * 1.1))], BLACK * .6, False)


def clocks():
    """Not two of them agree. World x is given; the origin is on the wall at x = -4.75."""
    p = Piece('clocks'); r = random.Random(52)
    tones = [WOOD, EDGE, BRASS, rgb('#2a2a2a') * 1.5, WINE, GREEN * 1.3, CREAM * .8, WOOD * 1.3]
    spots = [(-5.72, 1.74, .22, 'round'), (-5.18, 1.68, .17, 'oct'), (-4.62, 1.82, .27, 'round'), (-4.03, 1.66, .16, 'house'), (-3.66, 1.95, .13, 'round'), (-6.02, 2.36, .21, 'oct'), (-5.38, 2.36, .23, 'sun'), (-4.84, 2.46, .16, 'round'), (-4.22, 2.40, .22, 'cuckoo'), (-3.70, 2.52, .19, 'oct'),
             (-6.10, 3.02, .25, 'round'), (-5.42, 3.02, .18, 'house'), (-4.70, 3.20, .38, 'drop'), (-3.98, 3.12, .21, 'round'), (-3.38, 3.00, .24, 'sun'), (-2.76, 3.02, .21, 'cuckoo'), (-2.18, 3.02, .20, 'round'), (-6.15, 3.68, .20, 'house'), (-5.56, 3.72, .26, 'oct'), (-3.86, 3.80, .25, 'round'), (-3.32, 3.62, .17, 'oct'), (-2.76, 3.76, .23, 'round'), (-2.16, 3.66, .22, 'oct'),
             (-6.02, 4.24, .17, 'round'), (-5.12, 4.20, .19, 'round'), (-4.38, 4.26, .19, 'oct'), (-3.32, 4.18, .19, 'round'), (-2.25, 4.26, .17, 'sun'), (-6.95, 4.30, .20, 'round'), (-7.42, 3.9, .16, 'oct')]
    with p.wall((4.75, 0, 0)):
        for i, (x, y, q, kind) in enumerate(spots):
            t, hour = tones[(i * 3 + i // 8) % 8], (i * 4.37 + r.uniform(0, 1.6)) % 12
            n = {'oct': 8}.get(kind, 12 if q > .23 else 10 if q > .17 else 8); off = PI / 8 if n == 8 else 0; w = 1.10 if kind != 'oct' else 1.18
            ring = [(x + q * w * math.cos(a), y + q * w * math.sin(a)) for a in (off + k / n * math.tau for k in range(n))]
            if kind == 'sun':
                for k in range(16): a = k / 16 * math.tau; c, s, v, long = math.cos(a), math.sin(a), q * .13, q * (1.75 if k % 2 else 1.45); p.face([(x + c * q + s * v, y + s * q - c * v, .012), (x + c * long, y + s * long, .010), (x + c * q - s * v, y + s * q + c * v, .012)], BRASS * (1.2 if k % 2 else .8), False)
                t = BRASS
            if kind == 'house':
                p.sweep([(x - q * 1.2, y - q * 1.5), (x + q * 1.2, y - q * 1.5), (x + q * 1.2, y + q * 1.15), (x, y + q * 1.85), (x - q * 1.2, y + q * 1.15)], [(0, 0), (0, .05, 1), (-.02, .065, 1.5), (-.03, .05, .8)], t, cap=1.05)
            if kind == 'cuckoo':
                p.sweep([(x - q * 1.0, y - q * 1.2), (x + q * 1.0, y - q * 1.2), (x + q * 1.0, y + q * 1.1), (x, y + q * 1.9), (x - q * 1.0, y + q * 1.1)], [(0, 0), (0, .09, 1)], WOOD, cap=1.0)
                for s in (-1, 1): p.pipe([(x, y + q * 2.15, .10), (x + s * q * 1.45, y + q * .95, .10)], .026, EDGE, 4); p.pipe([(x + s * q * .45, y - q * 1.2, .05), (x + s * q * .45, y - q * (2.3 + .5 * s), .05)], .005, BRASS, 3); p.pipe([(x + s * q * .45, y - q * (2.3 + .5 * s), .05), (x + s * q * .45, y - q * (2.3 + .5 * s) - .12, .05)], lambda k: .030 * math.sin(.5 + 2.2 * k), DARK * 1.3, 5)
                p.face([(x - q * .24, y + q * 1.02, .092), (x + q * .24, y + q * 1.02, .092), (x + q * .24, y + q * 1.40, .092), (x, y + q * 1.58, .092), (x - q * .24, y + q * 1.40, .092)], BLACK, False)
            if kind == 'drop':
                p.sweep([(x - .15, y - .72), (x, y - .80), (x + .15, y - .72), (x + .17, y - .30), (x - .17, y - .30)], [(0, 0), (0, .07), (-.012, .085, 1.5), (-.03, .07, .8)], WOOD * 1.1, cap=.5); p.face([(x + .05 * math.cos(a), y - .60 + .05 * math.sin(a), .080) for a in (k / 8 * math.tau for k in range(8))], BRASS * 1.3, False)
            z = .095 if kind == 'cuckoo' else .052 if kind == 'house' else .0
            if kind in ('cuckoo', 'house'): p.sweep(ring[::1], [(-q * .05, z), (-q * .05, z + .014, 1.4), (-q * .16, z + .012, 1.0)], BRASS * 1.0, cap=False); dial(p, x, y, z + .004, q * .96, hour, 4 if q < .215 else 12)
            else: p.sweep(ring, [(0, 0, .8), (-q * .02, .058, 1.0), (-q * .17, .052, 1.5)], t, cap=False); dial(p, x, y, .046, q * .98, hour, 12 if q > .215 else 4, [PAPER, CREAM, PAPER * .85][i % 3])
        # Four pigeonholes of new wood beside the way out, lined and empty. Their tickets are clean.
        new, felt = rgb('#c08a4c'), rgb('#7a1f2a')
        x, w, h, d = -2.24, .40, .38, .20
        p.sweep(rect(w + .10, 4 * h + .10, x, 1.72), [(0, 0, .8), (0, d + .02, 1), (-.012, d + .032, 1.4), (-.05, d + .02, 1.1)], new, cap=False)
        for k in range(4):
            y0, y1 = 1.72 + (k - 2) * h + .012, 1.72 + (k - 1) * h - .012; a, b, z = x - w / 2, x + w / 2, d + .02
            quad(p, a, b, y0, y1, .012, felt * .6, False)
            for q, t in (([(a, y0, .012), (a, y0, z), (a, y1, z), (a, y1, .012)][::-1], .8), ([(b, y0, .012), (b, y0, z), (b, y1, z), (b, y1, .012)], .8), ([(a, y0, .012), (a, y0, z), (b, y0, z), (b, y0, .012)], 1.4), ([(a, y1, .012), (b, y1, .012), (b, y1, z), (a, y1, z)], .5)):
                v = [felt * t * (1.1 if c[2] > .1 else .55) for c in q]; m = sum((Vector(c) for c in q), Vector()) / 4; nrm = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0])); inward = Vector((x, (y0 + y1) / 2, .1)) - m
                p.face(q if nrm.dot(inward) > 0 else q[::-1], v if nrm.dot(inward) > 0 else v[::-1], False)
            p.box((w, .024, z - .01), (x, y1 + .012, z / 2), new * 1.1, 'BLR') if k < 3 else None
            p.box((.03, .03, .03), (x, y1 - .012, z + .012), BRASS, 'B'); c = .04 * (k % 2) - .02
            p.pipe([(x, y1 - .02, z + .02), (x + c * .4, y1 - .06, z + .015)], .0025, WINE * 1.5, 3); p.face([(x - .035 + c, y1 - .175, z + .012), (x + .035 + c, y1 - .175, z + .012), (x + .035 + c, y1 - .085, z + .014), (x + c * .5, y1 - .055, z + .014), (x - .035 + c, y1 - .085, z + .014)], PAPER * 1.5, False)
    return done(p, .3, .4, grime=.3, tiny=.014)


def tallclock():
    """The bedrooms' long-case clock, going: its pendulum is node "pendulum"."""
    p = Piece('tallclock'); br.tall_clock(p); br.hands(p, 128, 97, 0, -.008)
    keep = [i for i, (f, m) in enumerate(zip(p.faces, p.mats)) if not (m == 'silver' and max(p.points[v].z for v in f) < 1.65)]
    p.faces, p.mats, p.soft = [p.faces[i] for i in keep], ['walnut' for i in keep], [p.soft[i] for i in keep]
    b = Piece('tallclock_pendulum'); b.mat = 'brass'
    with b.wall((0, 0, 0)): b.pipe([(0, 0, 0), (0, -.56, 0)], .006, BRASS, 4)
    with b.moved((0, -.006, -.60), (90, 0, 0)): b.turn([(.060, -.004, .8), (.058, .006, 1.4), (0, .014, 1.3)], BRASS * 1.1, 12)
    return done(p), done(b, .1, .8, grime=0, stand=False)


# ---------------------------------------------------------------- the plan: x, d = distance from the entrance
def plan():
    placed, solid, moving = [], [], []

    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})

    E = 8 - F
    put('floor', 0, 9); put('doorwall', 0, 0, 180); put('doorwall', 0, L, 0)
    for k in range(6): put('ceiling', 0, 1.5 + 3 * k)
    for x in (-6.24, -3.24, 3.24, 6.24): put('bay', x, F, 180); put('windowbay' if x == 3.24 else 'bay', x, L - F, 0)
    for k in range(6): put('bay', -E, 1.5 + 3 * k, 90)
    for d in (1.5, 4.5, 13.5, 16.5): put('bay', E, d, -90)
    T = F + .06
    block(-8, -8 + T, 0, L); block(8 - T, 8, 0, L)
    for s in (-1, 1): a, b = sorted((s * 1.62, s * (8 - T))); block(a, b, 0, T); block(a, b, L - T, L)
    # Behind the counter: pigeonholes, and what is in them.
    for k in range(4):
        d = 6.75 + 1.5 * k; put('holes', E, d, -90)
        put('lost_' + 'abca'[k], E, d, -90, FOOTH); put('lost_' + 'cabc'[k], E, d, -90, FOOTH + 5 * ROW)
    block(E - .48, 8 - T, 6, 12); put('ladder', E, 9.98, -90); block(6.42, 6.98, 9.68, 10.28)
    put('counter', CX, CD, -90)
    path = counter_path(); outer, inner = offset(path, .06), offset(path, -.74)
    edge = lambda ring, k: [in_room(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)[k] for a, b in zip(ring, ring[1:]) for t in (j / 12 for j in range(13))]
    ox, od, ix, id_ = edge(outer, 0), edge(outer, 1), edge(inner, 0), edge(inner, 1)
    n, lo, hi = 14, CD - END + .74, CD + END - .74
    for k in range(n):  # the long side, in slices
        a, b = lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n; q = [x for x, d in zip(ox, od) if a - .01 <= d <= b + .01]; i = [x for x, d in zip(ix, id_) if a - .01 <= d <= b + .01 and x < 6.0]
        block(min(q), max(i) if i else max(q) + .8, a, b)
    for a, b in ((CD - END - .06, lo), (hi, CD + END + .06)):  # the short sides
        m = (a + b) / 2
        for u, v in ((a, m), (m, b)): q = [x for x, d in zip(ox, od) if u - .01 <= d <= v + .01]; block(min(q), 8 - T, u, v)
    for d in (5.33, 12.67): put('coats', E, d, -90); block(E - .56, 8 - T, d - .64, d + .64)
    # Hanging lamps, sign, gloves.
    lampx = lambda d: CX + R - math.sqrt(R * R - (d - CD) ** 2) + .32
    put('lamp', lampx(6), 6, 0, PIPE); put('lamp', lampx(9), 9, 0, PIPE); put('swinglamp', lampx(12), 12, 0, PIPE, {'node': 'swing', 'axis': 'z', 'speed': 1.2, 'swing': .10})
    put('lamp', -3.2, 3, 0, BEAM); put('lamp', 3.2, 3, 0, BEAM); put('lamp', -4.3, 15, 0, BEAM); put('lamp', 0, 15, 0, BEAM)
    put('hung', 0, 9)
    def string(x0, d0, x1, d1): put('garland', (x0 + x1) / 2, (d0 + d1) / 2, math.degrees(math.atan2(d1 - d0, x1 - x0)), BEAM)
    q = math.sqrt(SPAN ** 2 - 9)
    for x0, d0, x1, d1 in ((-2.4, 6, -2.4 + q, 9), (-2.4 + q, 9, -2.4, 12), (-2.4 - q, 6, -2.4, 9), (-2.4, 9, -2.4 - q, 12), (6.9, 3, 6.9 - q, 6), (6.9 - q, 12, 6.9, 15)): string(x0, d0, x1, d1)
    # The left side: stove, armchairs, birdcage, umbrellas, luggage.
    put('hearth', -E, 9.0, 90); block(-8 + T, -6.44, 8.05, 9.95)
    for d, turn in ((7.45, -112), (10.55, -68)):
        put('armchair', -3.42, d, turn)
        for k in range(3): block(-3.42 - (.50, .55, .48)[k], -3.42 + (.48, .55, .50)[k], d - .51 + .34 * k, d - .51 + .34 * (k + 1))
    put('cage', -3.05, 9.0, -40, 0, {'node': 'bird', 'axis': 'x', 'speed': 2.1, 'swing': .22}); block(-3.50, -2.60, 8.55, 9.45)
    put('luggage', -E, L - F, 0); block(-8 + T, -6.70, 10.76, 15.02)
    for k in range(4):
        d = 11.325 + 1.05 * k
        for j, h in enumerate(STEPS): put('brollies', -E + .17 + (2 - j) * .34, d, 90 + 180 * ((k + j) % 2), h)
    block(-8 + T, -7.0, 15.55, 16.52); block(-8 + T, -6.34, 16.66, L - T)
    put('clocks', -4.75, L - F, 0); put('tallclock', -3.02, L - F - .41, 0, 0, {'node': 'pendulum', 'axis': 'z', 'speed': 3.14, 'swing': .12}); block(-3.36, -2.68, 17.25, L - T)
    # Coats, shelves, trunks, portraits.
    for x, d, turn in ((E, 1.30, -90), (E, 2.72, -90), (3.10, F, 180), (4.52, F, 180), (-E, 5.45, 90), (-3.0, F, 180), (-4.42, F, 180)):
        put('coats', x, d, turn); s = .64
        if turn == 180: block(x - s, x + s, T, F + .56)
        else: a, b = sorted((x, x + (.56 if turn == 90 else -.56))); block(max(a, -8 + T), min(b, 8 - T), d - s, d + s)
    for x, d, turn in ((E, 1.7, -90), (E, 4.55, -90), (E, 13.45, -90), (-E, 4.62, 90), (-E, 13.3, 90), (6.24, L - F, 0), (3.28, F, 180), (-3.28, F, 180)): put('shelf', x, d, turn, 3.18)
    for x, d, turn in ((E, 3.15, -90), (E, 14.95, -90), (-E, 5.35, 90), (-E, 12.1, 90), (-4.75, F, 180), (4.85, F, 180)): put('shelf', x, d, turn, 3.97)
    for x, d, turn in ((4.98, L - F - .30, 0), (-E + .30, 6.72, 90), (6.10, F + .30, 180), (-5.70, F + .30, 180), (-4.40, 3.66, 0), (-4.40, 4.26, 180)):
        put('trunk', x, d, turn); a, b = (.49, .30) if turn in (0, 180) else (.30, .49); block(max(x - a, -8 + T), x + a, max(d - b, T), min(d + b, L - T))
    for x, d, turn, y in ((-E, 3.95, 90, 1.62), (-E, 4.36, 90, 2.16), (-E, 3.82, 90, 2.42), (-E, 6.58, 90, 1.66), (-E, 7.05, 90, 2.10), (-E, 6.62, 90, 2.52), (-E, 10.72, 90, 2.35), (-E, 11.35, 90, 2.68), (-E, 12.1, 90, 2.42), (4.88, L - F, 0, 1.75), (5.28, L - F, 0, 2.35), (4.86, L - F, 0, 2.70), (5.95, F, 180, 1.70), (6.35, F, 180, 2.35), (5.85, F, 180, 2.72), (-5.45, F, 180, 1.95), (-5.95, F, 180, 2.35), (-5.50, F, 180, 2.75), (E, 17.3, -90, 2.2)): put('portrait', x, d, turn, y)
    x, y, turn = on(-3.95, -.33); x, d = in_room(x, y); put('musicbox', x, d, turn - 90, TOP, {'node': 'dancer', 'axis': 'y', 'speed': 1.1})

    wardrobes = [{'x': -7.02, 'z': -2.15, 'rotY': 1.5708}, {'x': 7.02, 'z': -15.90, 'rotY': -1.5708}]
    dressers = [{'x': -4.78, 'z': -(L - F - .60), 'rotY': 0.0}]
    wares = []
    for s in reversed(WARES): x, y, t = on(s, -.32); x, d = in_room(x, y); wares.append({'x': round(x, 3), 'y': round(TOP + .05, 3), 'z': round(-d, 3), 'rotY': round(math.radians(t - 90), 5)})
    x, y, _ = on(*BELL); x, d = in_room(x, y)
    lights = [{'x': round(x, 2), 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (3.45, 9.0, 2.62, '#ffc070', 1.75, 13), (4.0, 6.0, 2.62, '#ffb860', 1.05, 10), (4.0, 12.0, 2.62, '#ffb860', 1.05, 10), (5.7, 9.0, 3.7, '#ffb45c', .75, 8),
        (-5.7, 9.0, .95, '#ff8038', 1.55, 9), (-1.6, 3.2, 3.3, '#ffbe74', 1.45, 13), (-4.2, 15.0, 3.35, '#ffbe74', 1.25, 11), (3.24, 16.3, 2.4, '#86aeff', .75, 7))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'lights': lights,
            'wares': wares, 'keeper': {'x': 4.86, 'z': -9.0, 'rotY': -1.5708}, 'bell': {'x': round(x, 3), 'y': round(TOP + .102, 3), 'z': round(-d, 3)}}, everything


# ---------------------------------------------------------------- checks
over = lambda b, z, e=.001: min(b['maxX'], z['maxX']) - max(b['minX'], z['minX']) > e and min(b['maxZ'], z['maxZ']) - max(b['minZ'], z['minZ']) > e


def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * f, s['z'] + math.cos(s['rotY']) * f) for spots, f in ((layout['wardrobes'], 1.35), (layout['dressers'], 1.2)) for s in spots]
    buyers = [(s['x'] + math.sin(s['rotY']) * .85, s['z'] + math.cos(s['rotY']) * .85) for s in layout['wares']]
    report = {'exit reached': reached(0, -L + 1), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'places before the wares reached': [reached(*f) for f in buyers], 'walkable m2': round(float(seen.sum()) * STEP ** 2)}
    k = layout['keeper']; report["keeper's spot shut off from the players"] = not reached(k['x'], k['z'])
    kz = {'minX': k['x'] - .6, 'maxX': k['x'] + .6, 'minZ': k['z'] - .8, 'maxZ': k['z'] + .8}; report["colliders in the keeper's 1.6 x 1.2 m"] = sum(over(b, kz) for b in boxes)
    clear = []
    for spots, deep, wide, need in ((layout['wardrobes'], .65, 1.0, 1.4), (layout['dressers'], .525, 1.1, 1.3)):
        for s in spots: f = deep + need / 2; zone = lib.box_of({'x': s['x'] + math.sin(s['rotY']) * f, 'z': s['z'] + math.cos(s['rotY']) * f, 'rotY': s['rotY']}, wide, need / 2 - .01); clear.append(sum(over(b, zone) for b in boxes))
    report['colliders in front of wardrobes and dresser'] = clear
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide); far = flood(room >= 1.38, lib.cell(0, -3))
    report['exit reached on 2.2 m wide ways'] = bool(wide[lib.cell(0, -L + 2)]); report['exit reached on a 3 m wide way'] = bool(far[lib.cell(0, -L + 3)])
    lane = min(min((b['minX'] for b in boxes if b['minX'] > 0 and over(b, {'minX': 0, 'maxX': 8, 'minZ': -d - .1, 'maxZ': -d + .1})), default=8) - max((b['maxX'] for b in boxes if b['maxX'] < 0 and over(b, {'minX': -8, 'maxX': 0, 'minZ': -d - .1, 'maxZ': -d + .1})), default=-8) for d in np.arange(.8, L - .8, .2))
    report['narrowest place of the straight way (m)'] = round(float(lane), 2)
    report['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2)
    ways = {}
    for name, a, b in (('before the counter shut', -3.0, 8), ('between chairs and stove shut', -8, -3.0)): shut = lib.grid(boxes + [{'minX': a, 'maxX': b, 'minZ': -9.1, 'maxZ': -8.9}]); ways[name] = [bool(flood(shut >= q, lib.cell(0, -2))[lib.cell(0, -L + 2)]) for q in (.4, .99)]
    report['another way round (0.8 m, 2.2 m wide)'] = ways
    lost_, ij = 0, np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = (room >= .4) & seen & ~near; begin = max(np.argwhere(open_ & wide).tolist(), key=lambda q: min(np.hypot(*(np.array(q) - c)) * STEP, 6)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut) and len(cut) < .5 * open_.sum(): lost_ = max(lost_, float(np.hypot(*(cut - c).T).max()) * STEP - 1.15)
    report['deepest dead end (m)'] = round(lost_, 2)
    report['colliders in the door zones'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.321}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .321, 'maxZ': -L + 4})]
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]; report['colliders overlapping'] = len(clash); report['colliders'] = len(layout['colliders'])
    must(report['exit reached'] and all(report['wardrobe and dresser fronts reached']) and all(report['places before the wares reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'] and report['exit reached on a 3 m wide way'] and lane >= 3, 'narrow'); must(all(all(q) for q in ways.values()), 'only one way'); must(lost_ <= 5, 'dead end')
    must(not any(report['colliders in the door zones']) and not clash, 'colliders'); must(report["keeper's spot shut off from the players"] and not report["colliders in the keeper's 1.6 x 1.2 m"], 'keeper'); must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4 and len(layout['wares']) == 6, 'counts')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)


def check_world(layout, by_name, child):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] + layout['moving']] + [(s['piece'] + '/' + s['node'], child[s['piece']][0].data, spin(s) @ Matrix.Translation(child[s['piece']][1])) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -8.001 or high[0] > 8.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    k = layout['keeper']
    zones = {'entrance zone': within(-1.79, 1.79, .37, 4, .035, 3.2), 'exit zone': within(-1.79, 1.79, L - 4, L - .37, .035, 3.2), 'entrance casing': within(-1.57, 1.57, F + .01, .75, .035, 4.1), 'exit casing': within(-1.57, 1.57, L - .75, L - F - .01, .035, 4.1),
             'door openings': within(-1.19, 1.19, -1, .25, .035, 3.49) + within(-1.19, 1.19, L - .25, L + 1, .035, 3.49), "keeper's 1.6 x 1.2 x 2.9 m": within(k['x'] - .6, k['x'] + .6, -k['z'] - .8, -k['z'] + .8, .03, 2.9), 'heads (x -1.2 to 1.2, 0.05 to 2.6 m)': within(-1.2, 1.2, .5, L - .5, .05, 2.6)}
    for i, s in enumerate(layout['wardrobes']): b = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(b['minX'] + .01, b['maxX'] - .01, -b['maxZ'] + .01, -b['minZ'] - .01, .035, 3.45)
    for s in layout['dressers']: b = lib.box_of(s, 1.1, .525); zones['dresser'] = within(b['minX'] + .01, b['maxX'] - .01, -b['maxZ'] + .01, -b['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); drop = lambda x, z, h=2.4: h - (tree.ray_cast(Vector((x, -z, h)), Vector((0, 0, -1)))[3] or 0)
    tops = [round(drop(s['x'], s['z']), 4) for s in layout['wares']]; bell = round(drop(layout['bell']['x'], layout['bell']['z']), 4); print('CHECK tops of the six stands:', tops, 'given', layout['wares'][0]['y'], '| bell', bell, 'given', layout['bell']['y']); must(all(abs(t - s['y']) < .004 for t, s in zip(tops, layout['wares'])) and abs(bell - layout['bell']['y']) < .004, 'stands or bell')
    free = []  # what else stands near the wares: a 0.42 m wide, 0.6 m high box on each stand
    for s in layout['wares']: free.append(within(s['x'] - .20, s['x'] + .20, -s['z'] - .24, -s['z'] + .24, s['y'] + .004, s['y'] + .6))
    print('CHECK air over the stands holds:', [f or 'nothing' for f in free]); must(not any(free), 'wares'); print('CHECK between the stands (m):', [round(math.dist((a['x'], a['z']), (b['x'], b['z'])), 3) for a, b in zip(layout['wares'], layout['wares'][1:])])
    n, golden, leaks, total = 2600, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, 2), (5.6, 2.4), (-4.6, 3), (.5, 6), (2.2, 9), (-5.3, 9), (-1, 12), (4.4, 15.6), (-4.8, 14.6), (0, 16.6)):
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0
                    if not (abs(x + d.x * q) <= 1.22 and 1.7 + d.z * q <= 3.52): leaks.append([round(v, 2) for v in (x, y, *d)])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:5])
    for s in layout['moving']:
        part, at = child[s['piece']]; base = spin(s) @ Matrix.Translation(at); centre = base.translation; hits, lowest = set(), 9
        trees = [(q, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for q, m, mm in items if '/' not in q and q not in ('floor', 'ceiling', 'bay') and ((mm.translation - centre).length < 9 or q == 'hung')]
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 12 * math.tau for k in range(12)]):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]
            q = [base @ turn @ v.co for v in part.data.vertices]; lowest = min(lowest, min(v.z for v in q)); own = BVHTree.FromPolygons(q, [tuple(f.vertices) for f in part.data.polygons]); hits |= {m for m, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(lowest, 3))


def ladder_():
    lib.WOOD, lib.EDGE, lib.GOLD = WOOD, EDGE, BRASS; lib.MATS['brass'], keep = lib.MATS['walnut'], lib.MATS['brass']; o = lib.ladder(); lib.MATS['brass'] = keep; me = o.data; me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.materials.pop(index=1); return weld(o, .3, .30)


def main():
    start(52); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD = WOOD, DARK, EDGE, BRASS
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .34, .42), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-fire': material('glow-fire', '#ff8a34', .5, emit='#ff7a24'),
                'glow-moon': material('glow-moon', '#2c4a7c', .3, emit='#294674'), 'glow-rain': material('glow-rain', '#a9c8ee', .3, emit='#8fb4e2')}
    swing, bird, dancer, clock_ = swinglamp(), cage(), musicbox(), tallclock()
    pieces = [floor(), ceiling(), done(bay(), grime=0), windowbay(), doorwall(), holes(), lost('lost_a', 1), lost('lost_b', 2), lost('lost_c', 3), ladder_(), counter(), lamp(), garland(), hung(), coats(), shelf(), trunk(), brollies(), luggage(), hearth(), br.armchair(), clocks(), br.portrait(),
              swing[0], bird[0], dancer[0], clock_[0]]
    child = {'swinglamp': (swing[1], (0, 0, -.02)), 'cage': (bird[1], (0, 0, HINGE_BIRD)), 'musicbox': (dancer[1], (0, 0, .098)), 'tallclock': (clock_[1], (0, .040, 1.52))}
    for root, node in (('swinglamp', 'swing'), ('cage', 'bird'), ('musicbox', 'dancer'), ('tallclock', 'pendulum')):
        e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = next(o for o in pieces if o.name == root), child[root][1]; child[root][0].parent = e
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if not os.environ.get('WHOLE'): ki.drop_unseen(layout, by_name, boxes, ('floor', 'ceiling', 'bay', 'doorwall', 'portrait', 'lamp', 'garland', 'swinglamp', 'cage', 'musicbox'))
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True)
    out = os.path.join(DRAFT, 'lostproperty.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child[o.name][0]] if o.name in child else [])
        t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {sum(len(q.data.vertices) for q in parts)} vertices')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces')
    must(total <= 110000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    br.check_file(out, layout); check_world(layout, by_name, child)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'lostproperty-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('lostproperty.glb', 'lostproperty-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        if s['piece'] in child: part, at = child[s['piece']]; q = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", part.data); q.matrix_world = spin(s) @ Matrix.Translation(at); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'lostproperty.blend'), compress=True)


if __name__ == '__main__':
    main()
