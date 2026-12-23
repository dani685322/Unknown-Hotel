"""Makes the .glb of a creature smaller without changing what you see (used by rosace.py and clatter.py).

Equal corners are stored once, keys that lie on the line between their neighbours go, equal time lines are shared and
turns are stored as 16-bit numbers. Plain glTF 2.0: no extensions, so three.js r128 reads it as before.
"""
import json
import os
import struct

import numpy as np

KINDS = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5122: np.int16}
CODES = {v: k for k, v in KINDS.items()}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def slim(path, exact=(), turn_limit=0.0025, move_limit=0.0015, limits=None, small_colors=False, slack=None):
    """`exact`: beginnings of node names whose keys are all kept (wheels: between two keys they turn far).
    `limits`: {clip: (turn_limit, move_limit)} for clips that need their own. `small_colors`: 8 bits a channel instead of 16.
    `slack`: {node: factor} for things that swing anyway, where a wider limit is never seen."""
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]

    def read(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        n = WIDTH[a['type']]
        kind = np.dtype(KINDS[a['componentType']])
        assert v.get('byteStride', n * kind.itemsize) == n * kind.itemsize
        return np.frombuffer(blob, kind, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    accessors, heaps = [], {}

    def store(values, kind, heap, **extra):
        """Equal data is stored once; everything of one sort lies in one view."""
        raw = values.tobytes()
        bytes_, seen = heaps.setdefault(heap, (bytearray(), {}))
        key = raw, kind, str(values.dtype)
        if key not in seen:
            bytes_.extend(b'\0' * (-len(bytes_) % 4))
            accessors.append({'bufferView': heap, 'byteOffset': len(bytes_), 'componentType': CODES[values.dtype.type], 'count': len(values), 'type': kind, **extra})
            bytes_.extend(raw)
            seen[key] = len(accessors) - 1
        return seen[key]
    before = after = 0
    for m in doc['meshes']:
        for p in m['primitives']:
            names = list(p['attributes'])
            lanes = {n: read(p['attributes'][n]) for n in names}
            order = read(p['indices']).ravel().astype(np.int64)
            loose = [np.round(v * (4000 if n == 'POSITION' else 60 if n == 'NORMAL' else 120 if v.dtype.kind == 'f' else 120 / np.iinfo(v.dtype).max)).astype(np.int64) for n, v in lanes.items()]
            _, first, back = np.unique(np.concatenate(loose, axis=1), axis=0, return_index=True, return_inverse=True)
            before += len(back)
            back = np.asarray(back).ravel()
            order = back[order].reshape(-1, 3)
            order = order[(order[:, 0] != order[:, 1]) & (order[:, 1] != order[:, 2]) & (order[:, 0] != order[:, 2])]
            used, order = np.unique(order.ravel(), return_inverse=True)  # corners in the order in which they are needed
            first = first[used]
            after += len(first)
            for n in names:
                v = lanes[n][first]
                if n == 'POSITION':
                    p['attributes'][n] = store(v, 'VEC3', 'shape', min=[float(x) for x in v.min(0)], max=[float(x) for x in v.max(0)])
                elif n == 'NORMAL':
                    p['attributes'][n] = store((v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)).astype(np.float32), 'VEC3', 'shape')
                else:
                    if v.dtype.kind == 'f':
                        v = np.round(np.clip(v, 0, 1) * 255).astype(np.uint8) if small_colors else np.round(np.clip(v, 0, 1) * 65535).astype(np.uint16)
                    elif small_colors and v.dtype == np.uint16:
                        v = np.round(v / 65535 * 255).astype(np.uint8)
                    if v.shape[1] == 3:
                        v = np.concatenate([v, np.full((len(v), 1), np.iinfo(v.dtype).max, v.dtype)], 1)
                    p['attributes'][n] = store(v.copy(), 'VEC4', 'shape', normalized=True)
            order = np.asarray(order).ravel()
            p['indices'] = store(order.astype(np.uint16 if order.max() < 65535 else np.uint32), 'SCALAR', 'faces')
    keys = kept = 0
    for anim in doc['animations']:
        turn_most, move_most = (limits or {}).get(anim['name'], (turn_limit, move_limit))
        groups = {}
        for c in anim['channels']:
            groups.setdefault(c['target']['node'], []).append(c)
        channels, samplers = [], []
        for owner, group in groups.items():
            for c in group:
                s = anim['samplers'][c['sampler']]
                t, v = read(s['input'])[:, 0].astype(np.float64), read(s['output']).astype(np.float64)
                turn = v.shape[1] == 4
                if turn:
                    for i in range(1, len(v)):
                        if v[i] @ v[i - 1] < 0:
                            v[i] = -v[i]
                keep, limit = {0, len(t) - 1}, turn_most if turn else move_most
                limit *= (slack or {}).get(doc['nodes'][owner]['name'], 1)
                if doc['nodes'][owner]['name'].startswith(tuple(exact)) and turn:
                    keep |= set(range(len(t)))
                stack = [(0, len(t) - 1)]
                while stack:
                    a, b = stack.pop()
                    if b - a < 2:
                        continue
                    k = ((t[a:b + 1] - t[a]) / (t[b] - t[a]))[:, None]
                    line = v[a] * (1 - k) + v[b] * k
                    if turn:  # three.js turns along the arc
                        line /= np.maximum(np.linalg.norm(line, axis=1, keepdims=True), 1e-9)
                        angle = np.arccos(np.clip(abs(v[a] @ v[b]), 0, 1))
                        gap = np.abs(v[a:b + 1] - line).max(1) + (angle > 0.6) * 1.0 * (k[:, 0] * (1 - k[:, 0]))
                    else:
                        gap = np.abs(v[a:b + 1] - line).max(1)
                    m = int(gap[1:-1].argmax()) + 1
                    if gap[m] > limit:
                        keep.add(a + m)
                        stack += [(a, a + m), (a + m, b)]
                order = sorted(keep)
                keys, kept = keys + len(t), kept + len(order)
                t, v = t[order].astype(np.float32)[:, None], v[order]
                samplers.append({'input': store(t, 'SCALAR', 'times', min=[float(t.min())], max=[float(t.max())]),
                                 'output': store(np.round(np.clip(v, -1, 1) * 32767).astype(np.int16), 'VEC4', 'turns', normalized=True) if turn else store(v.astype(np.float32), 'VEC3', 'moves')})
                channels.append({'sampler': len(samplers) - 1, 'target': c['target']})
        anim['channels'], anim['samplers'] = channels, samplers
    names = list(heaps)
    views, out = [], bytearray()
    for h in names:
        out.extend(b'\0' * (-len(out) % 4))
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(heaps[h][0]), **({'target': 34963} if h == 'faces' else {'target': 34962} if h == 'shape' else {})})
        out.extend(heaps[h][0])
    # corner data of different width shares one view, so each sort needs a view of its own stride
    for a in accessors:
        a['bufferView'] = names.index(a['bufferView'])
    doc['accessors'], doc['bufferViews'] = accessors, views
    split = {}
    for a in accessors:  # positions, normals and colours: a view per width (12 or 8 bytes)
        v = views[a['bufferView']]
        if v.get('target') == 34962:
            wide = WIDTH[a['type']] * np.dtype(KINDS[a['componentType']]).itemsize
            split.setdefault(wide, []).append(a)
    new_views = [v for v in views if v.get('target') != 34962]
    moved = {id(v): i for i, v in enumerate(new_views)}
    shape = bytes(heaps['shape'][0])
    tail = bytearray()
    for a in accessors:
        v = views[a['bufferView']]
        if v.get('target') != 34962:
            a['bufferView'] = moved[id(v)]
    rest = bytearray()
    for v in new_views:
        rest.extend(b'\0' * (-len(rest) % 4))
        raw = out[v['byteOffset']:v['byteOffset'] + v['byteLength']]
        v['byteOffset'] = len(rest)
        rest.extend(raw)
    for wide, group in split.items():
        tail = bytearray()
        for a in group:
            n = a['count'] * wide
            raw = shape[a['byteOffset']:a['byteOffset'] + n]
            a['byteOffset'], a['bufferView'] = len(tail), len(new_views)
            tail.extend(raw)
        rest.extend(b'\0' * (-len(rest) % 4))
        new_views.append({'buffer': 0, 'byteOffset': len(rest), 'byteLength': len(tail), 'byteStride': wide, 'target': 34962})
        rest.extend(tail)
    rest.extend(b'\0' * (-len(rest) % 4))
    doc['bufferViews'], doc['buffers'] = new_views, [{'byteLength': len(rest)}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(rest)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(rest), b'BIN\0') + bytes(rest))
    print(f'SLIM corners {before} to {after}, keys {keys} to {kept}, {len(data) // 1024} KB to {os.path.getsize(path) // 1024} KB')


