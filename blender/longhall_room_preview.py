"""Pictures of the long corridor: blender --background --factory-startup --threads 4 --python blender/longhall_room_preview.py
Lamps come from the layout and fall off as in the game; FOG=.035 (default) is a mist like the game's FogExp2, FOG=0 takes it away.
Writes pictures/longhall-*.png. SHOTS=entrance,exit picks some, WIDE=1120 sets the size, FILL=.30 the light that is everywhere."""
import json
import math
import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'longhall.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
L = layout['size']['length']
FOG, FOG_COLOUR = float(os.environ.get('FOG', .035)), (.0030, .0065, .0125, 1)
mists = []
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else None


def block(name, size, at, colour):
    """Stand-ins for the game's own door casing and for the tall one with the lantern."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location = at; scene.collection.objects.link(obj)
    return obj


for d in (.485, L - .485): block('door', (3.0, .45, 4.0), (0, d, 0), (.075, .035, .02)); block('leaf_', (2.3, .5, 3.4), (0, d, 0), (.12, .055, .03))
tall = block('tall', (.75, .5, 2.7), (0, 27, 0), (.004, .004, .006)); flame = block('glow-lantern', (.16, .16, .26), (-.52, 26.9, 1.15), (.1, .3, .8))
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = 2.2
        if mat.name == 'glow-lantern': shader.inputs['Emission Color'].default_value = (.1, .32, 1, 1)
    elif mat.name in ('walnut', 'brass'):
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    if FOG:
        view, square, mix, air, end = nodes.new('ShaderNodeCameraData'), nodes.new('ShaderNodeMath'), nodes.new('ShaderNodeMixShader'), nodes.new('ShaderNodeEmission'), next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
        scale, power, minus = nodes.new('ShaderNodeMath'), nodes.new('ShaderNodeMath'), nodes.new('ShaderNodeMath')
        mists.append(scale.inputs[1]); scale.operation = 'MULTIPLY'; links.new(view.outputs['View Distance'], scale.inputs[0])
        square.operation = 'MULTIPLY'; links.new(scale.outputs[0], square.inputs[0]); links.new(scale.outputs[0], square.inputs[1])
        power.operation, power.inputs[0].default_value = 'POWER', 1 / math.e; links.new(square.outputs[0], power.inputs[1])
        minus.operation, minus.inputs[0].default_value = 'SUBTRACT', 1; links.new(power.outputs[0], minus.inputs[1])
        air.inputs[0].default_value = FOG_COLOUR
        links.new(minus.outputs[0], mix.inputs[0]); links.new(shader.outputs[0], mix.inputs[1]); links.new(air.outputs[0], mix.inputs[2]); links.new(mix.outputs[0], end.inputs[0])


def lamp(x, y, z, colour, power, far):
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(colour[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = power * 330, .4, False
    data.use_custom_distance, data.cutoff_distance = True, far
    obj = bpy.data.objects.new('light', data); obj.location = (x, -z, y); scene.collection.objects.link(obj)
    return obj


for s in layout['lights']: lamp(s['x'], s['y'], s['z'], s['color'], s['intensity'], s['distance'])
blue = lamp(-.7, 1.3, -26.7, '#4f8cff', 1.1, 11)
FILL = float(os.environ.get('FILL', .30))
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.25, .25, .29, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = FILL
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 12
wide = int(os.environ.get('WIDE', 960))
scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'AgX'
# (x, distance from the entrance, height), aim, upright angle of view
SHOTS = {'entrance': ((0, 1.0, 1.7), (0, 12, 1.8), 72), 'second': ((-1.3, 13.6, 1.7), (.5, 22, 1.85), 72), 'middle': ((.4, 33.2, 1.7), (-.1, 43, 1.85), 72), 'exit': ((.3, 52.4, 1.7), (0, 65, 1.9), 66), 'back': ((-.3, 64.4, 1.7), (0, 54, 1.8), 72),
         'back-middle': ((.8, 30, 1.7), (0, 20, 1.9), 72), 'tall': ((0, 15.4, 1.7), (0, 27, 1.75), 60), 'doors': ((.6, 5.2, 1.65), (3.7, 9.6, 1.5), 66), 'last-doors': ((.4, 55.2, 1.65), (-3.5, 59.0, 1.2), 62), 'shoes': ((1.3, 45.8, 1.6), (3.5, 47.5, .7), 54), 'picture': ((1.9, 28.3, 1.72), (3.7, 28.27, 1.85), 56),
         'arch': ((.4, 9.6, 1.7), (1.9, 12.7, 3.4), 66), 'floor': ((0, 17, 1.7), (0, 20.4, 0), 70), 'gap': ((-1.6, 60.6, 1.6), (-3.55, 62.0, 1.1), 50), 'perspective': ((0, 1.0, 1.7), (0, 12, 1.8), 50), 'above': ((0, 33, 50), (0, 33.01, 0), 46)}  # 'above' last: it cuts the ceilings off
for name in only or SHOTS:
    at, aim, angle = SHOTS[name]
    for o in (tall, flame, blue): o.hide_render = name != 'tall'
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = .1
    for m in mists: m.default_value = 0 if name in ('above', 'perspective') else FOG
    scene.render.resolution_x, scene.render.resolution_y = (1600, 240) if name == 'above' else (wide, wide * 9 // 16)
    world.node_tree.nodes['Background'].inputs[1].default_value = {'above': 1.2, 'perspective': .8}.get(name, FILL)
    if name == 'above':  # the whole plan, entrance on the left, cut off at 3.2 m
        cam.rotation_euler, cam.data.angle = (0, 0, math.pi / 2), 2 * math.atan(33.6 / 50)
        import bmesh
        for mesh in {o.data for o in scene.objects if o.name.startswith(('half_', 'arch_', 'ends'))}:
            bm = bmesh.new(); bm.from_mesh(mesh); bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) > 3.2], context='FACES'); bm.to_mesh(mesh); bm.free()
    scene.render.filepath = os.path.join(OUT, f'longhall-{name}.png')
    bpy.ops.render.render(write_still=True)
