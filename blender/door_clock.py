"""The brass plate under the door number that shows how much time is left.

    blender --background --factory-startup --threads 2 --python blender/door_clock.py

Writes src/assets/rooms/doorclock.glb after checking it. Pictures: door_clock_preview.py. Original design.

One root `plate`, modelled round its own middle, back at z = 0. `face` is a single flat rectangle, 0.80 x 0.22 m at z = 0.052,
with a material of its own (`clockface`) that the game replaces. Its UVs run like those of THREE.PlaneGeometry: u from left to
right, v = 1 at the TOP edge, so a CanvasTexture with the usual flipY stands upright, as on all the other plates of the game.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from winding_clock import *

GLB = os.path.join(ROOMS, 'doorclock.glb')
STOPS = [rgb('#f3d479'), rgb('#c99b2e'), rgb('#8c6515')]   # the gradient of the number plates, from corner to corner


def shine(x, y):
    u, v = x + .5, (.17 - y) / .34; t = 2 * (u * 256 ** 2 + v * 112 ** 2) / (256 ** 2 + 112 ** 2)
    return blend(STOPS[0], STOPS[1], t) if t < 1 else blend(STOPS[1], STOPS[2], t - 1)


def loop(hx, hy, r, long=6, short=2):
    """A rectangle with round corners, always the same number of points, so that one can be tied to the next."""
    out = []
    for sx, sy, a0, n in ((1, -1, -90, short), (1, 1, 0, long), (-1, 1, 90, short), (-1, -1, 180, long)):
        out += [(sx * (hx - r) + r * math.cos(math.radians(a0 + q)), sy * (hy - r) + r * math.sin(math.radians(a0 + q))) for q in (0, 45, 90)]
        a, b = out[-1], {(1, -1): (hx, hy - r), (1, 1): (-hx + r, hy), (-1, 1): (-hx, -hy + r), (-1, -1): (hx - r, -hy)}[(sx, sy)]
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n)]
    return out


def plate_mesh():
    p = Kit('plate_mesh', 3); p.mat = 'brass'
    rings = [(.500, .170, .016, 0, .55), (.500, .170, .016, .046, .85), (.492, .162, .011, .056, 1.5), (.426, .136, .010, .056, 1.0), (.421, .131, .008, .060, 1.45), (.411, .121, .006, .060, 1.25), (.405, .115, .004, .047, .30)]
    soft = [[(x, y, z) for x, y in loop(hx, hy, r)] for hx, hy, r, z, _ in rings]; n = len(soft[0])
    def tone(k, i):
        x, y, z = soft[k][i]; wear = 1 + (.55 * max(0, fuzz(x * 9, y * 14, 3)) if k in (2, 4) else .20 * fuzz(x * 5, y * 8, 1)); return shine(x, y) * rings[k][4] * wear
    for k in range(len(rings) - 1):
        for i in range(n): j = (i + 1) % n; p.face([soft[k][i], soft[k][j], soft[k + 1][j], soft[k + 1][i]], [tone(k + 1 if k in (0, 2, 5) else max(k, 1), i), tone(k + 1 if k in (0, 2, 5) else max(k, 1), j), tone(k + 1, j), tone(k + 1, i)])
    quad(p, -.405, .405, -.115, .115, .047, BLACK * .5, False)   # the dark behind the figures
    for sx, sy, turn in ((-1, 1, 20), (1, 1, -65), (1, -1, 8), (-1, -1, 100)):
        x, y = sx * .459, sy * .130; t = shine(x, y)
        with p.moved((x, y, .056), (0, 0, turn)):
            p.turn([(.0165, 0, .35), (.0145, .0002, .5), (.0140, .0025, 1.2), (.0095, .0040, 1.5), (0, .0040, 1.35)], t, 9)
            p.face([(-.0130, -.0019, .0041), (.0130, -.0019, .0041), (.0130, .0019, .0041), (-.0130, .0019, .0041)], BLACK * 1.5, False)
    for x, y, long, lean in ((-.23, .149, .10, 3), (.31, -.150, .07, -6), (.466, .035, .055, 74), (-.463, -.045, .040, 60)):   # keys have slipped here
        with p.moved((x, y, .0563), (0, 0, lean)): p.face([(-long / 2, 0, 0), (long * .2, -.0011, 0), (long / 2, 0, 0), (0, .0011, 0)], shine(x, y) * 1.8, False)
    return p.done(.05, .45, dirt=.22)


def face():
    mesh = bpy.data.meshes.new('face_w'); z = .052
    mesh.from_pydata([(-.40, -z, -.11), (.40, -z, -.11), (.40, -z, .11), (-.40, -z, .11)], [], [(0, 1, 2, 3)]); mesh.materials.append(library.MATS['clockface'])
    uv = mesh.uv_layers.new(name='UVMap')
    for corner, at in zip(uv.data, ((0, 1), (1, 1), (1, 0), (0, 0))): corner.uv = at   # Blender's v; the export turns it over
    obj = bpy.data.objects.new('face', mesh); bpy.context.scene.collection.objects.link(obj); return obj


def main():
    start(7)
    # The same surface as the number plates in Props.js, so that the two look like one set.
    library.MATS = {'brass': material('brass', '#ffffff', .48, .12, emit='#120a06'), 'clockface': material('clockface', '#0d0a06', .6)}
    library.MATS['brass'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .5
    top = root('plate'); hang(plate_mesh(), 'plate_mesh', top); hang(face(), 'face', top)
    draft = GLB[:-4] + '-draft.glb'; export(draft, True)
    seen, bad = check(draft, {'plate': ['plate_mesh', 'face']}, {'plate': ((-.5, .5), (-.17, .17), (0, .06))}, {'plate': 600}, 60, pivots={'plate_mesh': (0, 0, 0), 'face': (0, 0, 0)}, exact=('plate',))
    want = {((-.4, -.11, .052), (0.0, 0.0)), ((.4, -.11, .052), (1.0, 0.0)), ((.4, .11, .052), (1.0, 1.0)), ((-.4, .11, .052), (0.0, 1.0))}
    print('CHECK face corners and UV', sorted(seen['face']['uv']), 'as wanted:', set(seen['face']['uv']) == want)
    if set(seen['face']['uv']) != want: bad.append('uv')
    if seen['face']['mats'] != ['clockface'] or 'clockface' in seen['plate_mesh']['mats'] or seen['plate_mesh']['uv']: bad.append('materials')
    if bad: os.remove(draft); raise SystemExit(f'NOT WRITTEN: {bad}')
    os.replace(draft, GLB); print('WRITTEN', os.path.getsize(GLB), 'bytes')


if __name__ == '__main__':
    main()
