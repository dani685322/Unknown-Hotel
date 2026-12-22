"""Pictures of the lift: blender --background --factory-startup --threads 4 --python blender/arrival_preview.py
Opens scenes/arrival.blend, hangs lamps in the cabin and a piece of lobby before it, writes pictures/arrival-*.png.
SHOTS=closed,open picks some; WIDE=960 sets the width."""
import math
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hall_kit import *

OUT = os.path.join(ROOT, 'pictures')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'arrival.blend'))
scene = bpy.context.scene
for mat in bpy.data.materials:
    if mat.name.startswith('glow'): mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.2
wall, carpet, ceiling = plain('wallpaper', '#5a1c22', .8, '#481419'), plain('carpet', '#3d1014', .95), plain('ceiling', '#2a1c14', .9)
lobby = group('lobby')
flat('floor', [(-6, 0, 12), (6, 0, 12), (6, 0, 0), (-6, 0, 0)], carpet, lobby); flat('ceiling', [(-6, 4.8, 0), (6, 4.8, 0), (6, 4.8, 12), (-6, 4.8, 12)], ceiling, lobby)
for name, x0, x1, y0, y1 in (('left', -6, -1.3, 0, 4.8), ('right', 1.3, 6, 0, 4.8), ('top', -1.3, 1.3, 3.2, 4.8)): flat('wall_' + name, [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], wall, lobby)
flat('wall_far', [(6, 0, 12), (-6, 0, 12), (-6, 4.8, 12), (6, 4.8, 12)], wall, lobby)
flat('wall_w', [(-6, 0, 12), (-6, 0, 0), (-6, 4.8, 0), (-6, 4.8, 12)], wall, lobby); flat('wall_e', [(6, 0, 0), (6, 0, 12), (6, 4.8, 12), (6, 4.8, 0)], wall, lobby)
flat('far_door', [(1.1, 0, 11.98), (-1.1, 0, 11.98), (-1.1, 3.0, 11.98), (1.1, 3.0, 11.98)], plain('door', '#6a3f2a', .7), lobby)
light(lobby, 0, 3.9, 4.5, 750, '#ffb468', .25); light(lobby, 0, 3.6, 10, 500, '#ffb468', .25)
for s in (-1, 1): light(lobby, s * 1.42, 3.1, .75, 22, '#ffc070', .1, False)
inside = group('cabin lamps')
light(inside, 0, 2.55, -1.30, 34, '#ffc486', .20); light(inside, 0, 1.75, -1.45, 9, '#ffc896', .30, False)
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .24, .18, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .5
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
cam.data.clip_start = .05
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12
scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
EYE = (0, 1.7, -1.5)
SHOTS = {  # name: (from, to, vertical angle, share of the way open, needle in degrees, width / height)
    'closed': (EYE, (0, 1.6, 0), 66, 0, -60, 16 / 9), 'half': (EYE, (0, 1.6, 0), 66, .5, 0, 16 / 9), 'open': (EYE, (0, 1.6, 0), 66, 1, 0, 16 / 9),
    'left': (EYE, (1.05, 1.15, -.45), 66, 0, 0, 16 / 9), 'right': (EYE, (-1.05, 1.30, -.45), 66, 0, 0, 16 / 9), 'back': ((0, 1.7, -1.2), (0, 1.55, -2.55), 66, 0, 0, 16 / 9),
    'up': (EYE, (.25, 2.75, -.75), 66, 0, 0, 16 / 9), 'down': (EYE, (.12, 0, -.75), 66, 0, 0, 16 / 9), 'panel': ((-.62, 1.62, -.85), (-1.03, 1.5, -.05), 48, 0, 0, 1), 'hat': ((.55, 1.6, -1.2), (1.02, 1.35, -.2), 62, 0, 0, .9), 'suitcase': ((.25, 1.25, -1.05), (1.0, .28, -.38), 50, 0, 0, 1.25),
    'lobby-closed': ((-.4, 1.7, 4.9), (0, 2.1, 0), 60, 0, 0, 1.25), 'lobby-open': ((-.4, 1.7, 4.9), (0, 2.1, 0), 60, 1, 0, 1.25), 'lobby-half': ((1.0, 1.7, 2.3), (-.1, 1.5, 0), 66, .5, 0, 1.25),
    'doors': ((0, 1.7, 2.6), (0, 1.45, 0), 60, 0, 0, .9), 'dial': ((0, 1.9, 2.6), (0, 3.2, .2), 34, 0, -90, 1.6)}
wide = int(os.environ.get('WIDE', 1100))
for name in os.environ.get('SHOTS', ','.join(SHOTS)).split(','):
    at, aim, angle, wide_open, turn, shape = SHOTS[name]
    for door, way in (('doorLeft', -1), ('doorRight', 1)): bpy.data.objects[door].location.x = way * .86 * wide_open
    bpy.data.objects['needle'].rotation_euler = (0, math.radians(-turn), 0)   # the game's z is Blender's -y
    cam.location = (at[0], -at[2], at[1]); cam.data.sensor_fit, cam.data.angle = 'VERTICAL', math.radians(angle)
    cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = wide if shape > 1 else int(wide * .75); scene.render.resolution_y = int(scene.render.resolution_x / shape)
    scene.render.filepath = os.path.join(OUT, f'arrival-{name}.png')
    bpy.ops.render.render(write_still=True)
