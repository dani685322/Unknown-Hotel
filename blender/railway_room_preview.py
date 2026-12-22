"""Pictures of the finished mine railway: blender --background --factory-startup --python blender/railway_room_preview.py
Lamps come from railway-layout.json and fall off as in the game. Writes pictures/railway-*.png. SHOTS=start,carriage picks some."""
import json
import math
import os
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'railway.blend'))
layout = json.load(open(os.path.join(HERE, '..', 'src', 'assets', 'rooms', 'railway-layout.json')))
scene = bpy.context.scene
for mat in list(bpy.data.materials):
    if not mat.node_tree or 'Principled BSDF' not in mat.node_tree.nodes: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
    if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = {'glow-guide': 4.0, 'glow-mushroom': 1.7}.get(mat.name, 1.4); continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])


def block(name, size, at, colour, glow=0):
    """Stand-ins for the game's own doors and lamps."""
    w, d, h = size; mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * w / 2, y * d / 2, z * h) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True; shader = mat.node_tree.nodes['Principled BSDF']; shader.inputs['Base Color'].default_value = (*colour, 1)
    if glow: shader.inputs['Emission Color'].default_value = (*colour, 1); shader.inputs['Emission Strength'].default_value = glow
    mesh.materials.append(mat); obj = bpy.data.objects.new(name, mesh); obj.location = at; scene.collection.objects.link(obj)


def light(x, y, z, color, power, reach):
    data = bpy.data.lights.new('light', 'POINT'); data.color = [((int(color[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]; data.energy, data.shadow_soft_size, data.use_shadow = power, .4, False
    data.use_custom_distance, data.cutoff_distance = True, reach; obj = bpy.data.objects.new('light', data); obj.location = (x, y, z); scene.collection.objects.link(obj)


for d in (.12 + .16, 63.88 - .16):
    for x in (-1.32, 1.32): block('casing', (.36, .32, 4.0), (x, d, 0), (.10, .035, .015))
    block('lintel', (3.0, .32, .5), (0, d, 3.5), (.10, .035, .015))
block('entrance', (2.4, .1, 3.5), (0, .1, 0), (.07, .02, .012)); block('exit', (2.4, .1, 3.5), (0, 63.9, 0), (.35, .65, 1.0), 1.4)
for s in layout['lights']: light(s['x'], -s['z'], s['y'], s['color'], s['intensity'] * 620, s['distance'])
for s in layout['chandeliers']: block('miners lamp', (.3, .3, .8), (s['x'], -s['z'], s['y'] - .9), (1, .25, .2), 1.5); light(s['x'], -s['z'], s['y'] - 1, '#ff2e3b', 1.2 * 620, 13)
if os.environ.get('SEEK'):  # how big it is on the way
    q = layout['route'][int(os.environ['SEEK'])]; block('seek', (1.4, .8, 2.6), (q['x'], -q['z'], 0), (.005, .005, .006))
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world; back = world.node_tree.nodes['Background']; back.inputs[0].default_value = (.23, .25, .32, 1)
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 8; scene.render.resolution_x, scene.render.resolution_y = 1120, 630; scene.view_settings.view_transform = 'AgX'
way = [(q['x'], -q['z']) for q in layout['route']]


def along(m):
    """The point `m` metres along the route."""
    for a, b in zip(way, way[1:]):
        k = math.dist(a, b)
        if m <= k: return a[0] + (b[0] - a[0]) * max(0, m) / k, a[1] + (b[1] - a[1]) * max(0, m) / k
        m -= k
    return way[-1]


def run(m, ahead=6.0, up=1.75): return (*along(m), 1.7), (*along(m + ahead), up), 74
c = next(s for s in layout['placements'] if s['piece'] == 'carriage'); t = Vector((-math.sin(c['rotY']), math.cos(c['rotY']))); r = Vector((t.y, -t.x)); m = Vector((c['x'], -c['z']))
q = next(s for s in layout['placements'] if s['piece'] == 'platform'); n = Vector((math.sin(q['rotY']), -math.cos(q['rotY']))); u = Vector((-n.y, n.x)); o = Vector((q['x'], -q['z']))
SHOTS = {'start': ((0, .7, 1.7), (0, 12, 1.9), 74), 'bend1': run(6.4, 6), 'leg1': run(10.6, 6), 'bend2': run(17.0, 5), 'heap': run(23.4, 7), 'platform': ((*(o + n * 3.6 - u * 2.6), 1.7), (*(o + u * .4), 1.0), 74), 'rubble': run(31.5, 7), 'bend3': run(38.5, 5),
         'carriage': run(46.6, 6, 1.8), 'inside': ((*(m - t * 2.6), 1.7), (*(m + t * 4), 1.6), 78), 'bench': ((*(m - r * .9 - t * .8), 1.7), (*(m + r * 1.9 + t * .9), 1.1), 74), 'bend4': run(60.0, 5), 'leg4': run(67.5, 6), 'last': run(78.2, 7, 2.0), 'exit': run(83.0, 6, 2.6), 'back': run(47.5, -8, 1.9), 'up': ((*along(30.0), 1.7), (*along(35.0), 4.6), 74), 'above': None}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else SHOTS
for name in only:
    above = name == 'above'; at, aim, angle = SHOTS[name] or ((0, 32, 62), (0, 32, 0), 60)
    cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9); cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if above: cam.rotation_euler = (0, 0, math.radians(90)); cam.data.angle = math.radians(60)
    back.inputs[1].default_value = 1.7 if above else .50
    for obj in scene.objects:  # the roof comes off for the view from above
        if obj.name.split('.')[0] in ('railway_roof', 'cap', 'cap_wide', 'roots', 'chains'): obj.hide_render = above
    scene.render.filepath = os.path.join(HERE, '..', 'pictures', f'railway-{name}.png'); bpy.ops.render.render(write_still=True)