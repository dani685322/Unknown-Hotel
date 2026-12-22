"""Pictures of the dining hall: blender --background --factory-startup --python blender/dining_room_preview.py
Lamps come from dining-layout.json and fall off as in the game. Writes pictures/dining-*.png. SHOTS=entrance,exit picks some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'dining.blend'))
layout = json.load(open(os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'dining-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-moon': .75, 'glow-flame': 1.7}.get(mat.name, 1.0)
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


L = layout['size']['length']
for d in (.485, L - .485): block('door', (3.0, .45, 4.0), (0, d, 0), 0, (.10, .035, .015)); block('leaf', (2.3, .5, 3.4), (0, d, 0), 0, (.16, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 600, .4, False
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.25, .25, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .38
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height)
SHOTS = {'entrance': ((0, 1.0, 1.7), (0, 26, 1.9), 72), 'high-table': ((.6, 12.0, 1.7), (10.2, 16.4, 2.2), 74), 'windows': ((3.2, 17.9, 1.7), (-11, 12.4, 2.3), 74), 'exit': ((-2.9, 18.4, 1.7), (.2, 32, 2.4), 74), 'back': ((1.6, 30.2, 1.7), (-.8, 6, 2.1), 74),
         'table': ((-1.6, 5.9, 1.62), (.6, 9.2, .85), 60), 'piano': ((-5.0, 24.6, 1.7), (-9.6, 29.4, 1.2), 70), 'service': ((7.6, 25.0, 1.7), (12, 27.6, 1.5), 74), 'giant': ((7.0, 18.6, 1.7), (11.2, 15.8, 2.5), 74), 'chandeliers': ((-1.8, 19.4, 1.7), (-1.6, 14.2, 3.9), 74), 'above': ((0, -9, 26), (0, 15.4, 0), 60)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the ceiling and the near wall off for the view from above
        if obj.name.split('.')[0] in ('ceiling', 'great_chandelier', 'low_chandelier', 'low_chandelier-part') or obj.name.split('.')[0] in ('doorwall', 'wall_panel', 'wall_mirror', 'pilaster') and obj.location.y < .1 or obj.name.startswith('door.'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'dining-{name}.png')
    bpy.ops.render.render(write_still=True)
