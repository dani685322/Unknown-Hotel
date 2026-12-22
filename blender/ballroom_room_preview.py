"""Pictures of the ballroom: blender --background --factory-startup --threads 2 --python blender/ballroom_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/ballroom-*.png. SHOTS=entrance,exit picks some,
WIDE=1120 sets the size, FILL=.30 the light that is everywhere, TIME=20 lets the dancers go on for so many seconds."""
import json
import math
import os
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'ballroom.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
L = layout['size']['length']
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    if not shader: continue
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-lamp': 1.9}.get(mat.name, 1.6); continue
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


for d in (.40 + .225, L - .40 - .225): block('door', (3.0, .45, 4.0), (0, d, 0), 0, (.10, .035, .015)); block('leaf', (2.3, .5, 3.4), (0, d, 0), 0, (.16, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 330, .4, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
time = float(os.environ.get('TIME', 0))
for i, s in enumerate(layout['moving']):
    a = math.sin(time * s['speed'] + s['x']) * s['swing'] if 'swing' in s else time * s['speed']
    o = bpy.data.objects[f"{s['piece']}.{i:03d}"]; o.matrix_world = o.matrix_world @ Matrix.Rotation(a, 4, {'y': 'Z', 'x': 'X'}[s['axis']])
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.25, .25, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('FILL', .28))
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 960))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.6, 1.7), (0, 14, 2.0), 72), 'near': ((-1.5, 6.4, 1.7), (-6.2, 9.6, 1.25), 60), 'couple': ((-1.75, 8.6, 1.7), (-4.4, 9.4, 1.15), 56), 'alone': ((1.55, 16.6, 1.7), (3.6, 17.3, 1.25), 62), 'star': ((-1.3, 13.4, 1.7), (3.2, 18.5, 1.3), 72), 'mirror-left': ((-11.0, 10.4, 1.7), (-13, 12.3, 1.7), 72), 'mirror': ((-9.6, 4.4, 1.7), (-13, 7.5, 1.9), 72), 'mirror-close': ((-11.6, 7.5, 1.7), (-13, 7.5, 1.6), 72),
         'resting': ((4.4, 3.6, 1.7), (6.6, 6.4, 1.1), 66), 'table': ((3.9, 24.2, 1.7), (6.8, 26.2, 1.1), 66), 'gallery': ((0, 23.5, 1.7), (0, 34, 5.0), 66), 'exit': ((.4, 20.5, 1.7), (0, 34, 2.9), 72), 'way-out': ((0, 28.6, 1.7), (0, 34, 2.0), 72), 'empty': ((1.8, 30.7, 1.7), (3.9, 34, 1.6), 66), 'back': ((0, 32.0, 1.7), (0, 14, 2.3), 72), 'up': ((0, 9.5, 1.7), (0, 17, 7.2), 72),
         'left': ((3.4, 20.8, 1.7), (-9, 15, 1.9), 72), 'right': ((-2.4, 13.6, 1.7), (10, 20, 2.1), 72), 'corner': ((-4.2, 31.2, 1.7), (-12.4, 27.0, 1.9), 72), 'above': ((0, 16.99, 34), (0, 17, 0), 54)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = .1
    for obj in scene.objects:  # from above, the roof is off
        if obj.name.split('.')[0] in ('medallion', 'strip', 'crown', 'chandelier'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'ballroom-{name}.png')
    bpy.ops.render.render(write_still=True)
