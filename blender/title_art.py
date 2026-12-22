# The picture behind the title screen: a hallway of the hotel, planned by the game itself and traced by Cycles.
# Rendered twice from the same spot, once with the lamps on and once in the dark with something at the far end,
# so that the page can let the lamps flicker by fading one picture into the other.
# blender --background --factory-startup --python title_art.py -- <plan.json> <assets folder> <out folder> [width] [samples]
import bpy, json, math, os, struct, sys
import numpy as np
from mathutils import Matrix, Vector

plan_file, assets, out = sys.argv[sys.argv.index('--') + 1:][:3]
rest = sys.argv[sys.argv.index('--') + 4:]
WIDTH = int(rest[0]) if rest else 960
SAMPLES = int(rest[1]) if len(rest) > 1 else 48
plan = json.load(open(plan_file))
W, L, H = plan['room']['width'], plan['room']['length'], plan['room']['height']

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.threads_mode = 'FIXED'
scene.render.threads = max(2, (os.cpu_count() or 4) // 2)  # the PC is shared with other work
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA') if os.environ.get('ART_GPU') else ():
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        cards = [d for d in prefs.devices if d.type == kind]
        if cards:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            print('RENDER ON', kind, [d.name for d in cards])
            break
    except TypeError:
        continue


# game (x right, y up, -z ahead) to Blender (x right, y ahead, z up)
def at(x, y, z):
    return Vector((x, -z, y))


FACTORS = {}


def read_factors(path):
    """The colour, roughness and metal of a GLB's own materials; vertex colours are multiplied with these."""
    with open(path, 'rb') as f:
        head = f.read(20)
        doc = json.loads(f.read(struct.unpack('<I', head[12:16])[0]))
    for m in doc.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        FACTORS[(os.path.basename(path), m['name'])] = (pbr.get('baseColorFactor', [1, 1, 1, 1])[:3], pbr.get('roughnessFactor', 1), pbr.get('metallicFactor', 1))


def principled(name, color=None, rough=0.5, metal=0.0, attribute=None, emit=None, strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    if attribute:
        node = nodes.new('ShaderNodeAttribute')
        node.attribute_name = attribute
        tint = nodes.new('ShaderNodeVectorMath')
        tint.operation = 'MULTIPLY'
        tint.inputs[1].default_value = color or (1, 1, 1)
        links.new(node.outputs['Color'], tint.inputs[0])
        links.new(tint.outputs[0], shader.inputs['Base Color'])
        if emit:
            links.new(tint.outputs[0], shader.inputs['Emission Color'])
    elif color:
        shader.inputs['Base Color'].default_value = (*color, 1)
    if emit and not attribute:
        shader.inputs['Emission Color'].default_value = (*emit, 1)
    shader.inputs['Emission Strength'].default_value = strength
    return mat


made = {}
glowing = []


def dress(mesh, file):
    """Gives an imported mesh a material that shows its vertex colours."""
    names = [a.name for a in mesh.color_attributes]
    attribute = names[0] if names else None
    for i, slot in enumerate(mesh.materials):
        old = slot.name.split('.')[0] if slot else 'walnut'
        key = (file, old, attribute)
        if key not in made:
            glow = old.startswith('glow')
            color, rough, metal = FACTORS.get((file, old), ((0.3, 0.2, 0.12), 0.5, 0.0))
            made[key] = principled(f'{old}-look', attribute=attribute, rough=rough * 0.8, metal=metal, emit=tuple(color) if glow else None, strength=6.0 if glow else 0.0, color=tuple(color))
            if glow:
                glowing.append((made[key], old))
        mesh.materials[i] = made[key]


library = {}


def load(file, prefix=''):
    before = set(bpy.data.objects)
    read_factors(os.path.join(assets, file))
    bpy.ops.import_scene.gltf(filepath=os.path.join(assets, file))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    for o in new:
        if o.type == 'MESH':
            dress(o.data, file)
    for top in [o for o in new if o.parent is None]:
        library[prefix + top.name.split('.')[0]] = [(o.data, o.matrix_world.copy()) for o in [top, *top.children_recursive] if o.type == 'MESH']
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)


for file, prefix in (('furniture-wood.glb', ''), ('furniture-decor.glb', ''), ('furniture-live.glb', ''), ('hall.glb', 'hall:')):
    load(file, prefix)
print('LIBRARY', len(library), sorted(library)[:80])

hall = bpy.data.collections.new('hall')
scene.collection.children.link(hall)


def place(piece, x, y, z, rot=0.0, sx=1.0, sz=1.0):
    if piece not in library:
        print('MISSING PIECE', piece)
        return
    move = Matrix.Translation(at(x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((sx, sz, 1, 1))
    for mesh, own in library[piece]:
        o = bpy.data.objects.new(piece, mesh)
        o.matrix_world = move @ own
        hall.objects.link(o)


for p in plan['placements']:
    place('hall:' + p['piece'], p['x'], p.get('y', 0), p['z'], p['rotY'], p.get('sx', 1), p.get('sz', 1))
for p in plan['props']:
    if p['kind'] == 'seating':  # two chairs and a table along the wall
        for shift, piece in ((-0.78, 'armchair'), (0.0, 'sidetable'), (0.78, 'armchair')):
            place(piece, p['x'], 0, p['z'] + shift, p['rotY'])
    else:
        place({'console': 'sidetable'}.get(p['kind'], p['kind']), p['x'], 0, p['z'], p['rotY'])
for p in plan['wardrobes']:
    place('wardrobe', p['x'], 0, p['z'], p['rotY'])
for p in plan['dressers']:
    place('dresser', p['x'], 0, p['z'], p['rotY'])


# ---- walls, floor and ceiling
def slab(name, size, where, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=where)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    return o


def hexa(code):
    c = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def wallpaper(name, wide, tall, tones, rough, flat=False):
    """Diamonds in the crimson wing's colours, painted by nodes along a wall, or over the floor when flat."""
    mat = principled(name, rough=rough)
    n, l = mat.node_tree.nodes, mat.node_tree.links
    geo = n.new('ShaderNodeNewGeometry')
    split = n.new('ShaderNodeSeparateXYZ')
    l.new(geo.outputs['Position'], split.inputs[0])

    def math_node(op, a, b=None, c=None):
        m = n.new('ShaderNodeMath')
        m.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                l.new(v, m.inputs[i])
        return m.outputs[0]
    along = split.outputs['X'] if flat else math_node('ADD', split.outputs['Y'], split.outputs['X'])
    up = split.outputs['Y'] if flat else split.outputs['Z']
    u = math_node('ABSOLUTE', math_node('SUBTRACT', math_node('FRACT', math_node('DIVIDE', along, wide)), 0.5))
    v = math_node('ABSOLUTE', math_node('SUBTRACT', math_node('FRACT', math_node('DIVIDE', up, tall)), 0.5))
    d = math_node('ADD', u, v)
    ring = math_node('ABSOLUTE', math_node('SUBTRACT', d, 0.5))
    line = math_node('LESS_THAN', ring, 0.022)
    inner = math_node('LESS_THAN', math_node('ABSOLUTE', math_node('SUBTRACT', d, 0.27)), 0.012)
    heart = math_node('LESS_THAN', d, 0.13)
    noise = n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1.3
    noise.inputs['Detail'].default_value = 6

    def mix(fac, a, b):
        m = n.new('ShaderNodeMix')
        m.data_type = 'RGBA'
        l.new(fac, m.inputs['Factor'])
        for name, value in (('A', a), ('B', b)):
            socket = [s for s in m.inputs if s.name == name and s.type == 'RGBA'][0]
            if isinstance(value, tuple):
                socket.default_value = (*value, 1)
            else:
                l.new(value, socket)
        return [s for s in m.outputs if s.type == 'RGBA'][0]
    base = mix(noise.outputs[0], hexa(tones[0]), hexa(tones[1]))
    one = mix(heart, base, hexa(tones[2]))
    two = mix(inner, one, hexa(tones[2]))
    three = mix(line, two, hexa(tones[3]))
    l.new(three, n['Principled BSDF'].inputs['Base Color'])
    return mat


paper = wallpaper('paper', 0.52, 0.74, ('#2f1210', '#5a2a22', '#8a4a35', '#c29a4e'), 0.72)
floor_wood = principled('boards', color=hexa('#2a1a10'), rough=0.34)
carpet = wallpaper('carpet', 1.16, 1.16, ('#2f0a0d', '#4d1217', '#7d5a26', '#a87d32'), 0.95, flat=True)
trim = principled('carpet edge', color=hexa('#a87d32'), rough=0.9)
plaster = principled('plaster', color=hexa('#2a211a'), rough=0.9)
for side in (-1, 1):
    slab('wall', (0.3, L + 1, H), (side * (W / 2 + 0.15), L / 2, H / 2), paper)
    slab('trim', (0.09, L, 0.012), (side * 1.66, L / 2, 0.017), trim)
for z in (0, L):
    for side in (-1, 1):
        slab('end', (W / 2 - 1.1, 0.3, H), (side * (W / 4 + 0.55), z + (0.15 if z else -0.15), H / 2), paper)
    slab('over', (2.3, 0.3, H - 3.1), (0, z + (0.15 if z else -0.15), H - (H - 3.1) / 2), paper)
slab('floor', (W, L, 0.2), (0, L / 2, -0.1), floor_wood)
slab('runner', (3.5, L, 0.012), (0, L / 2, 0.01), carpet)
slab('ceiling', (W, L, 0.2), (0, L / 2, H + 0.1), plaster)
seam = principled('seam', color=hexa('#0d0805'), rough=0.8)
for i in range(int(W / 0.42)):
    x = -W / 2 + 0.42 * i
    if abs(x) > 1.8:
        slab('seam', (0.012, L, 0.004), (x, L / 2, 0.001), seam)

# The last door, with its number.
wood = principled('door', color=hexa('#4a2414'), rough=0.36)
gold = principled('gold', color=hexa('#d6a54a'), rough=0.22, metal=1.0)
slab('door', (1.96, 0.12, 2.9), (0, L + 0.02, 1.45), wood)
for sx in (-0.46, 0.46):
    for z, tall in ((0.72, 0.95), (1.98, 1.15)):
        slab('panel', (0.72, 0.05, tall), (sx, L - 0.05, z), principled('panel', color=hexa('#5b2d19'), rough=0.36))
for sx in (-1.1, 1.1):
    slab('jamb', (0.26, 0.3, 3.1), (sx, L - 0.02, 1.55), wood)
slab('lintel', (2.62, 0.34, 0.3), (0, L - 0.02, 3.12), wood)
slab('plate', (0.7, 0.03, 0.32), (0, L - 0.09, 2.16), gold)
bpy.ops.object.text_add(location=(0, L - 0.11, 2.16), rotation=(math.pi / 2, 0, 0))
digits = bpy.context.object
digits.data.body = '001'
digits.data.size = 0.27
digits.data.extrude = 0.008
digits.data.align_x, digits.data.align_y = 'CENTER', 'CENTER'
digits.data.materials.append(seam)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0.8, L - 0.13, 1.2))
bpy.context.object.data.materials.append(gold)

# ---- light
lamp_lights, dark_lights = [], []


def point(where, color, power, size, group):
    light = bpy.data.lights.new('light', 'POINT')
    light.color, light.energy, light.shadow_soft_size = color, power, size
    o = bpy.data.objects.new('light', light)
    o.location = where
    scene.collection.objects.link(o)
    group.append(o)
    return o


WARM = (1.0, 0.58, 0.26)
chandelier = next((n for n in ('chandelier', 'chandelier_a', 'chandelier_small') if n in library), None)
for i, z in enumerate((-9.75, -19.5, -29.25)):
    if chandelier:
        place(chandelier, 0, H, z)
    point(at(0, 3.55, z), WARM, (300, 210, 300)[i], 0.18, lamp_lights)
sconce = next((n for n in ('sconce', 'wall_lamp', 'walllamp') if n in library), None)
for p in plan['lamps']:
    if sconce:
        place(sconce, p['x'], p['y'], p['z'], p['rotY'])
    side = 1 if p['x'] > 0 else -1
    point(at(p['x'] - side * 0.32, p['y'] + 0.2, p['z']), WARM, 26, 0.06, lamp_lights)
point(at(-0.5, 3.4, -1.0), (1.0, 0.66, 0.4), 130, 0.6, lamp_lights)  # the lamp behind you
for side in (-1.75, 1.75):  # beside the last door
    if sconce:
        place(sconce, side, 2.5, -L + 0.02, 0)
    point(at(side * 0.9, 2.75, -L + 0.75), WARM, 85, 0.1, lamp_lights)

# In the dark: moonlight through the windows, and something with a light of its own before the last door.
point(at(0, 2.2, -L + 6.0), (0.55, 0.75, 1.0), 420, 0.4, dark_lights)
point(at(0.1, 2.6, -17.6), (0.5, 0.7, 1.0), 260, 0.3, dark_lights)  # behind him, so that he stands out
point(at(0.9, 0.9, -12.6), (1.0, 0.42, 0.2), 70, 0.3, dark_lights)  # his own fire
point(at(3.6, 2.6, -8.0), (0.42, 0.55, 1.0), 120, 0.6, dark_lights)
point(at(-2.6, 3.0, -3.0), (0.4, 0.52, 1.0), 85, 0.8, dark_lights)
rush = []
rush_file = os.environ.get('RUSH_GLB', '')
if os.path.exists(rush_file):
    read_factors(rush_file)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=rush_file)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == 'MESH':
            dress(o.data, 'rush.glb')
    holder = bpy.data.objects.new('rush at the door', None)
    scene.collection.objects.link(holder)
    for o in [o for o in new if o.parent is None]:
        o.parent = holder
    holder.location = at(0.1, 1.95, -15.0)
    holder.scale = (1.25, 1.25, 1.25)
    rush = [o for o in new if o.type == 'MESH']

