"""Cloth over a knee: the skirt of the explorer's coat gives way where a thigh or a knee would come through it.

The skirt is one rigid part, and in a deep crouch, a step or a reach the legs went straight through its front. Here it
gets four shapes (morph targets: front left and front right, each high and low), and each clip (but the DEEP ones) gets
the weights that move them just far enough, worked out from the finished file itself. Node names, clips and lengths stay
as they are.

    blender --background --factory-startup --python blender/drape.py -- <explorer.glb> [report]

explorer_gestures.py calls drape() at the end of its build, after the file has been made slim.
"""
import json
import os
import struct
import sys

import numpy as np

AMPLITUDE = 0.25                        # metres that a weight of 1 moves the cloth
MOST = 0.18                             # and never further than this: a coat, not a balloon
ALONG_HEM = np.array((-70, -55, -40, -25, -10, 0, 10, 25, 40, 55, 70.0))        # where that is watched, near the hem
# degrees from the front (+ towards +x), metres below the waist from where the cloth hangs out in full
SHAPES = ((-40, 0.15), (40, 0.15), (-40, 0.29), (40, 0.29))
SPREAD, OUTWARD = 82, 60                # degrees where a shape has faded out: toward the front, and toward the side,
                                        # where the hands and the lantern hang and the cloth must not reach for them
# In these the knees come up to the waist. A coat that tried to follow would swell into a ball with holes in it: they
# keep their coat as it was (a knee parts it at the front for a moment).
DEEP = ('fall', 'help', 'getup', 'pickup')
MARGIN = 0.017                          # the cloth stays this far outside a leg (its faces are flat between corners)
HEM = 0.344                             # metres below the waist: further down a leg may show, it is under the hem
FPS = 60
LOOPS = ('idle', 'walk', 'run', 'sneak', 'crouch', 'scared', 'downed', 'hide_shiver')
LEGS = ('leftLeg', 'rightLeg', 'leftShin', 'rightShin')
HELD = ('leftForearm', 'rightForearm', 'lantern')       # hands and what they carry: the cloth stops at them


