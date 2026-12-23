"""Pictures of src/assets/rooms/items.glb as the player sees them, and the inventory icons.

    blender --background --factory-startup --python blender/items_preview.py [-- held frames finds lever gate picture icons scene]

`held` shows the lower right of the frame, `frames` the whole frame; a held piece's name shows only that one, `close` goes nearer.
`icons` makes the four icons in ICON, or only those named after it (the older three are in items_preview_before_sign.py).

Pictures go to pictures/items-*.png, icons to src/assets/icons/*.webp, the scene to blender/scenes/items.blend.
"""
import os
import sys
os.environ['ITEMS_ONLY_DEFINE'] = '1'
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'items.py'), encoding='utf8') as items_file:
    exec(compile(items_file.read(), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'items.py'), 'exec'))
ICONS = os.path.join(ROOT, 'src', 'assets', 'icons')
FACTORS = {}   # base colours as written in the file


def hook_colours(layer):
    for mat in list(bpy.data.materials):
        if mat.name.startswith('~') or not mat.node_tree or 'coloured' in mat:
            continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get('Principled BSDF')
        if not shader:
            continue
        mat['coloured'] = 1
        for link in list(shader.inputs['Base Color'].links):
            links.remove(link)
        mix, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        mix.inputs[6].default_value = FACTORS.get(mat.name) or shader.inputs['Base Color'].default_value
        col.layer_name = layer
        links.new(col.outputs['Color'], mix.inputs[7])
        links.new(mix.outputs[2], shader.inputs['Base Color'])
        if mat.name.startswith('glow') and 'off' not in mat.name:
            for link in list(shader.inputs['Emission Color'].links):
                links.remove(link)
            links.new(mix.outputs[2], shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value = 2.6
        if mat.name.startswith('glass'):
            mat.surface_render_method = 'BLENDED'


class Set(Studio):
    """The studio of the furniture, but drawn by the processor: the graphics card is often busy."""

    def __init__(self):
        Studio.__init__(self)
        self.scene.render.engine = 'CYCLES'
        c = self.scene.cycles
        c.device, c.samples, c.use_denoising = 'CPU', int(os.environ.get('SAMPLES', 20)), True
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 3, 1, 2, 6
        self.scene.render.use_persistent_data = True

    def shoot(self, eye, target, fov=72, size=(1600, 900), sky=0.05, crop=None):
        """crop: (left, right, bottom, top) as parts of the frame."""
        scene, cam = self.scene, self.camera
        cam.data.sensor_fit, cam.data.angle = 'VERTICAL', math.radians(fov)
        self.sky.default_value = (sky, sky * 0.93, sky * 0.95, 1)
        cam.location = B(eye)
        cam.rotation_euler = (B(target) - B(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.render.use_border = scene.render.use_crop_to_border = bool(crop)
        if crop:
            scene.render.border_min_x, scene.render.border_max_x, scene.render.border_min_y, scene.render.border_max_y = crop
        path = os.path.join(PICTURES, 'items-_tile.png')
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        w, h = image.size
        pixels = np.empty(w * h * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(path)
        return pixels.reshape(h, w, 4)

    def save(self, name, rows):
        whole = np.concatenate([np.concatenate(r, axis=1) for r in rows[::-1]], axis=0)
        out = bpy.data.images.new(name, whole.shape[1], whole.shape[0])
        out.pixels.foreach_set(whole.astype(np.float32).ravel())
        out.filepath_raw, out.file_format = os.path.join(PICTURES, f'items-{name}.png'), 'PNG'
        out.save()
        bpy.data.images.remove(out)
        print('PICTURE', name)


def room(s):
    s.slab((8, 0.1, 9), (0, -1.65, -3))
    s.slab((8, 6, 0.1), (0, 1, -5))
    s.slab((0.1, 6, 9), (-1.8, 1, -3))
    s.slab((0.1, 6, 9), (1.8, 1, -3))


def held_pictures(s, o):
    room(s)
    tiles, wides = [], []
    for name, at in HOLD.items():
        if any(w in HOLD for w in words) and name not in words:
            continue
        s.only(name)
        o[name].location = B(at)
        lamps = len(s.extra)
        if name == 'held_lighter':
            s.lamp((at[0], at[1] + 0.095, at[2]), 0.28, '#ffae5c', 0.012)
            s.lamp((-0.5, 0.4, 0.2), 3.0, '#ffd0a0')
        elif name == 'held_flashlight':
            s.lamp((0.2, 0.3, -2.4), 9, '#ffe9c0')
            s.lamp((-0.5, 0.5, 0.1), 4.5, '#ffd0a0')
        else:
            s.lamp((-0.45, 0.45, 0.05), 5.0, '#ffcf98')
        s.lamp((1.1, 0.35, -1.3), 1.6, '#8fa8ff')
        if 'frames' in words:
            wides.append(s.shoot((0, 0, 0), (0, 0, -1), 72, (640, 360), 0.16))
        elif 'close' in words:
            tiles.append(s.shoot((0, 0, 0), (0, 0, -1), 72, (3200, 1800), 0.16, (0.62, 0.84, 0.10, 0.56)))
        else:
            tiles.append(s.shoot((0, 0, 0), (0, 0, -1), 72, (1600, 900), 0.16, (0.53, 0.93, 0.0, 0.66)))
        for lamp in s.extra[lamps:]:
            o.remove(lamp)
        del s.extra[lamps:]
        o[name].location = (0, 0, 0)
    row = 3 if len(tiles) == 6 else max(1, len(tiles))
    if tiles:
        s.save('held' if row == 3 else 'held-part', [tiles[k:k + row] for k in range(0, len(tiles), row)])
    if wides:
        s.save('held-frames', [wides[:3], wides[3:]])
    s.clear()


def wall(s, z=-0.05):
    s.slab((9, 9, 0.1), (0, 2, z))


def front_lamps(s, reach, power=1.0):
    s.lamp((-1.1 * reach, 1.6 * reach, 1.9 * reach), 34 * power * reach ** 2, '#ffd2a0', 0.1 * reach)
    s.lamp((1.6 * reach, 0.5 * reach, 1.5 * reach), 9 * power * reach ** 2, '#ffb070', 0.1 * reach)
    s.lamp((1.5 * reach, 1.4 * reach, 0.3 * reach), 8 * power * reach ** 2, '#8fa8ff', 0.1 * reach)


def find_pictures(s, o):
    """The sign, the flask and the pass key as they lie in a drawer."""
    tiles = []
    for name, reach in (('crucifix', 0.30), ('vitamins', 0.24), ('lockpicks', 0.26)):
        s.only(name)
        s.slab((3, 0.1, 3), (0, -0.05, 0))
        s.lamp((-0.35, 0.55, 0.15), 3.0, '#ffd2a0', 0.05)
        s.lamp((0.5, 0.4, 0.4), 1.2, '#ffc080', 0.05)
        tiles.append(s.shoot((0.0, reach * 1.05, reach * 0.72), (0, 0, 0), 48, (560, 480), 0.12))
        s.clear()
    s.save('finds', [tiles])


def lever_pictures(s, o):
    s.only('wall_lever')
    wall(s)
    front_lamps(s, 0.75)
    a = s.shoot((0, 0.62, 1.45), (0, 0.52, 0.05), 46, (440, 660), 0.08)
    b = s.shoot((0.72, 0.85, 1.05), (0, 0.50, 0.12), 50, (440, 660), 0.08)
    o['handle'].rotation_euler.x += math.radians(80)
    c = s.shoot((-0.80, 0.75, 1.05), (0, 0.45, 0.12), 50, (440, 660), 0.08)
    o['handle'].rotation_euler.x -= math.radians(80)
    d = s.shoot((0, 1.6, 3.6), (0, 1.75, 0), 60, (300, 660), 0.08)
    s.save('lever', [[a, b, c, d]])
    s.clear()


def gate_pictures(s, o):
    s.only('iron_gate')
    s.slab((9, 0.1, 9), (0, -0.05, 0))
    wall(s, -2.5)
    front_lamps(s, 2.2)
    a = s.shoot((0, 1.65, 3.6), (0, 1.8, 0), 66, (700, 700), 0.08)
    b = s.shoot((0.9, 1.65, 1.5), (0.1, 1.9, 0), 66, (700, 700), 0.08)
    s.save('gate', [[a, b]])
    s.clear()


def picture_pictures(s, o):
    s.only('secret_picture', 'secret_niche')
    for x, w, y, h in ((-2.6, 4, 1, 4), (2.6, 4, 1, 4), (0, 1.2, 2.45, 1.1)):   # a wall with the hole in it
        s.slab((w, h, 0.03), (x, y if w != 4 else 1, -0.0155))
    s.slab((9, 0.1, 5), (0, -0.05, 2.5))
    front_lamps(s, 1.4)
    a = s.shoot((0, 1.45, 2.6), (0, 1.1, 0), 56, (640, 700), 0.08)
    o['leaf'].rotation_euler.z = math.radians(-100)
    b = s.shoot((0.5, 1.5, 2.5), (-0.1, 1.05, 0), 58, (640, 700), 0.08)
    o['leaf'].rotation_euler.z = 0
    s.save('picture', [[a, b]])
    s.clear()


# ---------------------------------------------------------------- icons
def night_lamp():
    """Revive: the Night Lamp of the house, a small oil lamp with a green shade over an amber flame. Only for the icon."""
    spun(brass, [(0, 0), (0.036, 0), (0.040, 0.003), (0.040, 0.007), (0.030, 0.011), (0.014, 0.016), (0.009, 0.022), (0.012, 0.027), (0.024, 0.032), (0.0315, 0.041), (0.0320, 0.050), (0.026, 0.058), (0.013, 0.062), (0.013, 0.066), (0.017, 0.068), (0.017, 0.072), (0.009, 0.074), (0, 0.074)], sides=30, angle=40)
    for y in (0.0405, 0.0505):
        keep(torus('part', gold_light, 0.0322, 0.0010, B((0, y, 0)), (0, 0, 0), 30, 4))
    rod(brass, [(0.0325, 0.046, 0), (0.041, 0.046, 0)], 0.0022, 6)   # little wheel for the wick
    spun(gold_light, [(0, -0.0022), (0.0070, -0.0022), (0.0070, 0.0022), (0, 0.0022)], sides=12)
    carry(parts[-1:], Matrix.Translation(V(0.042, 0.046, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
    for a in (20, 140, 260):   # three wires carry the shade
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        rod(brass, curve([(0.015 * c, 0.070, 0.015 * d), (0.036 * c, 0.078, 0.036 * d), (0.045 * c, 0.098, 0.045 * d), (0.045 * c, 0.114, 0.045 * d)], 4), 0.0015, 5)
    spun(shade_green, [(0.0560, 0.1080), (0.0575, 0.1095), (0.0560, 0.1130), (0.0500, 0.1260), (0.0390, 0.1390), (0.0260, 0.1480), (0.0150, 0.1520), (0.0135, 0.1550)], sides=34, angle=70)
    spun(shade_lit, [(0.0140, 0.1505), (0.0250, 0.1465), (0.0378, 0.1375), (0.0486, 0.1250), (0.0545, 0.1090)], sides=34, angle=70)
    spun(brass, [(0.0145, 0.1530), (0.0165, 0.1550), (0.0165, 0.1590), (0.0110, 0.1610), (0.0060, 0.1650), (0.0085, 0.1700), (0.0060, 0.1750), (0, 0.1765)], sides=20, angle=50)
    rings, tones = [], []
    for k in range(13):
        t = k / 12
        r = 0.0135 * math.sin(math.pi * min(1, t * 0.95 + 0.05) ** 0.60) ** 0.9 * (1 - 0.25 * t) if k < 12 else 0.0003
        rings.append([(0.002 * math.sin(t * 3) + r * math.cos(math.tau * j / 14), 0.0745 + 0.050 * t, -r * math.sin(math.tau * j / 14)) for j in range(14)])
        tones += [(1.0, 0.26 + 0.30 * math.sin(math.pi * t), 0.01 + 0.05 * math.sin(math.pi * t) ** 2)] * 14
    tint(loft(glow_amber, rings), tones)


def fatten(objs, by):
    """Bolder shapes for small pictures."""
    for o in objs:
        out = {}   # split edges must move together
        for v in o.data.vertices:
            key = tuple(round(c, 6) for c in v.co)
            out[key] = out.get(key, Vector()) + v.normal
        for v in o.data.vertices:
            v.co += out[tuple(round(c, 6) for c in v.co)].normalized() * by


def icon_crucifix():
    door_sign()
    path = [(-0.0330, 0.0830, 0.0050), (-0.0330, 0.1050, 0.0080), (-0.0240, 0.1300, 0.0020), (0.0, 0.1420, 0.0), (0.0240, 0.1300, 0.0020), (0.0330, 0.1050, 0.0080), (0.0330, 0.0830, 0.0050)]
    rod(ribbon_green, curve(path, 6), 0.0030, 7)


def icon_vitamins():
    flask()
    fatten(parts, 0.0006)


def icon_lockpick():
    """Bow at the top left, the three teeth at the lower right, the tag in the free corner."""
    pass_key()
    fatten(parts, 0.0016)
    turn_z(parts[:], -138)
    first = len(parts)
    ribbon_and_tag((0, 0, 0), 0.044)
    carry(parts[first:], Matrix.Translation(V(-0.012, -0.014, 0.004)) @ Matrix.Scale(1.35, 4))


# name: (what to build, turn about y, tip about x, roll in the picture)
ICON = {'lockpick': (icon_lockpick, 10, 6, 0), 'vitamins': (icon_vitamins, -20, 12, -11), 'crucifix': (icon_crucifix, 14, 4, -6), 'revive': (night_lamp, -14, 7, 0)}


def icons():
    s = Set()
    scene = s.scene
    scene.render.film_transparent = True
    scene.cycles.samples = 48
    os.makedirs(ICONS, exist_ok=True)
    made, tiles = {}, []
    for name, (build, yaw, tip, roll) in ICON.items():
        if any(w in ICON for w in words[words.index('icons'):]) and name not in words:
            continue
        random.seed(5)
        build()
        obj = fine(take(), None, 0.05, 0.42)
        turn = Matrix.Rotation(math.radians(roll), 4, 'Z') @ Matrix.Rotation(math.radians(tip), 4, 'X') @ Matrix.Rotation(math.radians(yaw), 4, 'Y')
        carry([obj], turn)
        pts = np.array([(v.co.x, v.co.z, -v.co.y) for v in obj.data.vertices])
        lo, hi = pts.min(0), pts.max(0)
        size = max(hi[0] - lo[0], hi[1] - lo[1])
        k = 1.0 / size   # everything one metre large, in the middle
        carry([obj], Matrix.Scale(k, 4) @ Matrix.Translation(-V(*((lo + hi) / 2))))
        obj.hide_render = True
        made[name] = obj
    hook_colours('Col')
    for mat in bpy.data.materials:   # brass must read as brass without a room to mirror
        if mat.name in ('brass', 'steel') and mat.node_tree:
            mat.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.45
    flame = bpy.data.materials.get('glow-amber')
    if flame:   # amber, not white
        shader = flame.node_tree.nodes['Principled BSDF']
        for link in list(shader.inputs['Base Color'].links):
            flame.node_tree.links.remove(link)
        shader.inputs['Base Color'].default_value, shader.inputs['Emission Strength'].default_value = (0, 0, 0, 1), 1.0
    s.lamp((-1.5, 1.9, 2.2), 62, '#ffd9a8', 0.5)
    s.lamp((1.9, 0.9, -1.0), 85, '#cfe2b8', 0.3)
    s.lamp((-1.6, -0.6, -1.4), 30, '#dfe0b8', 0.3)
    s.lamp((1.2, -0.6, 2.4), 16, '#ffc890', 0.5)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    s.camera.data.type = 'ORTHO'
    s.camera.data.ortho_scale = 1.045
    s.sky.default_value = (0.20, 0.17, 0.16, 1)
    scene.render.resolution_x = scene.render.resolution_y = 256
    s.camera.location, s.camera.rotation_euler = B((0, 0, 4)), (math.pi / 2, 0, 0)
    for name, obj in made.items():
        obj.hide_render = False
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.color_mode = 'RGBA'
        path = os.path.join(ICONS, name + '.webp')
        for quality in (92, 84, 76, 66, 55):
            scene.render.image_settings.quality = quality
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            if os.path.getsize(path) < 14000:
                break
        print('ICON', name, os.path.getsize(path), 'bytes, quality', quality)
        obj.hide_render = True
        image = bpy.data.images.load(path, check_existing=False)
        pixels = np.empty(256 * 256 * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        px = pixels.reshape(256, 256, 4)
        back = np.ones((256, 256, 4), dtype=np.float32) * (0.10, 0.075, 0.065, 1)
        back[..., :3] = px[..., :3] * px[..., 3:] + back[..., :3] * (1 - px[..., 3:])
        small = np.ones((256, 60, 4), dtype=np.float32) * (0.10, 0.075, 0.065, 1)
        cut = back[:252, :252].reshape(42, 6, 42, 6, 4).mean((1, 3))   # about the size in the inventory
        small[100:142, 9:51] = cut
        tiles += [back, small]
    s.save('icons', [tiles])


def stand_scene(s, o):
    """The scene to walk round in: everything side by side."""
    room_x = {'crucifix': -1.0, 'vitamins': -0.6, 'lockpicks': -0.25}
    for k, name in enumerate(HOLD):
        o[name].location = B((-1.6 + 0.62 * k, 1.35, 0.6))
    for name, x in room_x.items():
        o[name].location = B((x, 0.90, 0.6))
    for name, x in (('wall_lever', 3.4), ('iron_gate', 6.0), ('secret_picture', -3.0)):
        o[name].location = B((x, 0, 0))
    o['secret_niche'].location = B((-3.0, 0, 0))
    o['leaf'].rotation_euler.z = math.radians(-70)
    s.only(*[r.name for r in o if r.parent is None and r.type == 'EMPTY'])
    s.slab((14, 0.1, 6), (2, -0.05, 1.5))
    s.slab((1.4, 0.05, 0.6), (-0.6, 0.874, 0.6))
    s.lamp((-1, 2.8, 3.4), 130)
    s.lamp((5, 2.8, 3.4), 130)
    s.save('all', [[s.shoot((1.6, 1.9, 6.6), (1.6, 1.5, 0), 50, (1100, 550), 0.07)]])
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'items.blend'), compress=True)


SHOTS = {'held': held_pictures, 'finds': find_pictures, 'lever': lever_pictures, 'gate': gate_pictures, 'picture': picture_pictures, 'scene': stand_scene}
words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [*SHOTS, 'icons']
if any(w in HOLD or w == 'frames' for w in words) and 'held' not in words:
    words.append('held')
if any(w in SHOTS for w in words):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    for obj in bpy.data.objects:
        obj.rotation_mode = 'XYZ'
        obj['rest'] = 0
    layer = next(m.color_attributes[0].name for m in bpy.data.meshes if m.color_attributes)
    FACTORS.update({m['name']: tuple(m['pbrMetallicRoughness'].get('baseColorFactor', (1, 1, 1, 1))) for m in read_glb()[1]['materials']})
    hook_colours(layer)
    studio = Set()
    for word, shot in SHOTS.items():
        if word in words:
            shot(studio, bpy.data.objects)
if 'icons' in words:
    start(61)
    exec(compile(open(os.path.join(HERE, 'items.py'), encoding='utf8').read().split('# ---------------------------------------------------------------- build')[1], 'items.py', 'exec'))
    glow_amber = real('glow-amber', '#ffffff', 0.5, 0.0, '#ffb45a')
    shade_green, shade_lit = look('shade_green', '#1f6b41', gloss), look('shade_lit', '#e8c77a', gloss)
    icons()
