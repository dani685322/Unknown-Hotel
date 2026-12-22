"""Pictures of the finished winter garden: blender --background --factory-startup --python blender/glasshouse_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/glasshouse-*.png. SHOTS=entrance,flower picks some."""
import json
import math
import os
import tempfile
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'glasshouse.blend'))
draft = os.path.join(tempfile.gettempdir(), 'glasshouse-draft', 'preview-layout.json')  # the plan of the last run, valid or not
layout = json.load(open(draft if os.path.exists(draft) else os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'glasshouse-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name == 'glow-shaft':
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = shader.inputs['Alpha'].default_value
        links.new(col.outputs['Alpha'], mul.inputs[0]); links.new(mul.outputs[0], shader.inputs['Alpha']); shader.inputs['Emission Strength'].default_value = 2.2
        continue
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-lamp': 2.4}.get(mat.name, 2.2)
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing, doors, wardrobes and dressers."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    v = [(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
    mesh.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


for d, s in ((.475, 1), (33.525, -1)):
    for x in (-1.35, 1.35): block('casing', (.3, .45, 4.0), (x, d, 0), 0, (.13, .045, .02))
    block('head', (3.0, .45, .5), (0, d, 3.5), 0, (.13, .045, .02))
    block('door', (2.4, .1, 3.5), (0, d - s * .15, 0), 0, (.20, .07, .03))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 700, .4, False
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.27, .25, .27, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .32
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height)
SHOTS = {'entrance': ((0, .9, 1.7), (.4, 18, 2.5), 74), 'main': ((2.9, 8.8, 1.7), (.6, 24, 2.5), 74), 'pool': ((-4.3, 13.8, 1.7), (1.0, 23.5, 2.2), 74), 'exit': ((-4.0, 18.6, 1.7), (-.6, 34, 2.4), 72),
         'flower': ((1.6, 21.0, 1.7), (2.4, 24.5, 2.9), 74), 'side': ((-7.9, 1.8, 1.7), (-7.0, 12, 1.9), 74), 'bench': ((-7.4, 2.6, 1.7), (-10.6, 2.0, 1.3), 70), 'stair': ((3.6, 16.2, 1.7), (8.0, 19.6, 2.5), 74), 'lion': ((-3.7, 18.4, 1.7), (-6.7, 19.2, 1.4), 66),
         'throat': ((2.0, 22.6, 3.0), (2.2, 24.2, 3.35), 60), 'footprints': ((4.4, 17.6, 1.7), (3.3, 22.8, .4), 72),
         'tea': ((-4.2, 26.6, 1.7), (-8.4, 28.0, 1.0), 70), 'back': ((1.0, 32.6, 1.7), (-1.0, 14, 2.9), 76), 'nook': ((3.4, 2.6, 1.7), (10.6, 2.0, 1.2), 70), 'up': ((0, 12.2, 1.7), (0, 19.5, 7.6), 80), 'above': ((0, 16.99, 34), (0, 17, 0), 56)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * (16 / 9))
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'above': cam.data.angle = math.radians(66); cam.rotation_euler = (0, 0, math.radians(90))
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('bay_a', 'bay_b', 'arch', 'endwall', 'shafts', 'basket', 'basket_loose', 'loose'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'glasshouse-{name}.png')
    bpy.ops.render.render(write_still=True)
