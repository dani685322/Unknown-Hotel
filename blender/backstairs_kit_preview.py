"""Pictures of the four passage parts, each against the tiled wall of the service kit, from the exported file itself.

    blender --background --factory-startup --threads 2 --python blender/backstairs_kit_preview.py

SHOTS=flight,rack picks pictures (names in SHOTS_).
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backstairs_kit
from winding_clock_preview import *

W_, X = 8.6, -4.3            # as wide as 'A Landing'; the parts stand along the left wall
Z = {'flight': -4.875, 'livery_rack': -8.125, 'boot_rack': -11.375, 'ironing': -14.625}
SHOTS_ = {  # name: (from, to, vertical angle, width, height), as (out of the wall, up, along the hall from the middle of the piece)
    'flight': ('flight', (5.6, 1.7, 1.1), (.4, 2.15, .1), 52, 1000, 1000), 'flight-foot': ('flight', (3.0, 1.6, 1.75), (.8, .95, .85), 50, 1000, 800), 'flight-door': ('flight', (4.0, 1.7, -.3), (.4, 3.35, -1.0), 42, 1000, 800),
    'rack': ('livery_rack', (3.1, 1.6, .5), (.2, 1.15, 0), 46, 1200, 800), 'rack-close': ('livery_rack', (1.35, 1.62, -.15), (.2, 1.50, -.55), 48, 1100, 800), 'rack-page': ('livery_rack', (1.45, 1.6, .35), (.2, 1.35, .75), 52, 1100, 800),
    'boots': ('boot_rack', (2.5, 1.6, .3), (.2, .60, 0), 42, 1200, 800), 'boots-wet': ('boot_rack', (1.35, 1.25, .75), (.25, .25, .62), 46, 1000, 800), 'ironing': ('ironing', (2.1, 1.65, .45), (.3, .62, 0), 46, 1200, 800), 'ironing-close': ('ironing', (1.35, 1.45, .10), (.45, .72, .12), 46, 1000, 800),
    'hall': (None, (1.0, 1.7, -.8), (-2.6, 1.7, -9.5), 64, 1280, 720)}


def main():
    start(7); load(os.path.join(ROOMS, 'service.glb')); load(os.path.join(ROOMS, 'furniture-wood.glb')); load(os.environ.get('PIECES', backstairs_kit.GLB)); stage(strength=.42); g = group('landing')
    passage(g, W_, 5, [('timeclock', -1, 0)], (), {(-1, 1), (-1, 2), (-1, 3), (-1, 4), (1, 1), (1, 3)})
    for name, z in Z.items(): lay_out(name, g, X + .02, z, 90)
    # a carried lamp beside the camera, as weak as the game's
    data = bpy.data.lights.new('candle', 'POINT'); data.energy, data.color, data.shadow_soft_size = 34, srgb('#ffe0b0'), .15; lamp = bpy.data.objects.new('candle', data); g.objects.link(lamp)
    for name, (piece, at, aim, angle, wide, high) in SHOTS_.items():
        if not wanted(name): continue
        if piece: at, aim = ((X + d, y, Z[piece] - along) for d, y, along in (at, aim))   # turned by 90 degrees the piece's x runs toward -z
        data.energy = 34 if piece in ('livery_rack', 'boot_rack', 'ironing') else 110 if piece else 40; lamp.location = (at[0] + .3, -at[2] - .5, at[1] + .7); shoot('backstairs-' + name, at, aim, angle, wide, high)
    keep('backstairs')


if __name__ == '__main__':
    main()
