"""Checks and pictures of the Butler, the Gazelier and the Girandole, all from the finished .glb files: what the game gets.

    blender --background --factory-startup --threads 3 --python blender/guest_preview.py -- figure check views prowl ...

First the file (figure, eyes, girandole), then words: fast (Eevee instead of Cycles), check, views, dark, close, portrait, quick, and the names of clips.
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
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
FILE, *asked = sys.argv[sys.argv.index('--') + 1:]
PATH = os.path.normpath(os.path.join(HERE, '..', 'src', 'assets', 'creatures', FILE + '.glb'))
FPS = 30
BIPED = ['root', 'pelvis', 'spine', 'body', 'head', 'leftArm', 'rightArm', 'leftLeg', 'rightLeg', 'leftForearm', 'rightForearm', 'leftShin', 'rightShin']
WANTED = {
    'figure': dict(nodes=BIPED, kb=650, clips={'prowl': 4 / 3, 'charge': 16 / 15, 'listen': 2.4, 'grab': 0.85, 'banish': 2.4}, loops=('prowl', 'charge'), walks={'prowl': 4.6, 'charge': 5.0}, feet=('leftFoot', 'rightFoot')),
    'eyes': dict(nodes=['root', 'frame', *(f'eye_{i}' for i in range(9))], kb=500, clips={'hang': 5.0, 'descend': 1.8, 'banish': 1.1, 'turn': 0.8}, loops=('hang',), walks={}, feet=()),
    'girandole': dict(nodes=['root', 'head', 'jaw', 'shards', *(f'candle_{i}' for i in range(1, 5))], kb=700, clips={'fly': 2.0, 'scream': 0.9, 'banish': 1.0}, loops=('fly',), walks={}, feet=()),
}[FILE]


# ================================================================ the file, read the way three.js reads it
class File:
    def __init__(self, path):
        with open(path, 'rb') as f:
            self.data = data = f.read()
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
        self.clips = {a['name']: [(c['target']['node'], c['target']['path'], self.read(a['samplers'][c['sampler']]['input'])[:, 0], self.read(a['samplers'][c['sampler']]['output'])) for c in a['channels']] for a in self.doc['animations']}

    def read(self, i):
        a = self.doc['accessors'][i]
        v = self.doc['bufferViews'][a['bufferView']]
        kind = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5122: np.int16}[a['componentType']]
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        out = np.frombuffer(self.blob, kind, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
        return np.maximum(out / 32767.0, -1) if a.get('normalized') and kind is np.int16 else out

    def world(self, clip=None, t=0.0):
        """World matrices of all nodes at a moment of a clip, in game axes."""
        local = {i: {'translation': np.array(n.get('translation', (0, 0, 0)), float), 'rotation': np.array(n.get('rotation', (0, 0, 0, 1)), float), 'scale': np.array(n.get('scale', (1, 1, 1)), float)} for i, n in enumerate(self.nodes)}
        for node, path, times, values in self.clips.get(clip, []):
            k = int(np.clip(np.searchsorted(times, t, 'right') - 1, 0, max(0, len(times) - 2)))
            u = float(np.clip((t - times[k]) / (times[k + 1] - times[k]), 0, 1))
            a, b = values[k], values[k + 1]
            if path == 'rotation' and a @ b < 0:
                b = -b
            v = a * (1 - u) + b * u
            local[node][path] = v / np.linalg.norm(v) if path == 'rotation' else v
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

    def cloud(self, *args):
        w = self.world(*args)
        return {self.nodes[self.parent[i]]['name']: p @ w[i][:3, :3].T + w[i][:3, 3] for i, p in self.points.items()}


def check():
    g = File(PATH)
    print(f'FILE {FILE} {g.bytes / 1024:.0f} KB of {WANTED["kb"]}, {sum(g.tris.values())} triangles, {len(g.tris)} meshes, {g.calls} draw calls, {len(g.nodes)} nodes, materials', [m['name'] for m in g.doc['materials']])
    print('  nodes missing:', [n for n in WANTED['nodes'] if n not in g.index] or 'none', '| more nodes:', [n for n in g.index if n not in WANTED['nodes'] and not n.endswith('_mesh')])
    print('  clips missing:', [c for c in WANTED['clips'] if c not in g.clips] or 'none', '| not wanted:', [c for c in g.clips if c not in WANTED['clips']] or 'none')
    print('  folder or user names inside:', [w for w in (b'Users', b'AppData', b'scratchpad', b'Desktop', b'.blend') if w in g.data] + [w for w in (':/', ':\\\\') if w in json.dumps(g.doc)] or 'none', '| skins, textures:', [k for k in ('skins', 'textures', 'images') if k in g.doc] or 'none', '| extensions:', g.doc.get('extensionsUsed', 'none'))
    rest = g.cloud()
    everything = np.concatenate(list(rest.values()))
    print('  rest covers', ' '.join(f'{k} {a:.3f}..{b:.3f}' for k, a, b in zip('xyz', everything.min(0), everything.max(0))))
    w = g.world()
    print('  joints', {n: np.round(w[g.index[n]][:3, 3], 2).tolist() for n in WANTED['nodes'] if n in g.index})
    for name, seconds in WANTED['clips'].items():
        clip = g.clips.get(name)
        if clip is None:
            continue
        ends, begins = {round(float(t[-1]), 4) for _, _, t, _ in clip}, {round(float(t[0]), 4) for _, _, t, _ in clip}
        frames = round(seconds * 120)
        low, high, deepest, before = np.full(3, 9.0), np.full(3, -9.0), (9, '', 0), None
        slide, lifted, down_ = {k: [] for k in WANTED['feet']}, {k: 9.0 for k in WANTED['feet']}, {k: [] for k in WANTED['feet']}
        for i in range(frames + 1):
            t = i / frames * seconds
            cloud = g.cloud(name, t)
            for k, p in cloud.items():
                low, high = np.minimum(low, p.min(0)), np.maximum(high, p.max(0))
                deepest = min(deepest, (round(float(p[:, 1].min()), 4), k, round(t, 3)))
            for k in WANTED['feet']:
                p = cloud[k]
                down = p[:, 1] < 0.004
                down_[k].append(bool(down.any()))
                if before is not None:
                    both = down & (before[k][:, 1] < 0.004)
                    if both.any():
                        speed = WANTED['walks'].get(name, 0) / seconds  # the carpet runs back under him at walking speed
                        slide[k].append(float(np.median(np.abs((p[both, 2] - before[k][both, 2]) * frames / seconds + speed))))
            before = cloud
        a, b = g.cloud(name, 0.0), g.cloud(name, seconds)
        seam = max(float(np.abs(a[k] - b[k]).max()) for k in a)
        print(f'  CLIP {name}: from {begins} to {ends} s (wanted {seconds:.4f}), ' + ' '.join(f'{k} {p:.2f}..{q:.2f}' for k, p, q in zip('xyz', low, high)) + f', deepest {deepest}, first to last picture {seam * 1000:.2f} mm{" LOOP" if name in WANTED["loops"] else ""}')
        for k in WANTED['feet']:
            if slide[k]:
                on = down_[k]
                print(f'     {k}: stands {sum(on) / len(on):.2f} of the time, slips {np.mean(slide[k]):.3f} m/s in the middle, {sum(slide[k]) * seconds / frames * 100:.1f} cm in all' + (f', both in the air {sum(1 for x, y in zip(*down_.values()) if not x and not y)} of {len(on)}' if k == WANTED['feet'][0] else ''))
        if FILE == 'figure' and name in ('prowl', 'charge', 'listen', 'grab', 'banish'):
            tilt, height = [], []
            for i in range(41):
                m = g.world(name, i / 40 * seconds)[g.index['tray']]
                tilt.append(math.degrees(math.acos(min(1, m[1, 1] / np.linalg.norm(m[:3, 1])))))
                height.append(m[1, 3])
            print(f'     tray: tilts {max(tilt):.2f} degrees at most, height {min(height):.3f}..{max(height):.3f}')


# ================================================================ pictures
def srgb(value):
    c = [int(value.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class Stage:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = scene = bpy.context.scene
        scene.render.fps = FPS
        bpy.ops.import_scene.gltf(filepath=PATH)
        self.parts = {o.name: o for o in bpy.data.objects}
        for o in self.parts.values():
            if o.animation_data:
                o.animation_data.action = None
        for mat in bpy.data.materials:
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            shader = nodes.get('Principled BSDF')
            if not shader:
                continue
            if not mat.name.startswith('glow'):
                base = shader.inputs['Base Color']
                if not base.links:
                    col = nodes.new('ShaderNodeVertexColor')
                    links.new(col.outputs['Color'], base)
            else:
                shader.inputs['Emission Strength'].default_value = 2.4
        world = bpy.data.worlds.new('world')
        world.use_nodes = True
        self.sky = world.node_tree.nodes['Background']
        scene.world = world
        self.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        self.camera.data.clip_start = 0.267  # as near as the game shows it in a fright
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        scene.render.engine = 'BLENDER_EEVEE' if 'fast' in asked else 'CYCLES'  # on the processor, when other Blenders are using the graphics card
        scene.eevee.taa_render_samples = 12
        scene.cycles.device = 'CPU'
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 3
        scene.cycles.transparent_max_bounces = 12
        scene.render.use_persistent_data = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 3
        scene.view_settings.view_transform = 'AgX'
        self.set, self.lamps = [], []
        self.rest = {}
        for n in File(PATH).nodes:
            x, y, z = n.get('translation', (0, 0, 0))
            qx, qy, qz, qw = n.get('rotation', (0, 0, 0, 1))
            sx, sy, sz = n.get('scale', (1, 1, 1))
            self.rest[n['name']] = (x, -z, y), (qw, qx, -qz, qy), (sx, sz, sy)

    def show(self, clip, t):
        first = 1
        for name, (at, turn, size) in self.rest.items():  # what a clip does not move goes back to its place, as in the game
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

    def lamp(self, at, color, energy, radius=0.12):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        o = bpy.data.objects.new('lamp', data)
        o.location = at
        self.scene.collection.objects.link(o)
        self.lamps.append(o)
        return o

    def solid(self, middle, size, color, rough=0.8):
        mat = bpy.data.materials.new('set')
        mat.use_nodes = True
        s = mat.node_tree.nodes['Principled BSDF']
        s.inputs['Base Color'].default_value, s.inputs['Roughness'].default_value = (*srgb(color), 1), rough
        x, y, z = (q / 2 for q in size)
        mesh = bpy.data.meshes.new('set')
        mesh.from_pydata([Vector(middle) + Vector((a * x, b * y, c * z)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        mesh.materials.append(mat)
        o = bpy.data.objects.new('set', mesh)
        self.scene.collection.objects.link(o)
        self.set.append(o)

    def clear(self):
        for o in self.lamps + self.set:
            bpy.data.objects.remove(o)
        self.lamps, self.set = [], []

    def shot(self, eye, look, lens, wide, high, samples=6, roll=0):
        self.camera.location, self.camera.data.lens = eye, lens
        self.camera.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        r = self.scene.render
        r.resolution_x, r.resolution_y = wide, high
        self.scene.cycles.samples = samples
        path = os.path.join(tempfile.gettempdir(), f'_guest_{FILE}.png')
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        px = np.empty(wide * high * 4, np.float32)
        image.pixels.foreach_get(px)
        bpy.data.images.remove(image)
        os.remove(path)
        return px.reshape(high, wide, 4)

    def save(self, tiles, label, across=4):
        tall = tiles[0].shape[0]
        while len(tiles) % across:
            tiles.append(np.zeros_like(tiles[0]))
        px = np.concatenate([np.concatenate(tiles[i:i + across], axis=1) for i in range(0, len(tiles), across)][::-1], axis=0)
        out = bpy.data.images.new(label, px.shape[1], px.shape[0])
        out.pixels.foreach_set(px.ravel())
        out.filepath_raw = os.path.join(FOLDER, f'{FILE}-{label}.png')
        out.file_format = 'PNG'
        out.save()
        bpy.data.images.remove(out)
        print('PICTURE', f'{FILE}-{label}.png', flush=True)


GAME = 24.8 * 24 / 24  # the lens of the game: 72 degrees from the lower to the upper edge of a 3:2 picture
LOOKS = {
    'figure': dict(floor=0.0, middle=1.25, views=[((0.15, -4.4, 1.62), (0, 0, 1.24), 58), ((2.6, -3.4, 1.62), (0, 0, 1.24), 56), ((4.3, 0.2, 1.4), (0, 0, 1.24), 58), ((-2.0, 3.8, 1.9), (0, 0, 1.24), 58)],
                   close=[((0.10, -1.6, 2.05), (0, 0, 2.02), 45), ((0.75, -1.25, 1.85), (0.10, -0.2, 1.62), 42), ((-0.9, 1.3, 1.6), (0, 0, 1.45), 42), ((0.75, -1.5, 0.45), (0, 0, 0.22), 42)],
                   moves={'prowl': ((3.9, -1.5, 1.35), (0, 0, 1.2), 32, 8), 'charge': ((3.9, -1.5, 1.35), (0, 0, 1.2), 32, 8), 'listen': ((0.9, -4.0, 1.62), (0, 0, 1.28), 36, 12), 'grab': ((0, -2.0, 2.45), (0, 0, 2.45), GAME * 36 / 36, 12), 'banish': ((2.4, -3.4, 1.62), (0, 0, 1.2), 34, 12)}, front=('prowl',)),
    'eyes': dict(floor=-2.05, middle=0.0, views=[((0.2, -3.2, -0.35), (0, 0, -0.05), 40), ((2.4, -2.4, -0.4), (0, 0, -0.05), 40), ((0.6, -1.8, -1.4), (0, 0, -0.1), 34), ((1.2, -2.2, 1.5), (0, 0, -0.05), 40)],
                 close=[((0.7, -1.7, -0.35), (0.15, -0.5, -0.15), 40), ((1.3, -1.0, -0.45), (0.7, 0, -0.1), 40), ((0.35, -1.2, -1.0), (0.0, 0, -0.35), 34), ((0.9, -1.2, 0.8), (0, 0, 0.45), 40)],
                 moves={'hang': ((0.4, -3.4, -0.35), (0, 0, 0.05), 34, 8), 'descend': ((0.4, -4.4, -0.35), (0, 0, 0.7), 28, 12), 'banish': ((0.4, -4.0, -0.35), (0, 0, -0.35), 28, 12), 'turn': ((0.4, -3.0, -0.35), (0, 0, 0.0), 34, 12)}, front=()),
    'girandole': dict(floor=-1.7, middle=0.0, views=[((0.1, -4.6, 0.0), (0, 0, 0.05), 40), ((2.6, -3.6, 0.1), (0, 0, 0.05), 40), ((4.4, -0.6, 0.0), (0, 0.2, 0.05), 40), ((-2.0, 3.9, 0.5), (0, 0, 0.05), 40)],
                      close=[((0.3, -1.9, 0.7), (0.1, 0, 0.75), 38), ((-0.6, -1.8, -0.4), (-0.3, 0, -0.55), 38), ((1.5, -1.6, 0.4), (0.8, 0, 0.35), 38), ((0.0, -1.6, 0.0), (0, 0, 0.0), 28)],
                      moves={'fly': ((0.7, -4.8, 0.0), (0, 0, 0.05), 36, 12), 'scream': ((0, -2.5, 0.0), (0, 0, 0.0), GAME, 12), 'banish': ((0.4, -4.6, 0.0), (0, 0, 0.05), 34, 12)}, front=()),
}[FILE]


def pictures():
    st = Stage()
    m, f = LOOKS['middle'], LOOKS['floor']

    def studio(light=1.0, own=0.0):
        st.clear()
        st.sky.inputs[0].default_value = (0.016 * light, 0.013 * light, 0.013 * light, 1)
        st.solid((0, 2, f - 0.05), (16, 24, 0.1), '#4a3a30')
        st.solid((0, 7, f + 2), (16, 0.1, 7), '#3a342c')
        st.lamp((1.7, -3.6, m + 1.4), '#ffbf85', 300 * light)
        st.lamp((-2.6, -2.4, m + 1.0), '#ffb878', 150 * light)
        st.lamp((-2.2, 2.6, m + 1.9), '#8fa4ff', 170 * light, 0.3)
        if own:
            st.lamp((0.0, -1.5, m), '#ffd27a', own)
    first = next(iter(WANTED['clips']))
    if 'views' in asked:
        studio()
        st.show(first, 0.0)
        st.save([st.shot(*v, 560, 640, 10) for v in LOOKS['views']], 'views')
    if 'close' in asked:
        studio()
        st.show(first, 0.0)
        st.save([st.shot(*v, 640, 560, 12) for v in LOOKS['close']], 'close', 2)
    if 'dark' in asked:  # a dim hall at 12 m, and near with hardly any light
        studio(0.10)
        st.show(first, 0.0)
        st.save([st.shot((0.6, -12.0, m if f else 1.62), (0, 0, m), 60, 560, 560, 12), st.shot((0.4, -4.0, m if f else 1.62), (0, 0, m), 38, 560, 560, 12)], 'dark', 2)
    for name, (eye, look, lens, n) in LOOKS['moves'].items():
        if name not in asked:
            continue
        studio(1.1)
        seconds, loop = WANTED['clips'][name], name in WANTED['loops']
        tiles = []
        for i in range(n):
            st.show(name, seconds * i / (n if loop else n - 1))
            tiles.append(st.shot(eye, look, lens, 390, 300 if name != 'grab' else 260, 4))
        st.save(tiles, name)
        if name in LOOKS['front']:
            tiles = []
            for i in range(4):
                st.show(name, seconds * i / 8)
                tiles.append(st.shot((0.3, -4.6, 1.62), (0, 0, 1.24), 38, 390, 400, 5))
            st.save(tiles, name + '-front')


# ================================================================ the portraits, by the painter of portraits.py
SITTERS = {
    'figure': ('figure', "dict(file='figure', clip='listen', at=0.2, face='head_mesh', spot=(0.54, 0.235), tall=1.80, turn=-34, rise=-3, cloth=OLIVE, samples=32, light=(40, 26, 5))"),
    'eyes': ('eyes', "dict(file='eyes', clip='hang', at=0.2, face='eye_0_mesh', spot=(0.50, 0.55), tall=2.85, turn=-22, rise=-9, cloth=PRUSSIAN, glow=3.4, samples=36, light=(20, 22, 3))"),
    'girandole': ('ambush', "dict(file='girandole', clip='fly', at=0.12, face='head_mesh', spot=(0.50, 0.50), tall=3.95, turn=20, rise=-2, cloth=OXBLOOD, glow=3.4, samples=32, light=(30, 26, 4))"),
}


def portrait(what='both'):
    """portraits.py itself stays as it is: this puts a new sitter into it for this run, and teaches it frosted glass."""
    path = os.path.join(HERE, 'portraits.py')
    with open(path, encoding='utf-8') as f:
        text = f.read()
    name, sitter = SITTERS[FILE]
    mark = "ORDER = [*SITTERS, 'locked']"
    glass = '        mesh.materials[i] = made[key]\n'
    assert text.count(mark) == 1 and text.count(glass) == 1
    text = text.replace(mark, f"SITTERS['{name}'] = {sitter}\n{mark}", 1)
    text = text.replace(glass, "        if old == 'glass':\n            q = made[key].node_tree.nodes['Principled BSDF'].inputs\n            q['Alpha'].default_value, q['Emission Strength'].default_value = 0.42, 0.5\n" + glass)
    raw = os.path.join(tempfile.gettempdir(), 'guest_portraits')
    sys.argv = [path, '--', what, raw, name]
    exec(compile(text, path, 'exec'), {'__file__': path, '__name__': 'portraits'})


if __name__ == '__main__':
    began = time.time()
    if 'check' in asked:
        check()
    if set(asked) - {'check', 'portrait', 'quick', 'fast'}:
        pictures()
    if 'quick' in asked:
        portrait('quick')
    if 'portrait' in asked:
        portrait()
    print('TIME', round(time.time() - began), 's')
