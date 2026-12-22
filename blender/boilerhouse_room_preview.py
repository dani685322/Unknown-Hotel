"""Pictures of the boiler house: blender --background --factory-startup --python blender/boilerhouse_room_preview.py
Lamps come from boilerhouse-layout.json and fall off as in the game. Writes pictures/boilerhouse-*.png. SHOTS=mouth,rear picks some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'boilerhouse.blend'))
layout = json.load(open(os.environ.get('LAYOUT') or os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'boilerhouse-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-dial': .8, 'glow-lamp': 2.6, 'glow-fire': 1.5, 'glow-red': 1.1, 'glow-code': 2}.get(mat.name, 1.0)
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casings, wardrobes, dressers and the paper."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    v = [(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
    mesh.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


for d in (.475, 45.525): block('door', (3.0, .45, 4.0), (0, d, 0), 0, (.10, .035, .015))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['paperSpots']: block('paper', (.21, .30, .004), (s['x'], -s['z'], s['y']), s['rotY'], (.6, .5, .35))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 1000, .4, False
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.27, .23, .22, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .45
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'
if os.environ.get('ENGINE') == 'cpu':  # when the graphics card is busy
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 20; scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 0; scene.cycles.use_adaptive_sampling = True; scene.render.resolution_percentage = 86; scene.render.use_persistent_data = True
    for mat in bpy.data.materials:
        if mat.name.startswith('glow'): mat.cycles.emission_sampling = 'NONE'
# (x, distance from the entrance, height)
SHOTS = {'entrance': ((0, 1.0, 1.7), (0, 30, 3.6), 74), 'mouth': ((1.3, 25.2, 1.7), (-.1, 31, 2.7), 74), 'aisle': ((-2.8, 12.6, 1.7), (6.5, 17.5, 2.4), 76), 'outer': ((-11.6, 6.8, 1.7), (-13.6, 18, 2.4), 76), 'corner': ((-10.6, 5.6, 1.7), (-14.6, 2.2, 1.3), 70),
         'rear': ((8.2, 28.0, 1.7), (8.8, 40, 2.4), 76), 'exit': ((-3.6, 40.6, 1.7), (1.6, 46, 2.5), 76), 'gauges': ((6.6, 41.0, 1.7), (9.8, 46, 2.9), 76), 'throat': ((-1.6, 43.6, 1.7), (.2, 38, 2.7), 76), 'shovels': ((-13.6, 12.2, 1.7), (-17, 13.0, 1.5), 66),
         'back': ((-2.4, 23.0, 1.7), (1.0, 4, 4.4), 78), 'above': ((0, -9, 37), (0, 21, 0), 60), 'slippers': ((.7, 27.4, 1.5), (0, 29.4, .4), 50)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('roof', 'rib', 'gate', 'bulb', 'gallery'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'boilerhouse-{name}.png')
    bpy.ops.render.render(write_still=True)
