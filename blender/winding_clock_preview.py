"""Pictures of the regulator in a passage dressed with the service kit, from the exported file itself.

    blender --background --factory-startup --threads 2 --python blender/winding_clock_preview.py

SHOTS=near,far picks pictures (names in SHOTS_). Also holds the stage that door_clock_preview.py and backstairs_kit_preview.py use.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from winding_clock import *

KINDS = {}


def load(path):
    """Reads a glb as the game would: {root name: [(mesh, matrix, name)]}, vertex colours multiplied in."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); fresh = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update(); out = {}
    for o in fresh:
        top = o
        while top.parent: top = top.parent
        if o.type == 'MESH': out.setdefault(top.name.split('.')[0], []).append((o.data, o.matrix_world.copy(), o.name.split('.')[0]))
        for m in (o.data.materials if o.type == 'MESH' else ()):
            nodes, links = m.node_tree.nodes, m.node_tree.links; s = nodes['Principled BSDF']
            if m.name.startswith('glow'): s.inputs['Emission Strength'].default_value = 2.2   # as in hotelModels.js
            if any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in nodes) or not o.data.color_attributes: continue
            a, b = nodes.new('ShaderNodeVertexColor'), nodes.new('ShaderNodeMix'); a.layer_name = o.data.color_attributes[0].name; b.data_type, b.blend_type = 'RGBA', 'MULTIPLY'; b.inputs['Factor'].default_value = 1
            b.inputs[6].default_value = s.inputs['Base Color'].default_value; links.new(a.outputs['Color'], b.inputs[7]); links.new(b.outputs[2], s.inputs['Base Color'])
    for o in fresh: bpy.data.objects.remove(o)
    KINDS.update(out); return out


def lay_out(name, g, x, z, turn=0, sx=1, sz=1, y=0, only=None, spin={}):
    """A copy of a piece in game axes. `spin` {child: radians about z} turns the moving parts."""
    made = {}
    for mesh, m, child in KINDS[name]:
        if only and child not in only: continue
        o = bpy.data.objects.new(child, mesh); here = m @ Matrix.Rotation(-spin.get(child, 0), 4, 'Y')
        o.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Diagonal((sx, sz, 1, 1)) @ here; g.objects.link(o); made[child] = o
    return made


def passage(g, w, bays, extras=(), bare=(), lamps=(), pitch=3.25):
    """A stretch of service corridor from z = 0 to -bays * pitch. `extras` [(piece, side, bay)], `bare` bays without tiles' neighbours."""
    l = bays * pitch; wall, ground, ceiling = plain('plaster', '#8b8266', .9), plain('concrete', '#35342e', .75), plain('ceiling', '#2a2620', .9); shell_of_room(g, w, l, wall, ground, ceiling)
    for s, turn in ((-1, 90), (1, -90)):
        x = s * w / 2
        for k in range(bays):
            z = -(k + .5) * pitch; lay_out('tiles_broken' if (s, k) in bare else 'tiles', g, x, z, turn, (pitch - .24) / 3); lay_out('pipes', g, x, z, turn, (pitch + .02) / 3.25)
            if k: lay_out('downpipe', g, x, -k * pitch, turn)
            if k and (s, k) in lamps: lay_out('bulb_cage', g, x - s * .21, -k * pitch, turn, 1, 1, 2.75); light(g, x - s * .55, 2.72, -k * pitch, 70, '#dfe08c', .10)
    for k in range(bays):
        lay_out('slab', g, 0, -(k + .5) * pitch, 0, w / 10.5, (pitch - .36) / 3.2)
        if k: lay_out('duct', g, 0, -k * pitch, 0, w / 10.5)
    for s in (-1, 1): lay_out('tiles', g, s * (w / 4 + .76), -l, 0, (w / 2 - 1.52) / 3); lay_out('pipes', g, s * w / 4, -l, 0, (w / 2 + .02) / 3.25)
    for name, s, k in extras: lay_out(name, g, s * (w / 2 - (.10 if name in ('crates', 'shelf_supplies', 'boiler_small', 'mop', 'trunk_stack') else .06)), -(k + .5) * pitch, 90 if s < 0 else -90)
    for part in ('doorframe', 'doorleaf'): lay_out(part, g, 0, -l + .14)
    return l


