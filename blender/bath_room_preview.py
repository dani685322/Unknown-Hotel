"""Pictures of the swimming bath: blender --background --factory-startup --threads 2 --python blender/bath_room_preview.py
Lamps and water come from the layout, close to what the game draws. Writes pictures/bath-*.png.
SHOTS=entrance,exit picks some, WIDE=1120 sets the size, FILL=.30 the light that is everywhere, WATER=.72 how thick the water is."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'bath.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
L = layout['size']['length']
linear = lambda c: [((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    if not shader: continue
    if mat.name == 'glow-shaft':
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = shader.inputs['Alpha'].default_value
        links.new(col.outputs['Alpha'], mul.inputs[0]); links.new(mul.outputs[0], shader.inputs['Alpha']); shader.inputs['Emission Strength'].default_value = 2.2; continue
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-lamp': 1.8, 'glow-dial': 1.2, 'glow-star': 2.2, 'glow-night': 1.6}.get(mat.name, 2.0); continue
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


for d, s in ((.485, 1), (L - .485, -1)):
    for x in (-1.35, 1.35): block('casing', (.3, .45, 4.0), (x, d, 0), 0, (.12, .042, .02))
    block('head', (3.0, .45, .5), (0, d, 3.5), 0, (.12, .042, .02)); block('leaf', (2.4, .1, 3.5), (0, d - s * .15, 0), 0, (.17, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for w in layout['water']:  # the game's sheet: dark, half clear, glinting
    mesh = bpy.data.meshes.new('water'); a, b = w['width'] / 2, w['length'] / 2
    mesh.from_pydata([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new('water'); mat.use_nodes = True; shader = mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*linear(w['color']), 1); shader.inputs['Roughness'].default_value = .14; shader.inputs['Metallic'].default_value = .35; shader.inputs['Alpha'].default_value = float(os.environ.get('WATER', .72))
    wave, bump, where = (mat.node_tree.nodes.new(k) for k in ('ShaderNodeTexNoise', 'ShaderNodeBump', 'ShaderNodeTexCoord')); wave.inputs['Scale'].default_value = 1.6; bump.inputs['Strength'].default_value = .10
    mat.node_tree.links.new(where.outputs['Object'], wave.inputs['Vector']); mat.node_tree.links.new(wave.outputs[0], bump.inputs['Height']); mat.node_tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    mat.surface_render_method = 'BLENDED'; mesh.materials.append(mat); obj = bpy.data.objects.new('water', mesh); obj.location = (w['x'], -w['z'], w['y']); scene.collection.objects.link(obj)
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color, data.energy, data.shadow_soft_size, data.use_shadow = linear(s['color']), s['intensity'] * 330, .4, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.17, .27, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('FILL', .26))
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = int(os.environ.get('SAMPLES', 8))
wide = int(os.environ.get('WIDE', 960))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.1, 1.7), (.35, 14, 1.75), 72), 'moon': ((-.6, 4.3, 1.7), (3.0, 10, .9), 60), 'left': ((-7.6, 5.2, 1.7), (-4.4, 18, 1.8), 72), 'right': ((7.6, 5.4, 1.7), (6.6, 16, 1.7), 72), 'door': ((7.4, 14.6, 1.7), (4.0, 11.2, .9), 60), 'seat': ((6.35, 13.6, 1.65), (4.1, 11.4, .85), 44), 'feet': ((6.6, 11.6, 1.7), (8.8, 13.9, .5), 70),
         'exit': ((-1.0, 4.4, 1.7), (0, 32, 2.6), 50), 'far': ((-7.2, 21.5, 1.7), (0, 32, 2.4), 72), 'back': ((-1.0, 30.4, 1.7), (1.0, 14, 1.9), 72), 'up': ((-.6, 4.2, 1.7), (2.9, 10.2, 6.4), 72), 'sky': ((6.6, 6.6, 1.7), (3.4, 10.0, 7.8), 60), 'diving': ((-7.4, 13.6, 1.7), (-4.2, 18.6, 1.6), 72), 'cubicles': ((6.9, 18.6, 1.7), (10.6, 21.0, 1.2), 72),
         'bucket': ((-1.2, 2.9, 1.7), (-4.2, 4.6, .2), 62), 'chair': ((-2.6, 1.6, 1.7), (-5.2, 3.4, .6), 60), 'weigher': ((-7.4, 28.4, 1.7), (-10.2, 29.7, 1.2), 64), 'depth': ((-5.9, 14.2, 1.7), (-.8, 12.8, -1.2), 66), 'door2': ((-7.4, 26.5, 1.7), (3.4, 12, 1.2), 50), 'wreck': ((2.2, 4.4, 1.7), (4.2, 8.0, -.2), 56), 'board': ((-6.5, 13.7, 1.7), (-4.6, 15.3, 1.2), 52), 'towels': ((-7.0, 3.4, 1.7), (-10.4, 1.6, .9), 62), 'coat': ((7.4, 16.6, 1.7), (10.6, 15.4, 1.3), 60), 'above': ((0, 15.99, 27), (0, 16, 0), 62)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'above': cam.rotation_euler = (0, 0, math.radians(90))
    cam.data.clip_start = .1
    for obj in scene.objects:  # from above, the roof is off
        if obj.name.split('.')[0] in ('roof', 'roof_hole', 'bay', 'column', 'globes', 'globes_out', 'shaft', 'chain'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'bath-{name}.png')
    bpy.ops.render.render(write_still=True)
