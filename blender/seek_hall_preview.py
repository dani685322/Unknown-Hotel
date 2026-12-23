"""Pictures of the finished Long Way Round: blender --background --factory-startup --python blender/seek_hall_preview.py
Lamps come from seek-layout.json and fall off as in the game. Writes pictures/seek-hall-*.png. SHOTS=start,gallery picks some."""
import json
import math
import os
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'seek-hall.blend'))
layout = json.load(open(os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'seek-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'):
        shader.inputs['Emission Strength'].default_value = {'glow-moon': .9, 'glow-guide': 3.0}.get(mat.name, 1.5)
        continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, colour, glow=0):
    """Stand-ins for the game's own doors."""
    w, d, h = size
    mesh = bpy.data.meshes.new(name)
    v = [(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
    mesh.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']; shader.inputs['Base Color'].default_value = (*colour, 1)
    if glow: shader.inputs['Emission Color'].default_value = (*colour, 1); shader.inputs['Emission Strength'].default_value = glow
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); obj.location = at; scene.collection.objects.link(obj)


for d, sign in ((.12 + .16, 1), (63.88 - .16, -1)):
    for x in (-1.32, 1.32): block('casing', (.36, .32, 4.0), (x, d, 0), (.10, .035, .015))
    block('lintel', (3.0, .32, .5), (0, d, 3.5), (.10, .035, .015))
block('entrance', (2.4, .1, 3.5), (0, .1, 0), (.07, .02, .012)); block('exit', (2.4, .1, 3.5), (0, 63.9, 0), (1.0, .62, .25), 1.6)
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT')
    data.color = [((int(s['color'][i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
    data.energy, data.shadow_soft_size, data.use_shadow = s['intensity'] * 620, .4, False
    data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .25, .19, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .55
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.view_settings.view_transform = 'AgX'

way = [(q['x'], -q['z']) for q in layout['route']]
def along(m):
    """The point `m` metres along the route."""
    for a, b in zip(way, way[1:]):
        k = math.dist(a, b)
        if m <= k: return a[0] + (b[0] - a[0]) * m / k, a[1] + (b[1] - a[1]) * m / k
        m -= k
    return way[-1]


def run(m, ahead=6.0, up=1.75): return (*along(m), 1.7), (*along(m + ahead), up), 74
def door(i, back, high=1.7, side=0.0, aim=1.6):
    """Seen from `back` metres before crossdoor i (negative: from behind it)."""
    q = layout['crossdoors'][i]; c, o = (q['x'], -q['z']), (q['out']['x'], -q['out']['z']); r = (-o[1], o[0])
    return (c[0] + o[0] * back + r[0] * side, c[1] + o[1] * back + r[1] * side, high), (*c, aim), 74


def shut(on):
    """Turns the leaves and drops the bolts, as the game does with the angles of the layout."""
    for i, q in enumerate(layout['crossdoors']):
        for name in ('leaf_left', 'leaf_right'): scene.objects[f'{name}.{i}'].rotation_euler.z = q['shut'][name] if on else 0
        bolt = scene.objects[f'bolt.{i}']
        if 'rest' not in bolt: bolt['rest'] = bolt.location.z
        bolt.location.z = bolt['rest'] + (q['shut']['bolt'] if on else 0)


key = layout['keyboard']; n = (math.sin(key['rotY']), -math.cos(key['rotY'])); k = (key['x'], -key['z'])
SHOTS = {'start': ((0, .7, 1.7), (0, 12, 1.9), 74), 'keyboard': ((k[0] + n[0] * 1.5, k[1] + n[1] * 1.5 + .3, 1.7), (*k, 1.8), 74), 'bend1': run(6.6, 6), 'leg1': run(12.0, 6), 'bend2': run(18.6, 5), 'side': run(23.2, 7), 'gallery': run(34.2, 9, 2.0), 'gallery2': run(43.0, 8, 1.9),
         'left': run(55.2, 7), 'leg3': run(65.0, 7), 'last': run(75.6, 9, 1.9), 'exit': run(84.5, 6, 2.2), 'back': run(47.5, -9, 2.0), 'door-open': door(0, 3.0), 'door-shut': door(0, -1.9, side=.3), 'door-shut-front': door(1, 2.6, side=-.3), 'door-near': door(2, 1.2, 1.7, 0, 1.3), 'bell': ((*along(9.0), 1.7), (*along(12.4), 3.6), 60),
         'above': ((0, 31.9, 62), (0, 32, 0), 58)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    at, aim, angle = SHOTS[name]
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9)
    cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'above': cam.rotation_euler = (0, 0, math.radians(90)); cam.data.angle = math.radians(60)
    world.node_tree.nodes['Background'].inputs[1].default_value = 1.7 if name == 'above' else .55
    for obj in scene.objects:  # take the roof off for the view from above
        if obj.name.split('.')[0] in ('hall_ceiling',): obj.hide_render = name == 'above'
    shut('shut' in name)
    scene.render.filepath = os.path.join(OUT, f'seek-hall-{name}.png')
    bpy.ops.render.render(write_still=True)
