"""Pictures of the connecting rooms: blender --background --factory-startup --threads 3 --python blender/bedrooms_room_preview.py
Lamps come from the layout and fall off as in the game. Writes pictures/bedrooms-*.png. SHOTS=entrance,exit picks some, WIDE=1120 sets the size."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'bedrooms.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-moon': .8, 'glow-lamp': 1.6, 'glow-paper': 1.0}.get(mat.name, 1.0); continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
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


L = layout['size']['length']
for d in (.485, L - .485): block('door', (3.0, .45, 4.0), (0, d, 0), 0, (.10, .035, .015)); block('leaf', (2.3, .5, 3.4), (0, d, 0), 0, (.16, .06, .025))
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
world.node_tree.nodes['Background'].inputs[1].default_value = .32
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
wide = int(os.environ.get('WIDE', 800))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'mirror': ((-5.6, 2.3, 1.6), (-7.5, 1.9, 1.15), 50), 'bed': ((-.9, 3.0, 1.75), (2.3, 5.4, .62), 40), 'bed-side': ((5.0, 3.4, 1.7), (2.3, 5.2, .55), 44), 'entrance': ((0, 1.0, 1.7), (-.4, 10, 1.75), 72), 'first': ((-3.4, 7.6, 1.7), (3.6, 3.6, 1.2), 72), 'second': ((-3.4, 10.6, 1.7), (1.6, 17.6, 1.5), 74), 'lump': ((-.25, 13.75, 1.7), (2.3, 15.75, .75), 62),
         'third': ((3.4, 20.7, 1.7), (.2, 27, 2.0), 76), 'shadow': ((-.3, 23.7, 1.7), (-3.2, 25.8, 1.15), 62), 'suitcase': ((1.75, 23.75, 1.65), (2.4, 25.0, .75), 58), 'bed-above': ((.2, 21.9, 1.6), (2.0, 25.2, 4.0), 74), 'picture': ((3.6, 24.6, 1.7), (7.8, 24.6, 2.0), 66),
         'exit': ((1.2, 22.6, 1.7), (.2, 30, 2.1), 74), 'back': ((.8, 28.8, 1.7), (-.2, 20, 1.9), 76), 'behind': ((-4.9, 28.2, 1.7), (-2.6, 25.2, 1.0), 70), 'corner': ((-3.6, 5.6, 1.7), (-8.0, 1.6, 1.0), 66), 'bath': ((-4.2, 6.4, 1.65), (-7.4, 9.0, .8), 62), 'wash': ((4.6, 14.2, 1.7), (7.9, 13.8, 1.0), 70), 'gate': ((-1.4, 17.2, 1.7), (2.2, 20, 2.0), 74), 'above': ((0, -7.5, 25), (0, 13.6, 0), 50)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = .1
    for obj in scene.objects:  # from above, the ceilings are cut off
        if name == 'above' and obj.name.startswith('bedroom.') and not obj.modifiers:
            obj.data = obj.data.copy(); import bmesh; bm = bmesh.new(); bm.from_mesh(obj.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(v.co.z for v in f.verts) > 4.55 and abs(f.normal.z) > .3], context='FACES'); bm.to_mesh(obj.data); bm.free(); obj.modifiers.new('cut', 'TRIANGULATE')
    scene.render.filepath = os.path.join(OUT, f'bedrooms-{name}.png')
    bpy.ops.render.render(write_still=True)