def look(path, loops=()):
    """Reads the finished file back: parts, clips, seams of the loops."""
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]

    def read(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        n = WIDTH[a['type']]
        out = np.frombuffer(blob, KINDS[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
        return out / 32767 if out.dtype == np.int16 else out
    prims = [p for m in doc['meshes'] for p in m['primitives']]
    tris = sum(doc['accessors'][p['indices']]['count'] // 3 for p in prims)
    print(f'CHECK {os.path.basename(path)}: {tris} triangles, {len(doc["meshes"])} meshes, {len(prims)} draw calls, {len(data) / 1024:.0f} KB, materials {[m["name"] for m in doc["materials"]]}')
    print('CHECK nodes', [n['name'] for n in doc['nodes'] if 'mesh' not in n])
    print('CHECK parts', {n['name']: sum(doc['accessors'][p['indices']]['count'] // 3 for p in doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes'] if 'mesh' in n})
    for a in doc['animations']:
        long = max(float(read(s['input']).max()) for s in a['samplers'])
        gap = 0.0
        for s in a['samplers']:
            v = read(s['output'])
            d = np.abs(v[0] - v[-1]).max()
            gap = max(gap, min(d, np.abs(v[0] + v[-1]).max()) if v.shape[1] == 4 else d)
        print(f'CHECK clip {a["name"]}: {long:.3f} s, {len(a["channels"])} channels' + (f', largest seam {gap:.5f}' if a['name'] in loops else ''))
    words = [w for w in (b'Users', b'Desktop', b'AppData', b':\\', b':/') if w.lower() in data[20:20 + size].lower()]
    print('CHECK folder names inside:', words or 'none', '| extensions:', doc.get('extensionsUsed', 'none'), '| asset', doc['asset'])
