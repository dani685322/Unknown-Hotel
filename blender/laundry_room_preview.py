"""Pictures of the finished laundry: blender --background --factory-startup --python blender/laundry_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/laundry-*.png. SHOTS=entrance,person picks some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'laundry.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
for mat in list(bpy.data.materials):
    shader = mat.node_tree.nodes['Principled BSDF']
    if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = {'glow-bulb': 3.0}.get(mat.name, 2.2); continue
    col = mat.node_tree.nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    mat.node_tree.links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing, wardrobes and dressers."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


for y in (.475, 30 - .475): block('door', (3.0, .45, 4.0), (0, y, 0), 0, (.10, .035, .015)); block('leaf', (2.0, .5, 3.2), (0, y, 0), 0, (.16, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 560, .12, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.23, .26, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .3
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 1120)); scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.0, 1.7), (.3, 26, 1.8), 72), 'first-lane': ((1.5, 6.4, 1.7), (-4.5, 9.6, 1.6), 72), 'lamp': ((-2.0, 9.3, 1.7), (.2, 12.4, 1.4), 74), 'hall': ((-4.7, 12.6, 1.7), (4, 17.6, 1.3), 74), 'person': ((-.7, 15.6, 1.7), (1.3, 18, 1.25), 62),
         'behind': ((2.6, 19.7, 1.7), (1.0, 18, 1.2), 66), 'cabinet': ((-5.2, 13.6, 1.7), (-8.4, 14.7, 1.2), 66), 'uniforms': ((-1.3, 18.5, 1.7), (1.4, 21.4, 1.5), 74), 'chute': ((5.4, 18.5, 1.7), (8.7, 19.8, 1.4), 66), 'exit': ((0, 23.6, 1.7), (0, 30, 2.0), 72),
         'back': ((1.6, 28.8, 1.7), (-1.6, 14, 1.9), 74), 'boilers': ((3.4, 4.9, 1.7), (8.6, 2.4, 1.2), 70), 'wall': ((-3.0, 4.6, 1.7), (-7.6, .6, 1.3), 74), 'above': ((0, -5.5, 24), (0, 14.6, 0), 58), 'face': ((1.1, 16.6, 1.7), (1.27, 18, 1.2), 62), 'rush': ((-2, 7.4, 1.7), (0, 14, 3.4), 78)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('bay', 'lamp') or obj.name.startswith(('gate', 'end')) and obj.location.y < 5: obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'laundry-{name}.png')
    bpy.ops.render.render(write_still=True)
