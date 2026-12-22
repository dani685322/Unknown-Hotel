"""Pictures of the theatre: blender --background --factory-startup --threads 2 --python blender/theatre_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/theatre-*.png.
SHOTS=entrance,house picks some, WIDE=1120 sets the size, FILL=.30 the light that is everywhere."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'theatre.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
L = layout['size']['length']
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    if not shader: continue
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-lamp': 1.7}.get(mat.name, 1.0); continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casings, wardrobes and dressers."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


for y in (.485, L - .485):
    for s in (-1, 1): block('jamb', (.32, .45, 3.7), (s * 1.34, y, 0), 0, (.10, .035, .015))
    block('head', (3.0, .45, .40), (0, y, 3.6), 0, (.10, .035, .015)); block('leaf', (2.4, .1, 3.6), (0, .2 if y < 1 else L - .2, 0), 0, (.16, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 330, .4, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.25, .25, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('FILL', .32))
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 1120))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.6, 1.7), (0, 13, 2.0), 72), 'house': ((0, 12.3, 1.7), (0, 24, 2.7), 72), 'guests': ((-.5, 13.4, 1.7), (-3.6, 16.6, 1.0), 60), 'guests-right': ((.6, 13.5, 1.7), (4.2, 16.6, 1.0), 60), 'free': ((-1.4, 14.2, 1.7), (-2.3, 15.9, .75), 58), 'cross': ((0, 20.3, 1.7), (5.2, 23.4, 1.5), 72),
         'aisle': ((0, 17.0, 1.7), (0, 30, 2.2), 72), 'back': ((0, 29.6, 1.7), (0, 8, 2.6), 72), 'stage': ((.0, 13.6, 1.7), (0, 0, 2.2), 72), 'exit': ((.4, 28.6, 1.7), (0, 36, 2.4), 72), 'boxes': ((3.4, 13.4, 1.7), (-11, 20.5, 4.4), 72), 'up': ((0, 13.0, 1.7), (0, 20.5, 8.2), 80), 'wings': ((-9.3, 8.9, 1.7), (-1, 3.6, 2.2), 72), 'pins': ((7.4, 8.6, 1.7), (11.6, 2.6, 2.3), 72),
         'prompter': ((-2.3, 10.9, 1.7), (-3.05, 12.3, .35), 50), 'side': ((-10.3, 13.0, 1.7), (-9.6, 26, 2.1), 72), 'above': ((0, 17.9, 40), (0, 18, 0), 56), 'one': ((-2.6, 14.35, 1.45), (-3.35, 15.8, .95), 44), 'two': ((2.9, 14.35, 1.45), (3.9, 15.8, .95), 44)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else [k for k in SHOTS if k not in ('one', 'two')]
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'above': cam.rotation_euler = (0, 0, 0)
    cam.data.clip_start = .1
    for obj in scene.objects:  # from above, the roof is off
        if obj.name.split('.')[0] in ('ceiling', 'chandelier', 'chandelier-part'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'theatre-{name}.png')
    bpy.ops.render.render(write_still=True)
