"""Pictures of the lobby: blender --background --factory-startup --threads 3 --python blender/lobby_room_preview.py
Lamps come from the layout and fall off as in the game; the game's own lift, with its doors open, stands at the entrance.
Writes pictures/lobby-*.png. SHOTS=entrance,exit picks some, WIDE=1120 sets the size, FILL=.30 the light that is everywhere."""
import json
import math
import os
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'lobby.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
L = layout['size']['length']
old = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'arrival.glb'))
new = [o for o in bpy.data.objects if o not in old]
for o in new:
    if o.name in ('doorLeft', 'doorRight'): o.location.x += -.86 if o.name == 'doorLeft' else .86
bpy.context.view_layer.update()
half = Matrix.Rotation(math.pi, 4, 'Z')
for o in new:
    if o.parent is None: o.matrix_world = half @ o.matrix_world
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    if not shader: continue
    name = mat.name.split('.')[0]
    if name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-lamp': 1.7, 'glow-fire': 1.4}.get(name, 1.0); continue
    for link in list(shader.inputs['Base Color'].links): links.remove(link)
    layer = 'Col'
    for mesh in bpy.data.meshes:
        if mat.name in mesh.materials and mesh.color_attributes: layer = mesh.color_attributes[0].name; break
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = layer
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing, wardrobes and dressers."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


block('door', (3.0, .45, 4.0), (0, L - .485, 0), 0, (.10, .035, .015)); block('leaf', (2.3, .5, 3.4), (0, L - .485, 0), 0, (.16, .06, .025))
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
wide = int(os.environ.get('WIDE', 960))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the lift, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 2.5, 1.7), (0, 13, 1.7), 72), 'up': ((0, 6.2, 1.7), (0, 13.6, 6.4), 72), 'desk': ((1.2, 9.2, 1.7), (9, 11.4, 1.9), 72), 'behind-desk': ((8.7, 8.0, 1.7), (11.4, 11.4, 1.9), 72), 'fire': ((-6.0, 7.9, 1.7), (-11.4, 6.3, 1.7), 72), 'door': ((-4.6, 13.6, 1.7), (-11, 10.6, 1.8), 72),
         'stairs': ((1.2, 13.4, 1.7), (7.2, 20.5, 2.6), 72), 'gate': ((6.4, 13.2, 1.7), (8.1, 17.2, 1.5), 60), 'exit': ((.5, 17.5, 1.7), (0, 26, 2.6), 72), 'back': ((-.4, 23.0, 1.7), (.4, 8, 2.5), 72), 'lift': ((.6, 10.6, 1.7), (0, 0, 2.9), 66), 'gallery': ((3.2, 9.6, 1.7), (-9.2, 9.2, 4.9), 50), 'left': ((3.6, 13.6, 1.7), (-9, 11.6, 2.2), 72),
         'middle': ((-2.2, 7.0, 1.7), (5.5, 14.5, 2.4), 72), 'key': ((0, 4.8, 1.7), (0, 13, 5.8), 44), 'chest': ((-7.2, 13.2, 1.7), (-10.6, 17.2, 1.6), 72), 'corner': ((3.4, 6.4, 1.7), (9, 1.6, 1.6), 72), 'shoes': ((-2.4, 7.4, 1.7), (-9.2, 9.75, 4.75), 24), 'book': ((5.3, 12.2, 1.72), (6.9, 11.7, 1.05), 56), 'above': ((0, 8.5, 26), (0, 12.99, 0), 56)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = .1
    for obj in scene.objects:  # from above, the roof is off
        if obj.name.split('.')[0] in ('coffer', 'strip', 'dome', 'keylight', 'keylight-part', 'upper', 'gallery', 'column') or 'shoes' in obj.name: obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'lobby-{name}.png')
    bpy.ops.render.render(write_still=True)
