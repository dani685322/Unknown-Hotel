"""Gestures for the explorer: beckon, point, shush, cheer, dance, help, downed, getup.

    blender --background --factory-startup --python blender/explorer_gestures.py                     builds, exports and checks
    blender --background --factory-startup --python blender/explorer_gestures.py -- look beckon,help pictures only (fast)

The explorer has no elbows or knees, so this script fakes them the way a puppeteer would:
  * a hand is sent to a spot, and when the spot is nearer than the arm is long, the shoulder slides back into the coat;
  * a foot stays where it is put, and when the hips sink, the leg slides up into the coat;
  * the lantern is a real little pendulum that hangs from the fist.
Each clip is a set of tracks (one per body part, each with its own timing) that is solved for every frame.
Tracks start and end at the first pose of `idle` unless they say otherwise. Left is the free arm, at -X; front is -Y.
"""
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

import hotel_kit
import moves

PICTURES = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
# The explorer to compare with, for the checks: --old=<path of a glb>. Without it, the one that this build replaces.
OLD = next((w[6:] for w in sys.argv if w.startswith('--old=')), os.path.join(hotel_kit.MODELS, 'explorer.glb'))
FPS = moves.FPS
sin, cos, TAU = math.sin, math.cos, math.tau
LENGTHS = {'beckon': 1.4, 'point': 1.3, 'shush': 1.5, 'cheer': 1.5, 'dance': 3.2, 'help': 2.6, 'downed': 2.4, 'getup': 1.2}


# ---------------------------------------------------------------- what is already there
class Listener:
    """Stands in for moves.Stage and only remembers the poses."""

    def __init__(self):
        self.clips = {}

    def clip(self, name, poses):
        self.clips[name] = poses

    def loop(self, name, seconds, pose, keys=16):
        self.clip(name, [(seconds * i / keys, pose(TAU * i / keys)) for i in range(keys + 1)])


known = Listener()
moves.explorer(known)
IDLE, FALLEN = known.clips['idle'][0][1], known.clips['fall'][-1][1]

PARENT = {'root': None, 'pelvis': 'root', 'spine': 'pelvis', 'body': 'spine', 'head': 'spine', 'leftArm': 'spine', 'rightArm': 'spine',
          'lantern': 'rightArm', 'leftLeg': 'pelvis', 'rightLeg': 'pelvis'}
# Resting hinges (world), as printed by explorer.py; `measure` replaces them with the exact ones.
REST = {k: Vector(v) for k, v in {'root': (0, 0, 0), 'pelvis': (0, 0, 0.719), 'spine': (0, 0, 0.719), 'body': (0, 0, 0), 'head': (0, 0, 1.346),
                                  'leftArm': (-0.224, 0, 1.201), 'rightArm': (0.224, 0, 1.201), 'lantern': (0.366, -0.025, 0.725),
                                  'leftLeg': (-0.104, 0, 0.719), 'rightLeg': (0.104, 0, 0.719)}.items()}
PALM = Vector((-0.100, -0.030, -0.500))               # from the left shoulder to the fingers
LIPS = Vector((0, -0.170, 1.468))
SOLE = {'leftLeg': [], 'rightLeg': []}


def measure():
    nodes = moves._nodes()
    for name in PARENT:
        at, node = Vector(), nodes[name]
        while node:
            at += Vector(node.delta_location) + Vector(node.location)
            node = node.parent
        REST[name] = at
    for name in SOLE:
        mesh = next(c for c in nodes[name].children if c.type == 'MESH').data
        spots = [REST[name] + v.co for v in mesh.vertices]
        SOLE[name] = [p for p in spots if p.z < 0.045]


def euler(r):
    return Euler([math.radians(a) for a in r], 'XYZ').to_matrix().to_4x4()


def local(name, part):
    offset = REST[name] - (REST[PARENT[name]] if PARENT[name] else Vector())
    return Matrix.Translation(offset + Vector(part.get('l', (0, 0, 0)))) @ euler(part.get('r', (0, 0, 0))) @ Matrix.Diagonal((*part.get('s', (1, 1, 1)), 1))


def world(pose, name):
    m = local(name, pose.get(name, {}))
    return world(pose, PARENT[name]) @ m if PARENT[name] else m


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def along(keys, t):
    """A value on a track. Smooth, never overshooting its keys (so overshoots are drawn on purpose), at rest at turning points."""
    if t <= keys[0][0]:
        return Vector(keys[0][1])
    if t >= keys[-1][0]:
        return Vector(keys[-1][1])
    i = max(k for k in range(len(keys) - 1) if keys[k][0] <= t)
    h = keys[i + 1][0] - keys[i][0]
    u = (t - keys[i][0]) / h
    out = []
    for c in range(len(keys[0][1])):
        def slope(k):
            if k in (0, len(keys) - 1):
                return 0.0
            before, after = keys[k][0] - keys[k - 1][0], keys[k + 1][0] - keys[k][0]
            d0, d1 = (keys[k][1][c] - keys[k - 1][1][c]) / before, (keys[k + 1][1][c] - keys[k][1][c]) / after
            if d0 * d1 <= 0:
                return 0.0
            w0, w1 = 2 * after + before, after + 2 * before
            return (w0 + w1) / (w0 / d0 + w1 / d1)
        a, b, m0, m1 = keys[i][1][c], keys[i + 1][1][c], slope(i) * h, slope(i + 1) * h
        out.append(a * (1 + 2 * u) * (1 - u) ** 2 + m0 * u * (1 - u) ** 2 + b * u * u * (3 - 2 * u) + m1 * u * u * (u - 1))
    return Vector(out)


COAT = [tuple(v * 0.9646 for v in row) for row in ((0.62, 0.288, 0.240), (0.70, 0.278, 0.226), (0.84, 0.252, 0.200), (0.98, 0.226, 0.180), (1.20, 0.234, 0.174))]  # height, half width, half depth


def pokes(spine, leg):
    """How far the top end of a trouser leg sticks out of the coat, in metres (negative: well inside)."""
    inward, worst = spine.inverted() @ leg, -1.0
    for i in range(5):
        q = inward @ Vector((0, 0, 0.07 - 0.03 * i)) + REST['spine']
        flat = math.hypot(q.x, q.y)
        if q.z < COAT[0][0] or q.z > COAT[-1][0] or flat < 1e-4:
            continue
        a, b = next((a, b) for a, b in zip(COAT, COAT[1:]) if q.z <= b[0])
        f = (q.z - a[0]) / (b[0] - a[0])
        edge = 1 / math.hypot(q.x / flat / (a[1] + (b[1] - a[1]) * f), q.y / flat / (a[2] + (b[2] - a[2]) * f))
        worst = max(worst, flat + (0.055 if i == 0 else 0.085) - edge)
    return worst


