"""Pictures of the morning after: blender --background --factory-startup --threads 4 --python blender/dawn_room_preview.py
Lit as the game lights it (sun and sky from the layout, lamps with its falloff) and developed as the game does it: ACES film
curve, a little bloom, then the contrast and vignette of PostFX.js. Writes pictures/dawn-*.png. SHOTS=back,gate picks some,
WIDE=1280 sets the size, FOG=0.004 adds the game's mist (not on the sky)."""
import json
import math
import os
import tempfile
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'dawn.blend'))
scene = bpy.context.scene
layout = json.loads(scene['layout'])
lin = lambda c: tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
for mat in list(bpy.data.materials):
    if not mat.node_tree: continue
    nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
    if mat.name == 'glow-lamp': shader.inputs['Emission Strength'].default_value = 2.2; continue
    col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    if mat.name in ('glow-sky', 'glow-sun'):  # unlit in the game
        glow = nodes.new('ShaderNodeEmission'); links.new(col.outputs['Color'], glow.inputs['Color']); links.new(glow.outputs[0], nodes['Material Output'].inputs['Surface']); continue
    links.new(col.outputs['Color'], shader.inputs['Base Color'])
    if mat.name not in ('wet', 'iron'): shader.inputs['Specular IOR Level'].default_value = .15
sun = layout['sun']
world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world; n, l = world.node_tree.nodes, world.node_tree.links  # a hemisphere light: two halves
geo, split, step, mix = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMath'), n.new('ShaderNodeMix')
step.operation = 'LESS_THAN'; step.inputs[1].default_value = 0; mix.data_type = 'RGBA'; mix.inputs[6].default_value, mix.inputs[7].default_value = (*lin(sun['ground']), 1), (*lin(sun['sky']), 1)
coord = n.new('ShaderNodeTexCoord'); step.operation = 'GREATER_THAN'; l.new(coord.outputs['Generated'], split.inputs[0]); l.new(split.outputs[2], step.inputs[0]); l.new(step.outputs[0], mix.inputs[0]); l.new(mix.outputs[2], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = sun['ambient']
data = bpy.data.lights.new('sun', 'SUN'); data.color, data.energy, data.angle, data.use_shadow = lin(sun['color']), sun['intensity'] * math.pi, .02, False
obj = bpy.data.objects.new('sun', data); obj.rotation_euler = Vector((sun['x'], -sun['z'], sun['y'])).to_track_quat('Z', 'Y').to_euler(); scene.collection.objects.link(obj)
for s in layout['lights']:
    data = bpy.data.lights.new('light', 'POINT'); data.color, data.energy, data.shadow_soft_size, data.use_shadow = lin(s['color']), s['intensity'] * 90, .3, False; data.use_custom_distance, data.cutoff_distance = True, s['distance']
    obj = bpy.data.objects.new('light', data); obj.location = (s['x'], -s['z'], s['y']); scene.collection.objects.link(obj)
w = layout['window']; stand = os.environ.get('FRIEND')  # a dummy where the game puts the friend
if stand:
    mesh = bpy.data.meshes.new('friend'); a = .24; mesh.from_pydata([(x * a, y * .14, z) for z in (0, 1.4) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x * .13, y * .13, z) for z in (1.45, 1.78) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14), (11, 8, 12, 15), (12, 13, 14, 15)])
    m = bpy.data.materials.new('friend'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.10, .22, .32, 1); mesh.materials.append(m); obj = bpy.data.objects.new('friend', mesh); obj.location, obj.rotation_euler = (w['x'], -w['z'] - .55, w['floorY']), (0, 0, w['rotY']); scene.collection.objects.link(obj)
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam; cam.data.clip_start, cam.data.clip_end = .08, 95
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12
wide = int(os.environ.get('WIDE', 1120)); scene.render.resolution_x, scene.render.resolution_y = wide, wide * 9 // 16
scene.view_settings.view_transform = 'Raw'; scene.render.image_settings.file_format = 'OPEN_EXR'; scene.render.image_settings.color_depth = '32'
fog = float(os.environ.get('FOG', 0))
if fog:  # THREE.FogExp2, for everything but the sky
    for mat in bpy.data.materials:
        if not mat.node_tree or mat.name in ('glow-sky', 'glow-sun') or 'Material Output' not in mat.node_tree.nodes: continue
        n, l = mat.node_tree.nodes, mat.node_tree.links; out = n['Material Output']; old = out.inputs['Surface'].links[0].from_socket; far, a, b, c, mix, haze = n.new('ShaderNodeCameraData'), n.new('ShaderNodeMath'), n.new('ShaderNodeMath'), n.new('ShaderNodeMath'), n.new('ShaderNodeMixShader'), n.new('ShaderNodeEmission')
        a.operation, a.inputs[1].default_value = 'MULTIPLY', fog; b.operation = 'MULTIPLY'; c.operation, c.inputs[0].default_value = 'POWER', math.e; m = n.new('ShaderNodeMath'); m.operation, m.inputs[1].default_value = 'MULTIPLY', -1; haze.inputs[0].default_value = (*lin(os.environ.get('HAZE', '#a894ac')), 1)
        l.new(far.outputs['View Z Depth'], a.inputs[0]); l.new(a.outputs[0], b.inputs[0]); l.new(a.outputs[0], b.inputs[1]); l.new(b.outputs[0], m.inputs[0]); l.new(m.outputs[0], c.inputs[1]); l.new(c.outputs[0], mix.inputs[0]); l.new(haze.outputs[0], mix.inputs[1]); l.new(old, mix.inputs[2]); l.new(mix.outputs[0], out.inputs['Surface'])


