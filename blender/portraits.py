# Painted portraits of the guests, for the pages of the hotel's register: one series of small dark oils.
# Each sitter is posed from its own clips, lit like by a window at the upper left and traced by Cycles; then
# numpy paints the picture again stroke by stroke (large in the backdrop, fine in the face), and adds canvas,
# varnish, dark edges and fine cracks in the light places.
# blender --background --factory-startup --threads 4 --python portraits.py -- <what> <folder for raw renders> [names ...]
#   what = quick (small and rough, to judge the staging), render, paint, both, sheet, scene (saves portraits.blend)
import json, math, os, random, struct, sys, time, zlib

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, '..', 'src', 'assets', 'creatures')
ROOMS = os.path.join(os.path.dirname(HERE), 'src', 'assets', 'rooms')
OUT = os.path.join(HERE, '..', 'src', 'assets', 'portraits')
SHEET = os.path.join(HERE, '..', 'pictures', 'portraits-sheet.png')
SCENE = os.path.join(HERE, 'scenes', 'portraits.blend')
what, RAW, *names = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(RAW, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
WIDE, TALL = 480, 600
OVER = 2  # painted at twice the size and then made smaller


def hexa(code):
    c = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


# the backdrops: one muted family
OLIVE, OXBLOOD, PRUSSIAN, UMBER, AUBERGINE = '#58532f', '#63302a', '#30475a', '#664930', '#4e3650'

# face: the mesh the brush works finely on; spot: where its middle sits in the picture (from the left, from the top)
# tall: metres from the lower to the upper edge; turn, rise: where the painter stands; gain: exposure
SITTERS = {
    'rush': dict(file='rosace', clip='scream', at=0.37, face='rose_mesh', spot=(0.50, 0.48), tall=3.20, turn=-24, rise=-5, cloth=PRUSSIAN, light=(40, 26, 4)),
    'ambush': dict(file='girandole', clip='scream', at=0.45, face='head_mesh', spot=(0.51, 0.42), tall=4.0, turn=18, rise=-3, cloth=OXBLOOD),
    'screech': dict(file='latchling', clip='swing', at=0.06, face='head_mesh', spot=(0.50, 0.42), tall=0.50, turn=-13, rise=2, cloth=OXBLOOD, samples=10),
    'eyes': dict(file='eyes', clip='hang', at=0.2, face='eye_0_mesh', spot=(0.48, 0.49), tall=2.75, turn=-14, rise=0, cloth=OLIVE),
    'figure': dict(file='figure', clip='listen', at=0.3, face='head_mesh', spot=(0.48, 0.35), tall=2.6, turn=-46, rise=-3, cloth=AUBERGINE),
    'seek': dict(file='latchkey', clip='rattle', at=0.86, face='plate_mesh', spot=(0.49, 0.50), tall=3.30, turn=-55, rise=3, cloth=PRUSSIAN),
    'gloam': dict(file='gloam', clip='roll', at=0.3, face='moth_1_mesh', spot=(0.45, 0.35), tall=9.4, samples=14, gain=1.15, window=(-1.0, 0.25, 0.55), turn=-10, rise=7, cloth=AUBERGINE, lens=26, reach=0.48, light=(80, 24, 5), air=0.07),
    'porter': dict(file='porter', clip='notice', at=0.05, face='head_mesh', spot=(0.51, 0.29), tall=1.55, turn=-24, rise=0, cloth=PRUSSIAN),
    'linen': dict(file='linen', clip='listen', at=0.14, face='head_mesh', spot=(0.51, 0.41), tall=1.32, turn=-4, rise=-10, cloth=OLIVE, glow=1.3, samples=24, window=(-0.8, 0.10, 1.0)),
    'sitter': dict(file='sitter', clip='pose_3', at=0.4, face='head_mesh', spot=(0.54, 0.31), tall=1.4, turn=-16, rise=0, cloth=OXBLOOD),
    'timothy': dict(file='timothy', clip='tick', at=0.05, face='body_mesh', spot=(0.45, 0.53), tall=0.180, turn=-20, rise=9, light=(36, 14, 4), cloth=OLIVE, lens=42, samples=10),
    'dupe': dict(file='dupe', clip='wait', at=0.0, face='door_3_mesh', spot=(0.50, 0.60), tall=4.0, turn=-9, rise=0, cloth=UMBER, samples=10, window=(-0.55, 0.45, 1.2), gain=1.35, air=0.2),
    'hide': dict(file='hide', clip='ask', at=0.05, face='hand_right_mesh', spot=(0.45, 0.63), tall=0.98, turn=-5, rise=4, cloth=UMBER, samples=10, without=['post_mesh', 'arm_left_mesh', 'fore_left_mesh', 'hand_left_mesh', 'fingers_left_mesh', 'tips_left_mesh']),
    'concierge': dict(file='concierge', clip='glide', at=0.25, face='dome_mesh', spot=(0.56, 0.270), tall=1.54, turn=-12, rise=-4, cloth=PRUSSIAN, glow=4.0, window=(-1.0, -0.50, 0.42), light=(34, 26, 3), tweak={'leftArm': (-14, 0, 0), 'lantern': (14, 0, 0), 'head': (3, 5, -6)}),
    'clatter': dict(file='clatter', clip='fly', at=0.045, face='stack_mesh', spot=(0.50, 0.50), tall=3.80, turn=27, rise=5, cloth=UMBER, light=(40, 24, 5), glow=1.6),
    'drip': dict(file='drip', clip='twitch', at=0.7, face='head_mesh', spot=(0.50, 0.46), tall=0.98, turn=-10, rise=-14, cloth=PRUSSIAN),
    'stoker': dict(file='stoker', clip='listen', at=0.3, face='cowl_mesh', spot=(0.50, 0.30), tall=2.5, turn=-28, rise=-3, cloth=OXBLOOD, glow=2.6),
    # the four of the night shift
    'drizzle': dict(file='drizzle', clip='rain', at=0.2, face='canopy_4_mesh', spot=(0.52, 0.47), tall=2.35, turn=-55, rise=-5, cloth=AUBERGINE, samples=24),
    'runner': dict(file='runner', clip='tuck', at=0.39, face='roll_mesh', spot=(0.53, 0.60), tall=2.75, turn=132, rise=12, cloth=PRUSSIAN, samples=24),
    'auditor': dict(file='auditor', clip='count', at=0.1, face='body_mesh', spot=(0.47, 0.54), tall=1.5, turn=23, rise=13, cloth=OXBLOOD, glow=1.5, samples=24),
    'wakeup': dict(file='wakeup', clip='ring', at=0.02, face='body_mesh', spot=(0.45, 0.53), tall=0.76, turn=28, rise=5, cloth=OLIVE, light=(36, 16, 4), samples=20),
    # the Run Chase's runner and the library's listener
    'turnkey': dict(file='turnkey', clip='rattle', at=0.3, face='head_mesh', spot=(0.50, 0.30), tall=2.3, turn=-24, rise=-4, cloth=PRUSSIAN, light=(46, 34, 5), glow=2.8, samples=24),
    'hush': dict(file='hush', clip='listen', at=0.45, face='horn_mesh', spot=(0.52, 0.30), tall=2.05, turn=6, rise=-3, cloth=AUBERGINE, light=(40, 28, 4), samples=24),
}
ORDER = [*SITTERS, 'locked']


# ---- from title_art.py: models with their own colours
FACTORS = {}
made = {}


def read_glb(path):
    with open(path, 'rb') as f:
        head = f.read(20)
        doc = json.loads(f.read(struct.unpack('<I', head[12:16])[0]))
    for m in doc.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        FACTORS[(os.path.basename(path), m['name'])] = (pbr.get('baseColorFactor', [1, 1, 1, 1])[:3], pbr.get('roughnessFactor', 1), pbr.get('metallicFactor', 1), m.get('emissiveFactor'))
    return doc


def principled(name, color=None, rough=0.5, metal=0.0, attribute=None, emit=None, strength=0.0, sheen=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Sheen Weight'].default_value = sheen
    if attribute:
        node = nodes.new('ShaderNodeAttribute')
        node.attribute_name = attribute
        tint = nodes.new('ShaderNodeVectorMath')
        tint.operation = 'MULTIPLY'
        tint.inputs[1].default_value = color or (1, 1, 1)
        links.new(node.outputs['Color'], tint.inputs[0])
        links.new(tint.outputs[0], shader.inputs['Base Color'])
        if name.startswith('glow-within'):  # the light behind the linen fades out in the vertex alpha
            links.new(node.outputs['Alpha'], shader.inputs['Alpha'])
    elif color:
        shader.inputs['Base Color'].default_value = (*color, 1)
    if emit:
        shader.inputs['Emission Color'].default_value = (*emit, 1)
    shader.inputs['Emission Strength'].default_value = strength
    return mat


def dress(mesh, file, glow):
    found = [a.name for a in mesh.color_attributes]
    attribute = found[0] if found else None
    for i, slot in enumerate(mesh.materials):
        old = slot.name.split('.')[0] if slot else 'walnut'
        key = (file, old, attribute)
        if key not in made:
            color, rough, metal, emit = FACTORS.get((file, old), ((0.3, 0.2, 0.12), 0.5, 0.0, None))
            made[key] = principled(f'{old}-look', attribute=attribute, rough=rough * 0.8, metal=metal, emit=emit, strength=glow if old.startswith('glow') else 0.0, color=tuple(color))
        mesh.materials[i] = made[key]


def load(scene, file, clip=None, at=0.0, glow=2.2, tweak=None):
    """A model of the game in the given moment of one of its clips. Gives its objects back by name."""
    path = os.path.join(MODELS, file + '.glb')
    doc = read_glb(path)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = {o.name.split('.')[0]: o for o in bpy.data.objects if o not in before}
    rest = {n.get('name'): n for n in doc['nodes']}
    last = 1
    for name, o in new.items():
        if o.type == 'MESH':
            dress(o.data, file + '.glb', glow)
        if o.animation_data:
            o.animation_data.action = None
            for track in o.animation_data.nla_tracks:
                track.mute = track.name.split('.')[0] != clip
                if not track.mute:
                    last = max(last, track.strips[0].frame_end)
        n = rest.get(name)
        if n and 'matrix' not in n:  # the rest place, for the parts that this clip does not move
            x, y, z = n.get('translation', (0, 0, 0))
            o.location = (x, -z, y)
            qx, qy, qz, qw = n.get('rotation', (0, 0, 0, 1))
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = (qw, qx, -qz, qy)
            sx, sy, sz = n.get('scale', (1, 1, 1))
            o.scale = (sx, sz, sy)
    for name, (x, y, z) in (tweak or {}).items():  # a head turned to the painter
        new[name].delta_rotation_quaternion = Euler([math.radians(a) for a in (x, y, z)]).to_quaternion()
    frame = 1 + (last - 1) * at
    scene.frame_set(int(frame), subframe=frame - int(frame))
    return new


# ---- small things around the sitters
def solid(name, verts, faces, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.materials.append(mat)
    if smooth:
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(name, middle, size, mat):
    x, y, z = (s / 2 for s in size)
    verts = [Vector(middle) + Vector((a * x, b * y, c * z)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    return solid(name, verts, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, smooth=False)


def sheet_of(name, across, down, place, mat):
    """A surface from a function of two numbers between 0 and 1."""
    verts = [place(i / (across - 1), j / (down - 1)) for j in range(down) for i in range(across)]
    faces = [(j * across + i, j * across + i + 1, (j + 1) * across + i + 1, (j + 1) * across + i) for j in range(down - 1) for i in range(across - 1)]
    return solid(name, verts, faces, mat)


def holdout(name='wall'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    links.new(nodes.new('ShaderNodeHoldout').outputs[0], nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return mat


def cushion(top):
    """A silk cushion with a gold cord, a button and tassels; its middle dips under the guest."""
    silk = principled('silk', hexa('#8c1f2c'), rough=0.42, sheen=0.12)
    cord = principled('gold cord', hexa('#c9963c'), rough=0.38, metal=0.6)
    half, thick, twist = 0.088, 0.030, math.radians(14)

    def edge(a):  # a square with ears
        c, s = math.cos(a), math.sin(a)
        r = 1 / (abs(c) ** 5 + abs(s) ** 5) ** 0.2
        return r * half * (0.93 + 0.13 * abs(math.sin(2 * a)) ** 6)

    for side in (1, -1):
        def place(u, v):
            a = u * math.tau
            r = edge(a) * v
            fold = 0.0016 * math.sin(a * 22 + 3 * v) * v ** 2 * (1 - v) * 4 + 0.0012 * math.sin(a * 9) * v
            puff = (1 - v ** 3.2) ** 0.62
            dip = 0.35 * math.exp(-(v / 0.33) ** 2)
            return (r * math.cos(a), r * math.sin(a), side * (thick * (puff - (dip if side > 0 else 0)) + fold))
        o = sheet_of('cushion', 160, 40, place, silk)
        o.location.z, o.rotation_euler.z = top - thick * 0.66, twist
    rope = []
    for i in range(420):
        a = i / 420 * math.tau
        r = edge(a) * 1.008
        rope.append(Vector((r * math.cos(a), r * math.sin(a), 0)))
    verts, faces = [], []
    for i, p in enumerate(rope):
        out = p.normalized()
        for k in range(8):
            b = k / 8 * math.tau
            r = 0.0036 * (1 + 0.28 * math.sin(2 * b + i * 0.42))
            verts.append(p + out * r * math.cos(b) + Vector((0, 0, r * math.sin(b))))
            faces.append((i * 8 + k, i * 8 + (k + 1) % 8, ((i + 1) % 420) * 8 + (k + 1) % 8, ((i + 1) % 420) * 8 + k))
    o = solid('cord', verts, faces, cord)
    o.location.z, o.rotation_euler.z = top - thick * 0.66, twist
    for q in range(4):  # tassels
        a = math.pi / 4 + q * math.pi / 2
        corner = Vector((math.cos(a), math.sin(a), 0)) * edge(a) * 1.03
        def tassel(u, v):
            b = u * math.tau
            r = (0.0062 * math.sin(min(1, v * 5) * math.pi * 0.5) if v < 0.22 else 0.0042 + 0.008 * (v - 0.22)) * (1 + 0.14 * math.sin(b * 13) * (v > 0.25))
            return corner + Vector((r * math.cos(b), r * math.sin(b), -0.045 * v))
        o = sheet_of('tassel', 60, 16, tassel, cord)
        o.location.z, o.rotation_euler.z = top - thick * 0.6, twist
    table = principled('table cloth', hexa('#5e5436'), rough=0.9)
    return box('table', (0, -0.24, top - 0.075), (3, 0.8, 0.03), table)


def coat(x, y, top, wide, color, seed, long=1.9, trim=None):
    """An old coat on a rail: shoulders, hanging folds, an opening with a lapel."""
    rnd = random.Random(seed)
    mat = principled('coat', hexa(color), rough=0.85, sheen=0.35)
    waves = [(rnd.uniform(5, 9), rnd.uniform(0, 6), rnd.uniform(0.02, 0.034)), (rnd.uniform(12, 19), rnd.uniform(0, 6), rnd.uniform(0.008, 0.016))]

    def place(u, v):
        a = (u - 0.5) * math.pi * 1.25
        z = v * long
        shoulder = min(1, (z / 0.2) ** 0.5) if z > 0 else 0
        r = wide * (0.16 + 0.84 * shoulder) * (1 + 0.12 * v)
        fold = sum(h * math.sin(u * f * 3 + p + v * 1.3) for f, p, h in waves) * min(1, z * 1.6)
        drop = 0.10 * abs(math.sin(a)) * shoulder
        return (x + (r + fold) * math.sin(a), y - (r * 0.62 + fold) * math.cos(a), top - z - drop)
    sheet_of('coat', 90, 50, place, mat)
    if trim:
        edge = principled('trim', hexa(trim), rough=0.7)
        for side in (-1, 1):
            def lapel(u, v):
                a = side * (0.05 + 0.32 * u * (1 - 0.55 * v))
                r = wide * (0.94 + 0.12 * v) + 0.025
                return (x + r * math.sin(a), y - r * 0.64 * math.cos(a) - 0.02, top - 0.12 - v * 0.8 + 0.06 * u)
            sheet_of('lapel', 8, 24, lapel, edge)


def boards(wide, deep, middle=0.0, plank=0.15):
    """A floor of old boards for a sitter to stand on."""
    wood = principled('boards', hexa('#4a2c19'), rough=0.42)
    gap = principled('gap between boards', hexa('#140b06'), rough=0.9)
    box('floor', (0, middle, -0.0125), (wide, deep, 0.02), wood)
    for i in range(-int(wide / plank / 2), int(wide / plank / 2) + 1):
        box('seam', (i * plank + plank * 0.37, middle, -0.0024), (0.006, deep, 0.001), gap)


def rain(parts, drops=26):
    """It rains under every open umbrella: thin streaks that run off the rim."""
    water = principled('rain', hexa('#9fb6c4'), rough=0.2, emit=hexa('#a9c4d8'), strength=0.55)
    rnd = random.Random(7)
    for i in range(1, 8):
        low, high = bounds(parts[f'canopy_{i}_mesh'])
        middle, r = (low + high) / 2, (high.x - low.x + high.y - low.y) / 4
        for _ in range(drops):
            a, far = rnd.uniform(0, math.tau), r * rnd.uniform(0.72, 1.06)
            x, y = middle.x + far * math.cos(a), middle.y + far * math.sin(a)
            z = low.z + rnd.uniform(-0.55, 0.06)
            long = rnd.uniform(0.03, 0.085)
            box('drop', (x, y, z - long / 2), (0.0032, 0.0032, long), water)


def surroundings(name, parts):
    name = name.split('-')[0]
    if name == 'drizzle':  # their washing line under the ceiling, and their weather
        line = principled('cord', hexa('#8a7452'), rough=0.8)
        box('line', (0, 0.0, 0.004), (4.2, 0.012, 0.012), line)
        rain(parts)
    elif name == 'runner':
        boards(6.0, 6.0, 0.6, 0.2)
    elif name == 'auditor':
        boards(3.0, 4.0, 0.6)
    elif name == 'wakeup':
        boards(2.0, 2.4, 0.4, 0.12)
    elif name == 'timothy':  # on the sewing table, beside the reel his thread came from
        box('table', (0, 0.0, -0.011), (2, 0.50, 0.022), principled('table', hexa('#5a3520'), rough=0.45))
        wood, thread = principled('reel', hexa('#b98a55'), rough=0.5), principled('silk', hexa('#a8262a'), rough=0.6, sheen=0.3)
        def reel(u, v):
            r = 0.0165 if v < 0.10 or v > 0.90 else 0.0128 + 0.0006 * math.sin(v * 190)
            return (0.062 + r * math.cos(u * math.tau), 0.035 + r * math.sin(u * math.tau), 0.042 * (1 - v))
        o = sheet_of('reel', 40, 90, reel, thread)
        o.data.materials.append(wood)
        for f in o.data.polygons:
            f.material_index = int(f.center.z < 0.0045 or f.center.z > 0.0375)
        top = sheet_of('reel top', 40, 6, lambda u, v: (0.062 + 0.0165 * v * math.cos(u * math.tau), 0.035 + 0.0165 * v * math.sin(u * math.tau), 0.042), wood)
    elif name == 'gloam':
        wall, floor = principled('old wall', hexa('#4a4430'), rough=0.9), principled('floor', hexa('#4a2f1c'), rough=0.42)
        trim, dark = principled('panelling', hexa('#3a2216'), rough=0.5), principled('seam', hexa('#120a06'), rough=0.9)
        for side in (-1, 1):
            box('side wall', (side * 5.6, 0, 3.6), (0.2, 24, 7.2), wall)
            box('wainscot', (side * 5.45, 0, 0.7), (0.14, 24, 1.4), trim)
        box('far wall', (0, 5.0, 3.6), (11.4, 0.2, 7.2), wall)
        box('floor', (0, -3, -0.1), (11.4, 24, 0.2), floor)
        box('ceiling', (0, -1, 7.2), (11.4, 14, 0.2), principled('plaster', hexa('#39302a'), rough=0.9))
        pieces = load(bpy.context.scene, os.path.join(ROOMS, 'furniture-decor'))  # a chair that will be gone in a moment
        chair = pieces.get('armchair')
        keep = [chair, *chair.children_recursive] if chair else []
        if chair:
            chair.location, chair.rotation_mode, chair.rotation_euler = (1.5, -5.0, 0), 'XYZ', (0, 0, math.radians(-38))
            chair.scale = (1.35, 1.35, 1.35)
        for o in [o for o in pieces.values() if o not in keep]:
            bpy.data.objects.remove(o)
        for i in range(22):
            box('seam', (-5.4 + i * 0.5, -3, 0.002), (0.03, 24, 0.008), dark)
    elif name == 'linen':
        box('ceiling', (0, 0.8, 4.86), (8, 5.2, 0.1), principled('plaster', hexa('#5f5a40'), rough=0.95))
        for y, z, s in ((3.2, 4.72, 0.22), (3.1, 4.76, 0.12)):
            box('cornice', (0, y, z), (8, s, s), principled('stucco', hexa('#5a4c36'), rough=0.9))
    elif name == 'dupe':
        wood = principled('door frame', hexa('#4a2a18'), rough=0.42)
        gilt = principled('gilt', hexa('#b98a3c'), rough=0.35, metal=0.7)
        gone = holdout()
        for side in (-1, 1):
            box('wall', (side * 3.05, 0.02, 2), (4.0, 0.05, 8), gone)
            box('jamb', (side * 1.17, -0.05, 1.45), (0.24, 0.16, 2.98), wood)
            box('bead', (side * 1.075, -0.14, 1.47), (0.05, 0.05, 2.92), wood)
            box('bead', (side * 1.26, -0.13, 1.47), (0.06, 0.07, 3.0), wood)
            box('foot', (side * 1.17, -0.08, 0.14), (0.3, 0.24, 0.32), wood)
            box('block', (side * 1.17, -0.08, 3.06), (0.3, 0.22, 0.3), wood)
        box('wall', (0, 0.02, 5.0), (2.4, 0.05, 4.0), gone)
        box('lintel', (0, -0.05, 3.04), (2.2, 0.16, 0.24), wood)
        box('cornice', (0, -0.1, 3.24), (2.86, 0.3, 0.09), wood)
        box('plate', (0, -0.15, 3.045), (0.42, 0.03, 0.15), gilt)
        box('floor', (0, -1.2, -0.06), (9, 2.5, 0.1), principled('floor', hexa('#3a2416'), rough=0.5))


# ---- a sitting: the model, the painter's place and the window
def bounds(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def lamp(scene, name, where, target, color, power, size):
    light = bpy.data.lights.new(name, 'AREA')
    light.shape, light.size, light.color, light.energy = 'DISK', size, color, power
    o = bpy.data.objects.new(name, light)
    o.location = where
    o.rotation_euler = (target - where).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(o)
    return o


def sitting(name, quick=False):
    s = SITTERS[name]
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12 if quick else s.get('samples', 32)
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = (240, 300) if quick else (WIDE * OVER, TALL * OVER)
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_mode = 'RGBA'
    world = bpy.data.worlds.new(name)
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.42, 0.36, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = s.get('air', 0.10)
    parts = load(scene, s['file'], s['clip'], s['at'], s.get('glow', 2.2), s.get('tweak'))
    bpy.context.view_layer.update()
    for gone in s.get('without', ()):
        parts[gone].hide_render = True
    surroundings(name, parts)
    bpy.context.view_layer.update()

    low, high = bounds(parts[s['face']])
    face = (low + high) / 2
    turn, rise, tall = math.radians(s['turn']), math.radians(s['rise']), s['tall']
    back = Vector((math.sin(turn) * math.cos(rise), -math.cos(turn) * math.cos(rise), math.sin(rise)))
    right = Vector((math.cos(turn), math.sin(turn), 0))
    up = back.cross(right)
    eye = bpy.data.cameras.new(name)
    eye.sensor_fit, eye.sensor_height = 'VERTICAL', 24
    eye.lens = s.get('lens', 58)
    eye.clip_start, eye.clip_end = 0.01, 200
    away = tall * eye.lens / 24
    u, v = s['spot']
    middle = face + right * (0.5 - u) * tall * 0.8 - up * (0.5 - v) * tall
    camera = bpy.data.objects.new(name, eye)
    camera.matrix_world = Matrix.Translation(middle + back * away) @ Matrix((right, up, back)).transposed().to_4x4()
    scene.collection.objects.link(camera)
    scene.camera = camera

    k = tall * s.get('reach', 1.0)
    key, rim, fill = (x * k * k for x in s.get('light', (34, 26, 4)))
    a, b, c = s.get('window', (-0.95, 0.85, 0.85))
    lamp(scene, 'window', face + (right * a + up * b + back * c) * k, face, (1.0, 0.78, 0.52), key, 0.55 * k)
    lamp(scene, 'cold rim', face + (right * 0.95 + up * 0.45 - back * 0.75) * k, face, (0.45, 0.66, 1.0), rim, 0.45 * k)
    lamp(scene, 'room', face + (right * 0.7 - up * 0.2 + back * 1.4) * k, face, (1.0, 0.7, 0.5), fill, 1.2 * k)
    bpy.context.view_layer.update()

    spots = []
    for corner in [Vector((x, y, z)) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]:
        p = world_to_camera_view(scene, camera, corner)
        spots.append((p.x, 1 - p.y))
    xs, ys = [p[0] for p in spots], [p[1] for p in spots]
    json.dump({'face': [min(xs), min(ys), max(xs), max(ys)]}, open(os.path.join(RAW, name + '.json'), 'w'))
    return scene


def render(name, quick=False):
    began = time.time()
    scene = sitting(name, quick)
    scene.render.filepath = os.path.join(RAW, name + ('-quick' if quick else '') + '.exr')
    bpy.ops.render.render(write_still=True, scene=scene.name)
    print('RENDERED', name, round(time.time() - began, 1), 's', flush=True)


# ---- the painter
def read(path):
    picture = bpy.data.images.load(path, check_existing=False)
    w, h = picture.size
    px = np.empty(w * h * 4, dtype=np.float32)
    picture.pixels.foreach_get(px)
    bpy.data.images.remove(picture)
    return px.reshape(h, w, 4)[::-1].copy()  # the first row is the upper one


def smear(img, radius):
    """A soft blur: three box blurs one after the other, across and down."""
    radius = int(radius)
    if radius < 1:
        return img
    flat = img.ndim == 2
    img = (img[:, :, None] if flat else img).astype(np.float64)
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * 3
            pad[axis] = (radius + 1, radius)
            total = np.cumsum(np.pad(img, pad, mode='edge'), axis=axis)
            a, b = [slice(None)] * 3, [slice(None)] * 3
            a[axis], b[axis] = slice(2 * radius + 1, None), slice(None, -(2 * radius + 1))
            img = (total[tuple(a)] - total[tuple(b)]) / (2 * radius + 1)
    img = img.astype(np.float32)
    return img[:, :, 0] if flat else img


def clouds(rng, h, w, cell):
    """Soft noise around 0, about -1 to 1."""
    gh, gw = h // cell + 3, w // cell + 3
    grid = rng.normal(size=(gh, gw)).astype(np.float32)
    y, x = np.arange(h) / cell, np.arange(w) / cell
    iy, ix = y.astype(int), x.astype(int)
    fy, fx = y - iy, x - ix
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
    a = grid[iy][:, ix] * (1 - fx) + grid[iy][:, ix + 1] * fx
    b = grid[iy + 1][:, ix] * (1 - fx) + grid[iy + 1][:, ix + 1] * fx
    return ((a * (1 - fy) + b * fy) * 1.3).astype(np.float32)


def to_screen(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - 0.055).astype(np.float32)


def to_light(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def backdrop(rng, h, w, code, spot):
    """A plain wall: one colour, with a soft lighter patch behind the head and clouds of thin paint. In light values."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x / w, y / h
    base = np.array(hexa(code), np.float32)
    patch = np.exp(-(((x - spot[0] - 0.10) / 0.40) ** 2 + ((y - spot[1] - 0.03) / 0.36) ** 2))
    shade = 0.26 + 0.98 * patch + 0.12 * x
    shade *= 1 + 0.16 * np.tanh(clouds(rng, h, w, h // 6)) + 0.07 * np.tanh(clouds(rng, h, w, h // 15))
    tint = clouds(rng, h, w, h // 5)[:, :, None] * np.array((0.10, 0.02, -0.10), np.float32)
    warm = patch[:, :, None] * np.array((0.10, 0.06, -0.04), np.float32)
    return np.maximum(base * shade[:, :, None] * (1 + tint + warm), 0)


STAMPS = {}


def stamps(width, length):
    """Marks of a flat bristle brush in 24 directions and 4 kinds."""
    key = (round(width), round(length))
    if key in STAMPS:
        return STAMPS[key]
    rng = np.random.default_rng(int(width * 100 + length))
    sets = []
    for turn in range(24):
        a = math.pi * turn / 24
        c, s = math.cos(a), math.sin(a)
        rx = int(abs(c) * length / 2 + abs(s) * width / 2) + 2
        ry = int(abs(s) * length / 2 + abs(c) * width / 2) + 2
        y, x = np.mgrid[-ry:ry + 1, -rx:rx + 1].astype(np.float32)
        kinds = []
        for _ in range(4):
            along, across = x * c + y * s, -x * s + y * c
            across = across + width * 0.10 * rng.uniform(-1, 1) * np.cos(along / length * math.pi)  # a little bent
            hairs = max(4, int(width / 1.6))
            comb = rng.uniform(0.45, 1.0, hairs + 4)
            ends = rng.uniform(-0.16, 0.16, hairs + 4) * length
            place = np.clip((across / width + 0.5) * hairs + 1, 0, hairs + 2)
            i = place.astype(int)
            f = place - i
            hair = comb[i] * (1 - f) + comb[i + 1] * f
            end = ends[i] * (1 - f) + ends[i + 1] * f
            side = np.clip((width / 2 - np.abs(across)) / max(1.0, width * 0.12) + 0.3, 0, 1)
            tip = np.clip((length / 2 - np.abs(along + end * 0.6)) / max(1.0, length * 0.16) + 0.2, 0, 1)
            dry = 1 - 0.35 * np.clip(along / length + 0.5, 0, 1) * (1 - hair)
            kinds.append(((side * tip * dry).astype(np.float32), (side * tip * hair).astype(np.float32)))
        sets.append((ry, rx, kinds))
    STAMPS[key] = sets
    return sets


def directions(img, radius, field):
    """Where a stroke should run at every place: along the shapes, and where nothing happens along a soft field."""
    grey = smear(img @ np.array((0.35, 0.5, 0.15), np.float32), max(1, radius // 3))
    gy, gx = np.gradient(grey)
    xx, yy, xy = (smear(v, radius) for v in (gx * gx, gy * gy, gx * gy))
    weak = 1.2e-6
    run = 0.5 * np.arctan2(2 * xy + weak * np.sin(2 * field), xx - yy + weak * np.cos(2 * field)) + math.pi / 2
    return run


def paint_layer(canvas, relief, target, rng, width, stretch, step, run, wanted, opacity, wobble):
    h, w = target.shape[:2]
    soft = smear(target, width * 0.22)
    ys, xs = np.mgrid[step // 2:h:step, step // 2:w:step]
    ys = np.clip(ys.ravel() + rng.integers(-step // 2, step // 2 + 1, ys.size), 0, h - 1)
    xs = np.clip(xs.ravel() + rng.integers(-step // 2, step // 2 + 1, xs.size), 0, w - 1)
    keep = wanted(canvas, soft)[ys, xs] > rng.random(ys.size)
    ys, xs = ys[keep], xs[keep]
    order = rng.permutation(ys.size)
    ys, xs = ys[order], xs[order]
    colors = soft[ys, xs] * (1 + rng.normal(0, wobble, (ys.size, 1)) + rng.normal(0, wobble * 0.25, (ys.size, 3)))
    colors = np.clip(colors, 0, 1).astype(np.float32)
    turns = np.round((run[ys, xs] + rng.normal(0, 0.10, ys.size)) / math.pi * 24).astype(int) % 24
    kinds = rng.integers(0, 4, ys.size)
    sets = stamps(width, width * stretch)
    for y, x, color, turn, kind in zip(ys.tolist(), xs.tolist(), colors, turns.tolist(), kinds.tolist()):
        ry, rx, marks = sets[turn]
        mark, ridge = marks[kind]
        y0, x0, y1, x1 = max(0, y - ry), max(0, x - rx), min(h, y + ry + 1), min(w, x + rx + 1)
        part = (slice(y0 - y + ry, y1 - y + ry), slice(x0 - x + rx, x1 - x + rx))
        m = mark[part] * opacity
        spot = canvas[y0:y1, x0:x1]
        spot += m[:, :, None] * (color - spot)
        high = relief[y0:y1, x0:x1]
        high += m * (ridge[part] - high)
    return ys.size


def cracks(rng, h, w, cell):
    """Distance to the nearest border between cells of dry paint, in pixels."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x = x + cell * 0.22 * clouds(rng, h, w, int(cell * 0.8)) + cell * 0.06 * clouds(rng, h, w, max(3, cell // 6))
    y = y + cell * 0.22 * clouds(rng, h, w, int(cell * 0.8)) + cell * 0.06 * clouds(rng, h, w, max(3, cell // 6))
    gh, gw = h // cell + 8, w // cell + 8
    px = rng.random((gh, gw)).astype(np.float32)
    py = rng.random((gh, gw)).astype(np.float32)
    ix, iy = np.floor(x / cell).astype(int), np.floor(y / cell).astype(int)
    near, second = np.full((h, w), 1e9, np.float32), np.full((h, w), 1e9, np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = np.clip(ix + dx + 3, 0, gw - 1), np.clip(iy + dy + 3, 0, gh - 1)
            d = np.hypot((ix + dx + px[cy, cx]) * cell - x, (iy + dy + py[cy, cx]) * cell - y)
            second = np.minimum(second, np.maximum(d, near))
            near = np.minimum(near, d)
    return second - near


def finish(name, canvas, relief, rng):
    """Raised paint, canvas, varnish, cracks and dark edges; then the small picture."""
    h, w = canvas.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ridge = smear(relief, 1)
    slope = (np.roll(ridge, (-1, -1), (0, 1)) - np.roll(ridge, (1, 1), (0, 1)))
    slope[:2], slope[-2:], slope[:, :2], slope[:, -2:] = 0, 0, 0, 0
    grey = canvas @ np.array((0.3, 0.55, 0.15), np.float32)
    canvas = canvas * (1 + 0.62 * slope[:, :, None]) + 0.07 * np.maximum(slope, 0)[:, :, None] * (0.3 + grey[:, :, None])
    pitch = 3.2 * OVER
    weave = np.sin(x * math.tau / pitch) * np.sin(y * math.tau / pitch) + 0.5 * np.sin((x + y) * math.tau / pitch)
    canvas = canvas * (1 + 0.020 * weave * (1.2 - grey))[:, :, None]
    # cracks in the light places only
    vivid = smear(canvas.max(2) - canvas.min(2), 4)  # no cracks in flames and glowing eyes
    light = np.clip((smear(grey, 5) - 0.36) / 0.22, 0, 1) * np.clip(1.6 - vivid * 3.2, 0, 1) * np.clip(0.75 + 0.6 * clouds(rng, h, w, 130), 0, 1)
    big, small = cracks(rng, h, w, 54), cracks(rng, h, w, 23)
    line = np.maximum(np.clip(1.5 - big / 1.5, 0, 1), 0.6 * np.clip(1.4 - small / 1.3, 0, 1))
    canvas = canvas * (1 - 0.40 * light * line)[:, :, None]
    # yellow varnish: a warm veil that lifts the blacks and dims the blues
    canvas = np.clip(canvas, 0, 1)
    canvas = canvas * np.array((1.03, 0.985, 0.86), np.float32) + np.array((0.030, 0.021, 0.012), np.float32) * (1 - canvas)
    # dark edges, not quite regular
    u, v = np.abs(x / w - 0.5) * 2, np.abs(y / h - 0.5) * 2
    edge = (u ** 4.5 + v ** 4.5) ** (1 / 4.5) + 0.035 * clouds(rng, h, w, 110)
    canvas = canvas * (1 - 0.60 * np.clip((edge - 0.66) / 0.40, 0, 1) ** 1.6)[:, :, None]
    canvas = np.clip(canvas, 0, 1)
    small = to_light(canvas).reshape(TALL, OVER, WIDE, OVER, 3).mean((1, 3))
    return to_screen(small)


def save(picture, path, quality=82, kind='WEBP'):
    h, w = picture.shape[:2]
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = to_light(picture)
    image = bpy.data.images.new('out', w, h, float_buffer=True)
    image.pixels.foreach_set(px[::-1].ravel())
    scene = bpy.context.scene
    scene.view_settings.view_transform, scene.view_settings.look = 'Standard', 'None'
    scene.view_settings.exposure, scene.view_settings.gamma = 0, 1
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode = kind, 'RGB'
    if kind == 'WEBP':
        settings.quality = quality
    image.save_render(path, scene=scene)
    bpy.data.images.remove(image)


def grade(light, gain):
    """From light to a painter's tones: soft in the highlights, colours kept."""
    x = np.maximum(light * gain, 0)
    peak = x.max(2, keepdims=True)
    kept = x / np.maximum(peak, 1e-6) * (1 - np.exp(-peak * 1.15))
    each = 1 - np.exp(-x * 1.15)
    return to_screen(0.6 * kept + 0.4 * each)


def reference(name, rng, quick=False):
    s = SITTERS[name]
    px = read(os.path.join(RAW, name + ('-quick' if quick else '') + '.exr'))
    h, w = px.shape[:2]
    alpha = np.clip(px[:, :, 3], 0, 1)
    light = np.clip(px[:, :, :3], 0, 12)
    wall = backdrop(rng, h, w, s['cloth'], s['spot'])
    # the sitter's own shadow on the wall, thrown away from the window
    away = (int(h * 0.045), int(w * 0.09))
    shadow = np.roll(smear(alpha, h // 40), away, (0, 1))
    shadow[:away[0]], shadow[:, :away[1]] = 0, 0
    wall = wall * (1 - 0.42 * shadow)[:, :, None]
    gain = s.get('gain', 1.0)
    whole = light * gain + wall * (1 - alpha)[:, :, None]
    bright = np.maximum(whole - 0.75, 0)
    unit = max(1, w // 240)
    whole = whole + s.get('halo', 1.0) * (0.10 * smear(bright, unit * 2) + 0.10 * smear(bright, unit * 8) + 0.05 * smear(bright, unit * 22))
    return grade(whole, 1.0), alpha


def paint(name, target, alpha, face, rng, calm=1.0):
    """The same picture again, stroke by stroke."""
    h, w = target.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    fx, fy = (face[0] + face[2]) / 2 * w, (face[1] + face[3]) / 2 * h
    rx, ry = max(0.16, (face[2] - face[0]) * 0.58) * w, max(0.14, (face[3] - face[1]) * 0.58) * h
    near = np.clip(1.35 - np.sqrt(((x - fx) / rx) ** 2 + ((y - fy) / ry) ** 2), 0, 1)
    near = np.clip(near * 2, 0, 1) * smear(alpha, 6)
    body = np.clip(smear(alpha, 5) * 1.6, 0, 1)
    field = clouds(rng, h, w, h // 5) * 1.5 + 0.9
    canvas = np.empty_like(target)
    canvas[:] = np.array((0.20, 0.13, 0.08), np.float32)  # a brown ground
    relief = np.full((h, w), 0.5, np.float32)

    def off(limit, where):
        def wanted(now, soft):
            gap = smear(np.abs(now - soft).sum(2), 2)
            return np.clip(gap / limit - 0.35, 0, 1) * where
        return wanted
    everywhere = np.ones((h, w), np.float32)
    count = paint_layer(canvas, relief, target, rng, 46, 2.6, 15, directions(target, 26, field), lambda now, soft: everywhere, 0.84, 0.085 * calm)
    count += paint_layer(canvas, relief, target, rng, 25, 3.2, 10, directions(target, 14, field), lambda now, soft: 0.22 + 0.78 * body, 0.80, 0.075 * calm)
    fine = directions(target, 8, field)
    count += paint_layer(canvas, relief, target, rng, 13, 3.6, 6, fine, off(0.11, 0.10 + 0.90 * body), 0.84, 0.050)
    count += paint_layer(canvas, relief, target, rng, 7.5, 3.8, 4, directions(target, 4, field), off(0.10, body), 0.86, 0.040)
    thin = directions(target, 3, field)
    count += paint_layer(canvas, relief, target, rng, 4.6, 3.6, 3, thin, off(0.085, np.clip(0.45 * body + near, 0, 1)), 0.88, 0.030)
    count += paint_layer(canvas, relief, target, rng, 3.2, 3.4, 2, thin, off(0.095, near), 0.9, 0.022)
    sharp = np.clip(target + 0.7 * (target - smear(target, 2)), 0, 1)
    hold = (0.06 * body + 0.20 * near)[:, :, None]
    canvas = canvas * (1 - hold) + sharp * hold
    return canvas, relief, count


def missing(rng, h, w):
    """Where a portrait has been taken away: the wall kept its colour there; the nail is still in it."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    bare = backdrop(rng, h, w, UMBER, (0.38, 0.46))
    wall = bare * 0.60
    a = math.radians(-1.3)
    cx, cy = (x / w - 0.5) * 0.8, y / h - 0.545
    u, v = cx * math.cos(a) + cy * math.sin(a), -cx * math.sin(a) + cy * math.cos(a)
    inside = np.maximum(np.abs(u) / 0.262, np.abs(v) / 0.335)
    edge = np.minimum(0.262 - np.abs(u), 0.335 - np.abs(v)) * h  # pixels inside the shape
    pale = np.clip(edge / 9 + 0.5, 0, 1)
    light = bare * 1.02 + np.array((0.030, 0.024, 0.016), np.float32)
    wall = wall * (1 - pale)[:, :, None] + light * pale[:, :, None]
    dust = np.where(edge < 0, np.exp(np.minimum(edge, 0) / 26), 0) * (0.50 + 0.25 * (v > 0))  # the dirt that gathered along the frame
    wall = wall * (1 - 0.70 * np.clip(dust, 0, 1))[:, :, None]
    drip = np.exp(-((x / w - 0.5) / 0.012) ** 2) * np.clip((y / h - 0.125) * 12, 0, 1) * np.clip(1 - (y / h - 0.13) / 0.42, 0, 1)
    wall = wall * (1 - 0.30 * drip * (0.7 + 0.3 * clouds(rng, h, w, 40)))[:, :, None]
    px, py, split = 1.02 * w, 0.16 * h, np.zeros((h, w), np.float32)  # a crack in the plaster runs on through the pale place
    while px > 0.50 * w:
        qx, qy = px - rng.uniform(14, 34), py + rng.uniform(-10, 44)
        for t in np.linspace(0, 1, 24):
            ax, ay = int(px + (qx - px) * t), int(py + (qy - py) * t)
            if 3 <= ax < w - 4 and 3 <= ay < h - 4:
                split[ay - 1:ay + 2, ax - 1:ax + 2] = 1
        px, py = qx, qy
    split = np.clip(smear(split, 1) * 1.5, 0, 1)
    wall = wall * (1 - 0.72 * split)[:, :, None]
    target = grade(wall, 1.25)
    nx, ny = 0.5 * w, 0.125 * h
    for i in range(60):  # its shadow, long and to the lower right
        t = i / 59
        r = np.hypot(x - nx - t * 78, y - ny - t * 84)
        target *= (1 - 0.055 * np.clip(12 - 5 * t - r, 0, 1) * (1 - 0.6 * t))[:, :, None]
    for i in range(40):  # the shank, then the head
        t = i / 39
        r = np.hypot(x - nx - 5 + t * 5, y - ny + 2 + t * 5)
        m = np.clip(8.5 - r, 0, 1)[:, :, None]
        target = target * (1 - m) + np.array((0.16, 0.13, 0.11), np.float32) * m
    r = np.hypot((x - nx + 2), (y - ny + 6))
    m = np.clip(19 - r, 0, 1)[:, :, None]
    ball = np.clip(1 - np.hypot(x - nx + 7, y - ny + 13) / 25, 0, 1)[:, :, None]
    target = target * (1 - m) + (np.array((0.17, 0.14, 0.12), np.float32) + ball ** 1.5 * np.array((0.62, 0.53, 0.40), np.float32)) * m
    alpha = np.clip(60 - np.hypot(x - nx - 12, y - ny - 10), 0, 1)
    alpha = np.maximum(alpha, np.maximum(np.clip(2 - np.abs(edge) / 9, 0, 1), np.clip(smear(split, 5) * 6, 0, 1)))
    return target.astype(np.float32), alpha.astype(np.float32), (0.42, 0.06, 0.60, 0.20)


def portrait(name):
    began = time.time()
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    if name == 'locked':
        target, alpha, face = missing(rng, TALL * OVER, WIDE * OVER)
    else:
        target, alpha = reference(name, rng)
        face = SITTERS[name].get('fine') or json.load(open(os.path.join(RAW, name + '.json')))['face']
    canvas, relief, count = paint(name, target, alpha, face, rng, 0.5 if name == 'locked' else 1.0)
    if name == 'locked':
        relief *= 0.6
    picture = finish(name, canvas, relief, rng)
    path, quality = os.path.join(OUT, name + '.webp'), 82
    save(picture, path, quality)
    while os.path.getsize(path) > 45000 and quality > 60:
        quality -= 3
        save(picture, path, quality)
    print('PAINTED', name, count, 'strokes', round(time.time() - began, 1), 's', os.path.getsize(path), 'bytes, quality', quality, flush=True)


def tile(pictures, across, gap=14, ground=(0.07, 0.055, 0.045)):
    h, w = pictures[0].shape[:2]
    down = math.ceil(len(pictures) / across)
    sheet = np.empty((down * (h + gap) + gap, across * (w + gap) + gap, 3), np.float32)
    sheet[:] = ground
    for i, p in enumerate(pictures):
        y, x = gap + (i // across) * (h + gap), gap + (i % across) * (w + gap)
        sheet[y:y + h, x:x + w] = p
    return sheet


bpy.ops.wm.read_factory_settings(use_empty=True)
for i, name in enumerate(names):  # porter@0.3@-20 tries another moment and another place to stand
    if '@' in name:
        name, at, *turn = name.split('@')
        names[i] = f'{name}-{i}'
        SITTERS[names[i]] = {**SITTERS[name], 'at': float(at), **({'turn': float(turn[0])} if turn else {})}
names = names or list(ORDER)
if what == 'quick':
    pictures = []
    for name in names:
        if name in SITTERS:
            render(name, True)
            pictures.append(reference(name, np.random.default_rng(1), True)[0])
    save(tile(pictures, 5, 6), os.path.join(RAW, 'quick.png'), kind='PNG')
if what in ('render', 'both'):
    for name in names:
        if name in SITTERS:
            render(name)
if what in ('paint', 'both'):
    for name in names:
        portrait(name)
if what == 'sheet':
    pictures = [read(os.path.join(OUT, n + '.webp'))[:, :, :3] for n in names]
    save(tile(pictures, 7), SHEET, kind='PNG')
    small = [p.reshape(200, 3, 160, 3, 3).mean((1, 3)) for p in pictures]
    save(tile(small, 7, 8), os.path.join(RAW, 'small.png'), kind='PNG')
if what == 'scene':
    for name in names:
        if name in SITTERS:
            sitting(name)
    for scene in list(bpy.data.scenes):
        if scene.name not in SITTERS:
            bpy.data.scenes.remove(scene)
    bpy.ops.wm.save_as_mainfile(filepath=SCENE, compress=True)
print('READY', what, flush=True)