# ---------------------------------------------------------------- the solver
def solve(name, tracks, first=IDLE, frames={}, legs='planted'):
    """Turns tracks into one pose per frame, for Stage.clip.

    hips.l / hips.r        where the hips are (offset from standing) and how they are turned
    spine.r head.r body.s  as in moves.py
    leftArm.r rightArm.r   used where `left.w` / `right.w` is 0
    left.at left.w left.twist      the hand's spot, how much it counts, and the turn of the palm (90 = palm up). The same for `right`.
    leftFoot rightFoot     (x, y, lift) offset from standing. leftFoot.r: extra pitch, roll and yaw.
    legs.w lamp.w          0 = the pose of `first`, 1 = solved
    `frames` says what a hand's spot moves with: 'spine' (usual), 'head' or 'world'.
    """
    seconds = LENGTHS[name]
    count = round(seconds * FPS)

    def raw(pose, key, channel):
        return pose.get(key, {}).get(channel, (0, 0, 0))

    def hips(pose):
        m = world(pose, 'pelvis')
        return tuple(m.translation - REST['pelvis']), tuple(math.degrees(a) for a in m.to_euler('XYZ'))

    def spot(pose, side):
        tip = PALM if side == 'left' else REST['lantern'] - REST['rightArm']
        if frames.get(side) == 'world':
            return tuple(world(pose, side + 'Arm') @ tip)
        return tuple(REST[side + 'Arm'] + euler(raw(pose, side + 'Arm', 'r')).to_3x3() @ tip)
    ends = []
    for pose in (first, IDLE):
        at, turn = hips(pose)
        ends.append({
            'root.r': raw(pose, 'root', 'r'), 'root.l': raw(pose, 'root', 'l'), 'hips.l': at, 'hips.r': turn, 'spine.r': raw(pose, 'spine', 'r'), 'spine.l': (0, 0, 0),
            'head.r': raw(pose, 'head', 'r'), 'head.l': (0, 0, 0), 'body.s': (1, 1, 1), 'leftArm.r': raw(pose, 'leftArm', 'r'), 'rightArm.r': raw(pose, 'rightArm', 'r'),
            'left.at': spot(pose, 'left'), 'right.at': spot(pose, 'right'), 'left.w': (0,), 'right.w': (0,), 'left.twist': (0,), 'right.twist': (0,),
            'leftFoot': (0, 0, IDLE['pelvis']['l'][2]), 'rightFoot': (0, 0, IDLE['pelvis']['l'][2]), 'leftFoot.r': (0, 0, 0), 'rightFoot.r': (0, 0, 0),
            'legs.w': (1,), 'lamp.w': (1,), 'lamp.push': (0, 0),
        })
    for key in tracks:
        assert key in ends[0], key
    lines = {}
    for key, start in ends[0].items():
        keys = [(t, v if isinstance(v, (tuple, list)) else (v,)) for t, v in tracks.get(key, [])]
        if not keys or keys[0][0] > 0:
            keys.insert(0, (0.0, start))
        if keys[-1][0] < seconds:
            keys.append((seconds, ends[1][key]))
        lines[key] = [(t, v if len(v) > 1 else (v[0], 0)) for t, v in keys]   # vectors have at least two numbers

    poses, grips, turns, twist, sizes = [], [], [], {}, {'leftLeg': [], 'rightLeg': []}
    for f in range(count + 1):
        t = f / FPS
        v = {key: along(keys, t) for key, keys in lines.items()}
        root = Matrix.Translation(v['root.l']) @ euler(v['root.r'])
        pelvis = Matrix.Translation(REST['pelvis'] + v['hips.l']) @ euler(v['hips.r'])
        spine = pelvis @ Matrix.Translation(v['spine.l']) @ euler(v['spine.r'])
        head = spine @ Matrix.Translation(REST['head'] - REST['spine'] + v['head.l']) @ euler(v['head.r'])
        now = {'root': root, 'pelvis': pelvis, 'spine': spine, 'head': head, 'body': spine @ Matrix.Translation(REST['body'] - REST['spine']) @ Matrix.Diagonal((*v['body.s'], 1))}

        for side in ('left', 'right'):
            arm = side + 'Arm'
            tip = PALM if side == 'left' else REST['lantern'] - REST['rightArm']
            turn, slide = euler(v[arm + '.r']).to_quaternion(), Vector()
            w = v[side + '.w'][0]
            if w > 0:
                base = frames.get(side, 'spine')
                goal = v[side + '.at'] if base == 'world' else now[base] @ (v[side + '.at'] - REST[base])
                way = spine.inverted() @ goal - (REST[arm] - REST['spine'])
                aim = way.normalized()
                sent = tip.rotation_difference(aim) @ Quaternion(tip.normalized(), math.radians(v[side + '.twist'][0]))
                if f == 0:                            # a hand that is led from the very first frame starts with the turn it has
                    twist[side] = sent.inverted() @ turn
                if side in twist:
                    sent = sent @ twist[side].slerp(Quaternion(), smooth(0, 0.3, t))
                turn = turn.slerp(sent, w) if turn.dot(sent) >= 0 else turn.slerp(-sent, w)
                back = 0.19 - 0.13 * smooth(0.3, 0.9, -aim.z)      # a hanging arm may not push its shoulder up beside the neck
                slide = aim * max(-back, min(0.09, way.length - tip.length)) * w
            now[arm] = spine @ Matrix.Translation(REST[arm] - REST['spine'] + slide) @ turn.to_matrix().to_4x4()

        for leg, foot in (('leftLeg', 'leftFoot'), ('rightLeg', 'rightFoot')):
            standing = Vector((REST[leg].x * 1.13, 0.0, 0.0))
            hip = pelvis @ (REST[leg] - REST['pelvis'])
            here = standing + Vector((v[foot].x, v[foot].y, max(0.0, v[foot].z)))
            lean = (REST[leg] - standing).rotation_difference(hip - here)
            turn = lean.to_matrix().to_4x4() @ euler(v[foot + '.r'])

            def leg_of(size):                         # `size` shortens a folded leg, so that its top stays inside the coat
                placed = Matrix.Translation(here) @ turn @ Matrix.Diagonal((1, 1, size, 1)) @ Matrix.Translation(-standing)
                low = min((placed @ p).z for p in SOLE[leg])
                return Matrix.Translation((0, 0, v[foot].z - low)) @ placed @ Matrix.Translation(REST[leg])
            size = 1.0
            if pokes(spine, leg_of(1.0)) > 0:
                tries = [1 - 0.02 * i for i in range(23)]
                fits = next((k for k in tries if pokes(spine, leg_of(k)) <= 0), None)
                if fits is None:
                    fits = min(tries, key=lambda k: pokes(spine, leg_of(k)))
                small, big = fits, fits + 0.02
                for _ in range(5):
                    size = (small + big) / 2
                    small, big = (small, size) if pokes(spine, leg_of(size)) > 0 else (size, big)
            sizes[leg].append(size)
            solved = leg_of(size)
            w = v['legs.w'][0]
            if w < 1:
                loose = pelvis @ local(leg, first.get(leg, {}))
                solved = loose.lerp(solved, w)
            now[leg] = solved
        grips.append(now['rightArm'] @ (REST['lantern'] - REST['rightArm']))
        across = spine.to_3x3() @ Vector((1, 0, 0))
        turns.append(math.atan2(across.y, across.x) * smooth(0.35, 0.8, math.hypot(across.x, across.y)))
        poses.append((now, v))

    # The lantern: a damped pendulum below the fist, pushed about by the way the fist moves.
    hang = world(IDLE, 'lantern').to_3x3().normalized()
    length, steps = 0.27, 8
    u, du, sways = Vector((0, 0)), Vector((0, 0)), []
    for f in range(count + 1):
        a, b, c = grips[max(0, f - 1)], grips[f], grips[min(count, f + 1)]
        push = (a - 2 * b + c).to_2d() * FPS * FPS
        calm = poses[f][1]['lamp.w'][0]
        for _ in range(steps if f else 0):            # hangs still in the first frame
            du += (-(9.8 / length) * u - 2.6 * du - push * 0.62 * calm + poses[f][1]['lamp.push']) / (FPS * steps)
            u += du / (FPS * steps)
            u.x = max(-0.075, u.x)                    # not through the coat
            if u.length > 0.17:
                u, du = u.normalized() * 0.17, du * 0.6
        sways.append(u * (1 - smooth(seconds - 0.4, seconds, f / FPS)))
    out, before = [], {}
    for f, (now, v) in enumerate(poses):
        u = sways[f]
        sway = Euler((math.asin(u.y / length), -math.asin(u.x / length), 0)).to_matrix()
        free = (sway @ Matrix.Rotation(turns[f], 3, 'Z') @ hang).to_quaternion()
        held = (now['rightArm'] @ local('lantern', first.get('lantern', {}))).to_quaternion()
        turn = held.slerp(free if held.dot(free) >= 0 else -free, v['lamp.w'][0])
        now['lantern'] = Matrix.Translation(grips[f]) @ turn.to_matrix().to_4x4()
        pose = {}
        for key, parent in PARENT.items():
            m = (now[parent].inverted() if parent else Matrix()) @ now[key] if key != 'body' else Matrix.Translation(REST['body'] - REST['spine']) @ Matrix.Diagonal((*v['body.s'], 1))
            at = m.translation - (REST[key] - (REST[parent] if parent else Vector()))
            turn = m.to_euler('XYZ', before[key]) if key in before else m.to_euler('XYZ')
            before[key] = turn
            pose[key] = {'l': tuple(at), 'r': tuple(math.degrees(a) for a in turn)}
            if key == 'body':
                pose[key]['s'] = tuple(v['body.s'])
            elif key in SOLE:
                pose[key]['s'] = tuple(m.to_scale())
        out.append((f / FPS, pose))
    print('LEGS', name, {k: f'shortest {min(s):.2f}, largest change per frame {max(abs(a - b) for a, b in zip(s, s[1:])):.2f}' for k, s in sizes.items()})
    return out


