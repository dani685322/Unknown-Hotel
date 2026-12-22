"""Pictures of the lost property office: blender --background --factory-startup --threads 4 --python blender/lostproperty_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/lostproperty-*.png. SHOTS=entrance,exit picks some, WIDE=1120 sets the size, KEEPER=1 puts a dummy where the keeper stands."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'lostproperty.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-moon': .8, 'glow-lamp': 1.6, 'glow-fire': 1.4}.get(mat.name, 1.0); continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing, wardrobes and dressers."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


L = layout['size']['length']
for d in (.485, L - .485): block('door', (3.0, .45, 4.0), (0, d, 0), 0, (.10, .035, .015)); block('leaf', (2.3, .5, 3.4), (0, d, 0), 0, (.16, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
if os.environ.get('KEEPER'): k = layout['keeper']; block('keeper', (1.0, .7, 2.6), (k['x'], -k['z'], 0), k['rotY'], (.10, .10, .14))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 330, .4, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.25, .25, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .32
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 800))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.0, 1.7), (.1, 12, 1.85), 74), 'counter': ((.4, 8.6, 1.7), (6, 9.1, 1.9), 74), 'wares': ((2.35, 10.4, 1.7), (4.0, 8.4, 1.0), 66), 'holes': ((2.4, 10.4, 1.7), (7.5, 10.9, 2.0), 62), 'stove': ((-.9, 8.0, 1.7), (-7.2, 9.2, 1.35), 66), 'umbrellas': ((-3.7, 12.6, 1.7), (-7.5, 13.6, 1.2), 66),
         'clocks': ((-3.6, 13.9, 1.7), (-4.3, 18, 2.6), 72), 'exit': ((1.0, 11.4, 1.7), (.1, 18, 2.2), 74), 'window': ((1.4, 13.6, 1.7), (4.4, 17.8, 1.9), 70), 'back': ((-.8, 16.9, 1.7), (.6, 7, 1.9), 76), 'corner': ((-1.4, 7.6, 1.7), (-7.0, 2.4, 1.9), 72), 'right': ((.4, 5.2, 1.7), (6.4, 1.0, 1.7), 72), 'sign': ((.6, 4.6, 1.7), (3.2, 7.6, 3.1), 52),
         'cage': ((-1.75, 8.4, 1.6), (-3.05, 9.0, 1.15), 54), 'four': ((-1.0, 15.9, 1.7), (-2.3, 17.8, 1.7), 56), 'till': ((2.7, 5.0, 1.7), (4.3, 6.6, 1.15), 56), 'above': ((0, -4.5, 17), (0, 8.3, 0), 52)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = .1
    for obj in scene.objects:  # from above, the roof is off
        if obj.name.split('.')[0] in ('ceiling', 'garland', 'hung') or obj.name.startswith('doorwall') and obj.location.y < 5: obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'lostproperty-{name}.png')
    bpy.ops.render.render(write_still=True)
