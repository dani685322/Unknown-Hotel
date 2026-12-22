"""Pictures of the finished workshop: blender --background --factory-startup --python blender/workshop_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/workshop-*.png. SHOTS=entrance,row picks some, WIDE=800 sets the width."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'workshop.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
for mat in list(bpy.data.materials):
    shader = mat.node_tree.nodes['Principled BSDF']
    if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 3.0; continue
    col = mat.node_tree.nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    mat.node_tree.links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour):
    """Stand-ins for the game's own door casing."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


for y in (.525, 28 - .525): block('door', (3.0, .45, 4.0), (0, y, 0), 0, (.16, .06, .025)); block('leaf', (2.0, .5, 3.2), (0, y, 0), 0, (.24, .10, .04))
# The hotel's own wardrobes and dressers, from the game's file.
real = {}
try:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'furniture-wood.glb')); new = [o for o in bpy.data.objects if o not in before]
    for kind in ('wardrobe', 'dresser'):
        top = next(o for o in new if o.name.lower().startswith(kind)); real[kind] = [(o.data, top.matrix_world.inverted() @ o.matrix_world) for o in [top, *top.children_recursive] if o.type == 'MESH']
    for o in new: scene.collection.objects.unlink(o) if o.name in scene.collection.objects else None
    for o in new: o.hide_render = True
    for mat in bpy.data.materials:
        if mat.use_nodes and not any(n.type == 'VERTEX_COLOR' for n in mat.node_tree.nodes) and not mat.name.startswith(('glow', 'door', 'leaf')):
            shader = mat.node_tree.nodes.get('Principled BSDF')
            if shader and not shader.inputs['Base Color'].is_linked:
                nodes, links = mat.node_tree.nodes, mat.node_tree.links; mix, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor'); mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
                mix.inputs[6].default_value = shader.inputs['Base Color'].default_value; links.new(col.outputs['Color'], mix.inputs[7]); links.new(mix.outputs[2], shader.inputs['Base Color'])
except Exception as error: print('NO REAL FURNITURE', error)
for kind, size in (('wardrobe', (2.0, 1.3, 3.45)), ('dresser', (2.2, 1.05, 1.24))):
    for s in layout[kind + 's']:
        if kind not in real: block(kind, size, (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02)); continue
        from mathutils import Matrix
        for data, m in real[kind]:
            obj = bpy.data.objects.new(kind, data); obj.matrix_world = Matrix.Translation((s['x'], -s['z'], 0)) @ Matrix.Rotation(s['rotY'], 4, 'Z') @ m; scene.collection.objects.link(obj)
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 480, .12, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.30, .25, .20, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .3
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 1120)); scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.0, 1.7), (0, 26, 1.7), 72), 'row': ((-1.6, 14.6, 1.7), (-5.2, 19.6, 1.2), 70), 'last': ((-.8, 20.6, 1.7), (-3.3, 23.9, 1.15), 66), 'exit': ((-1.6, 17.0, 1.7), (.2, 28, 1.8), 72), 'back': ((-.6, 26.6, 1.7), (-3.0, 12, 1.5), 74),
         'faces': ((-3.0, 11.8, 1.7), (-6.3, 16.6, 1.45), 48), 'benches': ((-1.9, 5.6, 1.7), (-4.6, 10, .9), 70), 'lathe': ((1.9, 13.9, 1.7), (4.2, 11.6, .8), 66), 'right': ((5.0, 5.4, 1.7), (9.4, 10.6, 1.3), 74), 'stove': ((6.2, 5.6, 1.7), (9.5, 2.6, 1.1), 66), 'left': ((-5.4, 3.4, 1.7), (-9.4, 8.6, 1.3), 74),
         'hoist': ((.2, 14.2, 1.7), (3.6, 17.6, 1.7), 70), 'sewing': ((-6.6, 21.6, 1.7), (-9.3, 17.9, 1.1), 72), 'plates': ((7.0, 18.0, 1.7), (9.6, 20.6, 1.1), 66), 'papers': ((6.4, 15.4, 1.7), (9.6, 13.6, 1.3), 62), 'crates': ((-1.6, 18.9, 1.7), (.8, 21.2, .1), 62), 'curtains': ((-3.4, 21.6, 1.7), (-7.2, 28, 1.6), 72),
         'corner': ((4.6, 22.6, 1.7), (7.2, 28, 1.4), 72), 'above': ((0, -4.6, 23), (0, 13.6, 0), 58), 'clatter': ((0, 25.5, 1.9), (0, 0, 2.2), 74), 'toolboard': ((-2.6, 3.6, 1.7), (-4.2, .3, 1.8), 60), 'coat': ((-1.0, 23.2, 1.6), (-2.75, 24.2, 1.05), 60), 'page': ((-5.3, 13.4, 1.6), (-7.0, 14.6, 1.25), 52)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('bay', 'beam', 'lamp') or obj.name.startswith(('gate', 'wall')) and obj.location.y < 1: obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'workshop-{name}.png')
    bpy.ops.render.render(write_still=True)