# ---------------------------------------------------------------- the clips
def beckon():
    """Come here! The arm goes out palm up and scoops twice toward the chest; the body rocks with it."""
    out, up, near = (-0.44, -0.45, 1.15), (-0.40, -0.42, 1.40), (-0.14, -0.21, 1.33)
    return solve('beckon', {
        'left.w': [(0.0, 0), (0.10, 1), (1.26, 1)],
        'left.at': [(0.10, (-0.35, 0.10, 0.74)), (0.22, (-0.42, -0.30, 0.92)), (0.32, out), (0.38, (-0.44, -0.47, 1.20)), (0.47, up), (0.58, near), (0.64, (-0.14, -0.20, 1.31)),
                    (0.74, (-0.36, -0.36, 1.16)), (0.82, out), (0.87, (-0.44, -0.47, 1.20)), (0.96, up), (1.06, near), (1.12, (-0.15, -0.20, 1.30)), (1.20, (-0.33, -0.34, 1.08)), (1.29, (-0.36, -0.18, 0.80))],
        'left.twist': [(0.10, 0), (0.32, 80), (1.13, 80), (1.32, 0)],
        'spine.r': [(0.10, (-2, 0, -9)), (0.33, (10, -2, 13)), (0.40, (10, -2, 13)), (0.60, (-7, 3, -7)), (0.66, (-7, 3, -7)), (0.84, (10, -2, 12)), (0.89, (10, -2, 12)), (1.09, (-8, 3, -8)), (1.15, (-7, 3, -7))],
        'hips.l': [(0.10, (0, 0.02, -0.015)), (0.35, (-0.01, -0.04, -0.03)), (0.62, (0.01, 0.045, -0.01)), (0.86, (-0.01, -0.04, -0.03)), (1.11, (0.01, 0.045, -0.01))],
        'head.r': [(0.08, (4, 0, 8)), (0.36, (-9, 0, -8)), (0.50, (-8, -8, 6)), (0.68, (7, -9, 18)), (0.90, (-9, 0, 0)), (1.02, (-8, -6, 8)), (1.18, (7, -9, 18))],
        'rightArm.r': [(0.12, (-26, -7, 0)), (0.36, (-10, -10, 0)), (0.64, (-30, -9, 0)), (0.88, (-12, -10, 0)), (1.13, (-30, -8, 0))],
    })


def point():
    """There! Winds up, the arm shoots out, the whole body leans after it, two sharp shakes."""
    far = (-0.19, -0.86, 1.22)
    return solve('point', {
        'left.w': [(0.0, 0), (0.10, 1), (1.16, 1)],
        'left.at': [(0.17, (-0.33, 0.36, 0.82)), (0.21, (-0.35, 0.30, 0.78)), (0.27, (-0.36, -0.30, 0.74)), (0.33, far), (0.38, (-0.19, -0.80, 1.20)), (0.47, far), (0.54, (-0.19, -0.84, 1.35)), (0.61, (-0.19, -0.86, 1.14)),
                    (0.69, (-0.19, -0.84, 1.33)), (0.77, (-0.19, -0.86, 1.16)), (0.85, far), (0.97, far), (1.12, (-0.33, -0.42, 0.86))],
        'left.twist': [(0.18, 0), (0.33, -50), (0.95, -50), (1.15, 0)],
        'spine.r': [(0.18, (-6, 0, -22)), (0.34, (13, 0, 22)), (0.40, (10, 0, 19)), (0.54, (9, 0, 20)), (0.62, (14, 0, 21)), (0.70, (10, 0, 20)), (0.78, (14, 0, 21)), (0.98, (11, 0, 20)), (1.18, (-2, 0, -3))],
        'hips.l': [(0.18, (0, 0.05, -0.05)), (0.34, (0, -0.075, -0.05)), (0.98, (0, -0.07, -0.045)), (1.18, (0, 0.01, -0.02))],
        'head.r': [(0.16, (3, 0, 20)), (0.33, (-15, 0, -20)), (0.42, (-8, 0, -18)), (0.56, (-10, 0, -19)), (0.64, (-4, 0, -19)), (0.72, (-10, 0, -19)), (0.80, (-4, 0, -19)), (1.00, (-9, 0, -18)), (1.18, (4, 0, 4))],
        'rightArm.r': [(0.19, (-40, -8, 0)), (0.36, (8, -16, 0)), (0.98, (4, -14, 0)), (1.18, (-28, -8, 0))],
    }, frames={'left': 'world'})