class File:
    def __init__(self, path):
        data = open(path, 'rb').read()
        size = struct.unpack_from('<I', data, 12)[0]
        self.path, self.doc, self.bin = path, json.loads(data[20:20 + size]), bytearray(data[28 + size:])
        self.nodes = self.doc['nodes']
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        self.named = {n.get('name'): i for i, n in enumerate(self.nodes)}

    def read(self, i):
        a = self.doc['accessors'][i]
        v = self.doc['bufferViews'][a['bufferView']]
        kind = {5126: np.float32, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5120: np.int8}[a['componentType']]
        wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        item = np.dtype(kind).itemsize * wide
        stride = v.get('byteStride', item)
        raw = np.frombuffer(bytes(self.bin[start:start + stride * (a['count'] - 1) + item]), np.uint8)
        rows = np.stack([raw[k * stride:k * stride + item] for k in range(a['count'])]) if stride != item else raw.reshape(a['count'], item)
        out = rows.copy().view(kind).reshape(a['count'], wide)
        if a.get('normalized'):
            return np.maximum(out / {np.int16: 32767.0, np.uint16: 65535.0, np.uint8: 255.0, np.int8: 127.0}[kind], -1)
        return out

    def view(self, raw, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(raw), **({'target': target} if target else {})})
        self.bin += raw
        return len(self.doc['bufferViews']) - 1

    def add(self, accessor):
        self.doc['accessors'].append(accessor)
        return len(self.doc['accessors']) - 1

    def sparse(self, values, keep):
        """A morph target's accessor that stores only the vertices that move."""
        at = np.flatnonzero(keep)
        if not len(at):
            at = np.array([0])
        data = values[at].astype(np.float32)
        full = np.zeros_like(values, dtype=np.float32)
        full[at] = data
        return self.add({'componentType': 5126, 'count': len(values), 'type': 'VEC3', 'min': [float(x) for x in full.min(0)], 'max': [float(x) for x in full.max(0)],
                         'sparse': {'count': len(at), 'indices': {'bufferView': self.view(at.astype(np.uint16).tobytes()), 'componentType': 5123},
                                    'values': {'bufferView': self.view(data.tobytes())}}})

    def save(self):
        self.doc['buffers'] = [{'byteLength': len(self.bin)}]
        text = json.dumps(self.doc, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        blob = bytes(self.bin) + b'\0' * (-len(self.bin) % 4)
        with open(self.path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)

    # ---- the pose of a clip at a moment, the way three.js blends its keys
    def clip(self, anim):
        out = {}
        for c in anim['channels']:
            s = anim['samplers'][c['sampler']]
            if c['target']['path'] != 'weights':
                out[c['target']['node'], c['target']['path']] = (self.read(s['input'])[:, 0].astype(float), self.read(s['output']).astype(float))
        return out

    def matrices(self, clip, t):
        rest = {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}
        done = {}

        def local(i):
            part = {}
            for path, still in rest.items():
                if (i, path) in clip:
                    times, values = clip[i, path]
                    k = int(np.clip(np.searchsorted(times, t, 'right') - 1, 0, max(0, len(times) - 1)))
                    j = min(k + 1, len(times) - 1)
                    f = 0.0 if j == k else float(np.clip((t - times[k]) / (times[j] - times[k]), 0, 1))
                    a, b = values[k], values[j]
                    if path == 'rotation':
                        b = b if a @ b >= 0 else -b
                    v = a * (1 - f) + b * f
                    part[path] = v / np.linalg.norm(v) if path == 'rotation' else v
                else:
                    part[path] = np.array(self.nodes[i].get(path, still), float)
            x, y, z, w = part['rotation']
            m = np.eye(4)
            m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * part['scale']
            m[:3, 3] = part['translation']
            return m

        def world(i):
            if i not in done:
                done[i] = world(self.parent[i]) @ local(i) if i in self.parent else local(i)
            return done[i]
        return world


def window(theta, centre):
    d = (theta - centre + 180) % 360 - 180
    wide = np.where(d * centre > 0, OUTWARD, SPREAD)
    return np.cos(np.pi / 2 * np.minimum(np.abs(d) / wide, 1)) ** 2


def reach_down(y, low):
    s = np.clip(-y / low, 0, 1)
    return s * s * (3 - 2 * s)


def basis(theta, y):
    """How far (metres) each shape moves the cloth at these places, per unit of weight."""
    return np.stack([AMPLITUDE * window(theta, c) * reach_down(y, low) for c, low in SHAPES], 1)


def profile(tris, heights, angles):
    """The skirt's outer surface: how far from its axis it reaches, per height and angle; -1 where there is none."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    low, high = tris[:, :, 1].min(1), tris[:, :, 1].max(1)
    ways = np.stack([np.sin(angles), np.zeros_like(angles), np.cos(angles)], 1)
    out = np.full((len(heights), len(angles)), -1.0)
    for h, y in enumerate(heights):
        near = (low <= y) & (high >= y)
        if not near.any():
            continue
        v0, e1, e2 = a[near], b[near] - a[near], c[near] - a[near]
        origin = np.array((0.0, y, 0.0))
        p = np.cross(ways[:, None, :], e2[None, :, :])                  # Moeller-Trumbore, all rays against all near triangles
        det = (e1[None] * p).sum(2)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = origin - v0
        u = (s[None] * p).sum(2) * inv
        q = np.cross(s, e1)
        v = (ways[:, None, :] * q[None]).sum(2) * inv
        t = (e2 * q).sum(1)[None] * inv
        hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)
        out[h] = np.where(hit, t, -1).max(1)
    return out


def under(w, C, cap):
    """Holds the cloth back where a hand or the lantern is: it must not be pushed through them."""
    if not len(cap):
        return w
    norm = (C * C).sum(1)
    for _ in range(200):
        over = C @ w - cap
        p = int(over.argmax())
        if over[p] < 0.002:
            break
        w = np.clip(w - C[p] * over[p] / max(norm[p], 1e-12), 0, 1)
    return w


def solve(B, need, C, cap):
    """Weights (0 to 1) that move the cloth at every place at least as far as needed, and no further than that takes,
    but never further than the hands and the lantern leave room for."""
    w = np.zeros(B.shape[1])
    if not len(need):
        return w
    norm = (B * B).sum(1)
    # a knee right up at the waist is out of reach: asking for it would only blow the coat up further down
    can = B.max(1) > 0.4 * AMPLITUDE
    B, need, norm = B[can], np.minimum(need[can], MOST), norm[can]
    if not len(need):
        return w
    for _ in range(400):
        short = need - B @ w
        p = int(short.argmax())
        if short[p] < 0.002:
            break
        step = B[p] * short[p] / norm[p]
        step[(w >= 1) & (step > 0)] = 0
        moved = under(np.clip(w + step, 0, 1), C, cap)
        if np.abs(moved - w).max() < 1e-4:
            need[p] = B[p] @ w                                          # it cannot be helped further
            continue
        w = moved
    need = np.minimum(need, B @ w)
    for _ in range(3):                                                  # take back what the others have made needless
        for k in range(len(w)):
            if w[k] <= 0:
                continue
            rest = B @ w - B[:, k] * w[k]
            uses = B[:, k] > 1e-6
            least = float(np.max((need[uses] - rest[uses]) / B[uses, k], initial=0.0))
            w[k] = min(w[k], max(0.0, least))
    return w


def smoothed(W, loop):
    """A little early and a little late, and no corners: the cloth is moved by the leg, it does not twitch."""
    n = len(W) - 1 if loop else len(W)
    core = W[:n]
    pad = 8
    ext = np.concatenate([core[-pad:], core, core[:pad]]) if loop else np.concatenate([np.repeat(core[:1], pad, 0), core, np.repeat(core[-1:], pad, 0)])
    big = np.stack([ext[max(0, i - 3):i + 4].max(0) for i in range(len(ext))])
    bell = np.exp(-0.5 * (np.arange(-5, 6) / 2.2) ** 2)
    bell /= bell.sum()
    soft = np.stack([np.convolve(big[:, k], bell, 'same') for k in range(W.shape[1])], 1)
    out = soft[pad:pad + n]
    if loop:
        out = np.concatenate([out, out[:1]])
    else:                                                               # as it was asked at both ends: the neighbours start there
        for i in range(min(8, len(out))):
            s = i / 8
            out[i] = out[i] * s + W[i] * (1 - s)
            out[-1 - i] = out[-1 - i] * s + W[-1 - i] * (1 - s)
    return np.clip(out, 0, 1)


def thin(times, values, limit):
    """Takes out keys that lie on a line between their neighbours."""
    keep, stack = {0, len(times) - 1}, [(0, len(times) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        k = ((times[a:b + 1] - times[a]) / (times[b] - times[a]))[:, None]
        gap = np.abs(values[a:b + 1] - (values[a] * (1 - k) + values[b] * k)).max(1)
        m = int(gap.argmax())
        if gap[m] > limit:
            keep.add(a + m)
            stack += [(a, a + m), (a + m, b)]
    return sorted(keep)


def normals(points, tris):
    n = np.zeros_like(points)
    face = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
    for k in range(3):
        np.add.at(n, tris[:, k], face)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def drape(path, report=False):
    g = File(path)
    skirt = g.named['skirt']
    holder = next(c for c in g.nodes[skirt]['children'] if 'mesh' in g.nodes[c])
    mesh = g.doc['meshes'][g.nodes[holder]['mesh']]
    assert not any('targets' in p for p in mesh['primitives']), 'this file is draped already: build it anew'
    prims = [(p, g.read(p['attributes']['POSITION']).astype(float), g.read(p['attributes']['NORMAL']).astype(float), g.read(p['indices']).reshape(-1, 3).astype(int)) for p in mesh['primitives']]
    tris = np.concatenate([points[t] for _, points, _, t in prims])
    heights = -0.40 + 0.42 * (np.arange(126) + 0.5) / 126
    angles = (np.arange(144) + 0.5) / 144 * 2 * np.pi
    reach = profile(tris, heights, angles)

    def skin(primitive):
        """The corners, and the middles of edges and faces too: a flat face can cut through cloth between its corners."""
        points = g.read(primitive['attributes']['POSITION']).astype(float)
        a, b, c = (points[g.read(primitive['indices']).reshape(-1, 3).astype(int)[:, k]] for k in range(3))
        return np.concatenate([points, (a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3])

    def meshes_of(names):
        return [(c, np.concatenate([skin(p) for p in g.doc['meshes'][g.nodes[c]['mesh']]['primitives']]))
                for name in names for c in g.nodes[g.named[name]]['children'] if 'mesh' in g.nodes[c]]
    legs, held = meshes_of(LEGS), meshes_of(HELD)

    def around(world, meshes):
        """Points of these meshes beside the skirt: angle, height, distance from its axis, and where its cloth is there."""
        inverse = np.linalg.inv(world(holder))
        spots = []
        for node, points in meshes:
            m = inverse @ world(node)
            spots.append(points @ m[:3, :3].T + m[:3, 3])
        p = np.concatenate(spots)
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        keep = (y > -HEM) & (y < 0.0)
        x, y, z = x[keep], y[keep], z[keep]
        rho, theta = np.hypot(x, z), np.arctan2(x, z) % (2 * np.pi)
        h = np.clip(((y + 0.40) / 0.42 * 126).astype(int), 0, 125)
        a = (theta / (2 * np.pi) * 144).astype(int) % 144
        return np.degrees(theta), y, rho, reach[h, a]

    def legs_at(world):
        theta, y, rho, r = around(world, legs)
        keep = (r > 0) & (rho - r + MARGIN > 0)
        theta2, y2, rho2, r2 = around(world, held)
        stop = (r2 > 0) & (rho2 < r2 + MOST) & (rho2 > r2 - 0.04)               # just outside the cloth: it may not pass them
        C = basis(theta2[stop], y2[stop])
        cap = np.maximum(rho2[stop] - r2[stop] - 0.006, 0.012)
        near = (C * C).sum(1) > 1e-6
        C = np.concatenate([C[near], basis(ALONG_HEM, np.full(len(ALONG_HEM), -HEM))])
        cap = np.concatenate([cap[near], np.full(len(ALONG_HEM), MOST)])
        return basis(theta[keep], y[keep]), rho[keep] - r[keep] + MARGIN, C, cap

    plans, lines = [], []
    for anim in g.doc['animations']:
        name = anim['name']
        if name in DEEP:
            continue
        clip = g.clip(anim)
        length = max(float(t[-1]) for t, _ in clip.values())
        n = max(2, int(round(length * FPS)))
        times = np.array([length * i / n for i in range(n + 1)])
        W = np.zeros((n + 1, len(SHAPES)))
        seen = []
        for i, t in enumerate(times):
            B, need, C, cap = legs_at(g.matrices(clip, min(t, length - 1e-6)))
            W[i] = solve(B, need, C, cap)
            seen.append((B, need, C, cap))
        if name in LOOPS:
            W[-1] = W[0]
        S = smoothed(W, name in LOOPS)
        for i, (_, _, C, cap) in enumerate(seen):                       # the smoothing must not push it into a hand either
            S[i] = under(S[i], C, cap)
        if name in LOOPS:
            S[-1] = S[0]
        before = max((float(need.max()) - MARGIN for _, need, _, _ in seen if len(need)), default=0.0)
        after = max((float((need - B @ S[i]).max()) - MARGIN for i, (B, need, _, _) in enumerate(seen) if len(need)), default=0.0)
        out_before = np.mean([int((need > MARGIN + 0.005).sum()) for _, need, _, _ in seen])
        out_after = np.mean([int((need - B @ S[i] > MARGIN + 0.005).sum()) if len(need) else 0 for i, (B, need, _, _) in enumerate(seen)])
        lines.append(f'DRAPE {name:12} legs came out {max(0, before) * 100:5.1f} cm ({out_before:5.1f} points), now {max(0, after) * 100:5.1f} cm ({out_after:5.1f} points); shapes up to ' + ' '.join(f'{v:.2f}' for v in S.max(0)))
        if S.max() > 0.01:
            plans.append((anim, times, S))

    for p, points, normal, tri in prims:
        x, y, z = points[:, 0], points[:, 1], points[:, 2]
        rho = np.maximum(np.hypot(x, z), 1e-9)
        theta = np.degrees(np.arctan2(x, z))
        move = basis(theta, y)                                          # (vertices, shapes)
        out = np.stack([x / rho, np.zeros_like(x), z / rho], 1)
        base = normals(points, tri)
        targets = []
        for k in range(len(SHAPES)):
            delta = out * move[:, k:k + 1]
            turned = normal + (normals(points + delta, tri) - base)
            turned /= np.maximum(np.linalg.norm(turned, axis=1, keepdims=True), 1e-12)
            moved = np.abs(delta).max(1) > 0.0004
            targets.append({'POSITION': g.sparse(delta, moved), 'NORMAL': g.sparse(turned - normal, np.abs(turned - normal).max(1) > 0.01)})
        p['targets'] = targets
    mesh['weights'] = [0.0] * len(SHAPES)

    keys = 0
    for anim, times, S in plans:
        kept = thin(times, S, 0.008)
        keys += len(kept)
        t = times[kept].astype(np.float32)
        a = g.add({'bufferView': g.view(t.tobytes()), 'componentType': 5126, 'count': len(t), 'type': 'SCALAR', 'min': [float(t[0])], 'max': [round(float(t[-1]), 6)]})
        w = np.round(S[kept] * 255).astype(np.uint8).reshape(-1)
        b = g.add({'bufferView': g.view(w.tobytes()), 'componentType': 5121, 'normalized': True, 'count': len(w), 'type': 'SCALAR'})
        anim['samplers'].append({'input': a, 'output': b})
        anim['channels'].append({'sampler': len(anim['samplers']) - 1, 'target': {'node': holder, 'path': 'weights'}})
    was = os.path.getsize(path)
    g.save()
    for line in lines if report else []:
        print(line)
    print(f'DRAPED {len(plans)} clips with {keys} keys, {was // 1024} KB to {os.path.getsize(path) // 1024} KB')


if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    drape(words[0], 'report' in words)
