"""Pictures of the finished courtyard: blender --background --factory-startup --threads 4 --python blender/courtyard_preview.py
Lamps come from courtyard-layout.json. Writes pictures/courtyard-*.png. Set SHOTS=entrance,path to render only some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'courtyard.blend'))
layout = json.load(open(os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'courtyard-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow') and mat.name != 'glow-sky':
        shader.inputs['Emission Strength'].default_value = 2.2
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    if mat.name == 'glow-sky':  # unlit in the game
        shader.inputs['Base Color'].default_value = (0, 0, 0, 1); shader.inputs['Specular IOR Level'].default_value = 0
        links.new(col.outputs['Color'], shader.inputs['Emission Color']); shader.inputs['Emission Strength'].default_value = 1
    else: links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for what the game adds: doors, wardrobes, dressers."""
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
for s in layout['lights']:
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * (420 if s['y'] < 8 else 2600), .25, False
    obj = bpy.data.objects.new('lamp', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.16, .22, .38, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .42
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 960, 540
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = float(os.environ.get('EXPOSURE', '0.6'))
SHOTS = {'entrance': ((0, .9, 1.7), (0, 19, 2.9), 72), 'path': ((-3.9, 15.9, 1.7), (-1.0, 25, 2.4), 74), 'exit': ((1.0, 25.2, 1.7), (0, 38, 3.4), 72), 'facade': ((3.6, 27.5, 1.7), (9.5, 38, 7.4), 74),
         'above': ((0, -5, 33), (0, 19.5, 0), 62), 'statue': ((1.7, 12.6, 1.7), (-.1, 19, 3.1), 50), 'pavilion': ((-5.0, 16.0, 1.7), (-10.4, 19.4, 2.2), 72), 'garden': ((8.6, 14.2, 1.7), (11.2, 19.4, .9), 74),
         'maze': ((-11.6, 5.2, 1.7), (-9.5, 12, 1.8), 74), 'back': ((6.0, 35.0, 1.7), (-3, 20, 3.0), 74), 'porch': ((-10.0, 11.4, 1.7), (-14.6, 9.0, 2.2), 72)}
for name in (os.environ.get('SHOTS') or 'entrance,path,exit,facade,above').split(','):
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:
        if obj.name.split('.')[0] == 'sky': obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'courtyard-{name}.png')
    bpy.ops.render.render(write_still=True)