def shush():
    """Quiet... Hunches forward, hand to the lips, stays, and one tiny shake of the head."""
    lips = (-0.012, -0.228, 1.405)
    return solve('shush', {
        'left.w': [(0.0, 0), (0.10, 1), (1.36, 1)],
        'left.at': [(0.12, (-0.36, 0.06, 0.74)), (0.25, (-0.44, -0.36, 1.02)), (0.33, (-0.30, -0.44, 1.30)), (0.41, (-0.012, -0.25, 1.43)), (0.46, lips), (1.08, lips), (1.22, (-0.36, -0.34, 1.16)), (1.36, (-0.33, -0.10, 0.76))],
        'spine.r': [(0.13, (-6, 0, -4)), (0.42, (21, 0, 8)), (0.50, (18, 0, 7)), (1.08, (19, 0, 7)), (1.34, (-2, 0, -1))],
        'hips.l': [(0.13, (0, 0.02, 0.0)), (0.42, (0, 0.03, -0.12)), (0.52, (0, 0.03, -0.10)), (1.08, (0, 0.03, -0.105)), (1.34, (0, 0, -0.01))],
        'head.r': [(0.14, (3, 0, 0)), (0.42, (-18, 0, -4)), (0.52, (-14, 0, -4)), (0.62, (-14, 0, -4)), (0.72, (-14, 3, -17)), (0.84, (-14, -3, 10)), (0.95, (-14, 0, -5)), (1.10, (-14, 0, -4)), (1.32, (3, 0, 3))],
        'head.l': [(0.14, (0, 0.005, 0)), (0.44, (0, -0.045, -0.02)), (1.08, (0, -0.045, -0.02)), (1.32, (0, 0, 0))],
        'rightArm.r': [(0.14, (-28, -6, 0)), (0.44, (-26, -16, 0)), (1.08, (-26, -16, 0)), (1.34, (-20, -6, 0))],
    }, frames={'left': 'head'})


def cheer():
    """Yes! Crouch, hop with everything in the air, soft landing, one pump of the fist."""
    top, lamp = (-0.44, -0.07, 1.69), (0.58, -0.16, 1.52)
    return solve('cheer', {
        'hips.l': [(0.22, (0, 0.03, -0.20)), (0.26, (0, 0.03, -0.20)), (0.35, (0, 0, 0.03)), (0.42, (0, -0.01, 0.135)), (0.49, (0, -0.01, 0.170)), (0.56, (0, -0.01, 0.135)), (0.64, (0, 0, 0.0)), (0.73, (0, 0.03, -0.19)),
                   (0.80, (0, 0.03, -0.17)), (0.93, (0, 0.01, -0.09)), (1.05, (0, 0, 0.0)), (1.12, (0, 0, -0.01)), (1.24, (0, 0, -0.035))],
        'leftFoot': [(0.33, (0, 0, -0.008)), (0.41, (-0.11, 0.03, 0.10)), (0.49, (-0.17, 0.06, 0.19)), (0.57, (-0.12, 0.03, 0.11)), (0.65, (-0.05, 0, -0.008)), (1.10, (-0.05, 0, -0.008)), (1.20, (-0.02, 0, 0.02)), (1.30, (0, 0, -0.008))],
        'rightFoot': [(0.33, (0, 0, -0.008)), (0.41, (0.10, 0.02, 0.09)), (0.49, (0.16, 0.03, 0.16)), (0.57, (0.11, 0.02, 0.09)), (0.65, (0.05, 0, -0.008)), (1.22, (0.05, 0, -0.008)), (1.32, (0.02, 0, 0.02)), (1.42, (0, 0, -0.008))],
        'leftFoot.r': [(0.33, (4, 0, 0)), (0.49, (7, 0, 0)), (0.63, (-4, 0, 0)), (0.68, (0, 0, 0))],
        'rightFoot.r': [(0.33, (4, 0, 0)), (0.49, (5, 0, 0)), (0.63, (-4, 0, 0)), (0.68, (0, 0, 0))],
        'spine.r': [(0.23, (24, 0, 0)), (0.28, (22, 0, 0)), (0.42, (-9, 0, 0)), (0.56, (-8, 0, 0)), (0.74, (17, 0, -4)), (0.80, (16, 0, -8)), (0.92, (12, 4, -12)), (1.05, (-6, -5, 9)), (1.14, (-5, -4, 7)), (1.32, (2, 0, 0))],
        'head.r': [(0.20, (12, 0, 0)), (0.28, (-10, 0, 0)), (0.44, (-20, 0, 0)), (0.58, (-12, 0, 0)), (0.76, (10, 0, 0)), (0.92, (2, 0, 4)), (1.07, (-16, 5, -6)), (1.16, (-13, 5, -5)), (1.34, (4, 0, 3))],
        'left.w': [(0.0, 0), (0.10, 1), (1.38, 1)],
        'left.at': [(0.22, (-0.40, 0.26, 0.80)), (0.26, (-0.41, 0.22, 0.79)), (0.30, (-0.48, -0.04, 0.70)), (0.35, (-0.56, -0.36, 1.00)), (0.39, (-0.56, -0.34, 1.40)), (0.45, top), (0.58, (-0.47, -0.05, 1.67)), (0.74, (-0.52, -0.22, 1.56)), (0.82, (-0.40, -0.24, 1.42)),
                    (0.92, (-0.33, -0.22, 1.30)), (1.03, (-0.36, -0.10, 1.76)), (1.12, (-0.37, -0.11, 1.70)), (1.24, (-0.50, -0.34, 1.20)), (1.36, (-0.38, -0.08, 0.76))],
        'right.w': [(0.0, 0), (0.10, 1), (1.34, 1)],
        'right.at': [(0.22, (0.44, 0.10, 0.76)), (0.27, (0.44, 0.09, 0.76)), (0.36, (0.62, -0.25, 1.20)), (0.45, lamp), (0.60, (0.59, -0.15, 1.50)), (0.76, (0.62, -0.24, 1.28)), (0.92, (0.62, -0.24, 1.20)), (1.06, (0.62, -0.20, 1.34)), (1.16, (0.61, -0.22, 1.28)), (1.32, (0.43, -0.24, 0.79))],
    })


