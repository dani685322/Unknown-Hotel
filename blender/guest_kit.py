"""Helpers of three guests: the Butler (figure.py), the Gazelier (eyes.py) and the Girandole (girandole.py).

They stand on hotel_kit.py and moves.py and change nothing there. Everything is built from plain functions: skins through
rows of points, two-bone arms and legs that reach for a place, and an export that leaves out every key a straight line can
replace. Metres, Z up, the model looks towards -Y.
"""
import json
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler
import moves

TAU = math.tau
sin, cos = math.sin, math.cos
PLACE = {}  # node: (where it lies, parent)


# ================================================================ numbers and colours
def begin(seed):
    start(seed)
    PLACE.clear()


def white(name, rough, metal=0.0, both=False):
    """A white material: its colour comes from the vertices. `both`: seen from both sides, for single sheets of cloth."""
    mat = material(name, '#ffffff', rough, metal)
    mat.use_backface_culling = not both
    return mat


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x, low=0.0, high=1.0):
    t = clamp((x - low) / (high - low))
    return t * t * (3 - 2 * t)


def bell(d, wide):
    return math.exp(-(d / wide) ** 2)


def mix(a, b, t):
    t = clamp(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def dim(c, k):
    return tuple(x * k for x in c)


def table(rows, x):
    """Smooth lookup in rows of (x, a, b, ...); gives a tuple."""
    if x <= rows[0][0]:
        return rows[0][1:]
    for lo, hi in zip(rows, rows[1:]):
        if x <= hi[0]:
            t = (x - lo[0]) / (hi[0] - lo[0])
            t = lerp(t, t * t * (3 - 2 * t), 0.5)
            return tuple(lerp(a, b, t) for a, b in zip(lo[1:], hi[1:]))
    return rows[-1][1:]


def even(points, count, steps=8):
    """`count` points at even distances along a smooth curve."""
    pts = curve(points, steps)
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    out, i = [], 0
    for k in range(count):
        d = walk[-1] * k / (count - 1)
        while i < len(walk) - 2 and walk[i + 1] < d:
            i += 1
        out.append(pts[i].lerp(pts[i + 1], clamp((d - walk[i]) / max(1e-9, walk[i + 1] - walk[i]))))
    return out


# ================================================================ meshes
def colored(name, bm, mat, colors, smooth=True):
    """Mesh plus one colour per vertex, in the order the vertices were made."""
    obj = add(name, bm, mat, smooth)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def skin(name, mat, rows, tints, wrap=False, away=None, caps=(False, False), smooth=True):
    """A surface through rows of points, one colour each. `away`: a point it turns its back to (z None: an upright axis)."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    n = len(rows[0])
    for a, b in zip(verts, verts[1:]):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if caps[0]:
        bm.faces.new(list(reversed(verts[0])))
    if caps[1]:
        bm.faces.new(verts[-1])
    bm.normal_update()
    if away is not None:
        total = 0
        for f in bm.faces:
            m = f.calc_center_median()
            total += f.normal.dot(m - Vector((away[0], away[1], m.z if away[2] is None else away[2]))) * f.calc_area()
        if total < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return colored(name, bm, mat, [c for row in tints for c in row], smooth)


def rings(name, mat, steps, sides, caps=(True, True), ref=(1, 0, 0), smooth=True):
    """A skin round a path. steps: [(centre, way, rx, ry, colour or colour(a, p))]; a = 0 lies along `ref`."""
    rows, tints = [], []
    for c, way, rx, ry, color in steps:
        way = Vector(way).normalized()
        side = Vector(ref)
        side = side - way * side.dot(way)
        side = side.normalized() if side.length > 1e-4 else way.orthogonal().normalized()
        up = way.cross(side)
        row = [Vector(c) + side * (cos(a) * rx) + up * (sin(a) * ry) for a in (k / sides * TAU for k in range(sides))]
        rows.append(row)
        tints.append([color(k / sides * TAU, p) if callable(color) else color for k, p in enumerate(row)])
    return skin(name, mat, rows, tints, True, None, caps, smooth)


def dye(obj, color, vary=0.0, scale=14):
    return paint(obj, lambda co, n: tuple(x * (1 - vary * (0.5 + noise.noise(co * scale))) for x in color))


def aim(objs, at, way):
    """Turns things built along +Z towards `way` and puts them at `at`."""
    turn = Vector(way).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        o.data.transform(Matrix.Translation(at) @ turn)
        o.data.update()
    return objs


def move(objs, matrix):
    for o in objs:
        o.data.transform(matrix)
        if matrix.determinant() < 0:
            o.data.flip_normals()
        o.data.update()
    return objs


def outward(obj):
    """Faces of a closed body look out."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def count(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def node(name, at, objs, parent=None):
    PLACE[name] = Vector(at), parent
    return pivot(name, at, objs, bpy.data.objects[parent] if parent else None)


# ================================================================ movement
def turned(r):
    return Euler([math.radians(a) for a in r]).to_matrix()


def axes(along, normal):
    x = along.normalized()
    z = (normal - x * normal.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


MISSED = {}


def reach(start_, a, b, c, target, pole, label=''):
    """Two bones with resting joints a, b, c: the world turns that bring the end to `target`, the middle joint towards `pole`."""
    l1, l2 = (b - a).length, (c - b).length
    way = Vector(target) - start_
    far = way.length
    if far > (l1 + l2) * 0.9995:
        MISSED[label] = max(MISSED.get(label, 0), far - (l1 + l2) * 0.9995)
    d = clamp(far, abs(l1 - l2) * 1.03 + 1e-5, (l1 + l2) * 0.9995)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    k = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    bone1 = way * l1 * k + pole * l1 * math.sqrt(1 - k * k)
    bone2 = way * d - bone1
    normal, rest = bone1.cross(bone2), (b - a).cross(c - b)
    return axes(bone1, normal) @ axes(b - a, rest).transposed(), axes(bone2, normal) @ axes(c - b, rest).transposed()


class Angles:
    """Keeps angles running on from picture to picture, so nothing flips."""

    def __init__(self):
        self.before = {}

    def __call__(self, name, matrix):
        angles = matrix.to_euler('XYZ', self.before[name]) if name in self.before else matrix.to_euler('XYZ')
        self.before[name] = angles
        return tuple(math.degrees(x) for x in angles)


def between(keys):
    """Smooth settings between key pictures [(seconds, {name: tuple})], without overshooting them. What a key does not
    name keeps the value it had before."""
    full, now = [], {}
    for t, spec in keys:
        now = {**now, **spec}
        full.append((t, dict(now)))
    keys = [(t, {**{k: next(s[k] for _, s in full if k in s) for k in now}, **spec}) for t, spec in full]
    times, lines = [t for t, _ in keys], {}
    for k in now:
        rows = [spec[k] for _, spec in keys]
        slopes = []
        for i in range(len(rows)):
            if i in (0, len(rows) - 1):
                slopes.append((0,) * len(rows[0]))
                continue
            left = [(b - a) / (times[i] - times[i - 1]) for a, b in zip(rows[i - 1], rows[i])]
            right = [(b - a) / (times[i + 1] - times[i]) for a, b in zip(rows[i], rows[i + 1])]
            slopes.append(tuple(2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(left, right)))
        lines[k] = rows, slopes

    def at(t):
        i = max(0, min(len(times) - 2, sum(1 for x in times if x <= t + 1e-9) - 1))
        h = times[i + 1] - times[i]
        x = clamp((t - times[i]) / h)
        a, b, c, d = 2 * x ** 3 - 3 * x * x + 1, x ** 3 - 2 * x * x + x, -2 * x ** 3 + 3 * x * x, x ** 3 - x * x
        return {k: tuple(p * a + m * b * h + q * c + n * d * h for p, m, q, n in zip(rows[i], slopes[i], rows[i + 1], slopes[i + 1])) for k, (rows, slopes) in lines.items()}
    return at


LENGTH, LOOPS = {}, set()


def play(stage, name, seconds, pose_at, loop=False):
    """Works out every picture of a clip: pose_at(t, angles). The last picture of a loop is its first one."""
    MISSED.clear()
    frames = math.ceil(seconds * moves.FPS - 1e-6)
    LENGTH[name] = seconds
    if loop:
        LOOPS.add(name)
    angles = Angles()
    line = [(i / moves.FPS, pose_at(i / frames * seconds, angles)) for i in range(frames + 1)]
    if loop:
        line[-1] = (line[-1][0], line[0][1])
    stage.clip(name, line)
    print('CLIP', name, seconds, 's, loop' if loop else 's', {k: f'{v * 100:.1f} cm short' for k, v in MISSED.items()} or '')


# ================================================================ out of the door
def export(name, clips, exact=lambda clip, node_: False):
    """The same settings as hotel_kit.finish, without its pictures; then slim() goes through the file once more."""
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for obj in meshes:
        paint(obj)
    for obj in bpy.data.objects:
        if 'hinge' in obj:
            del obj['hinge']
    print('TRIANGLES', {o.parent.name: count([o]) for o in meshes})
    if 'root' not in bpy.data.objects:
        moves._wrap('root', (0, 0, 0), [o for o in moves._nodes().values() if o.parent is None])
    clips(moves.Stage())
    bpy.context.scene.frame_set(0)
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, f'{name}.glb')
    fresh = path + '.new.glb'  # the game never sees a half-written file
    bpy.ops.export_scene.gltf(filepath=fresh, export_format='GLB', export_yup=True, export_apply=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK',
                              export_anim_slide_to_zero=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False,
                              export_morph=False, export_extras=False, export_cameras=False, export_lights=False,
                              export_optimize_animation_keep_anim_object=True)
    slim(fresh, exact)
    os.replace(fresh, path)
    print(f'MODEL {name}: {count(meshes)} triangles, {sum(len(o.data.materials) for o in meshes)} draw calls, {os.path.getsize(path) / 1024:.0f} KB')
    bpy.context.preferences.filepaths.save_version = 0
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{name}.blend'), compress=True)


def slim(path, exact):
    """Takes out keys that lie on a straight line between their neighbours, stores equal data once, turns as 16 bits, and
    gives every clip its exact length."""
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]
    kinds = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5122: np.int16}
    code = {v: k for k, v in kinds.items()}
    width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * width[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, width[a['type']])
    accessors, views, chunks, seen, lines, at = [], [], [], {}, {}, 0

    def store(values, kind, extra, target):
        nonlocal at
        raw = values.tobytes()
        key = raw, kind, str(values.dtype), target
        if key not in seen:
            views.append({'buffer': 0, 'byteOffset': at, 'byteLength': len(raw), 'target': target})
            accessors.append({'bufferView': len(views) - 1, 'componentType': code[values.dtype.type], 'count': len(values), 'type': kind, **extra})
            chunks.append(raw + b'\0' * (-len(raw) % 4))
            at += len(chunks[-1])
            seen[key] = len(accessors) - 1
        return seen[key]

    def keep_line(values, kind, extra=None):
        raw = values.tobytes()
        line = lines.setdefault((kind, values.dtype.type), [bytearray(), {}, []])
        if raw not in line[1]:
            accessors.append({'bufferView': None, 'byteOffset': len(line[0]), 'componentType': code[values.dtype.type], 'count': len(values), 'type': kind, **(extra or {})})
            line[1][raw] = len(accessors) - 1
            line[2].append(accessors[-1])
            line[0].extend(raw)
        return line[1][raw]
    for m in doc['meshes']:
        for p in m['primitives']:
            for name, i in p['attributes'].items():
                a = doc['accessors'][i]
                p['attributes'][name] = store(read(i), a['type'], {k: a[k] for k in ('min', 'max', 'normalized') if k in a}, 34962)
            v = read(p['indices'])
            p['indices'] = store(v.astype(np.uint16) if v.max() < 65535 else v, 'SCALAR', {}, 34963)
    before = after = 0
    for anim in doc['animations']:
        longest, full = max(float(read(s['input']).max()) for s in anim['samplers']), LENGTH[anim['name']]
        need = []
        for c in anim['channels']:  # what stays at its resting place all the time needs no line
            v, what = read(anim['samplers'][c['sampler']]['output']), c['target']['path']
            still = np.array(doc['nodes'][c['target']['node']].get(what, {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}[what]))
            if min(np.abs(v - still).max(), np.abs(v + still).max() if what == 'rotation' else 9) > 0.0003:
                need.append(c)
        anim['samplers'] = [dict(anim['samplers'][c['sampler']]) for c in need]
        for i, c in enumerate(need):
            c['sampler'] = i
        anim['channels'] = need
        groups = {}
        for c in need:
            groups.setdefault(c['target']['node'], []).append(anim['samplers'][c['sampler']])
        for owner, group in groups.items():
            lanes, keep, most = [], set(), max(len(read(s['input'])) for s in group)
            for s in group:
                t, v = read(s['input'])[:, 0].astype(np.float64) * full / longest, read(s['output']).astype(np.float64)
                if len(t) < most:  # a value that stands still
                    lanes.append((s, None, v))
                    continue
                turn = v.shape[1] == 4
                if turn:
                    for i in range(1, len(v)):
                        if v[i] @ v[i - 1] < 0:
                            v[i] = -v[i]
                fine = exact(anim['name'], doc['nodes'][owner]['name'])
                stack, limit = [(0, len(t) - 1)], 0.0002 if fine else 0.0022 if turn else 0.0018
                keep |= {0, len(t) - 1}
                while stack:
                    a, b = stack.pop()
                    if b - a < 2:
                        continue
                    k = ((t[a:b + 1] - t[a]) / (t[b] - t[a]))[:, None]
                    gap = np.abs(v[a:b + 1] - (v[a] * (1 - k) + v[b] * k)).max(1)
                    m = int(gap.argmax())
                    if gap[m] > limit:
                        keep.add(a + m)
                        stack += [(a, a + m), (a + m, b)]
                before += len(t)
                lanes.append((s, t, v))
            order = sorted(keep)
            for s, t, v in lanes:
                t, v = (np.linspace(0, full, len(v)), v) if t is None else (t[order], v[order])
                after += len(t)
                s.pop('interpolation', None)
                s['input'] = keep_line(t.astype(np.float32)[:, None], 'SCALAR', {'min': [0], 'max': [round(float(t.max()), 6)]})
                s['output'] = keep_line(np.round(np.clip(v, -1, 1) * 32767).astype(np.int16), 'VEC4', {'normalized': True}) if v.shape[1] == 4 else keep_line(v.astype(np.float32), 'VEC3')
    for raw, _, users in lines.values():
        views.append({'buffer': 0, 'byteOffset': at, 'byteLength': len(raw)})
        for a in users:
            a['bufferView'] = len(views) - 1
        chunks.append(bytes(raw) + b'\0' * (-len(raw) % 4))
        at += len(chunks[-1])
    doc['accessors'], doc['bufferViews'], doc['buffers'] = accessors, views, [{'byteLength': at}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    blob = b''.join(chunks)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'SLIM {before} keys to {after}, {len(data) // 1024} KB to {os.path.getsize(path) // 1024} KB (text {len(text) // 1024} KB)')
