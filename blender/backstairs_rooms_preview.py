"""Pictures of the Back Hall and the Time Office: ROOM=backhall|timeoffice blender --background --factory-startup --threads 2 --python blender/backstairs_rooms_preview.py
Lamps come from the layout and fall off as in the game; the game's own doors and chest of drawers stand in their places.
Writes pictures/ROOM-*.png. SHOTS=entrance,exit picks some, WIDE=960 sets the size, FILL=.30 the light that is everywhere."""
import json
import math
import os
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOM = os.environ.get('ROOM', 'backhall')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', ROOM + '.blend'))
scene = bpy.context.scene; layout = json.loads(scene['layout']); L = layout['size']['length']; OPEN = os.environ.get('OPEN')
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'furniture-wood.glb')); fresh = [o for o in bpy.data.objects if o not in before]; keep = {}
for o in fresh:
    top = o
    while top.parent: top = top.parent
    if o.type == 'MESH': keep.setdefault(top.name.split('.')[0], []).append((o.data, o.matrix_world.copy()))
for o in fresh: bpy.data.objects.remove(o)
def game(name, x, d, turn):
    for data, m in keep.get(name, []): o = bpy.data.objects.new('game_' + name, data); o.matrix_world = Matrix.Translation((x, d, 0)) @ Matrix.Rotation(turn, 4, 'Z') @ m; scene.collection.objects.link(o)
for z, turn in ((L - .14, 0), (.14, math.pi)):
    game('doorframe', 0, z, turn)
    if not (OPEN and turn == 0): game('doorleaf', 0, z, turn)
for s in layout['dressers']: game('dresser', s['x'], -s['z'], s['rotY'])
for mat in list(bpy.data.materials):
    if not mat.node_tree or not mat.node_tree.nodes.get('Principled BSDF'): continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']; name = mat.name.split('.')[0]
    if name.startswith('glow'): shader.inputs['Emission Strength'].default_value = {'glow-lamp': 2.4, 'glow-day': 1.6}.get(name, 1.0); continue
    if any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in nodes): continue   # the game's furniture
    layer = next((m.color_attributes[0].name for m in bpy.data.meshes if mat.name in m.materials and m.color_attributes), None)
    if not layer: continue
    for link in list(shader.inputs['Base Color'].links): links.remove(link)
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = layer; mix = nodes.new('ShaderNodeMix'); mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'; mix.inputs['Factor'].default_value = 1; mix.inputs[6].default_value = shader.inputs['Base Color'].default_value; links.new(col.outputs['Color'], mix.inputs[7]); links.new(mix.outputs[2], shader.inputs['Base Color'])
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT'); data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]; data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 330, .4, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']; o = bpy.data.objects.new('light', data); o.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(o)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.25, .25, .29, 1); world.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('FILL', .32))
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 10; wide = int(os.environ.get('WIDE', 960)); scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16; scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'backhall': {'entrance': ((0, 1.2, 1.7), (0, 14, 2.3), 70), 'middle': ((.6, 6.4, 1.7), (.4, 14, 2.4), 70), 'stairs': ((.9, 3.0, 1.7), (-5.6, 7.0, 2.0), 66), 'clock': ((2.3, 11.6, 1.7), (3.9, 14, 1.7), 60), 'exit': ((-.4, 9.8, 1.7), (0, 14, 3.0), 74), 'right': ((-2.2, 6.6, 1.7), (6, 8.6, 1.4), 66),
                      'aprons': ((-.6, 9.4, 1.7), (-4.6, 11.4, 1.6), 62), 'back': ((.4, 12.6, 1.7), (0, 0, 1.9), 70), 'notice': ((-2.6, 10.6, 1.7), (-3.1, 14, 1.9), 50), 'machine': ((3.2, 12.55, 1.7), (3.2, 14, 1.62), 62), 'above': ((0, 7, 17.5), (0, 7.01, 0), 52)},
         'timeoffice': {'entrance': ((0, 1.0, 1.7), (0, 10, 1.9), 70), 'middle': ((-.9, 4.2, 1.7), (.6, 10, 1.9), 70), 'tags': ((1.0, 4.6, 1.7), (-5, 4.6, 1.75), 62), 'counter': ((-1.4, 3.6, 1.7), (3.0, 4.7, 1.6), 62), 'chair': ((-1.7, 7.0, 1.7), (-3.4, 9.6, 1.5), 62), 'exit': ((0, 6.6, 1.7), (.3, 10, 1.9), 72),
                        'back': ((-.6, 9.0, 1.7), (0, 0, 1.8), 70), 'machine': ((2.6, 8.55, 1.7), (2.6, 10, 1.62), 62), 'up': ((-2.8, 1.6, 1.7), (1.2, 7, 3.6), 70), 'above': ((0, 5, 13.5), (0, 5.01, 0), 52)}}[ROOM]
for name in os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS:
    at, aim, angle = SHOTS[name]; cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9); cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_start = .1
    for o in scene.objects:
        if o.name.split('.')[0] in ('ceiling', 'rib', 'bells', 'ring-part', 'lamp', 'sway-part'): o.hide_render = name == 'above'
    scene.render.filepath = os.path.join(HERE, '..', 'pictures', f'{ROOM}-{name}{"-open" if OPEN else ""}.png'); bpy.ops.render.render(write_still=True)
