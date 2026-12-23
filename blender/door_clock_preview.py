"""Pictures of the time plate on a door of the hotel, under a stand-in for the brass number plate.

    blender --background --factory-startup --threads 2 --python blender/door_clock_preview.py

The figures on the face are a sample drawn here. They are put on the way the game does it: a canvas with its first row at the
top, uploaded with flipY, onto the UVs as they stand in the file. If they stand upright here, they do so in the game.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import door_clock
from winding_clock_preview import *

SEGMENTS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgecd', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd'}


def canvas(text, tone, wide=512, high=141):
    """Rows from the top down, as in a browser: plain slanted bars on near-black."""
    art = np.zeros((high, wide, 4), np.float32); art[...] = (*srgb('#0d0a06'), 1); u, v = np.meshgrid(np.arange(wide), np.arange(high)); w, h, t = 46, 92, 7; x0 = wide / 2 - (len(text) * 72 - 44 * text.count(':')) / 2 + 10; top = (high - h) / 2
    def bar(x, y, dx, dy): lean = (high / 2 - v) * .10; art[(np.abs(u - lean - x) < dx) & (np.abs(v - y) < dy)] = (*srgb(tone), 1)
    for c in text:
        if c == ':': bar(x0 + 2, top + h * .30, t, t); bar(x0 + 2, top + h * .72, t, t); x0 += 28; continue
        for s in SEGMENTS[c]: bar(*{'a': (x0 + w / 2, top + t, w / 2, t), 'g': (x0 + w / 2, top + h / 2, w / 2, t), 'd': (x0 + w / 2, top + h - t, w / 2, t), 'b': (x0 + w, top + h * .25, t, h * .25), 'c': (x0 + w, top + h * .75, t, h * .25), 'f': (x0, top + h * .25, t, h * .25), 'e': (x0, top + h * .75, t, h * .25)}[s])
        x0 += 72
    return art


def sample(text, tone):
    """A picture on `clockface`. The importer turned v over; the game does not, so the picture is turned over here instead."""
    art = canvas(text, tone); image = bpy.data.images.new('time', art.shape[1], art.shape[0], float_buffer=True); image.colorspace_settings.name = 'Non-Color'
    # Three.js: v = 1 (top edge of the face) shows the canvas' first row. Blender after import: that edge has v = 0, which shows pixel row 0.
    image.pixels.foreach_set(art.ravel()); image.pack(); mat = next(m for m in bpy.data.materials if m.name.startswith('clockface')); nodes, links = mat.node_tree.nodes, mat.node_tree.links
    for n in [n for n in nodes if n.type == 'TEX_IMAGE']: nodes.remove(n)
    pic = nodes.new('ShaderNodeTexImage'); pic.image = image; s = nodes['Principled BSDF']; links.new(pic.outputs['Color'], s.inputs['Emission Color']); links.new(pic.outputs['Color'], s.inputs['Base Color']); s.inputs['Emission Strength'].default_value = 1.6


def main():
    start(7); load(os.path.join(ROOMS, 'service.glb')); load(os.path.join(ROOMS, 'furniture-wood.glb')); load(door_clock.GLB)
    stage(strength=.18); g = group('passage'); w = 6.6; l = passage(g, w, 4, [('crates', 1, 2), ('bells', -1, 3)], (), {(-1, 3), (1, 2)}); z = -l + .14
    number_plate(g, 'S07', 0, 2.62, z + .10); lay_out('plate', g, 0, z + .10, 0, 1, 1, 2.20); light(g, .9, 2.7, z + 2.3, 40, '#dfe08c', .1); near = bpy.data.objects[-1]
    if wanted('door'): sample('1:47', '#ffb347'); shoot('doorclock-door', (.35, 1.7, z + 2.6), (0, 2.02, z), 56, 900, 1000)
    if wanted('close'): sample('1:47', '#ffb347'); shoot('doorclock-close', (.28, 1.95, z + .95), (0, 2.30, z + .1), 62, 1100, 800)
    if wanted('passage'): sample('0:29', '#ff4a35'); shoot('doorclock-passage', (.8, 1.7, z + 9), (0, 2.0, z), 58, 1280, 720)
    sample('1:47', '#ffb347'); keep('doorclock')


if __name__ == '__main__':
    main()
