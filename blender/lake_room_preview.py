"""Pictures of the black lake: blender --background --factory-startup --threads 4 --python blender/lake_room_preview.py
Opens scenes/lake.blend, adds what the game adds (water, doors, furniture as blocks, lamps) and writes pictures/lake-*.png.
SHOTS=entrance,left renders only some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'lake.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
linear = lambda c: [((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 2.2
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    mix = nodes.new('ShaderNodeMix'); mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    mix.inputs[6].default_value = shader.inputs['Base Color'].default_value
    links.new(col.outputs['Color'], mix.inputs[7]); links.new(mix.outputs[2], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    x, y, z = (s / 2 for s in size)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(a * x, b * y, c * z + z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


for d in (.225, 37.775): block('door', (3.0, .45, 4.0), (0, d, 0), 0, (.10, .035, .018))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.11, .045, .025))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.11, .045, .025))
for pool in layout['water']:      # the game's own sheet: dark, 0.9 opaque, finely rippled
    w, l = pool['width'] / 2, pool['length'] / 2; mesh = bpy.data.meshes.new('water'); mesh.from_pydata([(-w, -l, 0), (w, -l, 0), (w, l, 0), (-w, l, 0)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new('water'); mat.use_nodes = True; nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']; shader.inputs['Base Color'].default_value = (*linear(pool['color']), 1)
    shader.inputs['Roughness'].default_value, shader.inputs['Metallic'].default_value, shader.inputs['Alpha'].default_value = .14, .35, .9; mat.surface_render_method = 'BLENDED'
    wave, bump, where = nodes.new('ShaderNodeTexNoise'), nodes.new('ShaderNodeBump'), nodes.new('ShaderNodeTexCoord'); wave.inputs['Scale'].default_value = 1.6; bump.inputs['Strength'].default_value = .25
    links.new(where.outputs['Object'], wave.inputs['Vector']); links.new(wave.outputs[0], bump.inputs['Height']); links.new(bump.outputs[0], shader.inputs['Normal'])
    mesh.materials.append(mat); obj = bpy.data.objects.new('water', mesh); obj.location = (pool['x'], -pool['z'], pool['y']); scene.collection.objects.link(obj)
for s in layout['lights']:
    data = bpy.data.lights.new('lamp', 'POINT'); data.color = linear(s['color'])
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * (380 if s['y'] < 8 else 1500), .25, False
    obj = bpy.data.objects.new('lamp', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.15, .20, .32, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .40
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 6
if os.environ.get('CYCLES'):      # slower, but it does not need the graphics card
    scene.render.engine = 'CYCLES'; scene.cycles.device, scene.cycles.samples, scene.cycles.max_bounces, scene.cycles.use_denoising = 'CPU', int(os.environ['CYCLES']), 2, True
scene.render.resolution_x, scene.render.resolution_y = 960, 540
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = float(os.environ.get('EXPOSURE', '0.6'))
SHOTS = {'entrance': ((0, .9, 1.7), (.4, 19, 2.6), 72), 'left': ((-11.8, 9.6, 1.7), (-9.0, 21, 1.7), 74), 'jetty': ((-10.6, 22.6, 1.7), (-6.6, 18.6, .6), 74), 'window': ((-3.2, 5.6, 1.7), (2.9, 14.5, 1.3), 26), 'right': ((11.0, 13.6, 1.7), (12.2, 24, 2.6), 74),
         'exit': ((10.6, 26.8, 1.7), (0, 38, 2.4), 74), 'exit2': ((-12.0, 26.6, 1.7), (0, 38, 2.4), 74), 'back': ((-2.0, 36.6, 1.7), (1.5, 18, 2.8), 74), 'above': ((0, -7, 36), (0, 19, 0), 56), 'finger': ((-8.4, 21.9, 1.7), (1.0, 18.6, 2.6), 74), 'stair': ((9.6, 9.0, 1.7), (14, 14.5, 4.4), 74), 'boat': ((-9.6, 20.9, 1.7), (-8.3, 19.1, .3), 60),
         'up': ((-4.0, 5.0, 1.7), (0, 19, 9), 74), 'bridge': ((11.4, 20.4, 1.7), (12.4, 27, 1.8), 74), 'footbridge': ((-9.6, 8.6, 1.7), (-12.4, 14, 1.0), 74)}
for name in (os.environ.get('SHOTS') or 'entrance,left,right,exit,back,above').split(','):
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:
        if obj.name.split('.')[0] in ('vault', 'stal_a', 'stal_b', 'roots'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'lake-{name}.png')
    bpy.ops.render.render(write_still=True)
