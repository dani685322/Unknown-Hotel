"""Pictures of the finished cistern: blender --background --factory-startup --python blender/cistern_room_preview.py
Lamps and water come from the layout, close to what the game draws. Writes pictures/cistern-*.png. SHOTS=entrance,heads picks some."""
import json
import math
import os
import tempfile
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'cistern.blend'))
layout = json.load(open(os.path.join(tempfile.gettempdir(), 'cistern-draft', 'cistern-layout.json')))  # the plan of the last run, valid or not
scene = bpy.context.scene
linear = lambda c: [((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name == 'glow-shaft':
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = shader.inputs['Alpha'].default_value
        links.new(col.outputs['Alpha'], mul.inputs[0]); links.new(mul.outputs[0], shader.inputs['Alpha']); shader.inputs['Emission Strength'].default_value = 1.6
        continue
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-lamp': 2.4, 'glow-cold': 1.3}.get(mat.name, 2)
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


for d, s in ((.725, 1), (33.275, -1)):
    for x in (-1.35, 1.35): block('casing', (.3, .45, 4.0), (x, d, 0), 0, (.13, .045, .02))
    block('head', (3.0, .45, .5), (0, d, 3.5), 0, (.13, .045, .02))
    block('door', (2.4, .1, 3.5), (0, d - s * .15, 0), 0, (.20, .07, .03))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for k, w in enumerate(layout['water']):  # the game's sheet: dark, nearly opaque, glinting
    mesh = bpy.data.meshes.new('water'); a, b = w['width'] / 2, w['length'] / 2
    mesh.from_pydata([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new('water'); mat.use_nodes = True; shader = mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*linear(w['color']), 1); shader.inputs['Roughness'].default_value = .14; shader.inputs['Metallic'].default_value = .35; shader.inputs['Alpha'].default_value = float(os.environ.get('WATER', w.get('opacity', .9)))
    wave, bump = mat.node_tree.nodes.new('ShaderNodeTexNoise'), mat.node_tree.nodes.new('ShaderNodeBump'); wave.inputs['Scale'].default_value = 1.6; bump.inputs['Strength'].default_value = .10
    where = mat.node_tree.nodes.new('ShaderNodeTexCoord'); mat.node_tree.links.new(where.outputs['Object'], wave.inputs['Vector']); mat.node_tree.links.new(wave.outputs[0], bump.inputs['Height']); mat.node_tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    mat.surface_render_method = 'BLENDED'; mesh.materials.append(mat); obj = bpy.data.objects.new('water', mesh); obj.location = (w['x'], -w['z'], w['y']); scene.collection.objects.link(obj)
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color, data.energy, data.shadow_soft_size, data.use_shadow = linear(s['color']), s['intensity'] * 480, .35, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .26, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .22
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = int(os.environ.get('SAMPLES', 8))
scene.render.resolution_x, scene.render.resolution_y = (1120, 630) if not os.environ.get('SMALL') else (800, 450)
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height)
SHOTS = {'entrance': ((0, 1.1, 1.7), (0, 18, 2.2), 74), 'left': ((-4.2, 5.2, 1.7), (-3.4, 20, 1.9), 74), 'heads': ((-.6, 11.2, 1.7), (.6, 17.5, .3), 74), 'sleeper': ((1.6, 12.7, 1.7), (2.5, 14.6, .1), 62), 'upside': ((-3.8, 17.2, 1.7), (-1.9, 19.2, 0), 66),
         'bed': ((5.0, 12.9, 1.7), (4.6, 17.0, -.4), 62), 'bedside': ((7.3, 17.6, 1.7), (4.4, 17.2, -.6), 66), 'valve': ((-4.9, 16.6, 1.7), (-10.5, 17.3, 1.4), 74), 'punt': ((5.0, 8.6, 1.7), (8.8, 6.4, 0), 72), 'exit': ((-1.0, 21.6, 1.7), (.2, 34, 2.2), 74),
         'back': ((0, 32.4, 1.7), (0, 14, 2.1), 76), 'right': ((8.9, 11.4, 1.7), (8.2, 26, 1.9), 74), 'up': ((-2.0, 9.6, 1.7), (.6, 15, 6.4), 80), 'above': ((0, 16.99, 34), (0, 17, 0), 56), 'wade': ((-4.4, 9.4, 1.7), (3.4, 4.6, .4), 74)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * (16 / 9))
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'above': cam.data.angle = math.radians(66); cam.rotation_euler = (0, 0, math.radians(90))
    for obj in scene.objects:  # take the vaults off for the view from above
        if obj.name.split('.')[0] in ('vault', 'vault_worn', 'vault_well', 'shafts', 'lantern'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'cistern-{name}.png')
    bpy.ops.render.render(write_still=True)
