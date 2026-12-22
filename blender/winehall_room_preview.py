"""Pictures of the finished Great Cellar: blender --background --factory-startup --threads 4 --python blender/winehall_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/winehall-*.png. SHOTS=entrance,tun picks some."""
import json
import math
import os
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'winehall.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
for mat in list(bpy.data.materials):
    shader = mat.node_tree.nodes['Principled BSDF']
    if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 5; continue
    col = mat.node_tree.nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    mat.node_tree.links.new(col.outputs['Color'], shader.inputs['Base Color'])

# The game's own door casing and furniture.
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'furniture-wood.glb')); fresh = [o for o in bpy.data.objects if o not in before]; keep = {}
bpy.context.view_layer.update()
for o in fresh:
    top = o
    while top.parent: top = top.parent
    if o.type == 'MESH':
        for m in o.data.materials:
            if not any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in m.node_tree.nodes) and o.data.color_attributes: a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = o.data.color_attributes[0].name; m.node_tree.links.new(a.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
        keep.setdefault(top.name.split('.')[0], []).append((o.data, o.matrix_world.copy()))
print('FURNITURE', {k: len(v) for k, v in keep.items()})
for o in fresh: bpy.data.objects.remove(o)


def furnish(name, x, d, turn):
    for data, m in keep.get(name, []): o = bpy.data.objects.new('game_' + name, data); o.matrix_world = Matrix.Translation((x, d, 0)) @ Matrix.Rotation(turn, 4, 'Z') @ m; scene.collection.objects.link(o)


for d, turn in ((.28, math.pi), (32 - .28, 0)): furnish('doorframe', 0, d, turn); furnish('doorleaf', 0, d, turn)
for s in layout['wardrobes']: furnish('wardrobe', s['x'], -s['z'], s['rotY'])
for s in layout['dressers']: furnish('dresser', s['x'], -s['z'], s['rotY'])
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT'); data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 560, .12, False; data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.36, .22, .14, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .30
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 1120)); scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.0, 1.7), (.9, 20, 2.1), 72), 'left': ((1.6, 5.6, 1.7), (-9, 13, 1.9), 72), 'tun': ((.4, 11.4, 1.7), (4.9, 19, 2.0), 72), 'home': ((3.4, 14.9, 1.7), (4.3, 21, 1.85), 66), 'tasting': ((4.7, 24.2, 1.7), (7.6, 27.8, 1.25), 70), 'glass': ((5.1, 26.2, 1.6), (6.2, 26.95, .8), 48),
         'cooper': ((-5.2, 26.2, 1.7), (-8.4, 31.6, 1.2), 72), 'exit': ((0, 23.5, 1.7), (0, 32, 2.3), 72), 'back': ((1.0, 30.8, 1.7), (-.8, 16, 2.2), 72), 'right': ((-1.8, 5.0, 1.7), (9, 11, 1.9), 72), 'face': ((-6.4, 8.2, 1.7), (-11, 9.9, 1.9), 66), 'aisle': ((8.6, 2.2, 1.7), (7.6, 20, 2.0), 72), 'up': ((0, 12.8, 1.7), (-3.4, 18, 5.6), 76), 'above': ((0, -5.5, 25), (0, 15.4, 0), 58)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, to, angle = SHOTS[name]; cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9); cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('vault', 'arch_t', 'arch_l', 'lantern') or obj.name.startswith(('gate', 'endwall')) and obj.location.y < 5: obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'winehall-{name}.png'); bpy.ops.render.render(write_still=True)