def dance():
    """Step and tap, right, left, right, home. The hips lead, the shoulders answer, the lantern does what it likes."""
    beat = 0.8
    hips_l, hips_r, spine, head = [], [], [], []
    for i, (side, size) in enumerate(((1, 1), (-1, 1), (1, 1), (-1, 0.55))):
        t, s = i * beat, side * size
        x = side * 0.19 if i < 3 else -0.05
        hips_l += [(t + 0.14, (x * 0.15 if i == 0 else (0.19 if i % 2 else -0.19) * 0.75, 0, 0.005)), (t + 0.36, (x, 0, -0.085)), (t + 0.54, (x + 0.035 * s, 0, -0.005)), (t + 0.72, (x + 0.085 * s, 0, -0.075))]
        hips_r += [(t + 0.36, (0, 0, -9 * s)), (t + 0.72, (0, 0, 10 * s))]
        spine += [(t + 0.18, (2, 8 * s, 6 * s)), (t + 0.40, (6, 5 * s, -9 * s)), (t + 0.56, (0, -3 * s, 0)), (t + 0.75, (5, -15 * s, 13 * s))]
        head += [(t + 0.24, (-4, 6 * s, 0)), (t + 0.44, (8, -2 * s, 5 * s)), (t + 0.60, (-6, 5 * s, 0)), (t + 0.78, (8, 17 * s, -9 * s))]
    hips_l[-3:] = [(2.76, (-0.05, 0, -0.085)), (2.92, (0.0, 0, 0.0)), (3.06, (0.0, 0, -0.03))]
    hips_r[-1:] = [(3.0, (0, 0, 2))]
    spine[-1:] = [(2.84, (5, 9, -8)), (3.04, (-1, -2, 2))]
    head[-1:] = [(2.88, (8, -10, 5)), (3.06, (-1, 2, 2))]

    def step(t0, t1, a, b, high=0.09):
        return [(t0, (a, 0, -0.008)), ((t0 + t1) / 2, ((a + b) / 2, -0.03, high)), (t1, (b, 0, -0.008))]
    out, tap = 0.25, 0.20
    left = step(0.42, 0.70, 0, tap, 0.07) + step(0.84, 1.14, tap, -out) + step(2.02, 2.30, -out, tap, 0.07) + step(2.44, 2.72, tap, 0)
    right = step(0.10, 0.36, 0, out) + step(1.22, 1.50, out, -tap, 0.07) + step(1.64, 1.94, -tap, out) + step(2.80, 3.02, out, 0, 0.06)
    # The free hand: two swings low and wide, then up in the air for the second half.
    hand = [(0.14, (-0.42, 0.05, 0.76)), (0.40, (-0.10, -0.42, 1.00)), (0.56, (-0.24, -0.46, 0.94)), (0.74, (-0.60, -0.20, 1.10)), (0.90, (-0.52, -0.30, 1.00)), (1.18, (-0.66, -0.12, 1.32)), (1.34, (-0.60, -0.26, 1.20)),
            (1.54, (-0.12, -0.40, 1.04)), (1.72, (-0.48, -0.36, 1.24)), (1.94, (-0.58, -0.10, 1.60)), (2.10, (-0.38, -0.12, 1.70)), (2.28, (-0.62, -0.10, 1.54)), (2.46, (-0.40, -0.14, 1.70)), (2.66, (-0.62, -0.12, 1.50)),
            (2.84, (-0.52, -0.34, 1.10)), (3.04, (-0.36, -0.06, 0.74))]
    lamp = [(0.16, (0.38, -0.12, 0.74)), (0.40, (0.56, -0.24, 0.88)), (0.60, (0.48, -0.32, 0.84)), (0.76, (0.56, -0.20, 0.90)), (1.16, (0.44, -0.40, 0.90)), (1.36, (0.52, -0.32, 0.86)), (1.56, (0.62, -0.18, 1.02)),
            (1.96, (0.62, -0.22, 1.02)), (2.12, (0.54, -0.32, 0.92)), (2.32, (0.62, -0.20, 1.04)), (2.72, (0.52, -0.32, 0.88)), (2.98, (0.40, -0.24, 0.77))]
    return solve('dance', {
        'hips.l': hips_l, 'hips.r': hips_r, 'spine.r': spine, 'head.r': head, 'leftFoot': left, 'rightFoot': right,
        'leftFoot.r': [(0.42, (0, 0, 0)), (0.70, (0, 0, 12)), (0.84, (0, 0, 12)), (1.14, (0, 0, -12)), (2.02, (0, 0, -12)), (2.30, (0, 0, 12)), (2.44, (0, 0, 12)), (2.72, (0, 0, 0))],
        'rightFoot.r': [(0.10, (0, 0, 0)), (0.36, (0, 0, 12)), (1.22, (0, 0, 12)), (1.50, (0, 0, -12)), (1.64, (0, 0, -12)), (1.94, (0, 0, 12)), (2.80, (0, 0, 12)), (3.02, (0, 0, 0))],
        'left.w': [(0.0, 0), (0.12, 1), (3.06, 1)], 'left.at': hand, 'right.w': [(0.0, 0), (0.12, 1), (3.06, 1)], 'right.at': lamp,
    })


def help_():
    """Up you get: down on one knee, a firm grip, and then the back and the legs do the lifting."""
    grip = (-0.13, -0.82, 0.30)
    return solve('help', {
        'hips.l': [(0.14, (0, 0.01, 0.0)), (0.50, (0, -0.02, -0.36)), (0.60, (0, -0.03, -0.34)), (0.84, (0, -0.05, -0.37)), (1.02, (0, -0.05, -0.37)), (1.14, (0, -0.02, -0.37)), (1.30, (0, 0.03, -0.31)), (1.62, (0, 0.05, -0.07)),
                   (1.80, (0, 0.06, 0.0)), (2.00, (0, 0.03, -0.03)), (2.25, (0, 0, -0.015))],
        'hips.r': [(0.50, (0, 0, 8)), (1.02, (0, 0, 10)), (1.62, (0, 0, -4)), (2.1, (0, 0, 0))],
        'spine.r': [(0.14, (-4, 0, 0)), (0.36, (22, 0, 4)), (0.54, (34, 0, 8)), (0.62, (30, 0, 8)), (0.84, (50, -5, 16)), (1.02, (50, -5, 16)), (1.16, (43, -2, 10)), (1.34, (28, 0, 2)), (1.60, (8, 0, -6)), (1.80, (-13, 0, -10)), (1.92, (-11, 0, -8)), (2.16, (4, 0, 0)), (2.36, (-1, 0, 0))],
        'head.r': [(0.12, (10, 0, 0)), (0.36, (12, 0, 0)), (0.60, (-8, 0, 0)), (0.86, (-22, 0, -8)), (1.04, (-22, 0, -8)), (1.14, (-4, 5, -6)), (1.36, (2, 6, 0)), (1.62, (6, 0, 4)), (1.84, (8, 0, 6)), (2.04, (12, 0, 2)), (2.18, (-4, 0, 2)), (2.36, (4, 0, 3))],
        'leftFoot': [(0.16, (0, 0, -0.008)), (0.28, (0, 0.32, 0.05)), (0.41, (0, 0.56, 0.0)), (1.34, (0, 0.56, 0.0)), (1.50, (0, 0.24, 0.07)), (1.62, (0, 0.0, -0.008))],
        'leftFoot.r': [(0.16, (0, 0, 0)), (0.46, (9, 0, 0)), (1.30, (9, 0, 0)), (1.60, (0, 0, 0))],
        'rightFoot': [(0.20, (0, 0, -0.008)), (0.32, (0.02, -0.18, 0.05)), (0.44, (0.03, -0.35, -0.008)), (1.86, (0.03, -0.35, -0.008)), (2.00, (0.02, -0.15, 0.05)), (2.14, (0, 0, -0.008))],
        'left.w': [(0.0, 0), (0.12, 1), (2.36, 1)],
        'left.at': [(0.14, (-0.34, 0.06, 0.72)), (0.46, (-0.44, -0.42, 0.62)), (0.62, (-0.40, -0.58, 0.62)), (0.84, grip), (0.92, (-0.13, -0.82, 0.27)), (1.04, (-0.13, -0.82, 0.29)), (1.16, (-0.13, -0.80, 0.33)), (1.34, (-0.14, -0.74, 0.52)),
                    (1.60, (-0.17, -0.62, 0.98)), (1.80, (-0.20, -0.46, 1.16)), (1.94, (-0.21, -0.46, 1.13)), (2.16, (-0.38, -0.34, 0.86)), (2.36, (-0.32, -0.03, 0.70))],
        'left.twist': [(0.5, 0), (0.86, 50), (1.9, 50), (2.2, 0)],
        'right.w': [(0.0, 0), (0.12, 1), (2.36, 1)],
        'right.at': [(0.16, (0.42, -0.16, 0.74)), (0.48, (0.62, -0.32, 0.66)), (0.84, (0.62, -0.42, 0.62)), (1.04, (0.62, -0.42, 0.62)), (1.30, (0.64, -0.18, 0.66)), (1.60, (0.56, 0.04, 0.80)), (1.84, (0.50, 0.12, 0.80)), (2.10, (0.42, -0.14, 0.75))],
    }, frames={'left': 'world', 'right': 'world'})


