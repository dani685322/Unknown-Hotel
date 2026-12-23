"""What the scripts of the moving residents share after the modelling: a studio for their pictures, the weight of the finished
file, and the scene that is kept to look at.

Used by clatter.py, drip.py and rosace.py. A tool file: it builds nothing by itself and brings frights.py along (and with
that small_ones.py and hotel_kit.py).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frights
from frights import *


# ================================================================ pictures
class Set(frights.Studio):
    """The studio of frights.py, with file names of its own."""
    label = 'studio'  # the beginning of the file names; every script puts its own name here

    def __init__(self, sky, strength=1.0):
        super().__init__(sky, strength)
        # On the processor: several Blenders drawing on one graphics card at a time made its driver give up on all of them.
        self.scene.render.engine = 'CYCLES'
        self.scene.cycles.device = 'CPU'
        self.scene.cycles.use_denoising = True
        self.scene.cycles.max_bounces = 3

    def shot(self, eye, target, lens, wide, high, samples=12):
        scene = self.scene
        self.camera.location, self.camera.data.lens = eye, lens
        self.camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.cycles.samples = samples
        path = os.path.join(tempfile.gettempdir(), f'_{self.label}.png')
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path, check_existing=False)
        pixels = np.empty(wide * high * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(path)
        return pixels.reshape(high, wide, 4)

    def save(self, rows, label):
        image = np.concatenate([np.concatenate(row, axis=1) for row in rows[::-1]], axis=0)
        out = bpy.data.images.new(label, image.shape[1], image.shape[0])
        out.pixels.foreach_set(image.ravel())
        out.filepath_raw = os.path.join(FOLDER, f'{self.label}-{label}.png')
        out.file_format = 'PNG'
        out.save()
        print('PICTURE', out.filepath_raw)
        bpy.data.images.remove(out)


def lights_off(objs, off=True):
    for o in objs:
        o.hide_render = off


# ================================================================ the finished file
def weight(name):
    doc, blob, size = read_glb(os.path.join(MODELS, f'{name}.glb'))
    moving = {s[k] for a in doc['animations'] for s in a['samplers'] for k in ('input', 'output')}
    bytes_ = lambda i: doc['bufferViews'][doc['accessors'][i]['bufferView']]['byteLength']
    prims = [p for m in doc['meshes'] for p in m['primitives']]
    print(f'  parts weigh: movement {sum(map(bytes_, moving)) // 1024} KB, shape {sum(bytes_(i) for p in prims for i in [*p["attributes"].values(), p["indices"]]) // 1024} KB, text {size // 1024} KB, points {sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims)}, colours', {(doc['accessors'][p['attributes']['COLOR_0']]['componentType'], doc['accessors'][p['attributes']['COLOR_0']]['type']) for p in prims if 'COLOR_0' in p['attributes']})


def store(name):
    """The finished scene, to open in Blender and look around."""
    scenes = os.path.join(HERE, 'scenes')
    os.makedirs(scenes, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(scenes, f'{name}.blend'), compress=True)
