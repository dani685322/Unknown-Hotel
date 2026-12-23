"""Shared by four residents of the night shift: the Wake-Up Call, the Runner, the Drizzle and the Night Auditor.

Everything comes from trade_kit.py; here are only the few tools those four need on top: sixty pictures a second (hammers
and type bars are quick), parts that rest folded up, flat painting, wheels, and shade in the creases of small things.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trade_kit
from trade_kit import *

moves.FPS = trade_kit.FPS = FPS = 60
R = lambda a, ax: Matrix.Rotation(math.radians(a), 4, ax)
T = lambda *p: Matrix.Translation(p[0] if len(p) == 1 else p)
NIGHT = {}


# ================================================================ shaping
def crease(objs, k=1.0, rays=14, reach=0.10, floor=0.35, power=1.1):
    """bake_ao for small things: it looks from 6 mm above the skin, so they are made k times larger for as long as it takes."""
    move(objs, Matrix.Scale(k, 4))
    bake_ao(objs, rays, reach * k, floor, power)
    return move(objs, Matrix.Scale(1 / k, 4))


def whole(obj):
    """Lets every face of a closed body look outwards."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def flat(name, mat, polys, y, color, vary=0.0):
    """Painted shapes [(x, z), ...] on a wall at y, to be read from -Y."""
    bm = bmesh.new()
    for poly in polys:
        bm.faces.new([bm.verts.new((x, y, z)) for x, z in poly])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    return dye(add(name, bm, mat, False), color, vary, 60)


def plate(name, mat, outline, y0, y1, angle=40):
    """An outline (x, z) cut from a board that reaches from y0 to y1."""
    bm = bmesh.new()
    a, b = [[bm.verts.new((x, y, z)) for x, z in outline] for y in (y0, y1)]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return sharpen(add(name, bm, mat), angle)


def gear(name, mat, r, thick, teeth=11, hole=0.30, deep=0.16):
    """A clock wheel round the z axis, its middle at zero."""
    bm = bmesh.new()
    n = teeth * 4
    ring = lambda f, z: [bm.verts.new((cos(k / n * TAU) * f(k), sin(k / n * TAU) * f(k), z)) for k in range(n)]
    out, inn = (lambda k: r if k % 4 < 2 else r * (1 - deep)), (lambda k: r * hole)
    a, b, c, d = ring(out, -thick / 2), ring(out, thick / 2), ring(inn, thick / 2), ring(inn, -thick / 2)
    for low, high in ((a, b), (b, c), (c, d), (d, a)):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return sharpen(add(name, bm, mat), 40)


def roman(text, high, narrow=0.68):
    """Roman figures as polygons round the origin, thick down and thin up, with serifs."""
    polys, x = [], 0.0
    bar = lambda a, b, z0, z1: [(a, z0), (b, z0), (b, z1), (a, z1)]
    for ch in text:
        if ch == 'I':
            polys += [[(px + x, pz) for px, pz in p] for p in (bar(0.09, 0.26, 0, 1), bar(0, 0.35, 0, 0.07), bar(0, 0.35, 0.93, 1))]
            x += 0.40
        elif ch == 'V':
            polys += [[(px + x, pz) for px, pz in p] for p in ([(0.04, 1), (0.24, 1), (0.48, 0), (0.36, 0)], [(0.64, 1), (0.71, 1), (0.46, 0), (0.38, 0)], bar(-0.03, 0.31, 0.93, 1), bar(0.55, 0.80, 0.93, 1))]
            x += 0.82
        else:
            polys += [[(px + x, pz) for px, pz in p] for p in ([(0.02, 1), (0.22, 1), (0.74, 0), (0.54, 0)], [(0.62, 1), (0.69, 1), (0.11, 0), (0.04, 0)], bar(-0.04, 0.28, 0.93, 1), bar(0.54, 0.78, 0.93, 1), bar(-0.04, 0.20, 0, 0.07), bar(0.48, 0.80, 0, 0.07))]
            x += 0.82
    return [[((px - (x - 0.05) / 2) * high * narrow, (pz - 0.5) * high) for px, pz in p] for p in polys]


def spun(polys, turn, at):
    """Turns painted shapes clockwise by `turn` degrees and puts them at `at`."""
    a = math.radians(turn)
    return [[(at[0] + x * cos(a) + z * sin(a), at[1] - x * sin(a) + z * cos(a)) for x, z in p] for p in polys]


# ================================================================ resting folded up, moving
def rests(name, turn=(0, 0, 0), size=(1, 1, 1)):
    """A part that is shaped unfolded and rests folded, or turned. Clips still speak of true sizes: see true_size."""
    o = bpy.data.objects[name]
    o.delta_rotation_euler, o.delta_scale = [math.radians(a) for a in turn], size
    NIGHT[name] = size


def true_size(name, size):
    return tuple(a / b for a, b in zip(size, NIGHT.get(name, (1, 1, 1))))


def frame_of(at, lift=(0, 0, 0), tilt=(0, 0, 0), size=(1, 1, 1)):
    """The matrix that a posed node gives to things at their resting places."""
    return T(V(at) + V(lift)) @ turned(tilt).to_4x4() @ Matrix.Diagonal((*size, 1)) @ T(-V(at))


def inside(name, ang, parent, rest, place_, turn=Matrix.Identity(3)):
    """Pose of a child so that it stands at `place_` with `turn` in the world, whatever its parent does (parent: frame_of)."""
    m = parent.inverted() @ (T(place_) @ turn.to_4x4())
    return {'l': tuple(m.translation - V(rest)), 'r': ang(name, m.to_3x3().normalized())}


def fall(p, v, t, g=9.8, low=0.0, bounce=0.3, drag=0.0):
    """A thrown thing: where it is after t seconds, with up to three bounces on the floor `low`; also how far it has settled."""
    x, y, z = p
    vx, vy, vz = v
    hits, left = 0, t
    while hits < 3:
        root = vz * vz + 2 * g * max(0.0, z - low)
        down = (vz + math.sqrt(root)) / g
        if left < down:
            return V((x + vx * left, y + vy * left, z + vz * left - g * left * left / 2)), hits
        x, y, z = x + vx * down, y + vy * down, low
        left -= down
        vz = (g * down - vz) * bounce
        vx, vy = vx * 0.45, vy * 0.45
        hits += 1
    k = min(left, 0.12)
    return V((x + vx * (k - k * k / 0.24), y + vy * (k - k * k / 0.24), low)), hits


def corridor(st, k, light=1.0, floor='#4a3226'):
    st.corridor(k, light, floor)
