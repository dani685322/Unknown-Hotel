"""Pictures of the finished exit room: blender --background --factory-startup --python blender/exit_room_preview.py
Lamps come from exit-layout.json and fall off as in the game. Writes pictures/exit-*.png. SHOTS=lift,bay picks some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'exit.blend'))
layout = json.load(open(os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'exit-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-night': .6, 'glow-cell': .9, 'glow-dial': 1.0, 'glow-spark': 4, 'glow-lamp': 2, 'glow-warm': 1.6}.get(mat.name, 1.0)
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing, wardrobes and dressers."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    v = [(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
    mesh.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


block('door', (3.0, .45, 4.0), (0, .475, 0), 0, (.10, .035, .015))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 750, .4, False
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.27, .25, .27, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .4
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height)
SHOTS = {'entrance': ((0, 1.0, 1.7), (0, 26, 2.6), 72), 'lift': ((0, 21.6, 1.7), (0, 28, 3.3), 74), 'bay': ((7.6, 3.4, 1.7), (7.4, 20, 2.0), 74), 'boilers': ((-6.9, 14.6, 1.7), (-9.6, 7.5, 2.0), 74), 'column': ((-1.2, 15.2, 1.7), (-4.6, 21.0, 2.9), 74),
         'switchboard': ((6.6, 12.4, 1.7), (10.5, 10.8, 2.2), 74), 'back': ((1.4, 26.2, 1.7), (-.6, 6, 3.4), 76), 'dynamo': ((-1.5, 3.2, 1.7), (-4.8, 7.4, 1.9), 74), 'above': ((0, -7, 24), (0, 13.2, 0), 60)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('vault', 'rib', 'gable', 'gatewall', 'hoist', 'lamp'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'exit-{name}.png')
    bpy.ops.render.render(write_still=True)
