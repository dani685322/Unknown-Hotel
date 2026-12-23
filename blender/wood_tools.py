"""Wood that reads as wood with vertex colours only: grain along the board, worn edges, dirt in the corners, dust on top.

Used by furniture_wood.py, furniture_live.py, furniture_decor.py and furniture_more.py. Everything here works in Blender's
axes. The real material is white; the whole colour lies in the corners of the mesh, so an edge can be lighter than its board
(numbers above 1 are cut off in a .glb).
"""
import json
import struct

from hotel_kit import *

# middle, light (rubbed edges, new wood), dark (grain lines, old polish, dirt)
WOODS = {
    'walnut': ('#6f4c36', '#b88f65', '#2b1c15'),
    'walnut_dark': ('#47301f', '#96704f', '#1c110c'),
    'mahogany': ('#713a28', '#c08458', '#2b130d'),
    'mahogany_dark': ('#46231a', '#925c40', '#190a07'),
    'oak': ('#674a33', '#ab855c', '#281b13'),
    'oak_dark': ('#402d1f', '#876746', '#180f0a'),
    'old': ('#6a4e36', '#9c7d59', '#261a12'),
    'raw': ('#a98459', '#d8b98c', '#6b4d32'),
    'gilt': ('#94713c', '#dcb871', '#3a2415'),   # old gilding, worn to the wood in the hollows
    'black': ('#2b1f1a', '#6e5441', '#0e0907'),
}
WOODS = {name: tuple(srgb(c) for c in three) for name, three in WOODS.items()}
DUST = srgb('#8b8070')


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def grainy(kind, t):
    """t = -1 the darkest line of the grain, 0 the board, 1 rubbed bare."""
    middle, light, dark = WOODS[kind]
    return mix(middle, light, min(1, t)) if t > 0 else mix(middle, dark, min(1, -t))


def colour(obj, values):
    """Sets the colours of all corners at once: a list of (r, g, b)."""
    paint(obj)
    obj.data.color_attributes['Col'].data.foreach_set('color', [q for c in values for q in (*c, 1.0)])
    obj['aged'] = 1
    return obj


