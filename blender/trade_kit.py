"""Shared by the five residents that are made from the trade of a thing: keys, porcelain, a thimble, doors, coats.

Numbers, room keys, a slim .glb, a check of the finished file and contact sheets that are drawn from that file, posed
the way three.js poses it. The tools for shaping come from small_ones.py and hotel_kit.py.
"""
import json
import os
import struct
import sys
import tempfile
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from small_ones import *

PICTURES = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
FPS = moves.FPS
V = Vector


# ================================================================ numbers
def arc(cx, cy, rx, ry, a0, a1, n):
    return [(cx + rx * cos(math.radians(lerp(a0, a1, i / n))), cy + ry * sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


SIX = [arc(0.5, 0.30, 0.40, 0.30, 90, 450, 9), [(0.12, 0.36), (0.22, 0.70), (0.48, 0.93), (0.82, 1.0)]]
GLYPH = {
    '0': [arc(0.5, 0.5, 0.40, 0.5, 90, 450, 10)], '1': [[(0.18, 0.76), (0.55, 1.0), (0.55, 0.0)], [(0.25, 0.0), (0.85, 0.0)]],
    '2': [arc(0.5, 0.70, 0.38, 0.30, 165, -35, 6) + [(0.08, 0.0), (0.94, 0.0)]], '3': [arc(0.46, 0.75, 0.36, 0.25, 150, -80, 5) + arc(0.46, 0.27, 0.42, 0.27, 80, -150, 6)],
    '4': [[(0.70, 0.0), (0.70, 1.0), (0.05, 0.30), (0.98, 0.30)]], '5': [[(0.86, 1.0), (0.24, 1.0), (0.16, 0.54)] + arc(0.47, 0.32, 0.42, 0.32, 125, -150, 6)],
    '6': SIX, '7': [[(0.08, 0.86), (0.08, 1.0), (0.94, 1.0), (0.40, 0.0)]], '8': [arc(0.5, 0.76, 0.32, 0.24, 90, 450, 8), arc(0.5, 0.27, 0.41, 0.27, 90, 450, 9)],
    '9': [[(1 - x, 1 - y) for x, y in line] for line in SIX], 'H': [[(0.1, 0), (0.1, 1)], [(0.9, 0), (0.9, 1)], [(0.1, 0.5), (0.9, 0.5)]]}


def numeral(text, high, mat, color, thick=0.15, wide=0.62, gap=0.24, mirror=False):
    """Painted figures, flat in the xz plane round the origin, to be read from -Y. `mirror`: the wrong way round."""
    bm = bmesh.new()
    whole = len(text) * wide + (len(text) - 1) * gap
    for i, ch in enumerate(text):
        for line in GLYPH.get(ch, []):
            pts = [V((x * wide + i * (wide + gap) - whole / 2, y - 0.5)) * high for x, y in line]
            shut = (pts[0] - pts[-1]).length < 1e-4 * high
            sides = []
            for k, p in enumerate(pts):
                a = pts[k - 1] if k else (pts[-2] if shut else p)
                b = pts[k + 1] if k < len(pts) - 1 else (pts[1] if shut else p)
                d1, d2 = (p - a), (b - p)
                d = (d1.normalized() if d1.length > 1e-9 else V((0, 0))) + (d2.normalized() if d2.length > 1e-9 else V((0, 0)))
                d = d.normalized() if d.length > 1e-6 else V((1, 0))
                n = V((-d.y, d.x))
                bend_ = max(0.55, abs(n.dot(V((-d1.y, d1.x)).normalized()))) if d1.length > 1e-9 else 1
                w = high * thick * (0.5 + 0.22 * abs(d.y)) / bend_  # thicker downwards than across, as a brush does it
                sides.append((p + n * w, p - n * w))
            verts = [[bm.verts.new((q.x * (-1 if mirror else 1), 0, q.y)) for q in pair] for pair in sides]
            for (a, b), (c, d) in zip(verts, verts[1:]):
                bm.faces.new((a, b, d, c) if not mirror else (c, d, b, a))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    return paint(add('number', bm, mat, False), lambda co, n: color)


# ================================================================ room keys
BRASSES = [(srgb('#f0bd5a'), srgb('#7a5220')), (srgb('#d89a3c'), srgb('#5a3614')), (srgb('#c08a4a'), srgb('#4a2c18')), (srgb('#e8cc88'), srgb('#80683a')), (srgb('#8c8478'), srgb('#36302c'))]
IVORY, INKY = srgb('#f2e4c4'), srgb('#1c120c')
FOBS = [srgb('#efe0be'), srgb('#efe0be'), srgb('#8c2a26'), srgb('#2f5a48'), srgb('#e4c98c')]


def bow_line(shape, n):
    out = []
    for i in range(n):
        a = i / n * TAU + math.pi / 2
        c, s = cos(a), sin(a)
        if shape == 0:
            p = c * 0.080, s * 0.080
        elif shape == 1:
            p = c * 0.106, s * 0.068
        elif shape == 2:
            r = 0.080 + 0.022 * cos(3 * (a - math.pi / 2))
            p = c * r, s * r
        elif shape == 3:  # a heart, its point down at the stem
            p = 0.094 * abs(c) ** 0.85 * math.copysign(1, c) * (0.80 + 0.28 * s), 0.080 * s - 0.030 * bell(c, 0.30) * (s > 0)
        elif shape == 4:  # a lozenge
            r = 0.108 / (abs(c) ** 1.35 + abs(s) ** 1.35) ** (1 / 1.35)
            p = c * r, s * r
        else:
            r = 0.086 + 0.017 * cos(4 * a)
            p = c * r, s * r
        out.append(V((p[0], 0, p[1])))
    return out


BIT = 1.18
BITS = [  # boxes of the bit: x from, x to, z from the end up, z to
    [(0, 0.085, 0.005, 0.030), (0, 0.062, 0.045, 0.070), (0, 0.085, 0.085, 0.110)], [(0, 0.075, 0.005, 0.105), (0.075, 0.098, 0.005, 0.025), (0.075, 0.098, 0.045, 0.062), (0.075, 0.098, 0.084, 0.105)],
    [(0, 0.040, 0.010, 0.110), (0.040, 0.090, 0.010, 0.045), (0.040, 0.090, 0.072, 0.110)], [(0, 0.090, 0.010, 0.036), (0, 0.030, 0.036, 0.080), (0, 0.090, 0.080, 0.104)],
    [(0, 0.055, 0.005, 0.024), (0, 0.075, 0.040, 0.060), (0, 0.095, 0.076, 0.100)], [(-0.062, 0.062, 0.010, 0.034), (-0.042, 0.042, 0.052, 0.074), (-0.062, 0.062, 0.090, 0.112)]]


def room_key(shape, long, mat, number='', tone=0, seed=0.0, fine=True, thick=0.0125, fob=0, side=1):
    """An old room key that hangs from the middle of its bow (the origin) along -Z, flat in the xz plane; `long` to its end."""
    bright, dull = BRASSES[tone % len(BRASSES)]

    def metal(co, n):
        c = mix(bright, dull, 0.34 + 0.85 * noise.fractal(co * 11 + V((seed, seed * 2, 0)), 1, 2, 2))
        return mix(c, bright, 0.35 * ease(abs(n.y), 0.6, 1.0))
    line = bow_line(shape, 14 if fine else 10)
    foot = min(p.z for p in line)
    parts = [tube('bow', mat, line, lambda t: thick, 5 if fine else 4, closed=True)]
    top = foot + 0.004
    stem = [(thick * 0.9, top), (thick * 1.9, top - 0.012), (thick * 1.9, top - 0.024), (thick * 0.95, top - 0.034), (thick * 1.5, top - 0.052), (thick * 0.88, top - 0.066), (thick * 0.88, -long + 0.008), (0, -long)]
    parts.append(lathe('stem', mat, stem[::-1], 6))
    for x0, x1, z0, z1 in BITS[shape]:
        parts.append(box('bit', mat, ((x1 - x0) * BIT, thick * 1.3, (z1 - z0) * BIT), ((x0 + x1) / 2 * BIT, 0, -long + 0.004 + (z0 + z1) / 2 * BIT)))
    for o in parts:
        paint(o, metal)
    if number:
        at = V((side * 0.094, -0.022, foot - 0.090))
        eye = V((side * 0.074, -0.004, foot + 0.052))
        parts.append(dye(tube('wire', mat, [eye, at + V((-side * 0.004, 0.002, 0.062))], 0.0032, 3, cap=False), dull))
        disc = [(0.0, -0.005), (0.054, -0.005), (0.054, 0.005), (0.0, 0.005)]
        plate = lathe('fob', mat, disc, 10 if fine else 7)
        move([plate], Matrix.Translation(at) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((0.86, 1.28, 1, 1)))
        sharpen(plate, 50)
        parts.append(dye(plate, FOBS[fob % len(FOBS)], 0.3, 30))
        dark = fob % len(FOBS) in (2, 3)
        n = numeral(number, 0.054 if len(number) < 3 else 0.042, mat, IVORY if dark else INKY, 0.20)
        move([n], Matrix.Translation(at + V((0, -0.0062, -0.004))))
        parts.append(n)
    return parts


# ================================================================ out of the door: slim files
def slim(path, lengths, turn_limit=0.004, way_limit=0.003, exact=()):
    """Takes out keys that lie on a line between their neighbours, stores equal data once, turns as 16 bits, colours as 8."""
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
        n = width[a['type']]
        assert 'byteStride' not in v or v['byteStride'] == n * np.dtype(kinds[a['componentType']]).itemsize
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    accessors, views, chunks, seen, at = [], [], [], {}, 0

    def store(values, kind, extra=None, target=None):
        nonlocal at
        raw = values.tobytes()
        key = raw, kind, str(values.dtype), target
        if key in seen:
            return seen[key]
        views.append({'buffer': 0, 'byteOffset': at, 'byteLength': len(raw), **({'target': target} if target else {})})
        accessors.append({'bufferView': len(views) - 1, 'componentType': code[values.dtype.type], 'count': len(values), 'type': kind, **(extra or {})})
        chunks.append(raw + b'\0' * (-len(raw) % 4))
        at += len(chunks[-1])
        seen[key] = len(accessors) - 1
        return seen[key]
    for m in doc['meshes']:
        for p in m['primitives']:
            for name, i in p['attributes'].items():
                a, values = doc['accessors'][i], read(i)
                extra = {k: a[k] for k in ('min', 'max', 'normalized') if k in a}
                if name.startswith('COLOR'):
                    top = {np.float32: 1.0, np.uint16: 65535.0, np.uint8: 255.0}[values.dtype.type]
                    values = values.astype(np.float64) / top
                    if values.shape[1] == 3:
                        values = np.concatenate([values, np.ones((len(values), 1))], 1)
                    # 16 bits: the darkest linear tones would show steps in 8
                    values, extra = np.round(np.clip(values, 0, 1) * 65535).astype(np.uint16), {'normalized': True}
                    p['attributes'][name] = store(values, 'VEC4', extra, 34962)
                    continue
                p['attributes'][name] = store(values, a['type'], extra, 34962)
            v = read(p['indices'])
            p['indices'] = store(v.astype(np.uint16) if v.max() < 65535 else v, 'SCALAR', None, 34963)
    before = after = 0
    for anim in doc['animations']:
        long = lengths[anim['name']]
        longest = max(float(read(s['input']).max()) for s in anim['samplers'])
        need = []
        for c in anim['channels']:
            v, kind = read(anim['samplers'][c['sampler']]['output']), c['target']['path']
            still = np.array(doc['nodes'][c['target']['node']].get(kind, {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}[kind]))
            if min(np.abs(v - still).max(), np.abs(v + still).max() if kind == 'rotation' else 9) > way_limit * 0.1:
                need.append(c)
        if not need:
            need = anim['channels'][:1]
        samplers = []
        for i, c in enumerate(need):
            s, name = anim['samplers'][c['sampler']], doc['nodes'][c['target']['node']]['name']
            t, v = read(s['input'])[:, 0].astype(np.float64), read(s['output']).astype(np.float64)
            turn = v.shape[1] == 4
            t = t * long / longest
            keep = {0, len(t) - 1}
            if turn:
                for k in range(1, len(v)):
                    if v[k] @ v[k - 1] < 0:
                        v[k] = -v[k]
            limit = (turn_limit if turn else 0.004 if c['target']['path'] == 'scale' else way_limit) * (0.15 if name in exact else 1)
            stack = [(0, len(t) - 1)]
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
            order = sorted(keep)
            after += len(order)
            t, v = t[order], v[order]
            samplers.append({'input': store(t.astype(np.float32)[:, None], 'SCALAR', {'min': [0], 'max': [round(float(t.max()), 6)]}),
                             'output': store(np.round(np.clip(v, -1, 1) * 32767).astype(np.int16), 'VEC4', {'normalized': True}) if turn else store(v.astype(np.float32), 'VEC3')})
            c['sampler'] = i
        anim['channels'], anim['samplers'] = need, samplers
    doc['accessors'], doc['bufferViews'], doc['buffers'] = accessors, views, [{'byteLength': at}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    blob = b''.join(chunks)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'SLIM {before} keys to {after}, {len(data) // 1024} KB to {os.path.getsize(path) // 1024} KB (text {len(text) // 1024} KB)')


def baked(stage, name, seconds, pose):
    """One key for every picture. A length of 25.5 pictures is made of 26; slim() then gives every clip its exact length."""
    n = max(2, round(seconds * FPS + 0.01))
    stage.clip(name, [(i / FPS, pose(i, i / n * seconds)) for i in range(n + 1)])


def send(name, clips, lengths, scene=True, **how):
    export(name, clips)
    slim(os.path.join(MODELS, f'{name}.glb'), lengths, **how)
    if scene:
        os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{name}.blend'), compress=True)


# ================================================================ the finished file, read the way three.js reads it
class File:
    def __init__(self, name):
        path = os.path.join(MODELS, f'{name}.glb')
        with open(path, 'rb') as f:
            data = f.read()
        size = struct.unpack_from('<I', data, 12)[0]
        self.raw, self.doc, self.blob = data, json.loads(data[20:20 + size]), data[28 + size:]
        self.nodes = self.doc['nodes']
        self.index = {n['name']: i for i, n in enumerate(self.nodes)}
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        self.meshes = {i: self.doc['meshes'][n['mesh']]['primitives'] for i, n in enumerate(self.nodes) if 'mesh' in n}
        self.points = {i: np.concatenate([self.read(p['attributes']['POSITION']) for p in prims]) for i, prims in self.meshes.items()}
        self.clips = {a['name']: [(c['target']['node'], c['target']['path'], self.read(a['samplers'][c['sampler']]['input'])[:, 0], self.read(a['samplers'][c['sampler']]['output'])) for c in a['channels']] for a in self.doc['animations']}

    def read(self, i):
        a = self.doc['accessors'][i]
        v = self.doc['bufferViews'][a['bufferView']]
        kind = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5122: np.int16}[a['componentType']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        out = np.frombuffer(self.blob, kind, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
        return np.maximum(out / {np.int16: 32767.0, np.uint16: 65535.0, np.uint8: 255.0}[kind], -1) if a.get('normalized') else out

    def world(self, clip=None, t=0.0):
        local = {i: {'translation': np.array(n.get('translation', (0, 0, 0)), float), 'rotation': np.array(n.get('rotation', (0, 0, 0, 1)), float), 'scale': np.array(n.get('scale', (1, 1, 1)), float)} for i, n in enumerate(self.nodes)}
        for node_, path, times, values in self.clips.get(clip, []):
            k = int(np.clip(np.searchsorted(times, t, 'right') - 1, 0, max(0, len(times) - 2)))
            if len(times) == 1:
                v = values[0]
            else:
                u = float(np.clip((t - times[k]) / (times[k + 1] - times[k]), 0, 1))
                a, b = values[k], values[k + 1]
                v = a * (1 - u) + (-b if path == 'rotation' and a @ b < 0 else b) * u
            local[node_][path] = v / np.linalg.norm(v) if path == 'rotation' else v
        out = {}

        def get(i):
            if i not in out:
                q = local[i]
                x, y, z, w = q['rotation']
                m = np.eye(4)
                m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * q['scale']
                m[:3, 3] = q['translation']
                out[i] = get(self.parent[i]) @ m if i in self.parent else m
            return out[i]
        for i in local:
            get(i)
        return out

    def cloud(self, clip=None, t=0.0):
        w = self.world(clip, t)
        return {self.nodes[i]['name'].replace('_mesh', ''): p @ w[i][:3, :3].T + w[i][:3, 3] for i, p in self.points.items()}


def check(name, nodes, lengths, loops, limit_kb, floor=True):
    """Everything the game relies on, from the finished file. Heights are y, forward is +z, as in the game."""
    g = File(name)
    prims = [p for m in g.meshes.values() for p in m]
    tris = sum(g.doc['accessors'][p['indices']]['count'] // 3 for p in prims)
    kb = len(g.raw) / 1024
    print(f'CHECK {name}: {kb:.0f} KB of {limit_kb}{"" if kb < limit_kb else "  TOO LARGE"}, {tris} triangles, {len(g.meshes)} meshes, {len(prims)} draw calls, materials', [m['name'] for m in g.doc['materials']])
    print('  nodes', {n: g.nodes[g.parent[g.index[n]]]['name'] if n in g.index and g.index[n] in g.parent else ('-' if n in g.index else 'MISSING') for n in nodes}, 'others', [n for n in g.index if n not in nodes and not n.endswith('_mesh')])
    low = json.dumps(g.doc).lower().encode()
    print('  user folder in the file:', any(w in low for w in (b'appdata', b'c:', b'users')) or any(w in g.raw.lower() for w in (b'users', b'appdata')), '| skins', len(g.doc.get('skins', [])), 'textures', len(g.doc.get('textures', [])), 'extensions', g.doc.get('extensionsUsed', []))
    at = lambda c: ' '.join(f'{k} {a:.3f}..{b:.3f}' for k, a, b in zip('xyz', np.concatenate(list(c.values())).min(0), np.concatenate(list(c.values())).max(0)))
    print('  rest', at(g.cloud()))
    for clip in [c for c in g.clips if c not in lengths] + [c for c in lengths if c not in g.clips]:
        print('  CLIP TOO MANY OR MISSING', clip)
    for clip, seconds in lengths.items():
        if clip not in g.clips:
            continue
        end = max(float(t[-1]) for _, _, t, _ in g.clips[clip])
        n = max(30, round(seconds * 60))
        lows, all_ = (9, '', 0), []
        for i in range(n + 1):
            t = i / n * seconds
            c = g.cloud(clip, t)
            all_.append((np.concatenate(list(c.values())).min(0), np.concatenate(list(c.values())).max(0)))
            for k, p in c.items():
                if p[:, 1].min() < lows[0]:
                    lows = round(float(p[:, 1].min()), 4), k, round(t, 2)
        a, b = g.cloud(clip, 0), g.cloud(clip, seconds)
        seam = max(float(np.abs(a[k] - b[k]).max()) for k in a)
        q0, q1 = np.min([x for x, _ in all_], 0), np.max([x for _, x in all_], 0)
        print(f'  {clip}: {end:.3f} s{"" if abs(end - seconds) < 1e-3 else "  WRONG LENGTH"}, x {q0[0]:.3f}..{q1[0]:.3f} y {q0[1]:.3f}..{q1[1]:.3f} z {q0[2]:.3f}..{q1[2]:.3f}, lowest {lows}' + (f', loop closes to {seam * 1000:.2f} mm{"" if seam < 0.0015 else "  DOES NOT CLOSE"}' if clip in loops else ''))


# ================================================================ contact sheets
class Studio:
    def __init__(self, name, look='warm'):
        self.name, self.file = name, File(name)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = scene = bpy.context.scene
        self.lamps, self.set, self.parts = [], [], []
        mats = []
        for m in self.file.doc['materials']:
            pbr = m.get('pbrMetallicRoughness', {})
            mat = bpy.data.materials.new(m['name'])
            mat.use_nodes, mat.use_backface_culling = True, not m.get('doubleSided', False)
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            shader, col, tint = nodes['Principled BSDF'], nodes.new('ShaderNodeVertexColor'), nodes.new('ShaderNodeVectorMath')
            col.layer_name, tint.operation = 'Col', 'MULTIPLY'
            tint.inputs[1].default_value = pbr.get('baseColorFactor', (1, 1, 1, 1))[:3]
            links.new(col.outputs['Color'], tint.inputs[0])
            links.new(tint.outputs[0], shader.inputs['Base Color'])
            shader.inputs['Roughness'].default_value, shader.inputs['Metallic'].default_value = pbr.get('roughnessFactor', 1), pbr.get('metallicFactor', 1)
            if m['name'].startswith('glow'):
                shader.inputs['Emission Color'].default_value = (*m.get('emissiveFactor', (0, 0, 0)), 1)
                shader.inputs['Emission Strength'].default_value = 2.4
            mats.append(mat)
        for i, prims in self.file.meshes.items():
            for p in prims:
                at = p['attributes']
                pos, nor, col = (self.file.read(at[k]) for k in ('POSITION', 'NORMAL', 'COLOR_0'))
                tri = self.file.read(p['indices']).reshape(-1, 3)
                mesh = bpy.data.meshes.new('m')
                mesh.from_pydata([(x, -z, y) for x, y, z in pos.tolist()], [], tri.tolist())
                mesh.materials.append(mats[p.get('material', 0)])
                layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
                layer.data.foreach_set('color', np.concatenate([col[:, :3], np.ones((len(col), 1))], 1).astype(np.float32).ravel())
                mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
                mesh.normals_split_custom_set_from_vertices([(x, -z, y) for x, y, z in nor.tolist()])
                o = bpy.data.objects.new(self.file.nodes[i]['name'], mesh)
                scene.collection.objects.link(o)
                self.parts.append((i, o))
        world = bpy.data.worlds.new('world')
        world.use_nodes = True
        self.sky = world.node_tree.nodes['Background']
        self.sky.inputs[0].default_value = (0.020, 0.017, 0.017, 1)
        scene.world = world
        self.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        self.camera.data.clip_start = 0.005
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        scene.render.engine = 'BLENDER_EEVEE'
        scene.view_settings.view_transform = 'AgX'

    def show(self, clip, t):
        turn = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        w = self.file.world(clip, t)
        for i, o in self.parts:
            o.matrix_world = turn @ Matrix(w[i].tolist()) @ turn.transposed()

    def lamp(self, at, color, energy, radius=0.08):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        o = bpy.data.objects.new('lamp', data)
        o.location = at
        self.scene.collection.objects.link(o)
        self.lamps.append(o)

    def corridor(self, k=1.0, light=1.0, floor='#4a3226'):
        """Warm lamps from in front and above, a cold one from behind; k is the size of the sitter."""
        self.lamp((1.3 * k, -2.4 * k, 1.8 * k), '#ffbf85', 150 * k * k * light, 0.08 * k)
        self.lamp((-1.8 * k, -1.6 * k, 2.1 * k), '#ffb878', 95 * k * k * light, 0.08 * k)
        self.lamp((-0.9 * k, 2.2 * k, 2.2 * k), '#8fa4ff', 90 * k * k * light, 0.2 * k)
        if floor:
            self.solid((0, 0, -0.012 * k), (60 * k, 60 * k, 0.02 * k), floor)

    def solid(self, middle, size, color, rough=0.8):
        mat = bpy.data.materials.new('set')
        mat.use_nodes = True
        s = mat.node_tree.nodes['Principled BSDF']
        s.inputs['Base Color'].default_value, s.inputs['Roughness'].default_value = (*srgb(color), 1), rough
        self.set.append(box('set', mat, size, middle))

    def dark(self, k):
        for o in self.lamps:
            o.data.energy *= k
        self.sky.inputs[0].default_value = (0.0022, 0.0021, 0.0026, 1)

    def shot(self, eye, look, lens, wide, high, samples=8):
        self.camera.location, self.camera.data.lens = eye, lens
        self.camera.rotation_euler = (V(look) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
        r = self.scene.render
        r.resolution_x, r.resolution_y = wide, high
        self.scene.eevee.taa_render_samples = samples
        path = os.path.join(tempfile.gettempdir(), f'_trade_{self.name}.png')
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        px = np.empty(wide * high * 4, np.float32)
        image.pixels.foreach_get(px)
        bpy.data.images.remove(image)
        os.remove(path)
        px = px.reshape(high, wide, 4)
        px[:1], px[:, :1] = 0.0, 0.0
        px[:, :, 3] = 1
        return px

    def strip(self, clip, seconds, eye, look, lens, wide=320, high=260, n=8, loop=False, when=None):
        out = []
        for i in range(n):
            t = when[i] if when else seconds * i / (n if loop else n - 1)
            self.show(clip, t)
            out.append(self.shot(eye, look, lens, wide, high, 6))
        return out

    def save(self, rows, label):
        px = np.concatenate([np.concatenate(row, axis=1) for row in rows[::-1]], axis=0)
        out = bpy.data.images.new(label, px.shape[1], px.shape[0])
        out.pixels.foreach_set(px.astype(np.float32).ravel())
        out.filepath_raw = os.path.join(PICTURES, f'{label}.png')
        out.file_format = 'PNG'
        out.save()
        bpy.data.images.remove(out)
        print('PICTURE', f'{label}.png', flush=True)


def wanted():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['make', 'check', 'pictures']