def downed(a):
    """On the floor, waiting for a friend: two heavy breaths, and on the second a hand gropes forward and drops."""
    t = a / TAU
    breath = (1 - cos(2 * a + 0.7 * sin(2 * a))) / 2
    lift, stretch = smooth(0.44, 0.60, t) * (1 - smooth(0.76, 0.84, t)), smooth(0.48, 0.68, t) * (1 - smooth(0.86, 1.0, t))
    shake = 2.2 * sin(TAU * t * 14) * smooth(0.56, 0.62, t) * (1 - smooth(0.72, 0.78, t))

    def more(key, r=(0, 0, 0), l=(0, 0, 0)):
        part = FALLEN.get(key, {})
        return {'r': tuple(x + y for x, y in zip(part.get('r', (0, 0, 0)), r)), 'l': tuple(x + y for x, y in zip(part.get('l', (0, 0, 0)), l))}
    return {
        'root': more('root', (-0.8 * breath, 0.6 * breath, 0), (0, 0, 0.012 * breath)), 'pelvis': more('pelvis'),
        'spine': more('spine', (-5.5 * breath - 4 * lift, 0, 3 * stretch)),
        'body': {'s': (1 + 0.045 * breath, 1 + 0.075 * breath, 1)},
        'head': more('head', (-7 * breath - 13 * lift, -10 * lift, 5 * stretch)),
        'leftArm': more('leftArm', (-30 * lift - 10 * stretch + shake, 12 * stretch, 0), (0, -0.02 * lift, 0.07 * stretch)),
        'rightArm': more('rightArm', (3 * breath, 0, 0)), 'lantern': more('lantern', (-3 * breath, 0, 0)),
        'leftLeg': more('leftLeg', (0, 3 * stretch, 0)), 'rightLeg': more('rightLeg', (0, -2 * stretch, 0)),
    }


def getup():
    """One hand on the floor, push, feet under the body, up a bit too fast, one sway, there."""
    floor = (-0.32, -0.86, 0.08)
    return solve('getup', {
        'root.r': [(0.10, FALLEN['root']['r']), (0.62, (0, 0, 0))], 'root.l': [(0.10, FALLEN['root']['l']), (0.62, (0, 0, 0))],
        'hips.l': [(0.10, (0.07, -0.70, -0.485)), (0.34, (0.02, -0.44, -0.31)), (0.44, (0.0, -0.36, -0.29)), (0.62, (0.0, -0.13, -0.22)), (0.82, (0.03, 0.02, -0.03)), (0.92, (0.075, 0.035, -0.01)), (1.06, (-0.04, -0.005, -0.03))],
        'hips.r': [(0.10, (85, 0, 7)), (0.36, (54, 0, 4)), (0.62, (20, 0, 0)), (0.82, (0, 0, 0))],
        'spine.r': [(0.10, (-3, 0, 0)), (0.34, (17, 0, -6)), (0.46, (26, 0, -8)), (0.64, (25, 0, 2)), (0.84, (-4, 5, 6)), (0.93, (-7, 9, 6)), (1.07, (5, -6, -4))],
        'head.r': [(0.10, (-9, 32, 0)), (0.28, (-30, 8, 0)), (0.46, (-34, 0, 4)), (0.64, (-14, 0, 0)), (0.86, (10, -4, 0)), (0.96, (10, -10, -6)), (1.10, (-3, 6, 6))],
        'left.w': [(0.0, 1), (0.52, 1), (0.72, 0)], 'left.at': [(0.07, (-0.50, -1.50, 0.12)), (0.15, (-0.60, -1.22, 0.14)), (0.23, (-0.50, -1.00, 0.11)), (0.31, floor), (1.2, floor)], 'left.twist': [(0, 0)],
        'leftArm.r': [(0.12, FALLEN['leftArm']['r']), (0.40, (-70, 10, 0)), (0.68, (-34, 24, 0)), (0.90, (-24, 50, 0)), (1.05, (-10, 26, 0))],
        'rightArm.r': [(0.12, (-112, 30, 0)), (0.36, (-84, -14, 0)), (0.62, (-58, -22, 0)), (0.88, (-40, -40, 0)), (1.05, (-26, -14, 0))],
        'lamp.w': [(0.0, 0), (0.10, 0), (0.38, 1)], 'legs.w': [(0.0, 0), (0.18, 1)],
        'leftFoot': [(0.0, (0, 0.02, 0)), (0.30, (0, 0.02, 0)), (0.42, (0, -0.10, 0.05)), (0.54, (0, -0.20, -0.008)), (0.80, (0, -0.20, -0.008)), (0.90, (0, -0.10, 0.05)), (1.00, (0, 0.0, -0.008))],
        'rightFoot': [(0.0, (0, 0.02, 0)), (0.66, (0, 0.02, 0)), (0.80, (0, 0.02, -0.008)), (0.86, (0.05, 0.01, 0.04)), (0.94, (0.09, 0, -0.008)), (1.06, (0.09, 0, -0.008)), (1.12, (0.04, 0, 0.025)), (1.18, (0, 0, -0.008))],
    }, first=FALLEN, frames={'left': 'world'})


def poses_of(name):
    if name == 'downed':
        return [(i / FPS, downed(TAU * i / 72)) for i in range(73)]
    return {'beckon': beckon, 'point': point, 'shush': shush, 'cheer': cheer, 'dance': dance, 'help': help_, 'getup': getup}[name]()


def gestures(stage):
    measure()
    for name in LENGTHS:
        if name == 'downed':
            stage.loop(name, LENGTHS[name], downed, keys=72)
        else:
            stage.clip(name, poses_of(name))


# ---------------------------------------------------------------- pictures
VIEWS = {name: ((35, 8), (-78, 5)) if name != 'dance' else ((12, 6), (12, 6)) for name in LENGTHS}


