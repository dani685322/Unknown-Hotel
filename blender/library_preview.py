"""Pictures of the finished library: blender --background --factory-startup --python blender/library_preview.py
Lamps come from library-layout.json and fall off as in the game. Writes pictures/library-*.png."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'library.blend'))
layout = json.load(open(os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'library-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = 1.0 if mat.name in ('glow-moon', 'glow-night') else 2.4
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def plane(name, corners, colour):
    mesh = bpy.data.meshes.new(name); mesh.from_pydata(corners, [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .85
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); scene.collection.objects.link(obj)
    return obj


w, l, h = 17, 46, 11
plane('floor', [(-w, 0, 0), (w, 0, 0), (w, l, 0), (-w, l, 0)], (.07, .02, .02))
top = plane('ceiling', [(-w, l, h), (w, l, h), (w, 0, h), (-w, 0, h)], (.06, .035, .02))
for i, c in enumerate(([(-w, 0, 0), (-w, l, 0), (-w, l, h), (-w, 0, h)], [(w, l, 0), (w, 0, 0), (w, 0, h), (w, l, h)], [(-w, l, 0), (w, l, 0), (w, l, h), (-w, l, h)], [(w, 0, 0), (-w, 0, 0), (-w, 0, h), (w, 0, h)])):
    plane(f'wall{i}', c, (.09, .035, .025))
for d in (.05, 45.95):  # stand-ins for the two doors the game adds
    plane(f'door{d}', [(-1.4, d, 0), (1.4, d, 0), (1.4, d, 3.8), (-1.4, d, 3.8)], (.12, .05, .02))
lamps = []
for s in layout['lights']:
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 1100, .4, False
    obj = bpy.data.objects.new('lamp', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj); lamps.append(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .24, .18, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .55
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 960, 540
scene.view_settings.view_transform = 'AgX'
SHOTS = {'entrance': ((0, .9, 1.7), (0, 23, 2.6), 72), 'aisle': ((4.75, 4.4, 1.7), (4.6, 16, 1.7), 72), 'hall': ((-6.6, 16.2, 1.7), (3, 25.5, 3.0), 78), 'fireplace': ((-8.2, 21.2, 1.7), (-17, 23.4, 2.6), 72), 'back': ((-8.6, 41.6, 1.7), (4, 30, 3.2), 78), 'above': ((0, -8, 34), (0, 21, 0), 62)}
only = os.environ.get('SHOTS', '').split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('ceiling', 'beam', 'chandelier', 'gallery', 'gallery_corner', 'gallery_gate', 'wall3', 'window'): obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'library-{name}.png')
    bpy.ops.render.render(write_still=True)