world = bpy.data.worlds.new('night')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.01, 0.008, 0.007, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0

eye = bpy.data.cameras.new('eye')
eye.lens = 24
eye.shift_x = -0.17  # the door sits in the right third, beside the title
camera = bpy.data.objects.new('eye', eye)
camera.location = at(-0.5, 1.55, -1.6)
camera.rotation_euler = (math.radians(90), 0, math.radians(-1.0))
scene.collection.objects.link(camera)
scene.camera = camera
eye.dof.use_dof = True
eye.dof.focus_distance = 16
eye.dof.aperture_fstop = 1.6

scene.render.resolution_x, scene.render.resolution_y = WIDTH, round(WIDTH * 9 / 16)
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.view_layers[0].use_pass_z = True


def smear(img, radius):
    """A soft blur: three box blurs one after the other, across and down."""
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * 3
            pad[axis] = (radius + 1, radius)
            total = np.cumsum(np.pad(img, pad, mode='edge'), axis=axis)
            a = [slice(None)] * 3
            b = [slice(None)] * 3
            a[axis], b[axis] = slice(2 * radius + 1, None), slice(None, -(2 * radius + 1))
            img = (total[tuple(a)] - total[tuple(b)]) / (2 * radius + 1)
    return img


def develop(raw, name, glow, exposure):
    """Lamps get a glow and the picture its film colours; done here because it costs seconds instead of minutes of mist."""
    picture = bpy.data.images.load(raw)
    w, h = picture.size
    px = np.empty(w * h * 4, dtype=np.float32)
    picture.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    light = np.minimum(px[:, :, :3], 14.0)
    bright = np.maximum(light - 0.55, 0)
    unit = max(1, w // 400)
    light = light + glow * (0.05 * smear(bright, unit) + 0.05 * smear(bright, unit * 5) + 0.06 * smear(bright, unit * 16))
    px[:, :, :3] = light
    out_image = bpy.data.images.new(name, w, h, float_buffer=True)
    out_image.pixels.foreach_set(px.ravel())
    scene.view_settings.exposure = exposure
    settings = scene.render.image_settings
    settings.file_format, settings.quality, settings.color_mode = 'WEBP', 84, 'RGB'
    out_image.save_render(os.path.join(out, name + '.webp'), scene=scene)
    settings.file_format = 'OPEN_EXR'


for name, lit in (('title-lit', True), ('title-dark', False)):
    if os.environ.get('ONLY', name) != name:
        continue
    for o in lamp_lights:
        o.hide_render = not lit
    for o in dark_lights + rush:
        o.hide_render = lit
    for mat, old in glowing:
        lamp = 'moon' not in old
        strength = (9.0 if lit else 0.0) if lamp else (1.2 if lit else 4.0)
        mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = strength
    if not lit:
        for o in rush:
            for m in o.data.materials:
                if m and m.name.startswith('glow'):
                    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 7.0
    scene.render.filepath = os.path.join(out, name + '.exr')
    bpy.ops.render.render(write_still=True)
    develop(scene.render.filepath, name, 1.0, 0.35 if lit else 0.7)
    print('DONE', name)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'title.blend'))