def look(names, views=None, count=8):
    """A strip of pictures per clip and view: pictures/explorer-<clip>.png. Uses the scene that is open."""
    scene = bpy.context.scene
    nodes = moves._nodes()
    marks = {m.name: m.frame for m in scene.timeline_markers}
    timeline = all(n in marks for n in names) and '--poses' not in sys.argv
    if not timeline:
        for node in nodes.values():
            node.animation_data_clear()
    measure()
    if not scene.camera:                              # a scene saved without lamps: let the kit set them up
        scene.frame_set(0)
        hotel_kit.PREVIEWS = PICTURES
        hotel_kit._render('explorer-views', (('front', 0, 4),), 120)
    floor = hotel_kit.box('floor', hotel_kit.material('floor', '#6d4038', 0.95), (9, 9, 0.02), (0, 0, -0.010))
    grid = [hotel_kit.box('line', hotel_kit.material('line', '#a8705c', 0.95), (9, 0.012, 0.002), (0, i * 0.5, 0), (0, 0, r)) for r in (0, 90) for i in range(-4, 5)]
    world_ = scene.world or bpy.data.worlds.new('world')
    scene.world = world_
    world_.use_nodes = True
    world_.node_tree.nodes['Background'].inputs[0].default_value = (0.30, 0.29, 0.31, 1)
    camera = scene.camera
    camera.data.lens = 74
    scene.render.engine = 'BLENDER_WORKBENCH' if '--quick' in sys.argv else 'BLENDER_EEVEE'
    scene.display.shading.color_type, scene.display.render_aa = 'VERTEX', '5'
    scene.display.shading.show_cavity = scene.display.shading.show_shadows = True
    scene.eevee.taa_render_samples = 4
    os.makedirs(PICTURES, exist_ok=True)
    shot = os.path.join(PICTURES, 'explorer-tile.png')
    for name in names:
        poses, rows = None if timeline else poses_of(name), []
        low = name in ('downed', 'getup', 'help')
        middle = {'downed': Vector((0, -0.95, 0.35)), 'getup': Vector((0, -0.6, 0.85)), 'help': Vector((0, -0.25, 0.88))}.get(name, Vector((0, -0.05, 1.0)))
        camera.data.lens = {'cheer': 62, 'dance': 62, 'help': 60, 'getup': 54}.get(name, 74)
        tile = (212, 170) if low else (156, 214)
        scene.render.resolution_x, scene.render.resolution_y = tile
        for turn, tilt in views or VIEWS[name]:
            a, b = math.radians(turn), math.radians(tilt + (8 if low else 0))
            away = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
            camera.location = middle + away * (5.6 if low else 4.9)
            camera.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
            row = []
            for i in range(count):
                f = round(LENGTHS[name] * FPS * min(1, (i + (0.5 if name == 'dance' and rows else 0)) / (count - 1)))   # the dance shows 16 moments
                if timeline:
                    scene.frame_set(marks[name] + f)
                else:
                    for key, node in nodes.items():
                        part = poses[f][1].get(key, {})
                        node.rotation_euler = [math.radians(x) for x in part.get('r', (0, 0, 0))]
                        node.location, node.scale = part.get('l', (0, 0, 0)), part.get('s', (1, 1, 1))
                scene.render.filepath = shot
                bpy.ops.render.render(write_still=True)
                image = bpy.data.images.load(shot, check_existing=False)
                pixels = np.empty(tile[0] * tile[1] * 4, dtype=np.float32)
                image.pixels.foreach_get(pixels)
                row.append(pixels.reshape(tile[1], tile[0], 4))
                bpy.data.images.remove(image)
            rows.append(np.concatenate(row, axis=1))
        sheet = np.concatenate(rows[::-1], axis=0)
        out = bpy.data.images.new(name, sheet.shape[1], sheet.shape[0])
        out.pixels.foreach_set(sheet.ravel())
        out.filepath_raw = os.path.join(PICTURES, f'explorer-{name}.png')
        out.file_format = 'PNG'
        out.save()
        print('PREVIEW', out.filepath_raw)
    os.remove(shot)


# ---------------------------------------------------------------- checks, on the exported file itself
class Glb:
    def __init__(self, path):
        data = open(path, 'rb').read()
        size = struct.unpack('<I', data[12:16])[0]
        self.size, self.doc, self.bin = len(data), json.loads(data[20:20 + size]), data[28 + size:]
        self.nodes = self.doc['nodes']
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}

    def read(self, index):
        a = self.doc['accessors'][index]
        view = self.doc['bufferViews'][a['bufferView']]
        kind = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(self.bin, kind, a['count'] * wide, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], wide)

    def clips(self):
        out = {}
        for clip in self.doc['animations']:
            out[clip['name']] = {(self.nodes[c['target']['node']]['name'], c['target']['path']): (self.read(clip['samplers'][c['sampler']]['input'])[:, 0], self.read(clip['samplers'][c['sampler']]['output'])) for c in clip['channels']}
        return out

    def shape(self):
        """Everything but the animations."""
        parts = [(n['name'], n.get('translation'), n.get('rotation'), n.get('scale'), self.nodes[self.parent[i]]['name'] if i in self.parent else None) for i, n in enumerate(self.nodes)]
        meshes = [(m['name'], [(self.doc['materials'][p['material']]['name'], {k: self.read(v).tobytes() for k, v in p['attributes'].items()}, self.read(p['indices']).tobytes()) for p in m['primitives']]) for m in self.doc['meshes']]
        return sorted(parts), sorted(meshes, key=lambda m: m[0]), self.doc['materials']

    def surfaces(self):
        """Per node: [(material, {attribute: bytes}, index bytes)]."""
        return {n['name']: [(self.doc['materials'][p['material']]['name'], {k: self.read(v).tobytes() for k, v in p['attributes'].items()}, self.read(p['indices']).tobytes()) for p in self.doc['meshes'][n['mesh']]['primitives']] for n in self.nodes if 'mesh' in n}

    def bounds(self):
        """Triangles, lowest and highest corner, standing at rest."""
        triangles, low, high = 0, [], []
        for i, n in enumerate(self.nodes):
            if 'mesh' in n:
                at, j = np.zeros(3), i
                while j is not None:
                    at, j = at + np.array(self.nodes[j].get('translation', (0, 0, 0))), self.parent.get(j)
                for p in self.doc['meshes'][n['mesh']]['primitives']:
                    spots = self.read(p['attributes']['POSITION']) + at
                    triangles, low, high = triangles + self.doc['accessors'][p['indices']]['count'] // 3, low + [spots.min(0)], high + [spots.max(0)]
        return triangles, np.min(low, 0), np.max(high, 0)


def value(track, t, path):
    times, values = track
    i = int(np.clip(np.searchsorted(times, t, 'right') - 1, 0, len(times) - 1))
    j = min(i + 1, len(times) - 1)
    f = 0 if i == j else float(np.clip((t - times[i]) / (times[j] - times[i]), 0, 1))
    a, b = values[i].astype(float), values[j].astype(float)
    if path == 'rotation':
        b = b if a @ b >= 0 else -b
        q = a * (1 - f) + b * f
        return q / np.linalg.norm(q)
    return a * (1 - f) + b * f


