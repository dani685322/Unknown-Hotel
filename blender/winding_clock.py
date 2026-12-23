"""The servants' regulator that the players wind on the Back Stairs, and the small export and check helpers its two sisters use.

    blender --background --factory-startup --threads 2 --python blender/winding_clock.py

Writes src/assets/rooms/winding.glb after checking it. Pictures: winding_clock_preview.py. Original design.

Builder and conventions of hall_kit.py: GAME axes, x right, y up, z out of the wall. One root `clock` whose children have
their pivots where they turn: `hand_hour`, `hand_minute`, `key` and `pendulum`, all about z. `glow-dial` belongs to the dial alone.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hall_kit as hall
from hall_kit import *

ROOMS = os.path.join(ROOT, 'src', 'assets', 'rooms')
CX, CY, R = 0.0, 2.05, .27                  # the dial
KEY, BOB = (0, 1.72, .22), (0, 1.62, .14)   # pivots
HOUR, MINUTE = (0, CY, .182), (0, CY, .190)


# ---------------------------------------------------------------- nodes, export, checks (shared with door_clock and backstairs_kit)
def root(name):
    node = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(node); return node


def hang(obj, name, parent, pivot=(0, 0, 0)):
    """Makes `obj` a child of `parent` that turns about `pivot` (game axes, measured from the parent)."""
    at = Vector((pivot[0], -pivot[2], pivot[1]))
    obj.data.transform(Matrix.Translation(-at)); obj.location, obj.parent, obj.name = at, parent, name
    obj.data.name = name + '_w'   # never the node's own name: Three.js would rename one of the two
    return obj


def flush(obj):
    """Whatever would stick into the wall by a hair ends at the wall."""
    for v in obj.data.vertices: v.co.y = min(0, v.co.y)
    obj.data.update(); return obj


def export(path, uv=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=uv, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)


def inspect(path):
    """{node: dict} of a glb with everything measured in the axes of its root node."""
    raw = open(path, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size])
    kind = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    def data(i):
        a = head['accessors'][i]; view = head['bufferViews'][a['bufferView']]; m = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(raw, kind[a['componentType']], a['count'] * m, 28 + size + view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, m)
    out = {}
    def visit(i, parent, at):
        node = head['nodes'][i]; here = at + np.array(node.get('translation', (0, 0, 0)), float); info = dict(parent=parent, pivot=here, own=node.get('translation'), turned=[k for k in ('rotation', 'scale', 'matrix') if k in node], tris=0, mats=[], uv=None)
        if 'mesh' in node:
            tri, nor = [], []
            for q in head['meshes'][node['mesh']]['primitives']:
                pos, idx, n = data(q['attributes']['POSITION']) + here, data(q['indices']).ravel().astype(int), data(q['attributes']['NORMAL'])
                tri.append(pos[idx].reshape(-1, 3, 3)); nor.append(n[idx].reshape(-1, 3, 3).astype(float)); info['mats'].append(head['materials'][q['material']]['name'])
                if 'TEXCOORD_0' in q['attributes']: info['uv'] = [(tuple(np.round(p, 4).tolist()), tuple(np.round(t, 4).tolist())) for p, t in zip(pos, data(q['attributes']['TEXCOORD_0']))]
            tri, nor = np.concatenate(tri), np.concatenate(nor); cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); mean = nor.mean(1); area = np.linalg.norm(cross, axis=1)
            wrong = (cross * mean).sum(1) < -.3 * area * np.linalg.norm(mean, axis=1)
            info.update(lo=tri.min((0, 1)), hi=tri.max((0, 1)), tris=len(tri), flipped=int(wrong.sum()), where=np.round(tri.mean(1)[wrong][:4], 2).tolist())
        out[node['name']] = info
        for c in node.get('children', ()): visit(c, node['name'], here)
    for i in head['scenes'][0]['nodes']: visit(i, None, np.zeros(3))
    return raw, head, out


def check(path, tree, boxes, most, kb, pivots={}, slack=.0006, exact=()):
    """`tree` {root: [children]}, `boxes` {root: ((x0, x1), (y0, y1), (z0, z1))}, `most` triangles per root, `kb` for the file."""
    raw, head, seen = inspect(path); bad = []
    print(f'CHECK {os.path.basename(path)}: {len(raw) / 1000:.1f} KB of {kb}, materials', [m['name'] for m in head['materials']], 'textures', len(head.get('textures', [])), 'animations', len(head.get('animations', [])), 'extensions', head.get('extensionsUsed', []))
    if len(raw) > kb * 1000: bad.append('file too big')
    if any(w in raw for w in (b'Users', b'AppData', b'scratchpad', b'Desktop')): bad.append('a folder name inside the file')
    if [k for k, v in seen.items() if v['parent'] is None] != list(tree): bad.append(f"roots {[k for k, v in seen.items() if v['parent'] is None]}")
    for top, kids in tree.items():
        if top not in seen: bad.append('missing ' + top); continue
        have = [k for k, v in seen.items() if v['parent'] == top]
        if sorted(have) != sorted(kids): bad.append(f'children of {top}: {have}')
        if seen[top]['own'] or seen[top]['turned']: bad.append('transform on root ' + top)
        parts = [seen[k] for k in [top, *have] if seen[k]['tris']]; lo, hi = np.min([v['lo'] for v in parts], 0), np.max([v['hi'] for v in parts], 0); n = sum(v['tris'] for v in parts)
        print('  %-12s x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f  %d triangles' % (top, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], n))
        if n > most[top]: bad.append(f'{top} has {n} triangles, more than {most[top]}')
        for axis, (a, b), u, v in zip('xyz', boxes[top], lo, hi):
            if u < a - slack or v > b + slack: bad.append(f'{top} leaves its box in {axis}: {u:.3f}..{v:.3f}')
            if top in exact and (u > a + .04 or v < b - .04): bad.append(f'{top} does not fill its box in {axis}: {u:.3f}..{v:.3f}')
        for k in [top, *have]:
            v = seen[k]
            if v['turned']: bad.append(f"{v['turned']} on {k}")
            if k in pivots and np.abs(v['pivot'] - pivots[k]).max() > 1e-4: bad.append(f"pivot of {k} at {v['pivot']}")
            if not v['tris']: continue
            print('    %-12s pivot (%.3f, %.3f, %.3f)  x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f  %4d tris  %s' % (k, *v['pivot'], v['lo'][0], v['hi'][0], v['lo'][1], v['hi'][1], v['lo'][2], v['hi'][2], v['tris'], '+'.join(v['mats'])))
            if v['flipped']: bad.append(f"{k}: {v['flipped']} faces the wrong way round, near {v['where']}")
    print('CHECK problems:', bad or 'none')
    return seen, bad


def deliver(path, uv, *rules, **more):
    """Exports to a draft beside the target and puts it in place only when every check passes."""
    draft = path[:-4] + '-draft.glb'; export(draft, uv); seen, bad = check(draft, *rules, **more)
    if bad: os.remove(draft); raise SystemExit('NOT WRITTEN: ' + path)
    os.replace(draft, path); print('WRITTEN', os.path.getsize(path), 'bytes'); return seen


# ---------------------------------------------------------------- the clock
def ring(r, n=32, y=CY): return [(r * math.cos(a), y + r * math.sin(a)) for a in ((k + .5) / n * math.tau for k in range(n))]
def dome(r): return .174 - .008 * (r / R)


def baton(p, a, r0, r1, w, tone, lift=.0015):
    c, s = math.cos(a), math.sin(a)
    p.face([(c * r0 + s * w, CY + s * r0 - c * w, dome(r0) + lift), (c * r1 + s * w, CY + s * r1 - c * w, dome(r1) + lift), (c * r1 - s * w, CY + s * r1 + c * w, dome(r1) + lift), (c * r0 - s * w, CY + s * r0 + c * w, dome(r0) + lift)], tone, False)


def band(p, r0, r1, a0, a1, n, tone, lift):
    for k in range(n):
        a, b = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        p.face([(math.cos(a) * r0, CY + math.sin(a) * r0, dome(r0) + lift), (math.cos(a) * r1, CY + math.sin(a) * r1, dome(r1) + lift), (math.cos(b) * r1, CY + math.sin(b) * r1, dome(r1) + lift), (math.cos(b) * r0, CY + math.sin(b) * r0, dome(r0) + lift)], tone, False)


ROMAN = ('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')
def numeral(p, text, a, r, h, ink):
    """Roman figures from straight strokes, their feet toward the middle; thick down, thin up, as a sign painter does it."""
    wide = {'I': .42, 'V': .92, 'X': .92}; total = sum(wide[c] for c in text) * h * .5; x = -total / 2
    z = dome(r + h / 2) + .0016
    with p.moved((r * math.cos(a), CY + r * math.sin(a), 0), (0, 0, math.degrees(a) - 90)):
        def stroke(x0, y0, x1, y1, w): p.face([(x0 - w, y0, z), (x0 + w, y0, z), (x1 + w, y1, z), (x1 - w, y1, z)], ink, False)
        for c in text:
            w = wide[c] * h * .5; m = x + w / 2; e = w * .36
            if c == 'I': stroke(m, 0, m, h, h * .062)
            if c == 'V': stroke(m, 0, m - e, h, h * .070); stroke(m, 0, m + e, h, h * .036)
            if c == 'X': stroke(m + e, 0, m - e, h, h * .070); stroke(m - e, 0, m + e, h, h * .036)
            x += w
        for y in (0, h): p.face([(-total / 2, y - h * .035, z), (total / 2, y - h * .035, z), (total / 2, y + h * .035, z), (-total / 2, y + h * .035, z)], ink, False)


def clock_mesh():
    p = Kit('clock_mesh', 5); W0, W1 = WOOD * 1.05, WOOD * 1.25
    # ---- board on the wall and the narrow case with its window
    p.sweep(notched(.58, .68, 0, 1.375, .05), [(0, 0), (0, .020), (-.010, .032, 1.6), (-.024, .028, .8)], DARK * 1.4, cap=.9)
    w, y0, y1, F = .46, 1.075, 1.70, .196
    p.sweep(rect(w, y1 - y0, 0, (y0 + y1) / 2), [(0, .026), (0, F - .014), (-.010, F, 1.6)], W0)
    a, b, c, d = .17, 1.120, 1.570, w / 2 - .010   # the window
    for q in ([(-d, y0 + .010), (d, y0 + .010), (a, b), (-a, b)], [(d, y0 + .010), (d, y1 - .010), (a, c), (a, b)], [(d, y1 - .010), (-d, y1 - .010), (-a, c), (a, c)], [(-d, y1 - .010), (-d, y0 + .010), (-a, b), (-a, c)]): p.face([(x, y, F) for x, y in q], W0)
    p.mat = 'brass'; p.sweep(rect(2 * a, c - b, 0, (b + c) / 2), [(.016, F), (.012, F + .010, 1.5), (.002, F + .010, 1.3), (-.004, F - .006, .7)], GOLD); p.mat = 'walnut'
    p.sweep(rect(2 * a - .008, c - b - .008, 0, (b + c) / 2), [(0, F - .004), (0, .040, .45)], W0)
    sheet(p, -a, a, b, c, .040, 4, 5, lambda u, v: blend(rgb('#3f3426'), rgb('#120d09'), abs(u - .5) * 1.7 + .4 * v), True)
    p.mat = 'brass'   # the scale the pendulum swings past
    p.sweep([(-.13, 1.150), (0, 1.132), (.13, 1.150), (.13, 1.166), (0, 1.148), (-.13, 1.166)], [(0, .040), (0, .060), (-.002, .064, 1.4)], GOLD * .8, cap=1)
    p.mat = 'walnut'
    for k in range(7): x = (k - 3) * .036; y = 1.141 + .018 * abs(x) / .13; quad(p, x - .0018, x + .0018, y + .001, y + .012, .0650, BLACK, False)
    for s in (-1, 1):   # two slender columns in front of the case
        p.mat = 'brass'
        for y in (1.105, 1.585): spindle(p, s * .204, y, F + .012, [(.013, 0, .9), (.018, .008, 1.5), (.018, .016, 1.3), (.012, .024, 1.1)], GOLD, 7)
        p.mat = 'walnut'; spindle(p, s * .204, 1.129, F + .012, [(.0125, 0, .8), (.0145, .15, 1.2), (.0145, .30, 1.2), (.0115, .456, .9)], DARK * 1.5, 7)
    # ---- foot of the case: moulding, tapering console, brass drop
    p.wrap([(-.03, 1.030, .5), (.014, 1.034, .8), (.026, 1.052, 1.3), (.026, 1.066, 1.6), (.008, 1.074, 1.3), (.004, 1.090, .8), (0, 1.092, 1.2)], w, .200, W1)
    p.face([(-.25, 1.031, 0), (.25, 1.031, 0), (.25, 1.031, .215), (-.25, 1.031, .215)], DARK * .6)
    p.sweep([(-.030, .972), (.030, .972), (.095, .990), (.165, 1.032), (-.165, 1.032), (-.095, .990)], [(0, 0), (0, .135), (-.010, .152, 1.6), (-.020, .150, .9)], W0, cap=1.05)
    shell(p, 0, .990, .150, .042, EDGE, 5, 74, 1.4)
    p.mat = 'brass'; spindle(p, 0, .950, .085, [(0, 0, 1.4), (.013, .008, 1.4), (.017, .016, 1.1), (.008, .024, .7), (.022, .030, 1.4)], GOLD, 8); p.mat = 'walnut'
    # ---- the round head
    p.sweep(ring(.385), [(0, 0), (0, .150), (-.010, .172, 1.6), (-.022, .177, 1.4), (-.028, .165, .6), (-.044, .168, 1.0), (-.062, .196, 1.6), (-.080, .200, 1.4)], W0 * 1.05)
    p.mat = 'brass'
    p.sweep(ring(.306), [(0, .190), (0, .207, 1.1), (-.008, .215, 1.7), (-.020, .212, 1.5), (-.028, .192, .9), (-.036, .165, .6)], GOLD)
    for t in (28, -28): a_ = math.radians(t); bolt = (.322 * math.cos(a_), CY + .322 * math.sin(a_)); p.pipe([(bolt[0], bolt[1] - .020, .205), (bolt[0], bolt[1] + .020, .205)], .009, GOLD * 1.1, 5)   # hinges of the glass
    with p.moved((-.334, CY, .198)): p.turn([(.013, -.01), (.013, .006, 1.3), (.007, .012, 1.5), (0, .013, 1.5)], GOLD, 7)
    # the milk glass
    p.mat = 'glow-dial'; milk = rgb('#c9bf9f'); n = 32
    mid = p.add([(0, CY, dome(0))], [milk * 1.05], False); rows = [p.add([(r * math.cos(q), CY + r * math.sin(q), dome(r)) for q in ((k + .5) / n * math.tau for k in range(n))], [milk * t] * n, False) for r, t in ((.15, 1.0), (.235, .88), (.2705, .55))]
    for k in range(n):
        j = (k + 1) % n; p.tie((mid, rows[0] + k, rows[0] + j))
        for u, v in zip(rows, rows[1:]): p.tie((u + k, v + k, v + j, u + j))
    p.mat = 'walnut'; ink = BLACK * .8
    for r0, r1 in ((.2325, .2350), (.2545, .2580)): band(p, r0, r1, 0, math.tau, 32, ink, .0012)
    band(p, .2350, .2545, math.radians(90), math.radians(150), 10, RED * 1.9, .0010)   # the last ten minutes, for those who dawdle
    for k in range(60):
        q = k * math.tau / 60
        if k % 5 == 0: baton(p, q, .2280, .2560, .0062 if k % 15 == 0 else .0042, ink, .0018)
        else: baton(p, q, .2350, .2545, .0010, ink, .0014)
    for k, text in enumerate(ROMAN): numeral(p, text, PI / 2 - k * PI / 6, .178, .047, ink)
    s = .30; p.face([(a * s, CY + .100 + b * s, dome(.1) + .0015) for a, b in ((-.032, -.08), (.032, -.08), (.012, .01), (.036, .045), (.018, .080), (-.018, .080), (-.036, .045), (-.012, .01))], ink * 2.5, False)   # the hotel's keyhole, very small
    # ---- where the key goes, and an arrow that says which way
    p.mat = 'brass'
    with p.moved((0, KEY[1], 0)): p.turn([(.050, .160, .7), (.050, .204, 1.0), (.043, .213, 1.7), (.026, .211, 1.3), (.021, .203, .5), (0, .203, .25)], GOLD, 16)
    p.mat = 'walnut'; z, r, t = F + .0012, .092, .0055; paint_ = CREAM * 1.5
    turns = [math.radians(q) for q in (322, 308, 294, 280, 266, 252, 238)]
    for u, v in zip(turns, turns[1:]): p.face([((r + o) * math.cos(q), KEY[1] + (r + o) * math.sin(q), z) for q, o in ((v, -t), (v, t), (u, t), (u, -t))], paint_, False)
    q = turns[-1]; c_, s_ = math.cos(q), math.sin(q); tip = (r * c_ + .036 * s_, KEY[1] + r * s_ - .036 * c_); p.face([((r + .017) * c_, KEY[1] + (r + .017) * s_, z), ((r - .017) * c_, KEY[1] + (r - .017) * s_, z), (*tip, z)], paint_, False)
    # ---- carving: scrolls that hold the head, a scallop and two leaves for a crown
    for s in (-1, 1):
        # a pierced bracket under the round head, with a rosette in its bend
        line = [(.226, 1.520), (.262, 1.560), (.292, 1.625), (.340, 1.668), (.392, 1.690), (.400, 1.725), (.372, 1.760), (.226, 1.760)]
        p.sweep([(s * a_, b_) for a_, b_ in line][::s], [(0, 0), (0, .100), (-.008, .114, 1.6), (-.016, .110, .9)], W0, cap=.95)
        with p.moved((s * .300, 1.700, .110)): p.turn([(.036, 0, .6), (.034, .008, 1.2), (.024, .012, 1.6), (.016, .008, .7), (.013, .016, 1.4), (0, .020, 1.6)], EDGE, 10, flute=.12)
        # a leaf that leans on the crown
        p.sweep([(s * a_, b_) for a_, b_ in ((.118, 2.405), (.262, 2.330), (.270, 2.352), (.214, 2.408), (.206, 2.440), (.176, 2.446), (.150, 2.462), (.120, 2.470))][::s], [(0, .020), (0, .086), (-.008, .098, 1.6)], EDGE * .85, cap=1.0)
        p.pipe([(s * .250, 2.349, .100), (s * .200, 2.398, .104), (s * .135, 2.440, .104)], lambda q: .005 + .004 * q, EDGE * 1.4, 4)
    crown = [(-.120, 2.395), (.120, 2.395)] + [(.139 * math.sin(math.radians(q)), 2.405 + .139 * math.cos(math.radians(q))) for q in range(78, -79, -13)]
    p.sweep(crown, [(0, 0), (0, .088), (-.006, .094, 1.2)], DARK * 1.3, cap=.6)
    shell(p, 0, 2.405, .094, .145, EDGE * 1.15, 9, 78, 1.5)
    return flush(p.done(.26, .26, dirt=.6))


def needle(name, outline, z, tone, thick=.004, tail=()):
    p = Kit(name, 6); p.sweep(outline, [(0, z), (0, z + thick * .6, .8), (-.0012, z + thick, 1.6)], tone, cap=1.2)
    return p


def hands():
    ink = BLACK * 1.3
    at = lambda pts: [(x, CY + y) for x, y in pts]
    # a spade for the hours, a long lance for the minutes, each with a tail to balance it
    half = [(.0055, -.030), (.0060, .050), (.0050, .078), (.0210, .100), (.0225, .114), (.0120, .130), (0, .158)]
    hour = needle('hand_hour', at([(x, y) for x, y in half] + [(-x, y) for x, y in reversed(half[:-1])] + [(-.0100, -.042), (0, -.050), (.0100, -.042)]), .1800, ink)
    hour.mat = 'brass'
    with hour.moved((0, CY, .1840)): hour.turn([(.017, -.002, .8), (.017, .0015, 1.4), (0, .0020, 1.0)], GOLD * .7, 12)
    half = [(.0045, -.045), (.0050, .110), (.0110, .150), (.0050, .176), (0, .232)]
    minute = needle('hand_minute', at([(x, y) for x, y in half] + [(-x, y) for x, y in reversed(half[:-1])] + [(-.0120, -.062), (-.0070, -.074), (.0070, -.074), (.0120, -.062)]), .1885, ink)
    minute.mat = 'brass'
    with minute.moved((0, CY, .1925)): minute.turn([(.013, -.002, .8), (.012, .004, 1.3), (.006, .008, 1.7), (0, .009, 1.6)], GOLD, 12)
    return hour.done(.05, .5, dirt=0), minute.done(.05, .5, dirt=0)


def key():
    p = Kit('key', 7); p.mat = 'brass'; x, y, z = KEY; g = GOLD * 1.25
    with p.moved((0, y, 0)): p.turn([(.013, .204, .6), (.013, .222, .9), (.021, .226, 1.4), (.021, .236, 1.1), (.016, .240, .8), (.018, .268, 1.2), (.013, .276, 1.7), (0, .278, 1.6)], g, 10)
    for s in (-1, 1):   # two pierced wings; a hand fits round them
        line = [(.012, -.011), (.028, -.030), (.050, -.043), (.069, -.035), (.0775, -.013), (.0775, .013), (.069, .035), (.050, .043), (.028, .030), (.012, .011)]
        line = [(s * a, y + b) for a, b in line][::s]
        with p.moved((0, 0, .262), (0, -s * 9, 0)), p.moved((0, 0, -.262)):
            p.sweep(line, [(0, .240), (0, .260, 1.0), (-.004, .267, 1.7), (-.013, .267, 1.5), (-.018, .260, .8), (-.018, .240, .6), (0, .240, .5)], g)
    return p.done(.10, .4, dirt=.35)


def pendulum():
    p = Kit('pendulum', 8); p.mat = 'brass'; x, y, z = BOB; by, r = 1.228, .058
    p.block(.034, .014, .020, 0, y - .007, z, GOLD * .9, ''); p.block(.036, .012, .012, 0, 1.302, z, GOLD * 1.1, '')
    for q, t in ((-.012, 1.0), (0, 1.35), (.012, 1.0)): p.pipe([(q, y - .010, z), (q, 1.30, z)], .0036, (GOLD if q else ZINC_) * t, 4)
    p.pipe([(0, 1.30, z), (0, by + r - .006, z)], .0045, GOLD, 4)
    with p.moved((0, by, z)): p.turn([(0, -.012, .5), (.050, -.012, .6), (r, -.003, .9), (r, .003, 1.2), (.052, .010, 1.6), (.040, .010, .9), (.036, .014, 1.5), (.015, .018, 1.7), (0, .019, 1.7)], GOLD * 1.15, 22)
    return p.done(.08, .45, dirt=.3)
ZINC_ = rgb('#858a86')


TREE = {'clock': ['clock_mesh', 'hand_hour', 'hand_minute', 'key', 'pendulum']}
GLB = os.path.join(ROOMS, 'winding.glb')


def materials():
    white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .58), 'brass': material('brass', white, .36, .45), 'glow-dial': material('glow-dial', white, .35, emit='#e0bd7c')}


def main():
    start(7); materials(); top = root('clock')
    hang(clock_mesh(), 'clock_mesh', top); hour, minute = hands()
    hang(hour, 'hand_hour', top, HOUR); hang(minute, 'hand_minute', top, MINUTE); hang(key(), 'key', top, KEY); hang(pendulum(), 'pendulum', top, BOB)
    seen = deliver(GLB, False, TREE, {'clock': ((-.46, .46), (.95, 2.55), (0, .30))}, {'clock': 6500}, 250, pivots={'clock_mesh': (0, 0, 0), 'hand_hour': HOUR, 'hand_minute': MINUTE, 'key': KEY, 'pendulum': BOB})
    print('CHECK key wings', round(float(seen['key']['hi'][0] - seen['key']['lo'][0]), 4), 'wide; pendulum hangs', round(1.62 - float(seen['pendulum']['lo'][1]), 4), 'below its pivot')


if __name__ == '__main__':
    main()