def curvature(obj):
    """For every corner the sharpest edge that meets there, in radians: above 0 it stands out, below 0 it is a hollow."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=3e-5)
    bm.normal_update()
    seen = {}
    for v in bm.verts:
        angles = [e.calc_face_angle_signed(0) for e in v.link_edges if len(e.link_faces) == 2]
        seen[tuple(round(c, 4) for c in v.co)] = max(angles, key=abs) if angles else 0.0
    bm.free()
    return [seen.get(tuple(round(c, 4) for c in v.co), 0.0) for v in obj.data.vertices]


def age(obj, kind, along=2, wear=1.0, dust=0.45, front=None):
    """Colours a carved or turned piece: grain along an axis (0 x, 1 y, 2 z), light where hands and dusters rub, dark in the hollows."""
    off = Vector((random.random() * 40, random.random() * 40, random.random() * 40))
    fine, wide = [26.0] * 3, [8.0] * 3
    fine[along], wide[along] = 1.6, 0.9
    front = Vector(front) if front else None
    out = []
    for v, bend in zip(obj.data.vertices, curvature(obj)):
        p, n = v.co, v.normal
        t = 0.95 * noise.noise(Vector((p.x * fine[0], p.y * fine[1], p.z * fine[2])) + off) + 0.55 * noise.noise(Vector((p.x * wide[0], p.y * wide[1], p.z * wide[2])) + off)
        patch = 0.55 + 0.75 * noise.noise(p * 5.0 + off)
        if bend > 0:
            t += max(0, min(1, (bend - 0.62) / 0.75)) * 0.70 * wear * max(0.15, patch + 0.25) - 0.10   # the facets of a turned leg are no edges
        else:
            t -= min(1, -bend / 1.0) * 0.75
        if front is not None:
            t += 0.35 * wear * (max(0, n.dot(front)) - 0.45)
        c = grainy(kind, t)
        if n.z > 0.75 and dust:
            c = mix(c, DUST, dust * min(1, 0.5 + 0.8 * abs(noise.noise(p * 6 + off))))
        out.append(c)
    return colour(obj, out)


def strips_of(count, low, high, uneven=0.5):
    """Cuts of uneven width: no two growth rings are the same."""
    sizes = [random.uniform(1 - uneven, 1 + uneven) for _ in range(count)]
    out, at = [low], low
    for s in sizes:
        at += (high - low) * s / sum(sizes)
        out.append(at)
    out[-1] = high
    return out


def lines_of(count, edge=-0.45):
    """The tone of each grain line across a board: neighbours differ, the edges are dirty."""
    out, last = [], random.choice((-1, 1))
    for k in range(count + 1):
        last = -last if random.random() < 0.75 else last
        out.append(last * random.uniform(0.18, 0.62) - 0.08)
    out[0], out[-1] = edge * random.uniform(0.5, 1.2), edge * random.uniform(0.5, 1.2)
    return out


def brassy(obj, bright=(0.84, 0.53, 0.15), old=(0.27, 0.155, 0.05), green=(0.13, 0.145, 0.075)):
    """Handled brass: bright where it is touched, brown in the hollows, a breath of green where nobody rubs."""
    off = Vector((random.random() * 40, random.random() * 40, 3))
    out = []
    for v, bend in zip(obj.data.vertices, curvature(obj)):
        t = 0.52 + 0.75 * noise.noise(v.co * 24 + off) + (min(1, bend) * 0.40 if bend > 0 else max(-1, bend) * 0.55)
        c = mix(old, bright, max(0, min(1, t)))
        if t < 0.25:
            c = mix(c, green, 0.35)
        out.append(c)
    return colour(obj, out)


def pack(path):
    """Makes a still .glb smaller without changing what you see: equal corners once, colours as bytes. Plain glTF 2.0, no extensions."""
    kinds = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}
    wide = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]

    def read(i):
        a = doc['accessors'][i]
        v, n = doc['bufferViews'][a['bufferView']], wide[a['type']]
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    accessors, heaps = [], {'shape': bytearray(), 'colour': bytearray(), 'faces': bytearray()}

    def store(values, heap, code, kind, **extra):
        heaps[heap].extend(b'\0' * (-len(heaps[heap]) % 4))
        accessors.append({'bufferView': heap, 'byteOffset': len(heaps[heap]), 'componentType': code, 'count': len(values), 'type': kind, **extra})
        heaps[heap].extend(values.tobytes())
        return len(accessors) - 1
    before = after = 0
    for m in doc['meshes']:
        for p in m['primitives']:
            at, look, tint = (read(p['attributes'][k]) for k in ('POSITION', 'NORMAL', 'COLOR_0'))
            top = 1.0 if tint.dtype.kind == 'f' else np.iinfo(tint.dtype).max
            tint = np.round(np.clip(tint[:, :3] / top, 0, 1) * 255).astype(np.uint8)
            tint = np.concatenate([tint, np.full((len(tint), 1), 255, np.uint8)], 1)
            order = read(p['indices']).ravel().astype(np.int64)
            rows = np.concatenate([np.round(at * 8000).astype(np.int64), np.round(look * 60).astype(np.int64), tint.astype(np.int64)], 1)
            _, first, back = np.unique(rows, axis=0, return_index=True, return_inverse=True)
            before += len(at)
            tri = np.asarray(back).ravel()[order].reshape(-1, 3)
            tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
            used, tri = np.unique(tri.ravel(), return_inverse=True)
            first, tri = first[used], np.asarray(tri).ravel()
            after += len(first)
            q = at[first]
            p['attributes'] = {'POSITION': store(q, 'shape', 5126, 'VEC3', min=[float(x) for x in q.min(0)], max=[float(x) for x in q.max(0)]), 'NORMAL': store(look[first], 'shape', 5126, 'VEC3'), 'COLOR_0': store(tint[first], 'colour', 5121, 'VEC4', normalized=True)}
            p['indices'] = store(tri.astype(np.uint16), 'faces', 5123, 'SCALAR')
    views, out = [], bytearray()
    for name, target in (('shape', 34962), ('colour', 34962), ('faces', 34963)):
        out.extend(b'\0' * (-len(out) % 4))
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(heaps[name]), 'target': target, **({'byteStride': 12 if name == 'shape' else 4} if name != 'faces' else {})})
        out.extend(heaps[name])
    out.extend(b'\0' * (-len(out) % 4))
    for a in accessors:
        a['bufferView'] = ('shape', 'colour', 'faces').index(a['bufferView'])
    doc['accessors'], doc['bufferViews'], doc['buffers'] = accessors, views, [{'byteLength': len(out)}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(out)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
    print(f'PACK corners {before} to {after}, {len(data) // 1024} KB to {os.path.getsize(path) // 1024} KB')