def number_plate(g, words, x, y, z):
    """Stands in for the number plate that Props.js draws: 1.0 x 0.44 x 0.05 m, back at z."""
    brass = plain('numberplate', '#c99b2e', .48); o = box('numberplate', brass, (1.0, .05, .44), (x, -z - .025, y)); bpy.context.scene.collection.objects.unlink(o); g.objects.link(o)
    rim = tube('rim', plain('rim', '#4a3208'), [(x + a, -z - .0505, y + b) for a, b in ((-.47, -.19), (.47, -.19), (.47, .19), (-.47, .19))], .012, 4, True); bpy.context.scene.collection.objects.unlink(rim); g.objects.link(rim)
    t = bpy.data.curves.new('words', 'FONT'); t.body, t.size, t.align_x, t.align_y = words, .32, 'CENTER', 'CENTER'; t.materials.append(plain('ink', '#170f04')); t.offset = .006
    o = bpy.data.objects.new('words', t); o.location, o.rotation_euler = (x, -z - .053, y), (PI / 2, 0, 0); g.objects.link(o)


def stage(world=(.24, .27, .16), strength=.42):
    scene = bpy.context.scene; w = bpy.data.worlds.new('world'); w.use_nodes = True; scene.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (*world, 1); w.node_tree.nodes['Background'].inputs[1].default_value = strength
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam; cam.data.sensor_fit = 'VERTICAL'
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12; scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'; scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    return scene, cam


def shoot(name, at, aim, angle, wide=1100, high=720):
    scene = bpy.context.scene; cam = scene.camera; cam.location = (at[0], -at[2], at[1]); cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(angle)
    scene.render.resolution_x, scene.render.resolution_y = wide, high; scene.render.filepath = os.path.join(ROOT, 'pictures', name + '.png'); bpy.ops.render.render(write_still=True)


def wanted(name): return name in os.environ.get('SHOTS', name).split(',')


def keep(name):
    bpy.context.preferences.filepaths.save_version = 0; os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    for image in bpy.data.images: image.filepath = image.filepath_raw = ''
    bpy.context.scene.render.filepath = '//'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', name + '.blend'), compress=True)


def main():
    start(7); load(os.path.join(ROOMS, 'service.glb')); load(os.path.join(ROOMS, 'furniture-wood.glb')); load(GLB)
    scene, cam = stage(strength=.16); g = group('passage'); w = 6.6
    # The clock hangs in the fifth bay on the left; the kit's own time clock is close by, to compare the two.
    l = passage(g, w, 7, [('timeclock', -1, 2), ('crates', 1, 2), ('staffdoor_a', 1, 3), ('chute', -1, 5), ('shelf_supplies', 1, 4)], {(-1, 2)}, {(1, 1), (1, 6)})
    z = -(4 + .5) * 3.25; x = -w / 2 + .05
    minute = -math.tau * 47 / 60; hour = -math.tau * (4 + 47 / 60) / 12   # thirteen minutes to five
    lay_out('clock', g, x, z, 90, spin={'hand_minute': minute, 'hand_hour': hour, 'key': math.radians(-25), 'pendulum': math.radians(7)})
    glow = bpy.data.lights.new('dial', 'POINT'); glow.energy, glow.color, glow.shadow_soft_size = 26, srgb('#ffd98f'), .22; o = bpy.data.objects.new('dial', glow); o.location = (x + .55, -z, 2.02); g.objects.link(o)
    hand = bpy.data.lights.new('candle', 'POINT'); hand.energy, hand.color = 9, srgb('#ffd9a0'); lamp = bpy.data.objects.new('candle', hand); g.objects.link(lamp)
    dial = next(m for m in bpy.data.materials if m.name.startswith('glow-dial')).node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    def state(lit): dial.default_value = 2.2 if lit else 0; glow.energy = 26 if lit else 0
    front = ((x + 1.5, 1.70, z + .25), (x, 1.80, z)); far = ((.5, 1.7, z + 12), (-1.1, 1.75, z))
    for name, lit, at, aim, angle, size, candle in (('near', True, *front, 62, (900, 1000), 6), ('near-dark', False, *front, 62, (900, 1000), 14), ('far', True, *far, 60, (1280, 720), 0), ('far-dark', False, *far, 60, (1280, 720), 0),
                                                    ('key', True, (x + .62, 1.72, z + .28), (x + .1, 1.66, z), 52, (1000, 800), 4), ('compare', True, (1.6, 1.7, -5.2), (-3.2, 1.75, -11.6), 60, (1280, 720), 0)):
        if not wanted(name): continue
        state(lit); hand.energy = candle; lamp.location = (at[0] + .2, -at[2] - .2, at[1] + .35); shoot('winding-' + name, at, aim, angle, *size)
    state(True); keep('winding')


if __name__ == '__main__':
    main()
