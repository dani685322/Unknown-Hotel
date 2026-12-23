"""Checks, pictures and the portrait of the Livery, all from the finished src/assets/creatures/livery.glb: what the game gets.

    blender --background --factory-startup --threads 3 --python blender/livery_preview.py -- check views march ring ...

Words: check, views, passage, sleeves, near, march, ring, knock, grab, banish, portrait.
"""
import json
import math
import os
import struct
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.normpath(os.path.join(HERE, '..', 'src', 'assets', 'creatures', 'livery.glb'))
FOLDER = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['check']
FPS = 30
LENGTHS = {'march': 0.8, 'ring': 3.0, 'knock': 1.6, 'grab': 0.85, 'banish': 1.4}


# ================================================================ the file, read the way three.js reads it
class File:
    def __init__(self, path):
        with open(path, 'rb') as f:
            data = f.read()
        size = struct.unpack_from('<I', data, 12)[0]
        self.bytes, self.doc, self.blob = len(data), json.loads(data[20:20 + size]), data[28 + size:]
        self.nodes = self.doc['nodes']
        self.index = {n['name']: i for i, n in enumerate(self.nodes)}
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        self.points, self.tris, self.calls = {}, {}, 0
        for i, n in enumerate(self.nodes):
            if 'mesh' in n:
                prims = self.doc['meshes'][n['mesh']]['primitives']
                self.calls += len(prims)
                self.points[i] = np.concatenate([self.read(p['attributes']['POSITION']) for p in prims])
                self.tris[n['name']] = sum(self.doc['accessors'][p['indices']]['count'] // 3 for p in prims)
        self.clips = {}
        for a in self.doc['animations']:
            self.clips[a['name']] = [(c['target']['node'], c['target']['path'], self.read(a['samplers'][c['sampler']]['input'])[:, 0], self.read(a['samplers'][c['sampler']]['output'])) for c in a['channels']]

    def read(self, i):
        a = self.doc['accessors'][i]
        v = self.doc['bufferViews'][a['bufferView']]
        kind = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5122: np.int16}[a['componentType']]
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        out = np.frombuffer(self.blob, kind, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
        return np.maximum(out / 32767.0, -1) if a.get('normalized') and kind is np.int16 else out

    def world(self, clip=None, t=0.0, change=None):
        """World matrices of all nodes at a moment of a clip, in game axes."""
        local = {}
        for i, n in enumerate(self.nodes):
            local[i] = {'translation': np.array(n.get('translation', (0, 0, 0)), float), 'rotation': np.array(n.get('rotation', (0, 0, 0, 1)), float), 'scale': np.array(n.get('scale', (1, 1, 1)), float)}
        for node, path, times, values in self.clips.get(clip, []):
            k = int(np.clip(np.searchsorted(times, t, 'right') - 1, 0, max(0, len(times) - 2)))
            if len(times) == 1:
                v = values[0]
            else:
                u = float(np.clip((t - times[k]) / (times[k + 1] - times[k]), 0, 1))
                a, b = values[k], values[k + 1]
                if path == 'rotation' and a @ b < 0:
                    b = -b
                v = a * (1 - u) + b * u
            local[node][path] = v / np.linalg.norm(v) if path == 'rotation' else v
        for name, s in (change or {}).items():
            local[self.index[name]]['scale'] = np.array(s, float)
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

    def cloud(self, *args, **more):
        w = self.world(*args, **more)
        return {self.nodes[i]['name'].replace('_mesh', ''): p @ w[i][:3, :3].T + w[i][:3, 3] for i, p in self.points.items()}


def check():
    g = File(FILE)
    print(f'FILE {g.bytes / 1024:.0f} KB, {sum(g.tris.values())} triangles, {g.calls} draw calls, {len(g.nodes)} nodes, points {sum(map(len, g.points.values()))}, materials', [m['name'] for m in g.doc['materials']])
    groups = {}
    for k, v in g.tris.items():
        groups[k.split('_')[0]] = groups.get(k.split('_')[0], 0) + v
    print('  triangles', groups)
    for need in ('root', 'body', 'head', 'clapper', 'sleeve_left', 'sleeve_right'):
        print('  node', need, 'yes' if need in g.index else 'MISSING', '<', g.nodes[g.parent[g.index[need]]]['name'] if need in g.index and g.index[need] in g.parent else '-')
    rest = g.world()
    at = lambda name, w=rest: np.round(w[g.index[name]][:3, 3], 3).tolist()
    print('  rest: head', at('head'), 'clapper', at('clapper'), 'sleeve_left', at('sleeve_left'), 'sleeve_right', at('sleeve_right'))
    chain, i = 0.0, g.index['head']
    while i is not None:
        chain += g.nodes[i].get('translation', [0, 0, 0])[1]
        i = g.parent.get(i)
    print(f'  height of head as the test adds it up: {chain:.3f}')
    for side in ('left', 'right'):
        p = g.points[g.index[f'sleeve_{side}_mesh']]
        print(f'  sleeve_{side} in its own axes: x {p[:, 0].min():.4f}..{p[:, 0].max():.4f}  y {p[:, 1].min():.3f}..{p[:, 1].max():.3f}  z {p[:, 2].min():.3f}..{p[:, 2].max():.3f}; keyed by a clip:', any(n == g.index[f'sleeve_{side}'] for c in g.clips.values() for n, *_ in c))
    c = {k: v for k, v in g.cloud().items()}
    everything = np.concatenate([v for k, v in c.items() if not k.startswith('sleeve')])
    print('  rest covers', [f'{a:.2f}..{b:.2f}' for a, b in zip(everything.min(0), everything.max(0))], 'without the two sleeves; top is', max(c, key=lambda k: c[k][:, 1].max()))
    for name, seconds in LENGTHS.items():
        clip = g.clips.get(name)
        if clip is None:
            print('  CLIP MISSING', name)
            continue
        ends = {round(float(t[-1]), 4) for _, _, t, _ in clip}
        begins = {round(float(t[0]), 4) for _, _, t, _ in clip}
        frames = round(seconds * 120)
        low, high, deepest, slide, touches = np.full(3, 9.0), np.full(3, -9.0), (9, '', 0), {}, {}
        before, lowest = None, (9, '', 0)
        for i in range(frames + 1):
            t = i / frames * seconds
            cloud = g.cloud(name, t)
            for k, p in cloud.items():
                if k.startswith('sleeve'):
                    lowest = min(lowest, (round(float(p[:, 1].min()), 3), k, round(t, 2)))
                    continue
                low, high = np.minimum(low, p.min(0)), np.maximum(high, p.max(0))
                if p[:, 1].min() < deepest[0]:
                    deepest = (round(float(p[:, 1].min()), 4), k, round(t, 3))
            if name in ('march', 'knock'):
                for k in cloud:
                    if not k.startswith('foot'):
                        continue
                    p = cloud[k]
                    down = p[:, 1] < 0.006
                    touches.setdefault(k, []).append(bool(down.any()))
                    if before is not None:
                        both = down & (before[k][:, 1] < 0.006)
                        if both.any():  # the ground runs towards +z... the body stands still, so the shoe has to go back (-z) at walking speed
                            speed = 5.2 / 0.8 if name == 'march' else 0
                            off = np.abs((p[both, 2] - before[k][both, 2]) * frames / seconds + speed)
                            slide.setdefault(k, []).append((float(np.median(off)), float(off.max()), round(t, 3)))
            before = cloud
        a, b = g.cloud(name, 0.0), g.cloud(name, seconds)
        seam = max(float(np.abs(a[k] - b[k]).max()) for k in a)
        print(f'  CLIP {name}: from {begins} to {ends} s, x {low[0]:.2f}..{high[0]:.2f} y {low[1]:.3f}..{high[1]:.2f} z {low[2]:.2f}..{high[2]:.2f}, deepest {deepest}, first to last picture {seam * 1000:.2f} mm; long sleeves lowest', lowest)
        if slide:
            worst = max((max(m for m, _, _ in v), k) for k, v in slide.items())
            print(f'     shoes on the floor: middle speed error, worst {worst[0]:.3f} m/s ({worst[1]}); mean of all {np.mean([m for v in slide.values() for m, _, _ in v]):.3f} m/s')
            drift = {k: 0.0 for k in slide}
            for k, v in slide.items():
                drift[k] = sum(m for m, _, _ in v) * seconds / frames * 100 / (1 if name == 'march' else 2)
            print(f'     all of that added up over one whole step: {max(drift.values()):.1f} cm at most')
            for k in ('foot_1l', 'foot_1r', 'foot_5l'):
                on = touches[k]
                starts = [round(i / frames * seconds, 3) for i in range(len(on)) if on[i] and not on[i - 1]]
                print(f'     {k} comes down at {starts}, stands {sum(on) / len(on):.2f} of the time')
        if name == 'grab':
            for t in (0.0, 0.13, 0.29, 0.4, 0.55, 0.7, 0.85):
                w = g.world(name, t)
                cl = g.cloud(name, t)['head']
                print(f'     {t:.2f} s: head', np.round(w[g.index['head']][:3, 3], 2).tolist(), 'clapper joint', np.round(w[g.index['clapper']][:3, 3], 2).tolist(), 'bell nearest to the camera z', round(float(cl[:, 2].max()), 2), 'ember', np.round(g.cloud(name, t)['clapper'].max(0), 2).tolist())
    # does anything jump between the end of a one-time clip and the march?
    for a, b in (('ring', 'march'),):
        p, q = g.cloud(a, LENGTHS[a]), g.cloud(b, 0)
        print(f'  {a} to {b}: largest way in the fade', max((round(float(np.abs(p[k] - q[k]).max()), 2), k) for k in p if not k.startswith('sleeve')))


# ================================================================ pictures
def srgb(value):
    c = [int(value.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class Stage:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = scene = bpy.context.scene
        scene.render.fps = FPS
        bpy.ops.import_scene.gltf(filepath=FILE)
        self.parts = {o.name: o for o in bpy.data.objects}
        for o in self.parts.values():
            if o.animation_data:
                o.animation_data.action = None
        for mat in bpy.data.materials:
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            shader = nodes.get('Principled BSDF')
            if not shader:
                continue
            if not shader.inputs['Base Color'].links and not mat.name.startswith('glow'):
                col = nodes.new('ShaderNodeVertexColor')
                col.layer_name = 'Color' if False else ''
                links.new(col.outputs['Color'], shader.inputs['Base Color'])
            if mat.name.startswith('glow'):
                shader.inputs['Emission Strength'].default_value = 2.4
        world = bpy.data.worlds.new('world')
        world.use_nodes = True
        self.sky = world.node_tree.nodes['Background']
        self.sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
        scene.world = world
        self.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        self.camera.data.clip_start = 0.02
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        scene.render.engine = 'CYCLES'  # on the processor: other Blenders are using the graphics card
        scene.cycles.device = 'CPU'
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 2
        scene.render.use_persistent_data = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 3
        scene.view_settings.view_transform = 'AgX'
        self.set = []
        self.lamps = []
        self.rest = {}

    def show(self, clip, t):
        first = 1
        for n in File(FILE).nodes if not self.rest else ():
            x, y, z = n.get('translation', (0, 0, 0))
            qx, qy, qz, qw = n.get('rotation', (0, 0, 0, 1))
            sx, sy, sz = n.get('scale', (1, 1, 1))
            self.rest[n['name']] = (x, -z, y), (qw, qx, -qz, qy), (sx, sz, sy)
        for name, (at, turn, size) in self.rest.items():  # what a clip does not move goes back to its place, as in the game
            if not name.startswith('sleeve'):
                o = self.parts[name]
                o.location, o.rotation_mode, o.rotation_quaternion, o.scale = at, 'QUATERNION', turn, size
        for o in self.parts.values():
            if o.animation_data:
                for track in o.animation_data.nla_tracks:
                    track.mute = track.name.split('.')[0] != clip
                    if not track.mute:
                        first = track.strips[0].frame_start
        frame = first + t * FPS
        self.scene.frame_set(int(frame), subframe=frame - int(frame))

    def stretch(self, length):
        for side in ('left', 'right'):
            self.parts[f'sleeve_{side}'].scale = (length, 1, 1)

    def lamp(self, at, color, energy, radius=0.08):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        o = bpy.data.objects.new('lamp', data)
        o.location = at
        self.scene.collection.objects.link(o)
        self.lamps.append(o)
        return o

    def clear(self):
        for o in self.lamps + self.set:
            bpy.data.objects.remove(o)
        self.lamps, self.set = [], []

    def solid(self, name, middle, size, color, rough=0.8):
        mat = bpy.data.materials.get(name + color) or bpy.data.materials.new(name + color)
        mat.use_nodes = True
        s = mat.node_tree.nodes['Principled BSDF']
        s.inputs['Base Color'].default_value, s.inputs['Roughness'].default_value = (*srgb(color), 1), rough
        x, y, z = (q / 2 for q in size)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([Vector(middle) + Vector((a * x, b * y, c * z)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        mesh.materials.append(mat)
        o = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(o)
        self.set.append(o)
        return o

    def passage(self, wide=6.6, high=3.9, light=1.0):
        """The servants' passage: 6.6 m wide, tiles to the shoulder, a lamp behind the player and one far away."""
        w = wide / 2
        self.solid('floor', (0, 2, -0.051), (wide, 40, 0.1), '#4a4038', 0.6)
        self.solid('ceiling', (0, 2, high + 0.05), (wide, 40, 0.1), '#4a4238', 0.95)
        for s in (-1, 1):
            self.solid('wall', (s * (w + 0.05), 2, high / 2), (0.1, 40, high), '#5c5240', 0.9)
            self.solid('tiles', (s * (w - 0.01), 2, 0.7), (0.04, 40, 1.4), '#24382e', 0.35)
            for i in range(-3, 8):
                self.solid('post', (s * (w - 0.06), i * 3.25, high / 2), (0.12, 0.22, high), '#3a2c20', 0.6)
        self.solid('end', (0, 21, high / 2), (wide, 0.1, high), '#241d18', 0.9)

    def shot(self, eye, look, lens, wide, high, samples=8):
        self.camera.location, self.camera.data.lens = eye, lens
        self.camera.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        r = self.scene.render
        r.resolution_x, r.resolution_y = wide, high
        self.scene.cycles.samples = samples
        path = os.path.join(tempfile.gettempdir(), '_livery_shot.png')
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        px = np.empty(wide * high * 4, np.float32)
        image.pixels.foreach_get(px)
        bpy.data.images.remove(image)
        os.remove(path)
        return px.reshape(high, wide, 4)

    def save(self, tiles, label, across=4):
        rows = [np.concatenate(tiles[i:i + across], axis=1) for i in range(0, len(tiles), across)]
        px = np.concatenate(rows[::-1], axis=0)
        out = bpy.data.images.new(label, px.shape[1], px.shape[0])
        out.pixels.foreach_set(px.ravel())
        out.filepath_raw = os.path.join(FOLDER, f'livery-{label}.png')
        out.file_format = 'PNG'
        out.save()
        bpy.data.images.remove(out)
        print('PICTURE', out if False else f'livery-{label}.png', flush=True)


def pictures(asked):
    st = Stage()

    def studio():
        st.clear()
        st.sky.inputs[0].default_value = (0.016, 0.013, 0.013, 1)
        st.solid('floor', (0, 2, -0.051), (16, 24, 0.1), '#4a4038')
        st.lamp((1.7, -3.6, 2.7), '#ffbf85', 330, 0.12)
        st.lamp((-2.4, -2.2, 2.4), '#ffb878', 150, 0.12)
        st.lamp((-2.2, 2.6, 3.2), '#8fa4ff', 170, 0.3)

    def hall(light=1.0, own=26):
        st.clear()
        st.passage()
        st.sky.inputs[0].default_value = (0.004, 0.004, 0.005, 1)
        st.lamp((0.4, -5.6, 3.2), '#ffb878', 210 * light, 0.12)
        st.lamp((-0.6, 7.6, 3.2), '#ffb070', 160 * light, 0.12)
        st.lamp((-0.35, -0.75, 2.12), '#ff6a24', own, 0.04)  # the game's light at the clapper
    if 'views' in asked:
        studio()
        st.stretch(1.0)
        st.show('march', 0.10)
        a = st.shot((0.10, -4.6, 1.62), (0, 0, 1.22), 38, 560, 560, 6)
        b = st.shot((3.1, -3.4, 1.9), (0, 1.0, 1.15), 36, 560, 560, 6)
        st.show('march', 0.42)
        c = st.shot((-3.9, 1.6, 2.0), (0.1, 1.9, 1.1), 27, 560, 560, 6)
        d = st.shot((0.0, -2.2, 1.85), (-0.02, 0, 1.72), 34, 560, 560, 6)
        st.save([a, b, c, d], 'views', 2)
    if 'near' in asked:
        studio()
        st.show('march', 0.10)
        a = st.shot((-0.55, -1.45, 1.95), (-0.40, 0, 1.98), 38, 560, 560, 7)
        b = st.shot((0.75, -1.70, 1.55), (0.50, 0, 1.42), 38, 560, 560, 7)
        c = st.shot((0.10, -1.8, 0.7), (0.05, 0, 0.62), 32, 560, 560, 7)
        d = st.shot((1.7, -1.2, 1.7), (1.45, 0, 1.30), 38, 560, 560, 7)
        st.save([a, b, c, d], 'near', 2)
    if 'passage' in asked:
        hall()
        st.stretch(2.0)
        st.show('march', 0.12)
        a = st.shot((0.0, -5.2, 1.6), (0, 0, 1.45), 24, 800, 460, 6)
        st.show('march', 0.44)
        b = st.shot((0.5, -10.5, 1.6), (0, 0, 1.5), 34, 800, 460, 6)
        hall(0.10, 26)
        c = st.shot((0.0, -5.2, 1.6), (0, 0, 1.45), 24, 800, 460, 8)
        d = st.shot((0.3, -17, 1.6), (0, 0, 1.5), 50, 800, 460, 8)
        st.save([a, b, c, d], 'passage', 2)
    if 'sleeves' in asked:
        studio()
        st.lamp((4.5, -3.0, 2.7), '#ffbf85', 220, 0.12)
        st.show('march', 0.10)
        tiles = []
        for length in (1.0, 2.0, 4.5, 9.0):
            st.stretch(length)
            x = 1 + length / 2
            tiles.append(st.shot((x, -1.9 - 0.62 * length, 1.6), (x, 0, 1.22), 34, 1000, 290, 5))
        st.save(tiles, 'sleeves', 1)
        st.stretch(2.0)
    views = {'march': ((0.0, -5.0, 1.6), (0, 0, 1.25), 36), 'ring': ((0.0, -5.0, 1.6), (0, 0, 1.15), 32), 'knock': ((0.0, -5.0, 1.6), (0, 0, 1.25), 36), 'grab': ((0.0, -1.7, 1.95), (0, 0, 1.95), 25), 'banish': ((0.0, -5.0, 1.6), (0, 0, 1.05), 32)}
    for name, (eye, look, lens) in views.items():
        if name not in asked:
            continue
        hall(1.7, 12)
        st.lamp((1.5, -4.2, 2.6), '#ffd0a0', 150, 0.15)  # more light than in the game, to judge the movement
        st.stretch(0.9 if name == 'knock' else 2.0)
        loop = name in ('march', 'knock')
        n = 12 if name in ('ring', 'banish') else 8
        when = [LENGTHS[name] * i / (n if loop else n - 1) for i in range(n)]
        if name == 'grab':
            when = [0.0, 0.13, 0.22, 0.29, 0.38, 0.47, 0.55, 0.85]
        if name == 'ring':
            when = [0.0, 0.5, 0.8, 1.1, 1.4, 1.7, 1.95, 2.15, 2.4, 2.56, 2.68, 3.0]
        tiles = []
        for t in when:
            st.show(name, t)
            tiles.append(st.shot(eye, look, lens, 390, 260, 4))
        st.save(tiles, name)
        if name == 'march':  # from the side too, for the steps
            studio()
            st.stretch(1.0)
            tiles = []
            for i in range(8):
                st.show(name, 0.8 * i / 8)
                tiles.append(st.shot((-5.2, 0.9, 1.3), (0, 0.9, 1.15), 34, 320, 260, 4))
            st.save(tiles, 'march-side')


# ================================================================ the portrait, by the painter of portraits.py
SITTER = "dict(file='livery', clip='march', at=0.62, face='head_mesh', spot=(0.50, 0.36), tall=1.62, turn=-9, rise=-7, cloth=UMBER, glow=3.2, samples=40, tweak={'head': (2, 15, 5)})"


def portrait(what='both'):
    """portraits.py itself stays as it is: this adds one sitter to it for this run."""
    path = os.path.join(HERE, 'portraits.py')
    with open(path, encoding='utf-8') as f:
        text = f.read()
    mark = "ORDER = [*SITTERS, 'locked']"
    assert mark in text
    lens = '    scene.camera = camera\n'  # the pairs behind the butler go soft
    assert text.count(lens) == 1
    text = text.replace(lens, lens + '    eye.dof.use_dof, eye.dof.focus_distance, eye.dof.aperture_fstop = True, away - 0.10, 0.22\n')
    raw = os.path.join(tempfile.gettempdir(), 'livery_portrait')
    sys.argv = [path, '--', what, raw, 'livery']
    exec(compile(text.replace(mark, f"SITTERS['livery'] = {SITTER}\n{mark}", 1), path, 'exec'), {'__file__': path, '__name__': 'portraits'})


if __name__ == '__main__':
    began = time.time()
    if 'check' in asked:
        check()
    if set(asked) & {'views', 'near', 'passage', 'sleeves', *LENGTHS}:
        pictures(asked)
    if 'portrait' in asked:
        portrait()
    print('TIME', round(time.time() - began), 's')
