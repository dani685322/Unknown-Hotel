"""Pictures of the cavern: blender --background --factory-startup --threads 4 --python blender/cavern_room_preview.py
Opens scenes/cavern.blend, adds what the game adds (water, doors, furniture as blocks, lamps) and writes pictures/cavern-*.png.
SHOTS=entrance,left renders only some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'cavern.blend'))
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
    mesh.materials.append(mat); obj = bpy.data.objects.new('water', mesh); obj.location = (pool['x'], -pool['z'], pool['y']); scene.collection.objects.link(obj)
for s in layout['lights']:
    data = bpy.data.lights.new('lamp', 'POINT'); data.color = linear(s['color'])
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 330, .25, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('lamp', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.15, .20, .32, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .36
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = float(os.environ.get('EXPOSURE', '0.6'))
SHOTS = {'entrance': ((0, .9, 1.7), (0, 19, 3.0), 74), 'left': ((-1.6, 6.5, 1.7), (-7.0, 15.5, 1.9), 74), 'right': ((2.0, 11.2, 1.7), (10.5, 5.5, 2.2), 74), 'bridge': ((0, 12.2, 1.7), (0, 24, 3.6), 74), 'arch': ((8.4, 11.6, 1.7), (7.4, 22, 1.0), 74), 'down': ((-1.3, 18.4, 1.7), (-6.5, 19.2, -5.5), 70), 'windows': ((-1.35, 18.6, 1.7), (-9.2, 18.9, -5.3), 40),
         'exit': ((3.6, 25.8, 1.7), (-.6, 38, 2.4), 74), 'far': ((1.0, 25.4, 1.7), (-9.5, 31.5, 2.4), 74), 'back': ((-1.6, 36.2, 1.7), (.8, 18, 3.0), 74), 'up': ((0, 13.4, 1.7), (0, 19.4, 6.3), 60), 'above': ((0, -8, 34), (0, 18.5, -1), 52), 'crane': ((-3.6, 10.6, 1.7), (-7.2, 15.6, 2.4), 74), 'side': ((9.0, 18.2, 1.7), (-4, 19.6, 1.6), 74), 'crate': ((-7.6, 7.6, 1.7), (-12, 7.4, 1.5), 74), 'pool': ((6.6, 5.6, 1.7), (11, 2.4, 1.2), 74)}
for name in (os.environ.get('SHOTS') or 'entrance,left,bridge,down,exit,back,above').split(','):
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:
        if obj.name.split('.')[0] in ('dome', 'stal_a', 'stal_b', 'roots', 'chandelier'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'cavern-{name}.png')
    bpy.ops.render.render(write_still=True)
