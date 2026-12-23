"""Pictures of src/assets/rooms/items.glb as the player sees them, and the inventory icons.

    blender --background --factory-startup --python blender/items_preview.py [-- held frames padlock paper fusebox lever gate picture icons scene]

`held` shows the lower right of the frame, `frames` the whole frame; a held piece's name shows only that one, `close` goes nearer.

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


def padlock_pictures(s, o):
    s.only('padlock')
    wall(s)
    front_lamps(s, 0.42)
    a = s.shoot((0, 0.02, 0.78), (0, 0, 0.05), 42, (640, 640), 0.10)
    for k, turns in enumerate((1, 9, 4, 7, 5)):
        o[f'wheel{k + 1}'].rotation_euler.x = math.radians(36 * turns)
    o['shackle'].location.z += 0.06
    o['shackle'].rotation_euler.z = math.radians(-38)
    b = s.shoot((0.30, 0.16, 0.62), (0, -0.01, 0.05), 46, (640, 640), 0.10)
    s.save('padlock', [[a, b]])
    for k in range(5):
        o[f'wheel{k + 1}'].rotation_euler.x = 0
    o['shackle'].location.z -= 0.06
    o['shackle'].rotation_euler.z = 0
    s.clear()


def paper_pictures(s, o):
    s.only('codepaper', 'fuse')
    s.slab((3, 0.1, 3), (0, -0.05, 0))
    o['fuse'].location = B((0.26, 0, 0.02))
    s.lamp((-0.4, 0.6, -0.1), 3.2, '#ffd2a0', 0.05)
    s.lamp((0.6, 0.5, 0.5), 1.2, '#ffc080', 0.05)
    a = s.shoot((0.04, 0.42, 0.30), (0.04, 0, 0.0), 50, (760, 560), 0.12)
    b = s.shoot((0.31, 0.16, 0.20), (0.26, 0.018, 0.02), 40, (600, 560), 0.12)
    s.save('paper-fuse', [[a, b]])
    o['fuse'].location = (0, 0, 0)
    s.clear()


def fusebox_pictures(s, o):
    s.only('fusebox', 'fuse')
    wall(s)
    front_lamps(s, 1.0)
    door, switch, fuse_node = o['door'], o['switch'], o['fuse']
    old = fuse_node.matrix_world.copy()
    fuse_node.parent = o['socket2']
    a = s.shoot((-0.5, 1.15, 2.5), (0, 0.86, 0.1), 48, (560, 660), 0.08)
    door.rotation_euler.z = math.radians(-112)
    b = s.shoot((0.10, 1.10, 2.35), (0, 0.86, 0.1), 48, (560, 660), 0.08)
    switch.rotation_euler.x += math.radians(100)
    c = s.shoot((0.42, 0.98, 1.05), (0.02, 0.76, 0.08), 50, (560, 660), 0.08)
    switch.rotation_euler.x -= math.radians(100)
    door.rotation_euler.z = 0
    fuse_node.parent = None
    fuse_node.matrix_world = old
    s.save('fusebox', [[a, b, c]])
    s.clear()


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
def candle():
    """Revive: a slim candle with a soft blue flame in a brass holder. Only for the icon."""
    spun(brass, [(0, 0), (0.040, 0), (0.046, 0.003), (0.052, 0.010), (0.049, 0.011), (0.041, 0.006), (0.016, 0.005), (0.012, 0.010), (0.010, 0.016), (0.017, 0.022), (0.020, 0.030), (0.0195, 0.036), (0.0145, 0.037)], sides=28, angle=40)
    rod(brass, curve([(0.044, 0.008, 0), (0.066, 0.014, 0), (0.074, 0.030, 0), (0.060, 0.041, 0), (0.044, 0.032, 0), (0.046, 0.016, 0)], 5), 0.0036, 8)
    spun(enamel, [(0.0135, 0.030), (0.0130, 0.100), (0.0138, 0.1035), (0.0125, 0.1050), (0.0050, 0.1020), (0, 0.1015)], sides=18, angle=60)
    for a, y, r in ((20, 0.082, 0.0042), (95, 0.090, 0.0034), (-50, 0.070, 0.0046), (-110, 0.088, 0.0036)):
        c, d = math.cos(math.radians(a)) * 0.0130, math.sin(math.radians(a)) * 0.0130
        rod(enamel, [(c, 0.1035, d), (c * 1.06, (0.1035 + y) / 2, d * 1.06), (c * 1.05, y, d * 1.05)], lambda t, q=r: q * (0.7 + 0.5 * t), 7)
    rod(ink, [(0, 0.101, 0), (0.001, 0.110, 0)], 0.0012, 5)
    rings, tones = [], []
    for k in range(12):
        t = k / 11
        r = 0.0125 * math.sin(math.pi * min(1, t * 0.95 + 0.05) ** 0.60) ** 0.9 * (1 - 0.25 * t) if k < 11 else 0.0003
        rings.append([(0.002 * math.sin(t * 3) + r * math.cos(math.tau * j / 14), 0.1065 + 0.056 * t, -r * math.sin(math.tau * j / 14)) for j in range(14)])
        tones += [(0.10, 0.25, 0.85) if t < 0.12 else (0.16 + 0.5 * math.sin(math.pi * t), 0.45 + 0.45 * math.sin(math.pi * t), 1.0)] * 14
    tint(loft(glow_soul, rings), tones)


def icon_lighter():
    thing_lighter()
    first = len(parts)
    lighter_lid()
    carry(parts[first:], Matrix.Translation(V(*LID)) @ Matrix.Rotation(math.radians(118), 4, 'Z') @ Matrix.Translation(-V(*LID)))
    lighter_flame()


def icon_flashlight():
    thing_flashlight()
    flashlight_lens()


def fatten(objs, by):
    """Bolder shapes for small pictures."""
    for o in objs:
        out = {}   # split edges must move together
        for v in o.data.vertices:
            key = tuple(round(c, 6) for c in v.co)
            out[key] = out.get(key, Vector()) + v.normal
        for v in o.data.vertices:
            v.co += out[tuple(round(c, 6) for c in v.co)].normalized() * by


def icon_key():
    """Bow at the top right, bit at the lower left, the tag hanging in the free corner."""
    thing_key()
    ring = parts.pop()
    a = math.radians(KEY_TURN)
    c = V(0.026 * math.cos(a), 0.026 * math.sin(a), 0)
    carry(parts[:], Matrix.Translation(c) @ Matrix.Rotation(math.radians(222 - KEY_TURN), 4, 'Z') @ Matrix.Translation(-c))
    first = len(parts)
    keep(ring)
    key_tag()
    carry(parts[first:], Matrix.Translation(c + V(0.0150, -0.0270, 0.004)) @ Matrix.Scale(1.25, 4) @ Matrix.Translation(-V(*HOOK)))
    fatten(parts[:first], 0.0014)


def icon_crucifix():
    thing_crucifix()
    fatten(parts, 0.0012)
    for o in parts:
        place(o, scale=(1.08, 1.2, 0.84))


def icon_lockpick():
    one_pick(ebony, 26, [(0.0010, 0.006), (0.0045, 0.012), (0.0105, 0.0145)], 0.044, 0.105)
    one_pick(brass, -14, [(0.0040, 0.004), (-0.0030, 0.008), (0.0040, 0.012), (-0.0010, 0.016)], 0.044, 0.105)
    carry(parts[-2:], Matrix.Translation(V(0.004, 0, 0.009)))
    first = len(parts)
    sheet(leather, coil(0.006, 0.0165, 1.8, -0.050, 0.0185, 18) + [(-0.02, 0.0018), (0.02, 0.0022), (0.052, 0.0030), (0.066, 0.0085)], 0.0040, 0.086)
    sheet(leather_light, [(-0.024, 0.0055), (0.0, 0.0058), (0.044, 0.0064)], 0.0030, 0.040)
    carry(parts[-1:], Matrix.Translation(V(0, 0, 0.021)))
    for k in range(4):
        rod(steel if k % 2 else brass, [(-0.016 + 0.018 * k, 0.0075, 0.016), (-0.016 + 0.018 * k, 0.0085, -0.018), (-0.013 + 0.018 * k, 0.0085, -0.030)], 0.0026, 6)
    carry(parts[first:], Matrix.Translation(V(0.0, -0.036, -0.022)) @ Matrix.Rotation(math.radians(62), 4, 'X'))


# name: (what to build, turn about y, tip about x, roll in the picture)
ICON = {'lighter': (icon_lighter, 24, 10, -7), 'flashlight': (icon_flashlight, 148, 14, 33), 'key': (icon_key, 14, 4, 0), 'lockpick': (icon_lockpick, 16, 12, 0),
        'vitamins': (thing_vitamins, 14, 14, -12), 'crucifix': (icon_crucifix, 24, 6, -9), 'revive': (candle, -18, 14, 0)}


def icons():
    s = Set()
    scene = s.scene
    scene.render.film_transparent = True
    scene.cycles.samples = 48
    os.makedirs(ICONS, exist_ok=True)
    made, tiles = {}, []
    for name, (build, yaw, tip, roll) in ICON.items():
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
    s.lamp((-1.5, 1.9, 2.2), 62, '#ffd9a8', 0.5)
    s.lamp((1.9, 0.9, -1.0), 85, '#7fa4ff', 0.3)
    s.lamp((-1.6, -0.6, -1.4), 30, '#8fb0ff', 0.3)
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
    s.save('icons', [tiles[:8], tiles[8:] + [np.ones((256, 316, 4), dtype=np.float32) * (0.10, 0.075, 0.065, 1)]])


def stand_scene(s, o):
    """The scene to walk round in: everything side by side."""
    room_x = {'padlock': -1.0, 'codepaper': -0.55, 'fuse': -0.25}
    for k, name in enumerate(HOLD):
        o[name].location = B((-1.6 + 0.62 * k, 1.35, 0.6))
    for name, x in room_x.items():
        o[name].location = B((x, 0.90 if name != 'padlock' else 1.15, 0.6))
    for name, x in (('fusebox', 3.0), ('wall_lever', 4.4), ('iron_gate', 6.8), ('secret_picture', -3.0)):
        o[name].location = B((x, 0, 0))
    o['secret_niche'].location = B((-3.0, 0, 0))
    o['leaf'].rotation_euler.z = math.radians(-70)
    o['door'].rotation_euler.z = math.radians(-105)
    s.only(*[r.name for r in o if r.parent is None and r.type == 'EMPTY'])
    s.slab((14, 0.1, 6), (2, -0.05, 1.5))
    s.slab((1.4, 0.05, 0.6), (-0.6, 0.874, 0.6))
    s.lamp((-1, 2.8, 3.4), 130)
    s.lamp((5, 2.8, 3.4), 130)
    s.save('all', [[s.shoot((1.6, 1.9, 6.6), (1.6, 1.5, 0), 50, (1100, 550), 0.07)]])
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'items.blend'), compress=True)


SHOTS = {'held': held_pictures, 'padlock': padlock_pictures, 'paper': paper_pictures, 'fusebox': fusebox_pictures, 'lever': lever_pictures, 'gate': gate_pictures, 'picture': picture_pictures, 'scene': stand_scene}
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
    glow_soul = real('glow-soul', '#ffffff', 0.5, 0.0, '#6fb0ff')
    icons()
