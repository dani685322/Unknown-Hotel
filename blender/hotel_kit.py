"""Shared modelling kit for the hotel's monsters. Run a model script with:

    blender --background --factory-startup --python blender/rush.py

Conventions: metres, Z up, the model FACES -Y (this becomes +Z in the game). Parts the game animates are named
nodes (see `pivot`). Shading comes from vertex colours (`paint`, `bake_ao`), so no textures are needed.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.normpath(os.path.join(HERE, '..', 'src', 'assets', 'creatures'))
PREVIEWS = os.path.join(HERE, 'previews')
KEEP_STILL = False  # True: a part that holds still in a clip, but not in its resting pose, keeps its keys (Blender leaves them out)


def start(seed=1):
    """Empty scene and repeatable randomness."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    noise.seed_set(seed)


# ---------------------------------------------------------------- materials
def srgb(value):
    """'#rrggbb' to linear RGB, so colours look in the game as they do in a colour picker."""
    value = value.lstrip('#')
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)


def material(name, color, rough=0.8, metal=0.0, emit=None):
    """Names starting with 'glow' shine brightly in the game (bloom picks them up). `emit` is a '#rrggbb' colour."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    shader = mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*srgb(color), 1)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    if emit:
        shader.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        shader.inputs['Emission Strength'].default_value = 1.0
    return mat


# ---------------------------------------------------------------- objects
def add(name, bm, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth', [smooth] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def place(obj, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Moves the mesh itself, keeping the object's origin at the world origin. `rot` is in degrees."""
    if isinstance(scale, (int, float)):
        scale = (scale,) * 3
    turn = Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
    obj.data.transform(Matrix.Translation(loc) @ turn @ Matrix.Diagonal((*scale, 1)))
    if scale[0] * scale[1] * scale[2] < 0:
        obj.data.flip_normals()
    obj.data.update()
    return obj


def ball(name, mat, loc=(0, 0, 0), scale=1, detail=3, rot=(0, 0, 0)):
    """Icosphere of radius 1 before scaling. detail 2 = 320 faces, 3 = 1280, 4 = 5120."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    return place(add(name, bm, mat), loc, rot, scale)


def box(name, mat, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segments=2, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, affect='EDGES', profile=0.5)
    return place(add(name, bm, mat, smooth), loc, rot)


def cone(name, mat, r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), sides=12, smooth=True):
    """Along Z, r1 at the bottom, r2 at the top. Use r2=0 for a spike, r1=r2 for a cylinder."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r1, radius2=r2, depth=depth)
    return place(add(name, bm, mat, smooth), loc, rot)


def torus(name, mat, radius, thick, loc=(0, 0, 0), rot=(0, 0, 0), sides=28, tube_sides=8, scale=(1, 1, 1)):
    ring = [(math.cos(a) * radius, math.sin(a) * radius, 0) for a in (i / sides * math.tau for i in range(sides))]
    return place(tube(name, mat, ring, thick, tube_sides, closed=True), loc, rot, scale)


def lathe(name, mat, profile, sides=24, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Spins [(radius, z), ...] around Z. Good for horns, cups, lampshades, bells and hats."""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in (i / sides * math.tau for i in range(sides))] for r, z in profile]
    for low, high in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return place(add(name, bm, mat), loc, rot)


def tube(name, mat, points, radius, sides=8, closed=False, cap=True):
    """Sweeps a round tube along points. `radius` is a number, or a function of t in 0..1 (taper, bulges)."""
    pts = [Vector(p) for p in points]
    size = radius if callable(radius) else (lambda t: radius)
    count = len(pts)
    bm = bmesh.new()
    rings, side = [], None
    for i, p in enumerate(pts):
        ahead = pts[(i + 1) % count] if closed or i < count - 1 else p
        behind = pts[i - 1] if closed or i > 0 else p
        along = (ahead - behind).normalized()
        if side is None:
            side = along.orthogonal().normalized()
        side = (side - along * side.dot(along)).normalized()
        up = along.cross(side)
        r = max(1e-4, size(i / max(1, count - 1)))
        rings.append([bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * r) for a in (k / sides * math.tau for k in range(sides))])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for low, high in pairs:
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((low[i], low[j], high[j], high[i]))
    if cap and not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add(name, bm, mat)


def curve(points, steps=16):
    """Smooth Catmull-Rom path through a few points, for `tube`."""
    pts = [Vector(p) for p in points]
    pts = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1:i + 3]
        for s in range(steps):
            t = s / steps
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(pts[-2])
    return out


# ---------------------------------------------------------------- shaping
def apply_modifiers(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
    obj.modifiers.clear()
    obj.data = mesh
    return obj


def join(objs, name=None):
    """Joins meshes into the first one, keeping their materials."""
    objs = [o for o in objs if o]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
    if name:
        objs[0].name = name
    return objs[0]


def fuse(objs, name, voxel=0.03, smooth=6, faces=6000):
    """Melts overlapping shapes into one organic skin, like clay. Keeps the first object's material only."""
    obj = join(objs, name)
    mat = obj.data.materials[0]
    remesh = obj.modifiers.new('remesh', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = voxel
    if smooth:
        soft = obj.modifiers.new('smooth', 'SMOOTH')
        soft.factor, soft.iterations = 0.5, smooth
    apply_modifiers(obj)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return reduce(obj, faces)


def reduce(obj, faces):
    """Lowers the triangle count to about `faces`."""
    now = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if now > faces:
        less = obj.modifiers.new('less', 'DECIMATE')
        less.ratio = faces / now
        apply_modifiers(obj)
    obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))
    return obj


