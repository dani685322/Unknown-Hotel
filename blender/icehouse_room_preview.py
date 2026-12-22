"""Pictures of the finished ice house: blender --background --factory-startup --threads 4 --python blender/icehouse_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/icehouse-*.png. SHOTS=entrance,guests picks some."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'pictures'); L = 28
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'icehouse.blend'))
scene = bpy.context.scene; layout = json.loads(scene['layout'])
for mat in list(bpy.data.materials):
    shader = mat.node_tree.nodes['Principled BSDF']
    if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 2.4; continue
    col = mat.node_tree.nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; mat.node_tree.links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, turn, colour, rough=.5):
    """Stand-ins for the game's own door casing, wardrobes, dressers and water."""
    w, d, h = size; mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True; s = mat.node_tree.nodes['Principled BSDF']; s.inputs['Base Color'].default_value = (*colour, 1); s.inputs['Roughness'].default_value = rough
    mesh.materials.append(mat); obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler = at, (0, 0, turn); scene.collection.objects.link(obj)


rgb = lambda c: [((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
for y in (.475, L - .475): block('door', (3.0, .45, 4.0), (0, y, 0), 0, (.10, .035, .015)); block('leaf', (2.0, .5, 3.2), (0, y, 0), 0, (.16, .06, .025))
for s in layout['wardrobes']: block('wardrobe', (2.0, 1.3, 3.45), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['dressers']: block('dresser', (2.2, 1.05, 1.24), (s['x'], -s['z'], 0), s['rotY'], (.12, .045, .02))
for s in layout['water']: block('water', (s['width'], s['length'], .001), (s['x'], -s['z'], s['y']), 0, rgb(s['color']), .06)
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT'); data.color = rgb(s['color']); data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 560, .12, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']; obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.23, .26, .29, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .3
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 8; wide = int(os.environ.get('WIDE', 1120)); scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16; scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.0, 1.7), (0, 20, 1.7), 72), 'flowers': ((1.5, 2.9, 1.7), (3.0, 4.5, .8), 60), 'supper': ((-2.3, 4.4, 1.7), (-3.0, 7.4, 1.15), 62), 'guests': ((2.9, 11.6, 1.7), (3.4, 15.0, 1.45), 66), 'tray': ((2.2, 13.7, 1.7), (2.95, 15.1, 1.35), 56),
         'clock': ((-7.4, 7.6, 1.7), (-5.2, 9.2, 1.35), 66), 'left-aisle': ((-6.6, 5.4, 1.7), (-6.9, 14, 1.4), 72), 'right-aisle': ((6.4, 5.4, 1.7), (7.0, 13, 1.4), 72), 'cross': ((-3.2, 13.3, 1.7), (3.6, 14.6, 1.5), 72), 'parcels': ((5.9, 16.6, 1.7), (8.0, 20.4, 1.5), 72),
         'chute': ((-3.4, 21.9, 1.7), (-7.8, 20.6, 1.5), 70), 'exit': ((-2.6, 19.4, 1.7), (.6, 28, 1.8), 72), 'back': ((1.4, 26.6, 1.7), (-.8, 12, 1.7), 74), 'nave': ((2.9, 6.0, 1.7), (2.9, 15, 1.6), 72), 'above': ((0, -4.5, 23), (0, 13.6, 0), 58)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, to, angle = SHOTS[name]; cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9); cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('bay', 'lamp', 'frame') or obj.name.startswith('gate') and obj.location.y < 5: obj.hide_render = name == 'above'
    scene.render.filepath = os.path.join(OUT, f'icehouse-{name}.png'); bpy.ops.render.render(write_still=True)
