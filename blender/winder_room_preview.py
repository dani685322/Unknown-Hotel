"""Pictures of the finished winding house: blender --background --factory-startup --python blender/winder_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/winder-*.png. SHOTS=entrance,cage picks some."""
import json
import math
import os
import tempfile
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'winder.blend'))
draft = os.path.join(tempfile.gettempdir(), 'winder-room-draft', 'winder-layout.json')  # the plan of the last run, valid or not
layout = json.load(open(draft if os.path.exists(draft) else os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'winder-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name == 'glow-shaft':
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = shader.inputs['Alpha'].default_value
        links.new(col.outputs['Alpha'], mul.inputs[0]); links.new(mul.outputs[0], shader.inputs['Alpha']); shader.inputs['Emission Strength'].default_value = 2.2
        continue
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = 2.2
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing, wardrobes, dressers and fuse box."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    v = [(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
    mesh.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


block('door', (3.0, .45, 4.0), (0, .475, 0), 0, (.10, .035, .015))
f = layout['fuseBox']; block('fusebox', (1.36, .36, 1.75), (f['x'], -f['z'] - .18, f['y']), 0, (.05, .045, .04))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 700, .4, False; data['full'] = data.energy
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.27, .25, .27, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .32
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 6
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height)
SHOTS = {'entrance': ((0, .95, 1.7), (0, 26, 2.7), 72), 'middle': ((0, 13.6, 1.7), (0, 28, 3.5), 74), 'before': ((0, 4.6, 1.7), (0, 28, 2.9), 72), 'cage': ((.5, 21.6, 1.7), (-.1, 28, 3.5), 76), 'up': ((.6, 24.0, 1.7), (-.1, 26.8, 6.4), 84), 'gloves': ((1.6, 16.6, 1.75), (4.6, 17.5, 1.75), 60),
         'drum': ((.9, 13.4, 1.7), (-4.9, 9.0, 3.2), 80), 'eye': ((2.2, 1.4, 1.7), (5.0, 6.4, 2.0), 72), 'left': ((-8.1, 1.2, 1.7), (-7.0, 14, 2.4), 76), 'right': ((7.9, 26.0, 1.7), (7.6, 10, 2.4), 76), 'back': ((.6, 26.4, 1.7), (-.8, 6, 3.2), 78),
         'engine': ((-7.8, 23.6, 1.7), (-4.2, 15.0, 3.0), 76), 'fuses': ((1.6, 23.6, 1.7), (5.6, 28, 2.0), 72), 'inside': ((0, 28.6, 1.7), (0, 29.8, 5.4), 90), 'ride': ((0, 29.15, 6.2), (0, 26, 5.9), 78), 'stairhead': ((0, 7.0, 1.7), (0, 26.4, 4.4), 50), 'above': ((0, -7, 24), (0, 13.2, 0), 60)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:
        kind = obj.name.split('.')[0]
        if kind in ('roof', 'roof_shaft', 'truss', 'gatewall', 'lamp', 'daylight'): obj.hide_render = name == 'above'
        if kind in ('lift', 'lift-part'): obj.location.z = 4.5 if name == 'ride' else 0
        if obj.name.startswith('light'): obj.data.energy = obj.data.get('full', obj.data.energy) * (.34 if name == 'before' else 1)  # as dark as the game keeps it until the switch is thrown
    scene.render.filepath = os.path.join(OUT, f'winder-{name}.png')
    bpy.ops.render.render(write_still=True)