def develop(c):
    """ACESFilmicToneMapping of three.js r128, bloom, GradeShader."""
    a = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]]); b = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
    c = np.maximum(c, 0) / .6 @ a.T; c = (c * (c + .0245786) - .000090537) / (c * (.983729 * c + .4329510) + .238081); c = np.clip(c @ b.T, 0, 1)
    luma = lambda q: q @ np.array([.2126, .7152, .0722]); bright = c * np.clip((luma(c) - .82) / .01, 0, 1)[..., None]
    for q in (4, 10, 24):  # box blurs stand in for the bloom
        g = bright
        for axis in (0, 1):
            for _ in range(2): pad = np.concatenate([np.repeat(np.take(g, [0], axis), q, axis), g, np.repeat(np.take(g, [-1], axis), q, axis)], axis); run = np.cumsum(pad, axis); g = (np.take(run, range(2 * q, run.shape[axis]), axis) - np.concatenate([np.zeros_like(np.take(run, [0], axis)), np.take(run, range(0, run.shape[axis] - 2 * q - 1), axis)], axis)) / (2 * q + 1)
        c = c + .10 * g
    c = c + np.array([.012, .006, .004]) * (1 - np.clip(luma(c) * 3, 0, 1))[..., None]; c = c * (1 - .22) + .22 * c * c * (3 - 2 * np.minimum(c, 1)); h, w_ = c.shape[:2]; y, x = np.mgrid[0:h, 0:w_]; r = ((x / w_ - .5) ** 2 + (y / h - .5) ** 2) * 1.7
    t = np.clip((r - .1) / (.62 + .1 - .1), 0, 1); c = np.clip(c * (1 - .5 * t * t * (3 - 2 * t))[..., None], 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


s = layout['shape']
# (x, distance from the door, height), aim, upright angle of view
SHOTS = {'start': ((0, 1.5, 1.7), (0, 24, 1.9), 72), 'middle-gate': ((-4.6, 21.0, 1.7), (-.8, 48, 2.4), 72), 'middle-back': ((4.7, 26.0, 1.7), (-1.2, 0, 8.4), 72), 'back': ((0, 46.6, 1.7), (-.6, 0, 8.6), 58), 'back-wide': ((0, 47.0, 1.7), (0, 0, 7.0), 72), 'steps-back': ((0, 13.0, 1.7), (0, 0, 7.4), 72),
         'window': ((.8, 14.5, 1.7), (3.7, .5, 5.0), 34), 'turret': ((2.0, 33.0, 1.7), (s['x'], 0, s['y'] + 1.5), 20), 'shape': ((0, 30.0, 1.7), (s['x'], 0, s['y'] + 1.1), 7), 'gate': ((.6, 39.5, 1.7), (-.4, 60, 2.7), 72), 'door': ((-1.4, 7.4, 1.7), (.7, 0, 2.6), 72), 'man': ((3.2, 31.0, 1.7), (8.6, 34.6, 1.5), 50), 'garden': ((-3.6, 18.5, 1.7), (-9.5, 25, 1.4), 72), 'isle': ((2.6, 19.2, 1.7), (0, 24, .9), 60),
         'above': ((0, -14, 60), (0, 24, 0), 62), 'roof': ((-4, 40, 14), (-6, 0, 18), 44), 'left': ((3.5, 30, 1.7), (13, 0, 10), 60), 'closed': ((0, 53.5, 1.7), (0, 0, 6.5), 66)}
only = os.environ['SHOTS'].split(',') if os.environ.get('SHOTS') else list(SHOTS)[:9]
for name in only:
    at, aim, angle = SHOTS[name]; cam.location, cam.data.angle = at, 2 * math.atan(math.tan(math.radians(angle) / 2) * 16 / 9); cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = 200 if name == 'above' else 95
    for obj in scene.objects:
        if obj.name.split('.')[0] == 'sky': obj.hide_render = name == 'above'
        if obj.name.startswith('gate_leaf'): obj.rotation_euler = (0, 0, 0 if name == 'closed' else layout['gate']['openRotLeft' if 'left' in obj.name else 'openRotRight'])
    raw = os.path.join(tempfile.gettempdir(), 'dawn-raw.exr'); scene.render.filepath = raw; bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(raw, check_existing=False); image.colorspace_settings.name = 'Non-Color'; w_, h_ = image.size; px = np.empty(w_ * h_ * 4, np.float32); image.pixels.foreach_get(px); bpy.data.images.remove(image); px = px.reshape(h_, w_, 4)
    px[..., :3] = develop(px[..., :3].astype(float)); px[..., 3] = 1
    out = bpy.data.images.new('out', w_, h_); out.pixels.foreach_set(px.ravel()); out.filepath_raw = os.path.join(OUT, f'dawn-{name}{os.environ.get("TAG", "")}.png'); out.file_format = 'PNG'; out.save(); bpy.data.images.remove(out); print('PICTURE', name)