def check(path, old=None):
    new, old = Glb(path), old or Glb(OLD)
    clips, before = new.clips(), {k: v for k, v in old.clips().items() if k not in LENGTHS}
    good = True

    def say(ok, text):
        nonlocal good
        good &= bool(ok)
        print('CHECK', 'ok  ' if ok else 'FAIL', text)
    say(new.size < 700_000, f'file {new.size} bytes ({old.size} before)')
    a, b = new.shape(), old.shape()
    fresh = {n[0] for n in a[0]} - {n[0] for n in b[0]}          # the cap became a part of its own (see hats.py)
    say(fresh <= {'cap', 'cap_mesh'} and [n for n in a[0] if n[0] not in fresh] == b[0], 'nodes: names, parents and rest pose the same: ' + ', '.join(n[0] for n in a[0] if not n[0].endswith('_mesh')) + (f'; new: {", ".join(sorted(fresh))}' if fresh else ''))
    x, y = new.surfaces(), old.surfaces()
    spots = lambda glb, *names: np.concatenate([np.frombuffer(at['POSITION'], np.float32).reshape(-1, 3) for k in names for m, at, _ in glb[k]])
    apart_ = lambda p, q: float(max(np.sqrt(((q - v) ** 2).sum(1)).min() for v in p))       # the farthest any point has moved
    exact = [k for k in y if x.get(k) == y[k]]
    say(len(exact) > 3, 'meshes byte for byte the same: ' + ', '.join(exact))
    for k in y:
        if k not in exact:                            # hands and skull are remeshed, which differs by a hair from run to run
            with_ = (k, 'cap_mesh') if fresh and k == 'head_mesh' else (k,)
            p, q = spots(y, k), spots(x, *with_)
            say(apart_(p, q) < 1e-4 and (len(p) == len(q) or fresh and k == 'head_mesh'), f'{" + ".join(with_)}: {len(p)} vertices before, {len(q)} now, every old one within {apart_(p, q) * 1000:.3f} mm of a new one')
    say(sorted(a[2], key=lambda m: m['name']) == sorted(b[2], key=lambda m: m['name']), 'materials the same: ' + ', '.join(m['name'] for m in a[2]))
    (n1, lo1, hi1), (n0, lo0, hi0) = new.bounds(), old.bounds()
    say(abs(n1 / n0 - 1) < 0.10 and max(np.abs(lo1 - lo0).max(), np.abs(hi1 - hi0).max()) < 1e-4, f'{n1} triangles ({n0} before, {100 * (n1 / n0 - 1):+.1f} %), size {np.round(hi1 - lo1, 4)} ({np.round(hi0 - lo0, 4)} before), top at {hi1[1]:.4f}')
    long = lambda clip: max(float(t[-1]) for t, _ in clip.values())
    for name, clip in before.items():
        ok = name in clips and set(clip) == set(clips[name])
        worst = max((max(np.abs(clip[k][0] - clips[name][k][0]).max(), np.abs(clip[k][1] - clips[name][k][1]).max()) if clip[k][1].shape == clips[name][k][1].shape else 9 for k in clip)) if ok else 9
        say(ok and worst < 1e-4, f'old clip {name}: {long(clip):.3f} s, now {long(clips[name]) if name in clips else -1:.3f} s, largest difference {worst:.6f}')
    say(set(clips) == set(before) | set(LENGTHS), 'clips: ' + ', '.join(clips))

    rest = {n['name']: {'translation': n.get('translation', [0, 0, 0]), 'rotation': n.get('rotation', [0, 0, 0, 1]), 'scale': n.get('scale', [1, 1, 1])} for n in new.nodes}

    def state(clip, t):
        return {name: {p: value(clip[(name, p)], t, p) if (name, p) in clip else np.array(rest[name][p], float) for p in rest[name]} for name in rest}

    def apart(s, t):
        return max(min(np.abs(s[n][p] - t[n][p]).max(), np.abs(s[n][p] + t[n][p]).max() if p == 'rotation' else 9) for n in s for p in s[n])

    def matrices(s):
        done = {}

        def of(i):
            if i not in done:
                part = s[new.nodes[i]['name']]
                x, y, z, w = part['rotation']
                m = np.eye(4)
                m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * part['scale']
                m[:3, 3] = part['translation']
                done[i] = of(new.parent[i]) @ m if i in new.parent else m
            return done[i]
        return {n['name']: of(i) for i, n in enumerate(new.nodes)}
    points = {n['name']: np.concatenate([new.read(p['attributes']['POSITION']) for p in new.doc['meshes'][n['mesh']]['primitives']]) for n in new.nodes if 'mesh' in n}
    idle, fallen = state(clips['idle'], 0), state(clips['fall'], long(clips['fall']))
    for name, seconds in LENGTHS.items():
        clip = clips[name]
        say(abs(long(clip) - seconds) < 0.002, f'{name}: {long(clip):.3f} s')
        s, e = state(clip, 0), state(clip, seconds)
        want = (fallen, fallen) if name == 'downed' else (state(clips['downed'], 0), idle) if name == 'getup' else (idle, idle)
        say(apart(s, want[0]) < 2e-3 and apart(e, want[1]) < 2e-3, f'{name}: start off by {apart(s, want[0]):.5f}, end off by {apart(e, want[1]):.5f}')
        low, fastest, last = {}, (0, '', 0), None
        for f in range(round(seconds * FPS) + 1):
            m = matrices(state(clip, f / FPS))
            for part, p in points.items():
                y = float((p @ m[part][1, :3] + m[part][1, 3]).min())
                if y < low.get(part, (9, 0))[0]:
                    low[part] = (y, f / FPS)
            if last:
                for part in ('leftArm', 'rightArm', 'lantern', 'head', 'leftLeg', 'rightLeg', 'body'):
                    one, two = (x[part][:3, :3] / np.linalg.norm(x[part][:3, :3], axis=0) for x in (m, last))   # without scale
                    c = (np.trace(one.T @ two) - 1) / 2
                    d = math.degrees(math.acos(np.clip(c, -1, 1)))
                    if d > fastest[0]:
                        fastest = (d, part, f / FPS)
            last = m
        legs = min(low['leftLeg_mesh'][0], low['rightLeg_mesh'][0])
        say(legs > -0.03, f'{name}: lowest leg point {legs * 100:.1f} cm; lowest of the rest (cm at s): ' + ', '.join(f'{k[:-5]} {v[0] * 100:.0f} at {v[1]:.2f}' for k, v in low.items() if 'Leg' not in k) + f'; fastest turn {fastest[0]:.0f} deg/frame ({fastest[1]} at {fastest[2]:.2f})')
    f = matrices(fallen)
    print('CHECK      for comparison, last pose of fall:', ', '.join(f'{k[:-5]} {float((p @ f[k][1, :3] + f[k][1, 3]).min()) * 100:.0f} cm' for k, p in points.items()))
    d = clips['downed']
    say(all(np.abs(v[0] - v[-1]).max() < 1e-5 for t, v in d.values()), 'downed: first and last key equal')
    print('CHECK', 'ALL GOOD' if good else 'SOMETHING FAILED')


# ---------------------------------------------------------------- build
def build():
    import runpy
    old = Glb(OLD)                                    # read before it is replaced
    old_moves = moves.explorer

    def everything(stage):
        old_moves(stage)
        gestures(stage)
    moves.CREATURES['explorer'] = (everything, 'biped')
    # The usual three views go next to the other pictures, small, under a name of their own.
    plain = hotel_kit._render
    hotel_kit.PREVIEWS = PICTURES
    hotel_kit._render = lambda name, views, size: plain('explorer-views', views, 360)
    runpy.run_path(os.path.join(HERE, 'explorer.py'), run_name='__main__')
    check(os.path.join(hotel_kit.MODELS, 'explorer.glb'), old)


if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if words and words[0] == 'look':
        bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'explorer.blend'))
        names = words[1].split(',') if len(words) > 1 and words[1] != 'all' else list(LENGTHS)
        look(names, count=int(words[2]) if len(words) > 2 and words[2].isdigit() else 8)
    elif words and words[0] == 'check':
        check(os.path.join(hotel_kit.MODELS, 'explorer.glb'))
    else:
        build()