def carve(obj, cutters):
    """Cuts shapes out of a mesh (mouths, sockets, keyholes). The cutters are removed; the cut faces take their material."""
    for cutter in cutters:
        cut = obj.modifiers.new('cut', 'BOOLEAN')
        cut.operation, cut.object, cut.solver = 'DIFFERENCE', cutter, 'EXACT'
        cut.material_mode = 'TRANSFER'
        apply_modifiers(obj)
        bpy.data.objects.remove(cutter)
    return obj


def rough_up(obj, strength=0.03, scale=3.0, octaves=3, ridged=False):
    """Pushes vertices in and out with noise: skin, bark, cracked plaster (ridged=True)."""
    mesh = obj.data
    normals = [v.normal.copy() for v in mesh.vertices]
    for v, n in zip(mesh.vertices, normals):
        value = noise.fractal(v.co * scale, 1.0, 2.0, octaves)
        v.co += n * strength * ((0.5 - abs(value)) * 2 if ridged else value)
    mesh.update()
    return obj


def sharpen(obj, angle=35):
    """Flat facets where faces meet at more than `angle` degrees, smooth elsewhere: broken plaster, metal, wood."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    split = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
    bmesh.ops.split_edges(bm, edges=split)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


# ---------------------------------------------------------------- colour
def paint(obj, shade=None):
    """Vertex colours that multiply the material colour. `shade(position, normal)` returns a number or (r, g, b)."""
    mesh = obj.data
    if 'Col' in mesh.color_attributes:
        layer = mesh.color_attributes['Col']
    else:
        layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        layer.data.foreach_set('color', [1.0] * (4 * len(mesh.vertices)))
    mesh.color_attributes.active_color = layer
    if shade:
        for v, entry in zip(mesh.vertices, layer.data):
            value = shade(v.co, v.normal)
            r, g, b = value if isinstance(value, (tuple, list)) else (value,) * 3
            old = entry.color
            entry.color = (old[0] * r, old[1] * g, old[2] * b, 1)
    return obj


def bake_ao(objs, rays=20, reach=0.6, floor=0.12, power=1.3):
    """Darkens creases and covered places, looking at all `objs` together. Call last, before `pivot`."""
    verts, faces, offset = [], [], 0
    for obj in objs:
        verts += [v.co.copy() for v in obj.data.vertices]
        faces += [[i + offset for i in p.vertices] for p in obj.data.polygons]
        offset += len(obj.data.vertices)
    tree = BVHTree.FromPolygons(verts, faces)
    golden = math.pi * (3 - math.sqrt(5))
    dirs = [Vector((math.cos(i * golden) * math.sqrt(1 - z * z), math.sin(i * golden) * math.sqrt(1 - z * z), z)) for i, z in ((i, (i + 0.5) / rays) for i in range(rays))]
    for obj in objs:
        if any(m and m.name.startswith('glow') for m in obj.data.materials):
            paint(obj)
            continue

        def shade(co, normal):
            if normal.length < 0.5:
                return 1.0
            turn = normal.to_track_quat('Z', 'X')
            open_sky = 0.0
            for d in dirs:
                hit = tree.ray_cast(co + normal * 0.006, turn @ d, reach)[3]
                open_sky += 1.0 if hit is None else hit / reach
            return floor + (1 - floor) * (open_sky / rays) ** power
        paint(obj, shade)


# ---------------------------------------------------------------- scene graph
def pivot(name, loc, objs, parent=None):
    """
    A named node the game can rotate, with its hinge at `loc` (world space). `objs` are joined into one mesh inside it.
    Give elbows and knees their own pivot with `parent` set to the upper limb's pivot.
    """
    node = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(node)
    node.location = Vector(loc) - (Vector(parent['hinge']) if parent else Vector())
    node['hinge'] = tuple(loc)
    if parent:
        node.parent = parent
    if objs:
        mesh = join(list(objs), f'{name}_mesh')
        mesh.data.transform(Matrix.Translation(-Vector(loc)))
        mesh.parent = node
    node.name = name  # a mesh may have held this name until it was joined
    return node


def finish(name, previews=(('front', 0, 4), ('three-quarter', 38, 8), ('side', 90, 4)), size=640):
    """Exports src/assets/models/<name>.glb and renders blender/previews/<name>.png (one row of views)."""
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            paint(obj)
        if 'hinge' in obj:
            del obj['hinge']
    import moves  # here, because moves.py needs a finished model to work on
    clips = moves.animate(name)
    bpy.context.scene.frame_set(0)
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, f'{name}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=bool(clips),
                              export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK', export_anim_slide_to_zero=True, export_force_sampling=True, export_optimize_animation_keep_anim_object=KEEP_STILL,
                              export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    triangles = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    parts = sum(max(1, len(o.data.materials)) for o in bpy.data.objects if o.type == 'MESH')
    print(f'MODEL {name}: {triangles} triangles, about {parts} draw calls, {os.path.getsize(path) // 1024} KB, clips: {", ".join(clips) or "none"}')
    if previews and not os.environ.get('HOTEL_QUICK'):
        _render(name, previews, size)
        if clips and os.environ.get('HOTEL_MOVES'):
            _render_moves(name, clips)
        bpy.context.scene.frame_set(1)
    # The finished scene, with lamps and camera, to open in Blender and look around.
    scenes = os.path.join(HERE, 'scenes')
    os.makedirs(scenes, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(scenes, f'{name}.blend'), compress=True)


def _render(name, views, size):
    scene = bpy.context.scene
    for mat in bpy.data.materials:  # show the vertex colours, which the exporter handles by itself
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        mix, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        mix.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], mix.inputs[7])
        links.new(mix.outputs[2], shader.inputs['Base Color'])
        if mat.name.startswith('glow'):
            shader.inputs['Emission Strength'].default_value = 3
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box]
    low, high = Vector(map(min, zip(*corners))), Vector(map(max, zip(*corners)))
    middle, reach = (low + high) / 2, (high - low).length / 2
    print(f'SIZE {name}: x {low.x:.2f}..{high.x:.2f}  y {low.y:.2f}..{high.y:.2f}  z {low.z:.2f}..{high.z:.2f}')

    def lamp(loc, color, energy, radius):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy * reach * reach, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = middle + Vector(loc) * reach
        scene.collection.objects.link(obj)
    # Roughly what the player sees: a warm flame in front, a chandelier above, cold light from behind.
    lamp((0.5, -2.2, 0.3), '#ffb070', 130, 0.2)
    lamp((-0.8, -0.6, 2.4), '#ffc98a', 110, 0.3)
    lamp((-1.8, 1.8, 0.8), '#6f8cff', 120, 0.3)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.010, 0.008, 0.009, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.lens = 60
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.view_settings.view_transform = 'AgX'
    os.makedirs(PREVIEWS, exist_ok=True)
    tiles = []
    for label, turn, tilt in views:
        a, b = math.radians(turn), math.radians(tilt)
        away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        camera.location = middle + away * reach * 3.1
        camera.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
        shot = os.path.join(PREVIEWS, f'_{name}_{label}.png')
        scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(shot)
        pixels = np.empty(size * size * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        tiles.append(pixels.reshape(size, size, 4))
        os.remove(shot)
    sheet = np.concatenate(tiles, axis=1)
    out = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(PREVIEWS, f'{name}.png')
    out.file_format = 'PNG'
    out.save()
    print('PREVIEW', out.filepath_raw)


def _render_moves(name, clips, count=7, size=300):
    """One row per clip, so a whole movement can be judged at a glance: blender/previews/<name>-moves.png."""
    scene = bpy.context.scene
    marks = sorted(scene.timeline_markers, key=lambda m: m.frame)
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.eevee.taa_render_samples = 8
    camera = scene.camera
    camera.data.lens = 46
    rows = []
    for mark, after in zip(marks, [m.frame - 10 for m in marks[1:]] + [scene.frame_end]):
        row = []
        for i in range(count):
            scene.frame_set(round(mark.frame + (after - mark.frame) * i / (count - 1)))
            shot = os.path.join(PREVIEWS, f'_{name}_move.png')
            scene.render.filepath = shot
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(shot, check_existing=False)
            pixels = np.empty(size * size * 4, dtype=np.float32)
            image.pixels.foreach_get(pixels)
            row.append(pixels.reshape(size, size, 4))
            bpy.data.images.remove(image)
            os.remove(shot)
        rows.append(np.concatenate(row, axis=1))
    sheet = np.concatenate(rows[::-1], axis=0)
    out = bpy.data.images.new('moves', sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(PREVIEWS, f'{name}-moves.png')
    out.file_format = 'PNG'
    out.save()
    print('PREVIEW', out.filepath_raw)
