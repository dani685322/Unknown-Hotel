"""Every movement of the explorer: standing, walking, running, hiding, searching, waving, falling and getting up.

    blender --background --factory-startup --python blender/explorer_gestures.py                     builds, exports and checks
    blender --background --factory-startup --python blender/explorer_gestures.py -- look run,closet_in   pictures only (fast)

How it works:
  * hands and feet are sent to spots; shoulders, elbows, hips, knees and ankles follow from that (two bones each);
  * a foot on the floor stays there: in the walking clips it travels back exactly as fast as the game moves the figure
    forward (STRIDE), rolls over the toe and is carried to the next step;
  * the lantern is a little pendulum that hangs from the fist, the skirt of the coat is another one, pushed by the thighs;
    where a knee would still come through it, the cloth gives way (shape weights in every clip, worked out in drape.py).
A clip is a set of tracks (one per body part, each with its own timing) or a function of time, solved for every frame.
Clips that play once start and end in the first pose of `idle` unless they say otherwise. Left is the free arm, at -X;
front is -Y. The root never moves: where the figure travels, the game carries it (see closet_in and closet_out).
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
FPS = 60                                              # twice the usual: a running foot covers 16 cm in a sixtieth of a second
sin, cos, TAU = math.sin, math.cos, math.tau
# Lengths in thirtieths of a second. The game knows these lengths and strides (avatarMoves.js, monsterModels.js).
FRAMES = {'idle': 96, 'walk': 18, 'run': 13, 'sneak': 27, 'crouch': 78, 'scared': 57, 'use': 18, 'wave': 40, 'fall': 30, 'beckon': 42, 'point': 39, 'shush': 45, 'cheer': 45,
          'dance': 96, 'help': 78, 'downed': 72, 'getup': 36, 'closet_in': 27, 'closet_out': 24, 'search': 42, 'pickup': 18, 'hide_shiver': 72}
FRAMES = {name: n * FPS // 30 for name, n in FRAMES.items()}
STRIDE = {'walk': 1.9, 'run': 4.3, 'sneak': 1.9}
# The game puts a friend who is down 12 cm above the floor, and gets there (and back) with exp(-10 t). The root takes that
# back, so that the body really lies on the floor. If the game stops doing it, set this to 0.
LIFTED = 0.12


def lifted(name, t):
    """How far the game has raised the figure at this moment of a clip."""
    return LIFTED * {'fall': 1 - math.exp(-10 * t), 'downed': 1.0, 'getup': math.exp(-10 * t)}.get(name, 0.0)


LOOPS = ('idle', 'walk', 'run', 'sneak', 'crouch', 'scared', 'downed', 'hide_shiver')
from drape import DEEP                                # the clips whose knees come up to the waist

PARENT = {'root': None, 'pelvis': 'root', 'spine': 'pelvis', 'body': 'spine', 'skirt': 'body', 'head': 'spine', 'leftArm': 'spine', 'leftForearm': 'leftArm', 'rightArm': 'spine', 'rightForearm': 'rightArm',
          'lantern': 'rightArm', 'leftLeg': 'pelvis', 'leftShin': 'leftLeg', 'leftFoot': 'leftShin', 'rightLeg': 'pelvis', 'rightShin': 'rightLeg', 'rightFoot': 'rightShin'}
REST, SOLE, TOE, HEEL = {}, {}, {}, {}
TIP = {'left': None, 'right': None}                   # the palm and the lantern's grip, at rest
FEET = {'left': (-0.016, -0.050, -7), 'right': (0.022, 0.034, 8)}     # how it stands: one foot a little ahead, toes out
SIGN = {'left': -1, 'right': 1}


def measure():
    nodes = moves._nodes()
    for name in PARENT:
        at, node = Vector(), nodes[name]
        while node:
            at += Vector(node.delta_location) + Vector(node.location)
            node = node.parent
        REST[name] = at
    TIP['left'], TIP['right'] = REST['leftArm'] + Vector((-0.100, -0.030, -0.500)), REST['lantern'].copy()
    for side in SIGN:
        foot = side + 'Foot'
        mesh = next(c for c in nodes[foot].children if c.type == 'MESH').data
        SOLE[side] = [p for p in (REST[foot] + v.co for v in mesh.vertices) if p.z < 0.045]
        under = [p for p in SOLE[side] if p.z < 0.007]
        TOE[side] = Vector((sum(p.x for p in under) / len(under), min(p.y for p in under) + 0.012, 0))
        HEEL[side] = Vector((TOE[side].x, max(p.y for p in under) - 0.008, 0))


def turned(r):
    return Euler([math.radians(a) for a in r], 'XYZ').to_quaternion()


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, w):
    return a + (b - a) * w


def bump(x, at, wide):
    return math.exp(-((x - at) / wide) ** 2)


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


# What a pose is made of. Angles in degrees, metres in world space.
PLAIN = {
    'hips.l': (0, 0, -0.012), 'hips.r': (0, 0, 0),    # where the hips are (offset from standing) and how they are turned
    'spine.r': (0, 0, 0), 'head.r': (0, 0, 0), 'head.l': (0, 0, 0), 'body.s': (1, 1, 1), 'skirt.r': (0, 0, 0),
    'leftArm.r': (0, 5, 0), 'rightArm.r': (-20, -5, 0),       # where the hands hang while left.w / right.w is 0
    'left.bend': (0.045,), 'right.bend': (0.02,),     # how much shorter than stretched the hanging arm is
    'left.at': (0, 0, 0), 'right.at': (0, 0, 0), 'left.w': (0,), 'right.w': (0,),   # the hand's spot and how much it counts
    'left.twist': (0,), 'right.twist': (0,),          # the turn of the palm (90 = palm up)
    'left.pole': (-0.55, 0.55, -0.62), 'right.pole': (0.55, 0.55, -0.62),           # where the elbow points
    'left.up': (0,), 'right.up': (0,),                # a lifted shoulder
    'leftFoot': (0, 0, 0), 'rightFoot': (0, 0, 0),    # x, y, lift, offset from where it stands
    'leftFoot.r': (0, 0, 0), 'rightFoot.r': (0, 0, 0),        # heel up (+) or toes up (-), roll, yaw
    'stance': (1,), 'legs.w': (1,),                   # 1: standing on FEET; 1: feet are sent to spots, 0: legs hang from the hips:
    'leftLeg.f': (0, 0, 0), 'leftShin.f': (0, 0, 0), 'leftToe.f': (0, 0, 0), 'rightLeg.f': (0, 0, 0), 'rightShin.f': (0, 0, 0), 'rightToe.f': (0, 0, 0),
    'lamp.w': (1,), 'lamp.r': (0, 0, 0),              # 1: hangs freely, 0: lies as lamp.r says
}


def pose(**more):
    out = {k: Vector(v if len(v) > 1 else (v[0], 0)) for k, v in PLAIN.items()}
    for key, v in more.items():
        key = key.replace('__', '.')
        assert key in out, key
        out[key] = Vector(v if isinstance(v, (tuple, list, Vector)) and len(v) > 1 else (v[0] if isinstance(v, (tuple, list)) else v, 0))
    return out


# ---------------------------------------------------------------- the solver
COAT = [tuple(v * 0.9646 for v in row) for row in ((0.62, 0.288, 0.240), (0.70, 0.278, 0.226), (0.84, 0.252, 0.200), (0.98, 0.226, 0.180), (1.20, 0.234, 0.174))]  # height, half width, half depth


def two_bones(top, goal, l1, l2, pole):
    """Where the middle joint goes, and where the end really arrives."""
    way = goal - top
    far = min(max(way.length, abs(l1 - l2) + 0.02), l1 + l2 - 0.0004)
    aim = way.normalized()
    out = pole - aim * pole.dot(aim)
    out = out.normalized() if out.length > 1e-4 else aim.orthogonal().normalized()
    c = (l1 * l1 + far * far - l2 * l2) / (2 * l1 * far)
    return top + aim * l1 * c + out * l1 * math.sqrt(max(0, 1 - c * c)), top + aim * far


def swing(turn, rest, way):
    """The turn, corrected so that a bone lying along `rest` points along `way`."""
    return (turn @ rest).rotation_difference(way) @ turn


class Frame:
    """World places of all parts for one pose; lantern and skirt are added later."""

    def __init__(self, v, frames):
        self.v, now = v, {}
        self.now, self.over = now, 0.0
        pelvis_q, pelvis_at = turned(v['hips.r']), REST['pelvis'] + v['hips.l']
        spine_q = pelvis_q @ turned(v['spine.r'])
        head_q = spine_q @ turned(v['head.r'])
        head_at = pelvis_at + spine_q @ (REST['head'] - REST['spine'] + v['head.l'])
        put = lambda name, at, q: now.__setitem__(name, (Vector(at), q))
        put('root', (0, 0, 0), Quaternion())
        put('pelvis', pelvis_at, pelvis_q)
        put('spine', pelvis_at, spine_q)
        put('head', head_at, head_q)
        put('body', pelvis_at + spine_q @ (REST['body'] - REST['spine']), spine_q)
        ahead = pelvis_q @ Vector((0, -1, 0))
        yaw_hips = math.degrees(math.atan2(ahead.x, -ahead.y))
        for side, s in SIGN.items():                  # legs
            leg, shin, foot = side + 'Leg', side + 'Shin', side + 'Foot'
            hip = pelvis_at + pelvis_q @ (REST[leg] - REST['pelvis'])
            spot, r, st = v[foot], v[foot + '.r'], v['stance'][0]
            dx, dy, dyaw = (k * st for k in FEET[side])
            ground = Vector((REST[foot].x, REST[foot].y, 0))
            yaw = r[2] + dyaw
            axis = (TOE if r[0] > 0 else HEEL)[side] - ground
            m = Matrix.Translation(ground + Vector((spot[0] + dx, spot[1] + dy, 0))) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation(axis) \
                @ Matrix.Rotation(math.radians(r[0]), 4, 'X') @ Matrix.Rotation(math.radians(r[1]), 4, 'Y') @ Matrix.Translation(-axis - ground)
            low = min((m @ p).z for p in SOLE[side])
            ankle = m @ REST[foot] + Vector((0, 0, max(0.0, spot[2]) - low))
            foot_q = m.to_quaternion()
            up, down = REST[shin] - REST[leg], REST[foot] - REST[shin]
            pole = Matrix.Rotation(math.radians(yaw * 0.6 + yaw_hips * 0.4), 3, 'Z') @ Vector((s * 0.12, -1, 0.02))
            knee, end = two_bones(hip, ankle, up.length, down.length, pole)
            base = Matrix.Rotation(math.radians(yaw * 0.6 + yaw_hips * 0.4), 3, 'Z').to_quaternion()
            thigh_q, shin_q = swing(base, up, knee - hip), swing(base, down, end - knee)
            w = v['legs.w'][0]
            if w < 1:
                a = pelvis_q @ turned(v[leg + '.f'])
                b = a @ turned(v[shin + '.f'])
                c = b @ turned(v[side + 'Toe.f'])
                thigh_q, shin_q, foot_q = a.slerp(thigh_q, w), b.slerp(shin_q, w), c.slerp(foot_q, w)
            else:
                self.over = max(self.over, (ankle - end).length)
            knee = hip + thigh_q @ up
            put(leg, hip, thigh_q)
            put(shin, knee, shin_q)
            put(foot, knee + shin_q @ down, foot_q)
        self.goals = {}
        for side, s in SIGN.items():                  # arms, thought out in the space of the spine
            arm, fore = side + 'Arm', side + 'Forearm'
            inward = spine_q.inverted()
            rest_top = REST[arm] - REST['spine']
            tip, elbow = TIP[side] - REST[arm], REST[fore] - REST[arm]
            hang = turned(v[arm + '.r'])
            free = rest_top + hang @ (tip * (1 - v[side + '.bend'][0]))
            w, base = v[side + '.w'][0], frames.get(side, 'spine')
            goal = free
            if w > 0:
                at = v[side + '.at']
                if base == 'world':
                    there = at.copy()
                elif base == 'knee':
                    there = now[side + 'Shin'][0] + (at - REST[side + 'Shin'])
                else:
                    there = now[base][0] + now[base][1] @ (at - REST[base])
                goal = free.lerp(inward @ (there - pelvis_at), w)
            lift = v[side + '.up'][0]
            top = rest_top + Vector((0, 0, lift))
            way = goal - top
            top = top + Vector((-s * 0.012, 0, 0.035)) * smooth(-0.1, 0.9, way.normalized().z)      # the shoulder follows a raised arm
            l1, l2 = elbow.length, (tip - elbow).length
            way = goal - top
            top = top + way.normalized() * min(0.055, max(0.0, way.length - (l1 + l2) * 0.985))         # and a stretched one
            way = goal - top
            sent = tip.rotation_difference(way) @ Quaternion(tip.normalized(), math.radians(v[side + '.twist'][0]))
            turn = hang.slerp(sent, w) if hang.dot(sent) >= 0 else hang.slerp(-sent, w)
            turn = swing(turn, tip, way)
            middle, end = two_bones(top, goal, l1, l2, v[side + '.pole'].normalized())
            self.goals[side] = (goal - end).length
            put(arm, pelvis_at + spine_q @ top, spine_q @ swing(turn, elbow, middle - top))
            put(fore, pelvis_at + spine_q @ middle, spine_q @ swing(turn, tip - elbow, end - middle))
            self.now[side + '.hand'] = (pelvis_at + spine_q @ end, None)
        self.grip = now['right.hand'][0]
        across = spine_q @ Vector((1, 0, 0))
        self.yaw = math.atan2(across.y, across.x) * smooth(0.35, 0.8, math.hypot(across.x, across.y))
        self.waist = pelvis_at + spine_q @ (REST['skirt'] - REST['spine'])
        self.upright = smooth(0.25, 0.8, (spine_q @ Vector((0, 0, 1))).z)
        down = spine_q.inverted() @ Vector((0, 0, -1))
        self.hang = (math.degrees(math.atan2(down.y, -down.z)) * self.upright, math.degrees(math.atan2(-down.x, -down.z)) * self.upright) if self.upright > 0 else (0, 0)
        # The skirt: how far it has to lean so that both thighs stay under the coat.
        thighs = []
        for side in SIGN:
            hip, q = now[side + 'Leg']
            for k in (-0.08, 0.0, 0.25, 0.45, 0.65, 0.85, 1.0):
                p = spine_q.inverted() @ (hip + q @ ((REST[side + 'Shin'] - REST[side + 'Leg']) * k) - self.waist)
                line = (q @ (REST[side + 'Shin'] - REST[side + 'Leg'])).normalized()
                line = spine_q.inverted() @ line
                thighs.append((p, (0.066 if k < 0.1 else 0.088) / max(0.45, abs(line.z))))
        still = max(-40, min(40, self.hang[0] * 0.6))
        best = None
        for lean in [still] + [x * 3.0 for x in range(-17, 13)]:
            c, s_ = cos(math.radians(lean)), sin(math.radians(lean))
            front = back = 0.0
            for p, thick in thighs:
                y, z = p.y * c + p.z * s_, -p.y * s_ + p.z * c      # into the leaning skirt
                h = z + REST['skirt'].z
                if h < COAT[0][0] - 0.01 or h > REST['skirt'].z:
                    continue
                a, b = next(((a, b) for a, b in zip(COAT, COAT[1:]) if h <= b[0]), (COAT[-2], COAT[-1]))
                edge = mix(a[2], b[2], max(0, (h - a[0]) / (b[0] - a[0]))) - 0.004
                front, back = max(front, -y + thick - edge), max(back, y + thick - edge)
            flown = max(0.0, lean - self.hang[0] - 30) * self.upright       # cloth hangs: nobody may look under the coat from behind
            cost = front ** 2 * 0.5 + back ** 2 * 4 + 0.0000030 * (lean - still) ** 2 + 0.00006 * flown ** 2      # a knee may push the coat open in front; at the back nothing may show
            if best is None or cost < best[0]:
                best = (cost, lean, max(front, back))
        self.lean, self.tight = best[1], best[2]


def solve(name, vs, frames={}):
    """One pose per frame for Stage.clip, from one description per frame."""
    loop = name in LOOPS
    shots = [Frame(v, frames) for v in vs]
    n = len(shots) - 1
    if loop:
        shots[n] = shots[0]
    at = (lambda f: shots[f % n]) if loop else (lambda f: shots[max(0, min(n, f))])
    leans = [sum(at(f + d).lean * k for d, k in ((-4, 1), (-2, 2), (0, 3), (2, 2), (4, 1))) / 9 for f in range(n + 1)]
    wides = [sum(at(f + d).tight * k for d, k in ((-4, 1), (-2, 2), (0, 3), (2, 2), (4, 1))) / 9 for f in range(n + 1)]
    # Two pendulums: the lantern under the fist and the hem under the waist. A loop runs until it repeats itself.
    length, steps = 0.27, 8
    u, du, hem, dhem = Vector((0, 0)), Vector((0, 0)), Vector((0, 0)), Vector((0, 0))
    spin, dspin = 0.0, 0.0
    sways, hems, spins = [None] * (n + 1), [None] * (n + 1), [None] * (n + 1)
    rounds = 6 if loop else 1
    for f in range(rounds * n + 1):
        a, b, c = at(f - 1), at(f), at(f + 1)
        push = (a.grip - 2 * b.grip + c.grip).to_2d() * FPS * FPS
        calm = b.v['lamp.w'][0]
        pull = (a.waist - 2 * b.waist + c.waist).to_2d() * FPS * FPS
        twist = math.degrees((c.yaw - b.yaw) - (b.yaw - a.yaw)) * FPS * FPS
        for _ in range(steps if f else 0):
            h = 1 / (FPS * steps)
            du += (-(9.8 / length) * u - 2.6 * du - push * 0.62 * calm) * h
            u += du * h
            u.x = max(-0.075, u.x)                    # not through the coat
            if u.length > 0.17:
                u, du = u.normalized() * 0.17, du * 0.6
            dhem += (-95 * hem - 11 * dhem - pull * 0.55) * h
            hem += dhem * h
            if hem.length > 0.06:
                hem, dhem = hem.normalized() * 0.06, dhem * 0.5
            dspin += (-120 * spin - 10 * dspin - twist * 0.5) * h
            spin = max(-9, min(9, spin + dspin * h))
        k = f - (rounds - 1) * n
        if k >= 0:
            fade = 1 if loop else 1 - smooth(n - 0.3 * FPS, n, k)
            sways[k], hems[k], spins[k] = u * fade, hem * fade, spin * fade
    out, before = [], {}
    if loop:
        sways[n], hems[n], spins[n] = sways[0], hems[0], spins[0]
    for f, shot in enumerate(shots):
        v, now = shot.v, shot.now
        spine_q = now['spine'][1]
        u = sways[f]
        free = (Euler((math.asin(u.y / length), -math.asin(u.x / length), 0)).to_matrix() @ Matrix.Rotation(shot.yaw, 3, 'Z')).to_quaternion()
        laid = turned(v['lamp.r'])
        now['lantern'] = (shot.grip, laid.slerp(free if laid.dot(free) >= 0 else -free, v['lamp.w'][0]))
        flat = Matrix.Rotation(-shot.yaw, 2) @ hems[f] * shot.upright
        reach = REST['skirt'].z - 0.60
        rx = leans[f] + math.degrees(flat.y / reach) + v['skirt.r'][0]
        ry = shot.hang[1] * 0.35 - math.degrees(flat.x / reach) + v['skirt.r'][1]
        now['skirt'] = (shot.waist, spine_q @ turned((max(-50, min(34, rx)), max(-14, min(14, ry)), spins[f] + v['skirt.r'][2])))
        pose_ = {}
        for key, parent in PARENT.items():
            (p, q), (p0, q0) = now[key], now[parent] if parent else (Vector(), Quaternion())
            if key == 'skirt':
                p0 = now['body'][0]
            at_ = q0.inverted() @ (p - p0) - (REST[key] - (REST[parent] if parent else Vector()))
            turn = (q0.inverted() @ q).to_euler('XYZ', before[key]) if key in before else (q0.inverted() @ q).to_euler('XYZ')
            before[key] = turn
            pose_[key] = {'l': tuple(at_), 'r': tuple(math.degrees(a) for a in turn)}
        pose_['body']['s'] = tuple(v['body.s'])
        # A leaning skirt lies over the bodice instead of in the same place; what still does not fit makes the coat fall a
        # little wider. Where a leg is, it gives way by itself (drape.py), except where the knees come right up to the
        # waist (DEEP): no cloth can follow them there, so only the whole coat falls wider.
        wider, widest = (0.040, 0.13) if name in DEEP else (0.016, 0.055)
        clear = 1 + wider * smooth(5, 15, abs(leans[f]))
        pose_['skirt']['s'] = (clear, max(clear, 1 + min(widest, max(0.0, wides[f]) / 0.21)), 1)
        pose_['root'] = {'l': (0, 0, -lifted(name, f / FPS)), 'r': (0, 0, 0)}
        out.append((f / FPS, pose_))
    if loop:                                          # the last key is the first one
        out[n] = (n / FPS, out[0][1])
    worst = max(range(n + 1), key=lambda f: shots[f].over)
    hands = {side: max((round(s.goals[side] * 100, 1), f) for f, s in enumerate(shots)) for side in SIGN}
    print(f'SOLVED {name}: feet off by at most {shots[worst].over * 100:.1f} cm (frame {worst}); hands (cm, frame) {hands}; thighs want the skirt at {min(leans):.0f}..{max(leans):.0f}')
    return out


def played(name, tracks, frames={}, first=None, last=None):
    """A clip that plays once, from tracks {channel: [(seconds, value), ...]}. Channels start and end as `first` and `last` say."""
    first, last = first or IDLE, last or IDLE
    seconds, lines = FRAMES[name] / FPS, {}

    def spot(v, side):
        if v[side + '.w'][0] > 0.5:
            return v[side + '.at']
        shot = Frame(v, {})
        hand, base = shot.now[side + '.hand'][0], frames.get(side, 'spine')
        if base == 'world':
            return hand
        if base == 'knee':
            return hand - shot.now[side + 'Shin'][0] + REST[side + 'Shin']
        return REST[base] + shot.now[base][1].inverted() @ (hand - shot.now[base][0])
    for key in tracks:
        assert key in PLAIN, key
    for key in PLAIN:
        start, end = (spot(first, key[:-3]), spot(last, key[:-3])) if key in ('left.at', 'right.at') else (first[key], last[key])
        keys = [(t, v if isinstance(v, (tuple, list, Vector)) and len(v) > 1 else (v[0] if isinstance(v, (tuple, list)) else v, 0)) for t, v in tracks.get(key, [])]
        if not keys or keys[0][0] > 0:
            keys.insert(0, (0.0, start))
        if keys[-1][0] < seconds - 1e-6:
            keys.append((seconds, end))
        lines[key] = keys
    return solve(name, [{key: along(keys, f / FPS) for key, keys in lines.items()} for f in range(FRAMES[name] + 1)], frames)


def looped(name, at, frames={}):
    """A clip that repeats. `at(p)` gives the pose for p from 0 to 1."""
    n = FRAMES[name]
    return solve(name, [at(f % n / n) for f in range(n + 1)], frames)


# ---------------------------------------------------------------- standing, walking, running
def wave_(p, k=1, late=0.0):
    return sin(TAU * k * p - late)


def rest_look(p, k=1.9, late=0.0):
    """Looks to one side, stays there, then to the other: a sine with flat tops."""
    return math.tanh(k * sin(TAU * p - late)) / math.tanh(k)


def idle(p):
    """The weight goes from one leg to the other; the head looks first, the chest breathes, the hands come last."""
    side = rest_look(p, 1.3, 0.5)                     # +1: stands on the right leg (+X)
    breath = (1 - cos(TAU * p - 0.9 + 0.5 * sin(TAU * p))) / 2
    look = rest_look(p, 2.0, -0.35)
    return pose(
        hips__l=(0.030 * side, 0.004 * side, -0.020 - 0.006 * abs(side)), hips__r=(0, -2.6 * side, 5 * side),
        spine__r=(1.5 - 2.4 * breath, 3.6 * side, 4.5 * look - 4 * side), body__s=(1 + 0.016 * breath, 1 + 0.030 * breath, 1 + 0.006 * breath),
        head__r=(1.5 + 1.8 * wave_(p, 2, 0.4), -2.2 * side + 2.0 * look, 11 * look),
        leftArm__r=(-3 + 4.0 * wave_(p, 1, 1.5), 6 + 1.6 * breath - 2.5 * side, 0), rightArm__r=(-21 + 2.6 * wave_(p, 1, 1.7), -5 + 2 * side, 0),
        left__bend=0.055 + 0.012 * wave_(p, 1, 2.0), right__bend=0.030, left__up=0.007 * breath, right__up=0.007 * breath - 0.004,
        leftFoot__r=(7 * max(0, side) ** 2, 0, 0), rightFoot__r=(0, 0, 0), rightFoot=(0, 0, 0),
    )


def step(u, stride, stand, front, strike, push, high, kick):
    """One foot: u from 0 (it touches the floor) to 1. Returns (y, lift, pitch)."""
    if u < stand:
        return front + stride * u, 0.0, -strike * (1 - smooth(0, 0.30 * stand, u)) + push * smooth(0.42 * stand, 1.12 * stand, u) / smooth(0.42 * stand, 1.12 * stand, stand)
    w, back = (u - stand) / (1 - stand), front + stride * stand
    m0, m1 = stride * (1 - stand) * 0.45, stride * (1 - stand) * 0.30
    y = back * (1 + 2 * w) * (1 - w) ** 2 + m0 * w * (1 - w) ** 2 + front * w * w * (3 - 2 * w) + m1 * w * w * (w - 1)
    pitch = along([(0, (push, 0)), (0.20, (push * kick, 0)), (0.66, (-strike * 0.4, 0)), (0.90, (-strike * 1.15, 0)), (1, (-strike, 0))], w)[0]
    return y, high * sin(math.pi * w ** 0.72) ** 1.25, pitch


def feet(p, **how):
    (y1, z1, r1), (y2, z2, r2) = step((p - 0.25) % 1, **how), step((p - 0.75) % 1, **how)
    return {'stance': 0, 'leftFoot': (0.022, y1, z1), 'leftFoot__r': (r1, 0, 4), 'rightFoot': (-0.022, y2, z2), 'rightFoot__r': (r2, 0, -4)}


def walk(p):
    """A guest in a hurry: heel, sole, toe; the hips go to the leg that carries, the shoulders against them."""
    lead, over = cos(TAU * (p - 0.25)), sin(TAU * (p - 0.25))       # +1: left leg ahead; +1: standing on the left leg
    fall = cos(2 * TAU * (p - 0.30))                  # lowest just after each heel
    late = cos(TAU * (p - 0.25) - 0.45)               # the free arm comes a little late
    return pose(**feet(p, stride=STRIDE['walk'], stand=0.50, front=-0.375, strike=17, push=46, high=0.060, kick=1.12),
                hips__l=(-0.026 * over, -0.012 * fall, -0.078 - 0.019 * fall), hips__r=(4, 4.5 * over, 12 * lead),
                spine__r=(6 + 2.2 * cos(2 * TAU * (p - 0.33)), -6.5 * over, -21 * cos(TAU * (p - 0.25) - 0.20)),
                head__r=(-8 - 2.6 * cos(2 * TAU * (p - 0.36)), 2.5 * over, 9 * lead),
                left__w=1, left__at=(-0.335 + 0.035 * late, 0.035 + 0.235 * late, 0.775 + 0.075 * late * late - 0.035 * late), left__pole=(-0.45, 0.85, -0.3),
                right__w=1, right__at=(0.375, -0.175 - 0.075 * late, 0.775 + 0.014 * cos(2 * TAU * (p - 0.30) - 1.0)), right__pole=(0.5, 0.8, -0.3),
                left__up=-0.006 * cos(2 * TAU * (p - 0.30) - 0.8), right__up=-0.008 * cos(2 * TAU * (p - 0.30) - 0.8))


def run(p):
    """Running for it: one foot at a time, both in the air in between, the elbow pumps, the lantern is held clear."""
    lead, over = cos(TAU * (p - 0.27)), sin(TAU * (p - 0.27))
    low = cos(2 * TAU * (p - 0.365))                  # lowest in the middle of each step
    late = cos(TAU * (p - 0.25) - 0.35)
    return pose(**feet(p, stride=STRIDE['run'], stand=0.20, front=-0.335, strike=9, push=64, high=0.215, kick=1.42),
                hips__l=(-0.020 * over, 0.01, -0.074 - 0.034 * low), hips__r=(9, 5 * over, 16 * lead),
                spine__r=(13 + 3.5 * cos(2 * TAU * (p - 0.40)), -7 * over, -33 * cos(TAU * (p - 0.25) - 0.12)),
                head__r=(-19 - 3.5 * cos(2 * TAU * (p - 0.44)), 3 * over, 17 * lead),
                left__w=1, left__at=(-0.300 - 0.055 * late, -0.120 + 0.300 * late, 1.000 - 0.140 * late + 0.02 * low), left__pole=(-0.40, 0.75, -0.55),
                right__w=1, right__at=(0.400, -0.250 - 0.085 * late, 0.955 + 0.024 * cos(2 * TAU * (p - 0.365) - 1.1)), right__pole=(0.55, 0.65, -0.5),
                left__up=0.012 - 0.010 * cos(2 * TAU * (p - 0.365) - 0.9), right__up=0.014 - 0.010 * cos(2 * TAU * (p - 0.365) - 0.9))


def sneak(p):
    """Low on bent knees, toes first, one hand feeling ahead; the head stays level and listens to both sides."""
    lead, over = cos(TAU * (p - 0.25)), sin(TAU * (p - 0.25))
    low = cos(2 * TAU * (p - 0.33))
    late = cos(TAU * (p - 0.25) - 0.6)
    return pose(**feet(p, stride=STRIDE['sneak'], stand=0.48, front=-0.405, strike=-7, push=52, high=0.085, kick=1.05),
                hips__l=(-0.034 * over, 0.045, -0.168 - 0.014 * low), hips__r=(10, 6 * over, 11 * lead),
                spine__r=(24 + 2.0 * cos(2 * TAU * (p - 0.38)), -7 * over, -15 * cos(TAU * (p - 0.25) - 0.25)),
                head__r=(-29 - 2 * cos(2 * TAU * (p - 0.38)), 3 * over, 4 * lead + 9 * rest_look(p, 1.6, 2.2)),
                left__w=1, left__at=(-0.300 + 0.02 * late, -0.330 + 0.055 * late, 1.030 + 0.022 * cos(2 * TAU * p - 1.2)), left__twist=-40, left__pole=(-0.7, 0.35, -0.6),
                right__w=1, right__at=(0.455, -0.150 - 0.045 * late, 0.860 + 0.012 * cos(2 * TAU * (p - 0.33) - 1.0)), right__pole=(0.6, 0.8, -0.2),   # clear of the coat
                left__up=0.018, right__up=0.018)


def crouch(p):
    """Down and still: one hand on the knee, the other heel lifted, ready to go. Only the head travels."""
    look, breath = rest_look(p, 2.2, -0.4), (1 - cos(2 * TAU * p - 0.6)) / 2
    shift = wave_(p, 1, 0.9)
    return pose(leftFoot=(-0.015, -0.115, 0), rightFoot=(0.020, 0.205, 0), rightFoot__r=(38 + 2 * shift, 0, 6), leftFoot__r=(0, 0, -4),
                hips__l=(-0.018 + 0.010 * shift, 0.055, -0.232 - 0.006 * breath), hips__r=(10, 1.5 * shift, 7), body__s=(1 + 0.014 * breath, 1 + 0.034 * breath, 1),
                spine__r=(23 - 2.4 * breath, -2 * shift, -5 + 7 * look), head__r=(-29 + 1.5 * breath + 2 * wave_(p, 2, 1.1), 4 * look, 24 * look),
                left__w=1, left__at=(-0.157, -0.103, 0.528), left__twist=-55, left__pole=(-0.95, 0.15, -0.1),   # on the coat over the knee
                right__w=1, right__at=(0.415 + 0.008 * shift, -0.200, 0.840 + 0.008 * breath), right__pole=(0.6, 0.8, -0.2), left__up=0.012 + 0.006 * breath, right__up=0.016 + 0.006 * breath)


def scared(p):
    """Something is coming: knees together, shoulders up, a fist at the mouth, the head jumps from one side to the other."""
    tense = 0.55 + 0.45 * bump((p - 0.30) % 1, 0.10, 0.12) + 0.35 * bump((p + 0.18) % 1, 0.10, 0.10)
    shake = tense * (0.8 * sin(TAU * 11 * p) + 0.5 * sin(TAU * 17 * p + 1))
    look = rest_look(p, 4.5, -0.5)
    follow = rest_look(p, 1.8, 0.1)
    return pose(leftFoot=(0.030, 0.015, 0), rightFoot=(-0.030, -0.020, 0), leftFoot__r=(9 + 1.2 * shake, 0, 15), rightFoot__r=(0, 0, -17),
                hips__l=(0.012 * follow + 0.0018 * shake, 0.055, -0.070 + 0.0016 * shake), hips__r=(-3, -2 * follow, 5 * follow),
                spine__r=(13 + 0.7 * shake, 1.0 * shake, 13 * follow), head__r=(-6 - 0.8 * shake, 5 * look, 33 * look - 6 * follow), head__l=(0, 0.004, -0.014),
                left__w=1, left__at=(-0.090 + 0.0035 * shake, -0.205, 1.300 + 0.003 * shake), left__twist=35, left__pole=(-0.75, 0.10, -0.75),
                right__w=1, right__at=(0.345 + 0.003 * shake, -0.265, 0.960 + 0.02 * follow), right__pole=(0.7, 0.6, -0.4), left__up=0.030, right__up=0.030,
                body__s=(1 + 0.012 * sin(TAU * 4 * p), 1 + 0.024 * sin(TAU * 4 * p), 1))


def hide_shiver(p):
    """In the wardrobe: narrow, back against the wood, a hand over the mouth. The breath is held; it only leaks out once."""
    leak = bump(p, 0.62, 0.055)                       # a little breath escapes, the shoulders drop and come up again
    shake = (0.35 + 0.65 * smooth(0.10, 0.55, p) * (1 - smooth(0.62, 0.72, p)) + 0.25 * bump(p, 0.9, 0.08)) * (0.7 * sin(TAU * 17 * p) + 0.5 * sin(TAU * 26 * p + 1))
    look = 0.5 - 0.5 * cos(TAU * min(1, p / 0.46)) if p < 0.46 else -0.6 * sin(math.pi * smooth(0.66, 1.0, p))
    return pose(leftFoot=(0.040, 0.050, 0), rightFoot=(-0.050, -0.030, 0), leftFoot__r=(0, 0, 13), rightFoot__r=(0, 0, -14),
                hips__l=(0.004 + 0.0012 * shake, 0.085, -0.058 - 0.010 * leak), hips__r=(-5, 0, 3),
                spine__r=(7 + 5.0 * leak + 0.45 * shake, 0.7 * shake, 4 + 3 * look), body__s=(1.018 - 0.020 * leak, 1.045 - 0.045 * leak, 1.006),
                head__r=(4 + 7 * leak - 0.5 * shake, -3 + 5 * look, -4 + 24 * look), head__l=(0, 0.012, -0.012 - 0.010 * leak),
                left__w=1, left__at=(0.004 + 0.0022 * shake, -0.238, 1.438 + 0.0022 * shake), left__twist=18, left__pole=(-0.45, 0.05, -0.95),
                right__w=1, right__at=(0.300, -0.200 + 0.002 * shake, 0.800 - 0.012 * leak), right__pole=(0.5, 0.85, -0.2), left__up=0.026 - 0.016 * leak, right__up=0.026 - 0.018 * leak)


LYING = dict(hips__l=(0.07, -0.70, -0.512), hips__r=(86, 0, 7), body__s=(1.03, 0.93, 1), skirt__r=(9, 0, 0), spine__r=(-3, 0, 0), head__r=(-6, 40, 6), legs__w=0,
             leftLeg__f=(3, 12, 0), leftShin__f=(12, 0, 0), leftToe__f=(62, 0, -14), rightLeg__f=(-6, -10, 0), rightShin__f=(24, 0, 0), rightToe__f=(52, 0, 16),
             left__w=1, left__at=(-0.44, -1.52, 0.060), left__twist=0, left__pole=(-0.9, 0.5, -0.1), right__w=1, right__at=(0.60, -1.22, 0.108), right__pole=(0.9, 0.5, -0.3),
             lamp__w=0, lamp__r=(4, -86, -28), left__up=0.02, right__up=0.0)


def downed(p):
    """On the floor, waiting for a friend: two heavy breaths, and on the second a hand gropes forward and drops."""
    breath = (1 - cos(2 * TAU * p + 0.7 * sin(2 * TAU * p))) / 2
    lift, stretch = smooth(0.44, 0.60, p) * (1 - smooth(0.76, 0.84, p)), smooth(0.48, 0.68, p) * (1 - smooth(0.88, 1.0, p))
    shake = 0.010 * sin(TAU * p * 14) * smooth(0.56, 0.62, p) * (1 - smooth(0.72, 0.78, p))
    v = pose(**LYING)
    v['spine.r'] += Vector((-5.0 * breath - 5 * lift, 0, 4 * stretch))
    v['body.s'] = Vector((1.03 + 0.035 * breath, 0.93 + 0.075 * breath, 1))
    v['hips.l'] += Vector((0, 0, 0.008 * breath))
    v['hips.r'] += Vector((0, 1.0 * breath, 0))
    v['head.r'] += Vector((-5 * breath - 17 * lift, -16 * lift, 6 * stretch))
    v['left.at'] += Vector((0.05 * stretch, -0.080 * stretch, 0.135 * lift + shake))
    v['left.up'] += Vector((0.03 * stretch, 0))
    v['leftShin.f'] += Vector((13 * stretch, 0, 0))
    v['rightShin.f'] += Vector((-6 * stretch, 0, 0))
    return v


# ---------------------------------------------------------------- once: to see and to be seen
def use():
    """Reaching for a door, a key or a book. A foot goes ahead, the hand arrives, holds, and the weight comes back."""
    there = (-0.145, -0.640, 1.045)
    return played('use', {
        'left.w': [(0, 0), (0.08, 1), (0.50, 1)], 'left.at': [(0.05, (-0.345, 0.045, 0.75)), (0.13, (-0.300, -0.300, 0.88)), (0.22, there), (0.34, there), (0.46, (-0.330, -0.270, 0.84))],
        'left.twist': [(0.06, 0), (0.22, -55), (0.34, -30), (0.5, 0)],
        'hips.l': [(0.06, (0.018, 0.022, -0.024)), (0.22, (-0.012, -0.085, -0.050)), (0.35, (-0.012, -0.078, -0.044))], 'hips.r': [(0.06, (0, 0, -4)), (0.23, (3, 0, 10)), (0.36, (3, 0, 8))],
        'spine.r': [(0.07, (-2, 0, -7)), (0.23, (9, -2, 15)), (0.35, (7, -2, 12))], 'head.r': [(0.05, (4, 0, 4)), (0.20, (6, 0, -17)), (0.36, (5, 0, -14)), (0.50, (-1, 0, 2))],
        'leftFoot': [(0.05, (0, 0, 0)), (0.12, (0.01, -0.10, 0.045)), (0.19, (0.01, -0.175, 0)), (0.37, (0.01, -0.175, 0)), (0.47, (0.005, -0.08, 0.04)), (0.57, (0, 0, 0))],
        'leftFoot.r': [(0.05, (0, 0, 0)), (0.12, (6, 0, 0)), (0.19, (-6, 0, 0)), (0.23, (0, 0, 0)), (0.37, (0, 0, 0)), (0.47, (8, 0, 0)), (0.57, (0, 0, 0))],
        'rightFoot.r': [(0.10, (0, 0, 0)), (0.23, (17, 0, 0)), (0.36, (14, 0, 0)), (0.48, (0, 0, 0))],
        'rightArm.r': [(0.08, (-28, -6, 0)), (0.25, (-8, -9, 0)), (0.38, (-14, -8, 0))],
    }, {'left': 'world'})


def wave():
    """Hello! Dips, the arm comes up elbow first, the forearm waves and the hips answer."""
    t0, beats, hand, spine, hips, head = 0.30, 5, [], [], [], []
    for i in range(beats):
        t, s, k = t0 + i * 0.158, 1 if i % 2 else -1, (1, 1, 0.95, 0.85, 0.7)[i]
        hand.append((t, (-0.415 + s * 0.135 * k, -0.125 - 0.02 * s, 1.665 - 0.040 * (s < 0) * k)))
        spine.append((t + 0.03, (-3, 4 + 3.0 * s * k, 5)))
        hips.append((t + 0.02, (0.030 + 0.008 * s, 0.0, -0.018)))
        head.append((t + 0.05, (-6, 5 + 3.5 * s * k, -3)))
    return played('wave', {
        'left.w': [(0, 0), (0.09, 1), (1.24, 1)], 'left.pole': [(0.25, (-0.95, 0.10, -0.55)), (1.05, (-0.95, 0.10, -0.55))],
        'left.at': [(0.08, (-0.335, 0.055, 0.745)), (0.16, (-0.475, -0.130, 0.95)), (0.23, (-0.470, -0.170, 1.36)), *hand, (1.06, (-0.440, -0.180, 1.50)), (1.18, (-0.420, -0.170, 0.98)), (1.27, (-0.345, -0.030, 0.75))],
        'left.twist': [(0.10, 0), (0.28, 60), (1.00, 60), (1.22, 0)],
        'hips.l': [(0.09, (0.012, 0.012, -0.045)), *hips, (1.12, (0.018, 0, -0.024))], 'hips.r': [(0.09, (0, 0, 2)), (0.30, (0, -3.5, -3)), (0.98, (0, -3.0, -3))],
        'spine.r': [(0.10, (5, -2, -4)), *spine, (1.14, (1, 0, 0))], 'head.r': [(0.07, (5, 0, 2)), (0.20, (-4, 4, -4)), *head, (1.16, (3, 0, 4))],
        'leftFoot.r': [(0.10, (0, 0, 0)), (0.34, (12, 0, 0)), (0.95, (10, 0, 0)), (1.12, (0, 0, 0))], 'rightArm.r': [(0.12, (-27, -7, 0)), (0.32, (-15, -8, 0)), (0.62, (-19, -7, 0)), (0.95, (-15, -8, 0)), (1.14, (-25, -5, 0))],
    })


def fall():
    """Hit, one step to save it, the knees go, the hands come too late, and the floor. The lantern rolls over."""
    end = pose(**LYING)
    return played('fall', {
        'hips.l': [(0.09, (0.02, 0.075, -0.030)), (0.22, (0.03, -0.03, -0.09)), (0.38, (0.05, -0.16, -0.270)), (0.50, (0.06, -0.26, -0.330)), (0.60, (0.065, -0.44, -0.400)), (0.70, (0.07, -0.66, -0.505)), (0.78, (0.07, -0.70, -0.470)), (0.87, (0.07, -0.70, -0.515))],
        'hips.r': [(0.09, (-6, 0, 8)), (0.24, (10, 0, -6)), (0.40, (24, 0, 2)), (0.52, (36, 0, 6)), (0.62, (64, 0, 8)), (0.71, (87, 0, 8)), (0.79, (82, 0, 8)), (0.88, (87, 0, 7))],
        'spine.r': [(0.09, (-17, 3, 12)), (0.22, (4, -4, -12)), (0.38, (26, 0, -6)), (0.54, (22, 0, 4)), (0.64, (2, 0, 2)), (0.72, (-5, 0, 0)), (0.80, (-11, 0, 0)), (0.90, (-2, 0, 0))],
        'head.r': [(0.08, (22, 0, 4)), (0.19, (-24, 5, -8)), (0.36, (-14, 0, 8)), (0.54, (-34, 0, 4)), (0.68, (-32, 8, 2)), (0.76, (2, 26, 4)), (0.84, (-13, 34, 6)), (0.94, (-6, 40, 6))],
        'left.w': [(0, 0), (0.09, 1), (1.0, 1)], 'left.at': [(0.05, (-0.46, -0.10, 0.92)), (0.12, (-0.60, -0.28, 1.20)), (0.24, (-0.58, -0.42, 1.06)), (0.38, (-0.46, -0.64, 0.72)), (0.52, (-0.40, -0.98, 0.30)), (0.60, (-0.38, -1.13, 0.085)), (0.70, (-0.41, -1.32, 0.070)), (0.80, (-0.43, -1.47, 0.085)), (0.88, (-0.44, -1.52, 0.060))],
        'right.w': [(0, 0), (0.09, 1), (1.0, 1)], 'right.at': [(0.05, (0.46, -0.10, 0.84)), (0.13, (0.60, -0.14, 1.08)), (0.24, (0.60, -0.30, 1.06)), (0.38, (0.62, -0.48, 0.82)), (0.54, (0.64, -0.82, 0.56)), (0.64, (0.62, -1.04, 0.40)), (0.72, (0.61, -1.18, 0.17)), (0.82, (0.60, -1.22, 0.112))],
        'left.pole': [(0.15, (-0.9, 0.4, -0.3)), (0.9, end['left.pole'])], 'right.pole': [(0.15, (0.9, 0.4, -0.3)), (0.9, end['right.pole'])],
        'lamp.w': [(0.50, 1), (0.70, 0)], 'lamp.r': [(0.50, (0, -40, -10)), (0.68, (4, -78, -20)), (0.80, (6, -91, -24)), (0.90, (4, -83, -29)), (0.97, end['lamp.r'])],
        'legs.w': [(0.50, 1), (0.66, 0)],
        'leftFoot': [(0.08, (0, 0, 0)), (0.16, (0, -0.06, 0.06)), (0.24, (0, -0.16, 0)), (0.36, (0, -0.16, 0)), (0.52, (0, 0.02, 0.02))], 'leftFoot.r': [(0.24, (0, 0, 0)), (0.38, (30, 0, 0)), (0.52, (70, 0, 0))],
        'rightFoot': [(0.10, (0, 0, 0)), (0.52, (0, 0.10, 0))], 'rightFoot.r': [(0.08, (-9, 0, 0)), (0.20, (0, 0, 0)), (0.36, (45, 0, 0)), (0.52, (74, 0, 0))],
        'leftLeg.f': [(0.50, (-34, 4, 0)), (0.58, (-22, 6, 0)), (0.72, (8, 12, 0)), (0.80, (10, 12, 0)), (0.92, end['leftLeg.f'])], 'rightLeg.f': [(0.50, (-34, -4, 0)), (0.58, (-22, -6, 0)), (0.72, (4, -10, 0)), (0.82, (2, -10, 0)), (0.94, end['rightLeg.f'])],
        'leftShin.f': [(0.50, (88, 0, 0)), (0.60, (80, 0, 0)), (0.74, (34, 0, 0)), (0.84, (24, 0, 0)), (0.93, end['leftShin.f'])], 'rightShin.f': [(0.50, (88, 0, 0)), (0.60, (84, 0, 0)), (0.74, (56, 0, 0)), (0.84, (22, 0, 0)), (0.95, end['rightShin.f'])],
        'leftToe.f': [(0.50, (20, 0, 0)), (0.76, end['leftToe.f'])], 'rightToe.f': [(0.50, (20, 0, 0)), (0.76, end['rightToe.f'])],
        'body.s': [(0.66, (1, 1, 1)), (0.73, (1.06, 0.88, 1)), (0.83, (1.02, 0.97, 1))], 'skirt.r': [(0.55, (0, 0, 0)), (0.72, (14, 0, 0)), (0.82, (4, 0, 0))],
    }, {'left': 'world', 'right': 'world'}, last=end)


def getup():
    """One hand on the floor, push, a knee, a foot under the body, up a bit too fast, one sway, there."""
    down = pose(**LYING)
    floor = (-0.34, -0.96, 0.065)
    return played('getup', {
        'hips.l': [(0.08, (0.07, -0.69, -0.515)), (0.24, (0.05, -0.56, -0.420)), (0.36, (0.03, -0.38, -0.335)), (0.48, (0.0, -0.27, -0.320)), (0.62, (0.0, -0.15, -0.210)), (0.80, (0.02, -0.03, -0.060)), (0.90, (0.070, 0.030, -0.024)), (1.04, (-0.040, -0.005, -0.034))],
        'hips.r': [(0.08, (86, 0, 7)), (0.24, (66, 0, 4)), (0.38, (34, 0, 4)), (0.62, (18, 0, -2)), (0.82, (0, 0, 0))],
        'spine.r': [(0.08, (-6, 0, 0)), (0.22, (-4, 0, -4)), (0.38, (22, 0, -8)), (0.50, (30, 0, -8)), (0.64, (24, 0, 2)), (0.83, (-5, 5, 6)), (0.92, (-7, 9, 6)), (1.06, (5, -6, -4))],
        'head.r': [(0.08, (-22, 32, 0)), (0.24, (-38, 8, 0)), (0.44, (-38, 0, 4)), (0.62, (-16, 0, 0)), (0.85, (10, -4, 0)), (0.95, (10, -10, -6)), (1.09, (-3, 6, 6))],
        'left.w': [(0, 1), (0.44, 1), (0.74, 0)], 'left.at': [(0.06, (-0.46, -1.42, 0.10)), (0.14, (-0.42, -1.12, 0.085)), (0.21, floor), (0.36, floor), (0.52, (-0.40, -0.74, 0.36)), (1.2, (-0.40, -0.40, 0.70))],
        'left.pole': [(0, down['left.pole']), (0.24, (-0.9, 0.5, 0.0)), (0.7, (-0.6, 0.6, -0.5))],
        'leftArm.r': [(0.60, (-40, 24, 0)), (0.86, (-22, 46, 0)), (1.03, (-8, 24, 0))],
        'right.w': [(0, 1), (0.62, 1), (0.88, 0)], 'right.at': [(0.05, (0.60, -1.20, 0.12)), (0.14, (0.60, -1.12, 0.33)), (0.24, (0.60, -1.04, 0.42)), (0.40, (0.60, -0.92, 0.44)), (0.60, (0.58, -0.58, 0.62)), (1.2, (0.58, -0.40, 0.74))],
        'right.pole': [(0, down['right.pole']), (0.3, (0.8, 0.6, -0.2))], 'rightArm.r': [(0.60, (-46, -20, 0)), (0.86, (-38, -36, 0)), (1.03, (-25, -14, 0))],
        'lamp.w': [(0, 0), (0.05, 0), (0.26, 1)], 'legs.w': [(0, 0), (0.06, 0), (0.30, 1)],
        'leftLeg.f': [(0.05, down['leftLeg.f']), (0.28, (-52, 4, 0))], 'leftShin.f': [(0.05, down['leftShin.f']), (0.15, (66, 0, 0)), (0.28, (84, 0, 0))],
        'rightLeg.f': [(0.05, down['rightLeg.f']), (0.28, (-58, -4, 0))], 'rightShin.f': [(0.05, down['rightShin.f']), (0.15, (72, 0, 0)), (0.28, (84, 0, 0))],
        'leftFoot': [(0.0, (0, 0.20, 0)), (0.36, (0, 0.20, 0)), (0.44, (0, -0.06, 0.09)), (0.52, (0, -0.24, 0)), (0.82, (0, -0.24, 0)), (0.91, (0, -0.12, 0.05)), (1.00, (0, 0.0, 0))],
        'leftFoot.r': [(0.0, (72, 0, 0)), (0.36, (72, 0, 0)), (0.46, (10, 0, 0)), (0.52, (0, 0, 0)), (0.82, (0, 0, 0)), (0.91, (12, 0, 0)), (1.00, (0, 0, 0))],
        'rightFoot': [(0.0, (0, 0.16, 0)), (0.62, (0, 0.16, 0)), (0.78, (0.02, 0.05, 0.06)), (0.88, (0.07, 0.02, 0)), (1.02, (0.07, 0.02, 0)), (1.09, (0.03, 0.01, 0.03)), (1.16, (0, 0, 0))],
        'rightFoot.r': [(0.0, (74, 0, 0)), (0.52, (74, 0, 0)), (0.70, (40, 0, 0)), (0.88, (0, 0, 0))],
    }, {'left': 'world', 'right': 'world'}, first=down)


# ---------------------------------------------------------------- once: things to do in the hotel
def carried(keys, away, start, end, sign=1):
    """Foot tracks drawn on the floor, for a figure that the game carries `away` metres (+ is backwards) between two moments."""
    times = sorted({t for t, _ in keys} | {start + (end - start) * k / 6 for k in range(7)})
    return [(t, tuple(along(keys, t) - Vector((0, away * smooth(start, end, t), 0)))) for t in times]


CLOSET = (0.80, 0.28, 0.66)                           # metres backwards into the wardrobe, from this second to that


def closet_in():
    """Back to the wardrobe: the left hand finds the door behind, swings it open, two steps backwards, and pulls it shut.

    The door hangs on the left (-X), 0.50 m from the middle, 0.34 m behind the figure. The game carries the figure
    0.80 m backwards between 0.28 s and 0.66 s (smoothstep); the clip itself stays where it is."""
    away, start, end = CLOSET
    left = carried([(0.0, (0, 0, 0)), (0.42, (0, 0, 0)), (0.52, (0.02, 0.40, 0.085)), (0.63, (0.040, away + 0.05, 0)), (0.9, (0.040, away + 0.05, 0))], *CLOSET)
    right = carried([(0.0, (0, 0, 0)), (0.24, (0, 0, 0)), (0.36, (-0.01, 0.28, 0.085)), (0.46, (-0.02, 0.50, 0)), (0.58, (-0.02, 0.50, 0)), (0.66, (-0.04, 0.68, 0.05)), (0.74, (-0.050, away - 0.03, 0)), (0.9, (-0.050, away - 0.03, 0))], *CLOSET)
    return played('closet_in', {
        'left.w': [(0, 0), (0.07, 1), (0.9, 1)],
        'left.at': [(0.06, (-0.38, 0.04, 0.80)), (0.16, (-0.20, 0.37, 0.98)), (0.20, (-0.20, 0.36, 0.98)), (0.28, (-0.44, 0.20, 1.00)), (0.35, (-0.60, -0.08, 1.02)), (0.46, (-0.52, -0.38, 1.06)), (0.60, (-0.50, -0.50, 1.10)),
                    (0.69, (-0.42, -0.50, 1.10)), (0.80, (-0.13, -0.35, 1.12))],
        'left.twist': [(0.06, 0), (0.18, -60), (0.34, -20), (0.60, 40), (0.80, 40)], 'left.pole': [(0.18, (-0.95, -0.1, -0.35)), (0.26, (-0.45, -0.35, -0.85)), (0.33, (-0.15, 0.2, -0.97)), (0.41, (-0.35, 0.5, -0.8)), (0.52, (-0.8, 0.4, -0.5)), (0.78, (-0.75, 0.2, -0.7))],
        'hips.l': [(0.08, (0.022, 0.0, -0.036)), (0.20, (-0.012, 0.030, -0.050)), (0.34, (-0.020, 0.030, -0.075)), (0.46, (0.022, -0.010, -0.105)), (0.60, (-0.010, 0.050, -0.110)), (0.74, (0.004, 0.080, -0.090)), (0.84, (0.004, 0.090, -0.066)), (0.9, SHUT['hips.l'])],
        'hips.r': [(0.10, (0, 0, -6)), (0.20, (0, 0, -15)), (0.36, (4, 0, -8)), (0.50, (6, -3, 4)), (0.62, (6, 3, 6)), (0.76, (-2, 0, -4)), (0.9, SHUT['hips.r'])],
        'spine.r': [(0.08, (2, 0, -8)), (0.19, (3, 2, -26)), (0.34, (12, 0, -14)), (0.50, (21, 0, 8)), (0.62, (19, 0, 16)), (0.72, (13, 0, 14)), (0.83, (4, 0, -5)), (0.9, SHUT['spine.r'])],
        'head.r': [(0.05, (0, 0, -10)), (0.14, (3, 0, -44)), (0.24, (4, 0, -36)), (0.36, (10, 0, 6)), (0.52, (14, 0, 14)), (0.64, (-8, 0, -20)), (0.78, (-4, 2, -8)), (0.9, SHUT['head.r'])],
        'head.l': [(0.40, (0, 0, 0)), (0.9, SHUT['head.l'])],
        'right.w': [(0, 0), (0.10, 1), (0.9, 1)], 'right.at': [(0.12, (0.42, -0.10, 0.76)), (0.34, (0.46, -0.20, 0.82)), (0.56, (0.36, -0.30, 0.90)), (0.76, (0.31, -0.24, 0.84)), (0.9, SHUT['right.at'])],
        'leftFoot': left, 'rightFoot': right,
        'leftFoot.r': [(0.34, (0, 0, 0)), (0.44, (14, 0, 0)), (0.54, (20, 0, 4)), (0.62, (12, 0, 10)), (0.70, (0, 0, 13)), (0.9, (0, 0, 13))],
        'rightFoot.r': [(0.16, (0, 0, 0)), (0.26, (14, 0, 0)), (0.38, (20, 0, -4)), (0.46, (10, 0, -8)), (0.52, (0, 0, -10)), (0.60, (10, 0, -12)), (0.68, (12, 0, -14)), (0.75, (0, 0, -14)), (0.9, (0, 0, -14))],
    }, last=SHUT)


def closet_out():
    """Listens, pushes the door with the left hand, looks out first, then steps out and stands up straight.

    The game carries the figure 0.80 m forward between 0.24 s and 0.62 s (smoothstep)."""
    away, start, end = -0.80, 0.24, 0.62
    left = carried([(0.0, (0.040, 0.050, 0)), (0.18, (0.040, 0.05, 0)), (0.30, (0.02, -0.28, 0.10)), (0.40, (0.0, -0.52, 0)), (0.54, (0.0, -0.52, 0)), (0.64, (0, -0.72, 0.05)), (0.72, (0, away, 0)), (0.8, (0, away, 0))], away, start, end)
    right = carried([(0.0, (-0.050, -0.030, 0)), (0.36, (-0.050, -0.03, 0)), (0.47, (-0.02, -0.45, 0.10)), (0.58, (0, away, 0)), (0.8, (0, away, 0))], away, start, end)
    return played('closet_out', {
        'left.w': [(0, 1), (0.60, 1), (0.74, 0)], 'left.at': [(0.0, SHUT['left.at']), (0.09, (-0.12, -0.30, 1.16)), (0.13, (-0.12, -0.34, 1.12)), (0.26, (-0.24, -0.50, 1.12)), (0.36, (-0.46, -0.36, 1.10)), (0.46, (-0.56, -0.10, 1.04)), (0.60, (-0.44, 0.06, 0.84)), (0.8, (-0.34, 0.0, 0.75))],
        'left.twist': [(0.0, 18), (0.11, -60), (0.40, -60), (0.66, 0)], 'left.pole': [(0.0, SHUT['left.pole']), (0.16, (-0.8, 0.3, -0.6)), (0.8, (-0.55, 0.55, -0.62))], 'leftArm.r': [(0.6, (-2, 14, 0))],
        'hips.l': [(0.0, SHUT['hips.l']), (0.10, (0.004, 0.070, -0.075)), (0.24, (0.015, -0.010, -0.080)), (0.36, (-0.018, -0.030, -0.095)), (0.52, (0.016, -0.010, -0.065)), (0.66, (0.010, 0.012, -0.020)), (0.8, IDLE['hips.l'])],
        'hips.r': [(0.0, SHUT['hips.r']), (0.26, (6, 0, 8)), (0.40, (6, 4, 8)), (0.54, (4, -3, -6)), (0.70, (0, 0, 0))],
        'spine.r': [(0.0, SHUT['spine.r']), (0.10, (9, 0, -4)), (0.26, (22, 0, 12)), (0.40, (19, 0, 6)), (0.56, (9, 0, 4)), (0.70, (-3, 0, 2))],
        'head.r': [(0.0, SHUT['head.r']), (0.07, (4, 0, -14)), (0.20, (-8, 4, -14)), (0.32, (-16, 5, -36)), (0.42, (-14, 0, -30)), (0.54, (-6, -3, 30)), (0.66, (-1, 0, 26))], 'head.l': [(0.0, SHUT['head.l']), (0.4, (0, 0, 0))],
        'right.w': [(0, 1), (0.62, 1), (0.76, 0)], 'right.at': [(0.0, SHUT['right.at']), (0.20, (0.30, -0.24, 0.84)), (0.44, (0.38, -0.30, 0.88)), (0.62, (0.40, -0.20, 0.78)), (0.8, (0.37, -0.19, 0.75))],
        'leftFoot': left, 'rightFoot': right,
        'leftFoot.r': [(0.0, (0, 0, 13)), (0.14, (0, 0, 13)), (0.22, (24, 0, 10)), (0.34, (0, 0, 4)), (0.39, (-14, 0, 0)), (0.44, (0, 0, 0)), (0.52, (22, 0, 0)), (0.62, (14, 0, 0)), (0.71, (0, 0, 0))],
        'rightFoot.r': [(0.0, (0, 0, -14)), (0.28, (0, 0, -14)), (0.38, (34, 0, -8)), (0.50, (0, 0, 0)), (0.57, (-12, 0, 0)), (0.62, (0, 0, 0))],
        'left.up': [(0.0, SHUT['left.up']), (0.5, 0.0)], 'right.up': [(0.0, SHUT['right.up']), (0.5, 0.0)], 'body.s': [(0.0, SHUT['body.s']), (0.24, (0.995, 0.975, 1)), (0.50, (1.02, 1.045, 1)), (0.8, IDLE['body.s'])],
    }, first=SHUT)


def search():
    """At a drawer: bends to it, pulls, holds the lantern over it, looks, takes something out and straightens up with it."""
    knob, open_ = (-0.115, -0.600, 0.700), (-0.120, -0.395, 0.690)
    return played('search', {
        'left.w': [(0, 0), (0.10, 1), (1.30, 1)],
        'left.at': [(0.08, (-0.36, 0.02, 0.76)), (0.20, (-0.27, -0.36, 0.76)), (0.30, knob), (0.36, knob), (0.42, (-0.115, -0.585, 0.70)), (0.55, open_), (0.62, (-0.120, -0.405, 0.70)), (0.72, (-0.140, -0.440, 0.80)), (0.82, (-0.080, -0.545, 0.640)),
                    (0.90, (-0.035, -0.560, 0.620)), (0.98, (-0.060, -0.550, 0.618)), (1.06, (-0.080, -0.500, 0.76)), (1.17, (-0.090, -0.330, 1.080)), (1.24, (-0.130, -0.290, 1.050)), (1.33, (-0.300, -0.160, 0.82))],
        'left.twist': [(0.12, 0), (0.30, 20), (0.60, 20), (0.80, -50), (0.96, -50), (1.10, 60), (1.24, 60), (1.36, 0)],
        'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.30, (-0.9, 0.5, -0.1)), (1.05, (-0.9, 0.5, -0.1)), (1.3, (-0.55, 0.55, -0.62))],
        'right.w': [(0, 0), (0.14, 1), (1.28, 1)], 'right.at': [(0.14, (0.40, -0.14, 0.75)), (0.36, (0.42, -0.36, 0.86)), (0.62, (0.36, -0.50, 1.07)), (0.72, (0.35, -0.53, 1.10)), (0.92, (0.30, -0.54, 1.08)), (1.04, (0.34, -0.48, 1.05)), (1.22, (0.40, -0.26, 0.84))],
        'right.pole': [(0.0, (0.55, 0.55, -0.62)), (0.5, (0.85, 0.3, -0.45)), (1.0, (0.85, 0.3, -0.45))],
        'hips.l': [(0.10, (0.020, 0.018, -0.030)), (0.30, (0.0, 0.040, -0.150)), (0.42, (0.0, 0.030, -0.155)), (0.55, (0.012, 0.085, -0.150)), (0.72, (0.006, 0.050, -0.160)), (0.88, (-0.012, 0.020, -0.185)), (0.98, (-0.010, 0.024, -0.185)), (1.18, (0.012, 0.030, -0.045)), (1.28, (0.020, 0.010, -0.016))],
        'hips.r': [(0.12, (0, 0, -4)), (0.32, (9, 0, 5)), (0.54, (7, 0, -6)), (0.74, (10, 0, 2)), (0.92, (12, 2, 9)), (1.20, (1, 0, 0))],
        'spine.r': [(0.10, (-2, 0, -4)), (0.31, (25, 0, 9)), (0.41, (26, 0, 8)), (0.54, (17, -2, -10)), (0.70, (25, 2, 0)), (0.86, (34, 3, 9)), (0.98, (33, 3, 9)), (1.16, (4, 0, -3)), (1.26, (-3, 0, -2))],
        'head.r': [(0.07, (9, 0, 0)), (0.26, (6, 0, -8)), (0.44, (4, 0, -6)), (0.56, (12, 0, 2)), (0.68, (8, -8, 8)), (0.80, (10, 9, -9)), (0.92, (4, 9, -10)), (1.02, (10, 4, -4)), (1.14, (22, 5, -6)), (1.26, (20, 5, -6)), (1.35, (3, 0, 4))],
        'leftFoot': [(0.08, (0, 0, 0)), (0.17, (0, -0.06, 0.04)), (0.25, (-0.01, -0.10, 0)), (1.14, (-0.01, -0.10, 0)), (1.24, (0, -0.05, 0.035)), (1.33, (0, 0, 0))], 'rightFoot.r': [(0.14, (0, 0, 0)), (0.32, (16, 0, 0)), (0.54, (6, 0, 0)), (0.88, (24, 0, 0)), (1.0, (22, 0, 0)), (1.18, (0, 0, 0))],
    }, {'left': 'world', 'right': 'world'})


def pickup():
    """Down and up again in one breath: the knees bend, the back follows, the hand closes, the head is up first."""
    thing = (-0.150, -0.430, 0.130)
    return played('pickup', {
        'left.w': [(0, 0), (0.06, 1), (0.54, 1)], 'left.at': [(0.05, (-0.34, 0.05, 0.76)), (0.14, (-0.28, -0.32, 0.44)), (0.23, thing), (0.29, thing), (0.36, (-0.17, -0.44, 0.40)), (0.45, (-0.12, -0.36, 0.98)), (0.50, (-0.16, -0.30, 1.00)), (0.56, (-0.29, -0.14, 0.82))],
        'left.twist': [(0.05, 0), (0.22, -30), (0.30, 20), (0.46, 60), (0.57, 0)], 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.22, (-0.9, 0.4, 0.1)), (0.4, (-0.7, 0.5, -0.5))],
        'hips.l': [(0.05, (0.018, 0.010, -0.030)), (0.16, (-0.008, 0.075, -0.230)), (0.25, (-0.012, 0.080, -0.325)), (0.30, (-0.010, 0.075, -0.320)), (0.43, (0.006, 0.030, -0.080)), (0.51, (0.022, 0.0, -0.014))],
        'hips.r': [(0.06, (0, 0, -3)), (0.25, (20, 0, 8)), (0.30, (20, 0, 8)), (0.46, (0, 0, 0))],
        'spine.r': [(0.05, (3, 0, -3)), (0.18, (28, 0, 8)), (0.26, (40, -4, 14)), (0.31, (38, -4, 13)), (0.44, (10, 0, 2)), (0.52, (-3, 0, -2))],
        'head.r': [(0.04, (13, 0, 0)), (0.16, (4, 0, -8)), (0.25, (-14, 0, -10)), (0.32, (-26, 0, -8)), (0.42, (6, 4, -4)), (0.50, (14, 4, -6)), (0.57, (3, 0, 4))],
        'leftFoot': [(0.04, (0, 0, 0)), (0.10, (-0.005, -0.04, 0.03)), (0.16, (-0.01, -0.07, 0)), (0.42, (-0.01, -0.07, 0)), (0.49, (0, -0.03, 0.025)), (0.56, (0, 0, 0))],
        'rightFoot': [(0.06, (0, 0, 0)), (0.12, (0.01, 0.05, 0.02)), (0.18, (0.015, 0.09, 0)), (0.40, (0.015, 0.09, 0)), (0.48, (0.01, 0.04, 0.02)), (0.55, (0, 0, 0))], 'rightFoot.r': [(0.06, (0, 0, 0)), (0.20, (44, 0, 0)), (0.32, (46, 0, 0)), (0.48, (4, 0, 0)), (0.55, (0, 0, 0))],
        'right.w': [(0, 0), (0.08, 1), (0.52, 1)], 'right.at': [(0.10, (0.43, -0.10, 0.70)), (0.25, (0.56, -0.16, 0.52)), (0.31, (0.56, -0.18, 0.53)), (0.46, (0.43, -0.20, 0.76))], 'right.pole': [(0.2, (0.9, 0.5, 0.0)), (0.35, (0.9, 0.5, 0.0))],
    }, {'left': 'world', 'right': 'world'})


# ---------------------------------------------------------------- once: gestures
def beckon():
    """Come here! The arm goes out palm up and scoops twice toward the chest; the body rocks with it."""
    out, up, near = (-0.44, -0.45, 1.13), (-0.40, -0.40, 1.42), (-0.17, -0.22, 1.33)
    return played('beckon', {
        'left.w': [(0.0, 0), (0.10, 1), (1.26, 1)], 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.3, (-0.7, 0.2, -0.7)), (1.1, (-0.7, 0.2, -0.7))],
        'left.at': [(0.10, (-0.35, 0.10, 0.74)), (0.22, (-0.42, -0.30, 0.92)), (0.32, out), (0.38, (-0.44, -0.47, 1.17)), (0.47, up), (0.58, near), (0.64, (-0.17, -0.21, 1.31)),
                    (0.74, (-0.36, -0.36, 1.14)), (0.82, out), (0.87, (-0.44, -0.47, 1.17)), (0.96, up), (1.06, near), (1.12, (-0.18, -0.21, 1.30)), (1.20, (-0.33, -0.34, 1.05)), (1.29, (-0.36, -0.18, 0.80))],
        'left.twist': [(0.10, 0), (0.32, 80), (1.13, 80), (1.32, 0)],
        'spine.r': [(0.10, (-2, 0, -9)), (0.33, (10, -2, 13)), (0.40, (10, -2, 13)), (0.60, (-7, 3, -7)), (0.66, (-7, 3, -7)), (0.84, (10, -2, 12)), (0.89, (10, -2, 12)), (1.09, (-8, 3, -8)), (1.15, (-7, 3, -7))],
        'hips.l': [(0.10, (0.01, 0.03, -0.034)), (0.35, (-0.015, -0.060, -0.055)), (0.62, (0.02, 0.055, -0.040)), (0.86, (-0.015, -0.060, -0.055)), (1.11, (0.02, 0.055, -0.040))],
        'hips.r': [(0.12, (0, 0, -5)), (0.36, (2, 0, 8)), (0.63, (-2, 0, -5)), (0.87, (2, 0, 7)), (1.12, (-2, 0, -5))],
        'leftFoot.r': [(0.30, (0, 0, 0)), (0.62, (-9, 0, 0)), (0.82, (0, 0, 0)), (1.10, (-9, 0, 0)), (1.24, (0, 0, 0))], 'rightFoot.r': [(0.12, (0, 0, 0)), (0.36, (16, 0, 0)), (0.60, (0, 0, 0)), (0.87, (16, 0, 0)), (1.08, (0, 0, 0))],
        'head.r': [(0.08, (4, 0, 8)), (0.36, (-9, 0, -8)), (0.50, (-8, -8, 6)), (0.68, (7, -9, 18)), (0.90, (-9, 0, 0)), (1.02, (-8, -6, 8)), (1.18, (7, -9, 18))],
        'rightArm.r': [(0.12, (-26, -7, 0)), (0.36, (-10, -10, 0)), (0.64, (-30, -9, 0)), (0.88, (-12, -10, 0)), (1.13, (-30, -8, 0))],
    })


def point():
    """There! Winds up, steps, the arm shoots out, the whole body leans after it, two sharp shakes."""
    far = (-0.19, -0.90, 1.20)
    return played('point', {
        'left.w': [(0.0, 0), (0.10, 1), (1.16, 1)], 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.17, (-0.6, 0.7, 0.2)), (0.33, (-0.8, 0.2, -0.6)), (1.1, (-0.55, 0.55, -0.62))],
        'left.at': [(0.17, (-0.36, 0.24, 1.02)), (0.21, (-0.36, 0.20, 1.02)), (0.27, (-0.30, -0.30, 1.14)), (0.33, far), (0.38, (-0.19, -0.83, 1.18)), (0.47, far), (0.54, (-0.19, -0.88, 1.33)), (0.61, (-0.19, -0.90, 1.13)),
                    (0.69, (-0.19, -0.88, 1.31)), (0.77, (-0.19, -0.90, 1.15)), (0.85, far), (0.97, far), (1.12, (-0.33, -0.42, 0.86))],
        'left.twist': [(0.18, 0), (0.33, -50), (0.95, -50), (1.15, 0)],
        'spine.r': [(0.18, (-6, 0, -22)), (0.34, (13, 0, 22)), (0.40, (10, 0, 19)), (0.54, (9, 0, 20)), (0.62, (14, 0, 21)), (0.70, (10, 0, 20)), (0.78, (14, 0, 21)), (0.98, (11, 0, 20)), (1.18, (-2, 0, -3))],
        'hips.l': [(0.18, (0.02, 0.06, -0.060)), (0.34, (-0.01, -0.125, -0.085)), (0.42, (-0.01, -0.115, -0.075)), (0.98, (-0.01, -0.115, -0.070)), (1.18, (0, 0.01, -0.030))], 'hips.r': [(0.18, (0, 0, -8)), (0.34, (4, 0, 12)), (0.98, (4, 0, 10)), (1.18, (0, 0, 0))],
        'leftFoot': [(0.16, (0, 0, 0)), (0.25, (0, -0.14, 0.05)), (0.32, (0, -0.22, 0)), (0.98, (0, -0.22, 0)), (1.08, (0, -0.10, 0.045)), (1.18, (0, 0, 0))], 'leftFoot.r': [(0.16, (0, 0, 0)), (0.31, (-8, 0, 0)), (0.35, (0, 0, 0)), (0.98, (0, 0, 0)), (1.08, (10, 0, 0)), (1.18, (0, 0, 0))],
        'rightFoot.r': [(0.20, (0, 0, 0)), (0.35, (26, 0, 0)), (0.98, (24, 0, 0)), (1.12, (0, 0, 0))],
        'head.r': [(0.16, (3, 0, 20)), (0.33, (-15, 0, -20)), (0.42, (-8, 0, -18)), (0.56, (-10, 0, -19)), (0.64, (-4, 0, -19)), (0.72, (-10, 0, -19)), (0.80, (-4, 0, -19)), (1.00, (-9, 0, -18)), (1.18, (4, 0, 4))],
        'rightArm.r': [(0.19, (-40, -8, 0)), (0.36, (12, -16, 0)), (0.98, (8, -14, 0)), (1.18, (-28, -8, 0))],
    }, {'left': 'world'})


def shush():
    """Quiet... Hunches forward, hand to the lips, stays, and one tiny shake of the head."""
    lips = (-0.006, -0.236, 1.426)
    return played('shush', {
        'left.w': [(0.0, 0), (0.10, 1), (1.36, 1)], 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.36, (-0.65, 0.05, -0.9)), (1.1, (-0.65, 0.05, -0.9))],
        'left.at': [(0.12, (-0.36, 0.06, 0.74)), (0.25, (-0.42, -0.32, 1.02)), (0.34, (-0.22, -0.40, 1.30)), (0.41, (-0.010, -0.262, 1.446)), (0.46, lips), (1.08, lips), (1.22, (-0.34, -0.34, 1.16)), (1.36, (-0.33, -0.10, 0.76))],
        'spine.r': [(0.13, (-6, 0, -4)), (0.42, (19, 0, 8)), (0.50, (16, 0, 7)), (1.08, (17, 0, 7)), (1.34, (-2, 0, -1))],
        'hips.l': [(0.13, (0, 0.02, -0.014)), (0.42, (0, 0.045, -0.150)), (0.52, (0, 0.04, -0.130)), (1.08, (0, 0.04, -0.138)), (1.34, (0, 0, -0.016))], 'hips.r': [(0.2, (0, 0, 0)), (0.44, (6, 0, 4)), (1.08, (6, 0, 4)), (1.34, (0, 0, 0))],
        'leftFoot.r': [(0.22, (0, 0, 0)), (0.46, (0, 0, 7)), (1.10, (0, 0, 7)), (1.3, (0, 0, 0))], 'rightFoot.r': [(0.22, (0, 0, 0)), (0.46, (18, 0, 0)), (1.10, (18, 0, 0)), (1.3, (0, 0, 0))],
        'head.r': [(0.14, (3, 0, 0)), (0.42, (-22, 0, -4)), (0.52, (-18, 0, -4)), (0.62, (-18, 0, -4)), (0.72, (-18, 3, -17)), (0.84, (-18, -3, 10)), (0.95, (-18, 0, -5)), (1.10, (-18, 0, -4)), (1.32, (3, 0, 3))],
        'head.l': [(0.14, (0, 0.005, 0)), (0.44, (0, -0.030, -0.014)), (1.08, (0, -0.030, -0.014)), (1.32, (0, 0, 0))],
        'left.up': [(0.2, 0), (0.44, 0.02), (1.08, 0.02), (1.3, 0)], 'right.up': [(0.2, 0), (0.44, 0.02), (1.08, 0.02), (1.3, 0)],
        'rightArm.r': [(0.14, (-28, -6, 0)), (0.44, (-34, -16, 0)), (1.08, (-34, -16, 0)), (1.34, (-20, -6, 0))], 'right.bend': [(0.2, 0.03), (0.46, 0.14), (1.08, 0.14), (1.34, 0.03)],
    }, {'left': 'head'})


def cheer():
    """Yes! Crouch, hop with everything in the air, soft landing, one pump of the fist."""
    top, lamp = (-0.42, -0.09, 1.71), (0.56, -0.16, 1.50)
    return played('cheer', {
        'hips.l': [(0.22, (0, 0.05, -0.215)), (0.26, (0, 0.05, -0.215)), (0.35, (0, 0, 0.0)), (0.42, (0, -0.01, 0.135)), (0.49, (0, -0.01, 0.170)), (0.56, (0, -0.01, 0.135)), (0.64, (0, 0, -0.02)), (0.73, (0, 0.045, -0.205)),
                   (0.80, (0, 0.04, -0.185)), (0.93, (0, 0.01, -0.09)), (1.05, (0, 0, -0.012)), (1.12, (0, 0, -0.020)), (1.24, (0, 0, -0.045))],
        'leftFoot': [(0.33, (0, 0, 0)), (0.41, (-0.06, 0.09, 0.14)), (0.49, (-0.09, 0.17, 0.27)), (0.57, (-0.07, 0.07, 0.13)), (0.65, (-0.05, 0, 0)), (1.10, (-0.05, 0, 0)), (1.20, (-0.02, 0, 0.03)), (1.30, (0, 0, 0))],
        'rightFoot': [(0.33, (0, 0, 0)), (0.41, (0.06, 0.03, 0.11)), (0.49, (0.09, 0.05, 0.19)), (0.57, (0.07, 0.03, 0.10)), (0.65, (0.05, 0, 0)), (1.22, (0.05, 0, 0)), (1.32, (0.02, 0, 0.03)), (1.42, (0, 0, 0))],
        'leftFoot.r': [(0.24, (0, 0, 0)), (0.33, (38, 0, 0)), (0.49, (52, 0, 0)), (0.62, (22, 0, 0)), (0.69, (0, 0, 0))],
        'rightFoot.r': [(0.24, (0, 0, 0)), (0.33, (38, 0, 0)), (0.49, (30, 0, 0)), (0.62, (22, 0, 0)), (0.69, (0, 0, 0))],
        'spine.r': [(0.23, (24, 0, 0)), (0.28, (22, 0, 0)), (0.42, (-9, 0, 0)), (0.56, (-8, 0, 0)), (0.74, (17, 0, -4)), (0.80, (16, 0, -8)), (0.92, (12, 4, -12)), (1.05, (-6, -5, 9)), (1.14, (-5, -4, 7)), (1.32, (2, 0, 0))],
        'head.r': [(0.20, (12, 0, 0)), (0.28, (-14, 0, 0)), (0.44, (-20, 0, 0)), (0.58, (-12, 0, 0)), (0.76, (10, 0, 0)), (0.92, (2, 0, 4)), (1.07, (-16, 5, -6)), (1.16, (-13, 5, -5)), (1.34, (4, 0, 3))],
        'left.w': [(0.0, 0), (0.10, 1), (1.38, 1)], 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.4, (-0.95, 0.15, -0.3)), (1.1, (-0.95, 0.15, -0.3))],
        'left.at': [(0.22, (-0.40, 0.26, 0.80)), (0.26, (-0.41, 0.22, 0.79)), (0.30, (-0.46, -0.04, 0.72)), (0.35, (-0.52, -0.34, 1.00)), (0.39, (-0.50, -0.32, 1.40)), (0.45, top), (0.58, (-0.45, -0.07, 1.68)), (0.74, (-0.48, -0.22, 1.50)), (0.82, (-0.40, -0.24, 1.38)),
                    (0.92, (-0.33, -0.24, 1.22)), (1.03, (-0.35, -0.12, 1.76)), (1.12, (-0.36, -0.13, 1.70)), (1.24, (-0.46, -0.34, 1.20)), (1.36, (-0.38, -0.08, 0.76))],
        'right.w': [(0.0, 0), (0.10, 1), (1.34, 1)], 'right.pole': [(0.0, (0.55, 0.55, -0.62)), (0.4, (0.9, 0.2, -0.5)), (1.1, (0.9, 0.2, -0.5))],
        'right.at': [(0.22, (0.44, 0.10, 0.76)), (0.27, (0.44, 0.09, 0.76)), (0.36, (0.60, -0.25, 1.18)), (0.45, lamp), (0.60, (0.57, -0.15, 1.48)), (0.76, (0.58, -0.24, 1.22)), (0.92, (0.58, -0.24, 1.12)), (1.06, (0.59, -0.22, 1.30)), (1.16, (0.58, -0.22, 1.24)), (1.32, (0.43, -0.24, 0.79))],
    })


def dance():
    """Step and tap, right, left, right, home. The hips lead, the shoulders answer, the lantern does what it likes."""
    beat = 0.8
    hips_l, hips_r, spine, head = [], [], [], []
    for i, (side, size) in enumerate(((1, 1), (-1, 1), (1, 1), (-1, 0.55))):
        t, s = i * beat, side * size
        x = side * 0.145 if i < 3 else -0.04
        hips_l += [(t + 0.14, (x * 0.15 if i == 0 else (0.145 if i % 2 else -0.145) * 0.75, 0, -0.050)), (t + 0.36, (x, 0.02, -0.125)), (t + 0.54, (x + 0.030 * s, 0, -0.045)), (t + 0.72, (x + 0.060 * s, 0.02, -0.140))]
        hips_r += [(t + 0.36, (0, -4 * s, -9 * s)), (t + 0.72, (0, 6 * s, 10 * s))]
        spine += [(t + 0.18, (2, 8 * s, 6 * s)), (t + 0.40, (6, 5 * s, -9 * s)), (t + 0.56, (0, -3 * s, 0)), (t + 0.75, (5, -15 * s, 13 * s))]
        head += [(t + 0.24, (-4, 6 * s, 0)), (t + 0.44, (8, -2 * s, 5 * s)), (t + 0.60, (-6, 5 * s, 0)), (t + 0.78, (8, 17 * s, -9 * s))]
    hips_l[-3:] = [(2.76, (-0.05, 0.02, -0.115)), (2.92, (0.0, 0, -0.018)), (3.06, (0.01, 0, -0.045))]
    hips_r[-1:] = [(3.0, (0, 0, 2))]
    spine[-1:] = [(2.84, (5, 9, -8)), (3.04, (-1, -2, 2))]
    head[-1:] = [(2.88, (8, -10, 5)), (3.06, (-1, 2, 2))]

    def step_(t0, t1, a, b, high=0.09):
        return [(t0, (a, 0, 0)), ((t0 + t1) / 2, ((a + b) / 2, -0.03, high)), (t1, (b, 0, 0))]
    out, tap = 0.21, 0.17
    left = step_(0.42, 0.70, 0, tap, 0.07) + step_(0.84, 1.14, tap, -out) + step_(2.02, 2.30, -out, tap, 0.07) + step_(2.44, 2.72, tap, 0)
    right = step_(0.10, 0.36, 0, out) + step_(1.22, 1.50, out, -tap, 0.07) + step_(1.64, 1.94, -tap, out) + step_(2.80, 3.02, out, 0, 0.06)
    # The free hand: two swings low and wide, then up in the air for the second half.
    hand = [(0.14, (-0.42, 0.05, 0.78)), (0.40, (-0.12, -0.36, 1.00)), (0.56, (-0.24, -0.40, 0.96)), (0.74, (-0.58, -0.20, 1.10)), (0.90, (-0.50, -0.28, 1.02)), (1.18, (-0.60, -0.12, 1.32)), (1.34, (-0.55, -0.26, 1.20)),
            (1.54, (-0.14, -0.36, 1.04)), (1.72, (-0.46, -0.34, 1.24)), (1.94, (-0.55, -0.10, 1.60)), (2.10, (-0.36, -0.14, 1.68)), (2.28, (-0.58, -0.10, 1.54)), (2.46, (-0.38, -0.16, 1.68)), (2.66, (-0.58, -0.12, 1.50)),
            (2.84, (-0.50, -0.32, 1.10)), (3.04, (-0.36, -0.04, 0.75))]
    lamp = [(0.16, (0.38, -0.12, 0.76)), (0.40, (0.56, -0.24, 0.90)), (0.60, (0.48, -0.32, 0.88)), (0.76, (0.56, -0.20, 0.92)), (1.16, (0.44, -0.36, 0.94)), (1.36, (0.52, -0.30, 0.90)), (1.56, (0.60, -0.18, 1.04)),
            (1.96, (0.60, -0.22, 1.04)), (2.12, (0.54, -0.30, 0.95)), (2.32, (0.60, -0.20, 1.06)), (2.72, (0.52, -0.30, 0.92)), (2.98, (0.40, -0.22, 0.79))]
    heel = lambda t0, t1, t2: [(t0, (0, 0, 0)), (t1, (26, 0, 0)), (t2, (0, 0, 0))]
    return played('dance', {
        'hips.l': hips_l, 'hips.r': hips_r, 'spine.r': spine, 'head.r': head, 'leftFoot': left, 'rightFoot': right,
        'leftFoot.r': [(0.42, (0, 0, 0)), (0.70, (22, 0, 12)), (0.84, (22, 0, 12)), (1.10, (0, 0, -8)), (2.02, (0, 0, -8)), (2.30, (22, 0, 12)), (2.44, (22, 0, 12)), (2.70, (0, 0, 0))],
        'rightFoot.r': [(0.10, (0, 0, 0)), (0.36, (0, 0, 8)), (1.22, (0, 0, 8)), (1.50, (22, 0, -12)), (1.64, (22, 0, -12)), (1.90, (0, 0, 8)), (2.80, (0, 0, 8)), (3.02, (0, 0, 0))],
        'left.w': [(0.0, 0), (0.12, 1), (3.06, 1)], 'left.at': hand, 'right.w': [(0.0, 0), (0.12, 1), (3.06, 1)], 'right.at': lamp, 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.4, (-0.8, 0.3, -0.6)), (2.8, (-0.8, 0.3, -0.6))],
    })


def help_():
    """Up you get: down on one knee, a firm grip, and then the back and the legs do the lifting."""
    grip = (-0.13, -0.80, 0.34)
    return played('help', {
        'hips.l': [(0.14, (0.02, 0.02, -0.02)), (0.32, (0.02, -0.02, -0.22)), (0.50, (0.01, -0.06, -0.328)), (0.58, (0.01, -0.06, -0.318)), (0.84, (0, -0.09, -0.330)), (1.02, (0, -0.09, -0.330)), (1.14, (0, -0.05, -0.318)), (1.32, (0.01, 0.00, -0.230)), (1.62, (0.02, -0.01, -0.090)),
                   (1.80, (0.01, -0.02, -0.068)), (1.92, (0.01, 0.00, -0.060)), (2.04, (0.01, 0.03, -0.045)), (2.25, (0.01, 0, -0.022))],
        'hips.r': [(0.50, (8, 0, 8)), (1.02, (12, 0, 10)), (1.40, (6, 0, 2)), (1.62, (0, 0, -4)), (2.1, (0, 0, 0))],
        'spine.r': [(0.14, (-4, 0, 0)), (0.36, (20, 0, 4)), (0.54, (28, 0, 8)), (0.62, (25, 0, 8)), (0.84, (40, -5, 16)), (1.02, (40, -5, 16)), (1.16, (33, -2, 10)), (1.34, (22, 0, 2)), (1.60, (6, 0, -6)), (1.80, (-13, 0, -10)), (1.92, (-11, 0, -8)), (2.16, (4, 0, 0)), (2.36, (-1, 0, 0))],
        'head.r': [(0.12, (10, 0, 0)), (0.36, (10, 0, 0)), (0.60, (-10, 0, 0)), (0.86, (-26, 0, -8)), (1.04, (-26, 0, -8)), (1.14, (-8, 5, -6)), (1.36, (0, 6, 0)), (1.62, (6, 0, 4)), (1.84, (8, 0, 6)), (2.04, (12, 0, 2)), (2.18, (-4, 0, 2)), (2.36, (4, 0, 3))],
        'leftFoot': [(0.12, (0, 0, 0)), (0.26, (0, 0.24, 0.07)), (0.38, (0, 0.47, 0)), (1.30, (0, 0.47, 0)), (1.48, (0, 0.22, 0.09)), (1.62, (0, 0.0, 0))],
        'leftFoot.r': [(0.12, (0, 0, 0)), (0.26, (30, 0, 0)), (0.38, (52, 0, 0)), (0.50, (76, 0, 0)), (1.12, (76, 0, 0)), (1.30, (52, 0, 0)), (1.48, (24, 0, 0)), (1.61, (0, 0, 0))],
        'rightFoot': [(0.20, (0, 0, 0)), (0.32, (0.02, -0.18, 0.05)), (0.44, (0.03, -0.32, 0)), (1.86, (0.03, -0.32, 0)), (2.00, (0.02, -0.15, 0.05)), (2.14, (0, 0, 0))], 'rightFoot.r': [(1.84, (0, 0, 0)), (1.98, (14, 0, 0)), (2.13, (0, 0, 0))],
        'left.w': [(0.0, 0), (0.12, 1), (2.36, 1)], 'left.pole': [(0.0, (-0.55, 0.55, -0.62)), (0.5, (-0.9, 0.4, 0.0)), (1.2, (-0.9, 0.4, 0.0)), (1.8, (-0.7, 0.6, -0.4))],
        'left.at': [(0.14, (-0.34, 0.06, 0.74)), (0.46, (-0.42, -0.42, 0.62)), (0.62, (-0.38, -0.55, 0.60)), (0.84, grip), (0.92, (-0.13, -0.80, 0.31)), (1.04, (-0.13, -0.80, 0.33)), (1.16, (-0.13, -0.78, 0.37)), (1.34, (-0.14, -0.70, 0.55)),
                    (1.60, (-0.17, -0.54, 0.98)), (1.80, (-0.20, -0.38, 1.14)), (1.94, (-0.21, -0.40, 1.12)), (2.16, (-0.38, -0.32, 0.86)), (2.36, (-0.33, -0.03, 0.74))],
        'left.twist': [(0.5, 0), (0.86, 50), (1.9, 50), (2.2, 0)],
        'right.w': [(0.0, 0), (0.12, 1), (2.36, 1)], 'right.pole': [(0.4, (0.9, 0.5, -0.1)), (1.2, (0.9, 0.5, -0.1))],
        'right.at': [(0.16, (0.42, -0.16, 0.76)), (0.48, (0.56, -0.36, 0.66)), (0.84, (0.54, -0.44, 0.60)), (1.04, (0.54, -0.44, 0.60)), (1.30, (0.58, -0.18, 0.68)), (1.60, (0.54, 0.04, 0.82)), (1.84, (0.48, 0.12, 0.82)), (2.10, (0.41, -0.12, 0.77))],
    }, {'left': 'world', 'right': 'world'})


IDLE = SHUT = None
ONCE = {'use': use, 'wave': wave, 'fall': fall, 'beckon': beckon, 'point': point, 'shush': shush, 'cheer': cheer, 'dance': dance, 'help': help_, 'getup': getup,
        'closet_in': closet_in, 'closet_out': closet_out, 'search': search, 'pickup': pickup}
ROUND = {'idle': idle, 'walk': walk, 'run': run, 'sneak': sneak, 'crouch': crouch, 'scared': scared, 'downed': downed, 'hide_shiver': hide_shiver}
BASES = {'crouch': {'left': 'knee'}, 'downed': {'left': 'world', 'right': 'world'}, 'hide_shiver': {'left': 'head'}, 'scared': {'left': 'head'}}


def poses_of(name):
    global IDLE, SHUT
    if not REST:
        measure()
    if IDLE is None:
        IDLE = idle(0.0)
        SHUT = hide_shiver(0.0)
        shot = Frame(SHUT, BASES['hide_shiver'])       # closet_in thinks in the space of the spine, not of the head
        hand = shot.now['left.hand'][0]
        SHUT['left.at'] = REST['spine'] + shot.now['spine'][1].inverted() @ (hand - shot.now['spine'][0])
    return looped(name, ROUND[name], BASES.get(name, {})) if name in ROUND else ONCE[name]()


def gestures(stage):
    """All clips, for moves.py."""
    REST.clear()
    moves.FPS = bpy.context.scene.render.fps = FPS
    for name in FRAMES:
        stage.clip(name, poses_of(name))


# ---------------------------------------------------------------- pictures
def look(names, count=10):
    """A strip of pictures per clip: pictures/explorer-<clip>.png. Uses the scene that is open and the poses of this file."""
    scene, nodes = bpy.context.scene, moves._nodes()
    for node in nodes.values():
        node.animation_data_clear()
        node.location, node.rotation_euler, node.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    measure()
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)
    for m in [o for o in bpy.data.objects if o.type == 'MESH']:
        layer = m.data.color_attributes['Col']
        base = [next((n.inputs['Base Color'].default_value[:3] for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), (1, 1, 1)) for mat in m.data.materials]
        base = [(0.55, 0.32, 0.08) if mat.name == 'accent' else (1, 0.62, 0.2) if mat.name.startswith('glow') else (0.70, 0.38, 0.055) if mat.name == 'brass' else tuple(b) for mat, b in zip(m.data.materials, base)]
        which = {}
        for f in m.data.polygons:
            for v in f.vertices:
                which[v] = f.material_index
        for i, e in enumerate(layer.data):
            e.color = (*(a * b for a, b in zip(e.color[:3], base[which.get(i, 0)])), 1)
    floor = hotel_kit.box('floor', hotel_kit.material('floor', '#6d4038', 0.95), (9, 9, 0.02), (0, 0, -0.012))
    hotel_kit.paint(floor, lambda p, n: (0.10, 0.06, 0.055))
    grid = [hotel_kit.paint(hotel_kit.box('line', hotel_kit.material('line', '#a8705c', 0.95), (9, 0.014 if i % 4 == 0 else 0.006, 0.002), (0, i * 0.25, 0), (0, 0, r)), lambda p, n: (0.30, 0.17, 0.13)) for r in (0, 90) for i in range(-10, 11)]
    camera = bpy.data.objects.new('eye', bpy.data.cameras.new('eye'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light, shading.color_type, shading.show_shadows, shading.show_cavity, shading.shadow_intensity = 'STUDIO', 'VERTEX', True, True, 0.45
    shading.background_type, shading.background_color = 'VIEWPORT', (0.16, 0.15, 0.17)
    scene.display.render_aa = '5'
    scene.view_settings.view_transform = 'Standard'
    big = next((int(w[6:]) for w in sys.argv if w.startswith('--big=')), 0)
    turns = [float(x) for x in next((w[8:] for w in sys.argv if w.startswith('--turns=')), '35,-90').split(',')]
    os.makedirs(PICTURES, exist_ok=True)
    shot = os.path.join(PICTURES, 'explorer-tile.png')
    for name in names:
        poses, rows = poses_of(name), []
        wide = name in ('downed', 'getup', 'help', 'fall')
        middle = {'downed': Vector((0, -0.85, 0.45)), 'getup': Vector((0, -0.65, 0.85)), 'fall': Vector((0, -0.65, 0.85)), 'help': Vector((0, -0.25, 0.88))}.get(name, Vector((0, -0.05, 0.97)))
        tile = (230, 190) if wide else (150, 215)
        if big:
            tile = tuple(round(k * big / 100) for k in tile)
        scene.render.resolution_x, scene.render.resolution_y = tile
        camera.data.lens = 56 if wide else 70
        for turn in turns:
            a, b = math.radians(turn), math.radians(8)
            away = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
            camera.location = middle + away * (5.2 if wide else 4.4 if name not in ('cheer', 'dance') else 5.4)
            camera.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
            row = []
            for i in range(count):
                f = round(FRAMES[name] * i / (count - (0 if name in LOOPS else 1)))
                for key, node in nodes.items():
                    part = poses[f][1].get(key, {})
                    node.rotation_euler = [math.radians(x) for x in part.get('r', (0, 0, 0))]
                    node.location, node.scale = part.get('l', (0, 0, 0)), part.get('s', (1, 1, 1))
                for line in grid[:21]:
                    line.location.y = STRIDE.get(name, 0) * f / FRAMES[name] % 1.0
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
        kind = {5126: np.float32, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        out = np.frombuffer(self.bin, kind, a['count'] * wide, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], wide)
        return out / 32767 if kind is np.int16 else out

    def clips(self):
        out = {}
        for clip in self.doc['animations']:
            out[clip['name']] = {(self.nodes[c['target']['node']]['name'], c['target']['path']): (self.read(clip['samplers'][c['sampler']]['input'])[:, 0], self.read(clip['samplers'][c['sampler']]['output'])) for c in clip['channels']}
        return out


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


def check(path):
    glb = Glb(path)
    clips, good = glb.clips(), True

    def say(ok, text):
        nonlocal good
        good &= bool(ok)
        print('CHECK', 'ok  ' if ok else 'FAIL', text)
    say(set(clips) == set(FRAMES), 'clips: ' + ', '.join(clips))
    rest = {n['name']: {'translation': n.get('translation', [0, 0, 0]), 'rotation': n.get('rotation', [0, 0, 0, 1]), 'scale': n.get('scale', [1, 1, 1])} for n in glb.nodes}
    points = {n['name']: np.concatenate([glb.read(p['attributes']['POSITION']) for p in glb.doc['meshes'][n['mesh']]['primitives']]) for n in glb.nodes if 'mesh' in n}

    def state(clip, t):
        return {name: {p: value(clip[(name, p)], t, p) if (name, p) in clip else np.array(rest[name][p], float) for p in rest[name]} for name in rest}

    def matrices(s):
        done = {}

        def of(i):
            if i not in done:
                part = s[glb.nodes[i]['name']]
                x, y, z, w = part['rotation']
                m = np.eye(4)
                m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * part['scale']
                m[:3, 3] = part['translation']
                done[i] = of(glb.parent[i]) @ m if i in glb.parent else m
            return done[i]
        return {n['name']: of(i) for i, n in enumerate(glb.nodes)}
    long = lambda clip: max(float(t[-1]) for t, _ in clip.values())
    apart = lambda s, t: max((min(np.abs(s[n][p] - t[n][p]).max(), np.abs(s[n][p] + t[n][p]).max() if p == 'rotation' else 9), n) for n in s for p in s[n])
    first = {name: state(clip, 0) for name, clip in clips.items()}
    for name, clip in clips.items():
        seconds = FRAMES[name] / FPS
        say(abs(long(clip) - seconds) < 0.002, f'{name}: {long(clip):.3f} s')
        want = first[{'fall': 'downed', 'closet_in': 'hide_shiver'}.get(name, name if name in LOOPS else 'idle')]
        begin = first[{'getup': 'downed', 'closet_out': 'hide_shiver'}.get(name, name if name in LOOPS else 'idle')]
        one, two = apart(first[name], begin), apart(state(clip, seconds), want)
        say(one[0] < 0.025 and two[0] < 0.025, f'{name}: starts within {one[0]:.4f} ({one[1]}) and ends within {two[0]:.4f} ({two[1]}) of the clip next to it')
        lowest, fastest, last, slips = {}, (0, '', 0), None, []
        steps = FRAMES[name] * 2                      # also between the keys
        for f in range(steps + 1):
            t = seconds * f / steps
            m = matrices(state(clip, t))
            for part, p in points.items():
                y = float((p @ m[part][1, :3] + m[part][1, 3]).min()) + lifted(name, t)
                if y < lowest.get(part, (9, 0))[0]:
                    lowest[part] = (y, t)
            now = {}
            for part in ('leftFoot_mesh', 'rightFoot_mesh') if 'leftFoot_mesh' in points else ('leftLeg_mesh', 'rightLeg_mesh'):
                q = points[part] @ m[part][:3, :3].T + m[part][:3, 3]
                q[:, 2] += STRIDE.get(name, 0) * t / seconds
                now[part] = q
                if last is not None and name in STRIDE:
                    both = (q[:, 1] < 0.006) & (last[0][part][:, 1] < 0.006)
                    if both.any():
                        slips.append(float(np.abs(q[both] - last[0][part][both])[:, [0, 2]].max(1).min()) / (seconds / steps))
            if last is not None:
                for part in [k for k in ('leftForearm', 'rightForearm', 'lantern', 'head', 'leftShin', 'rightShin', 'skirt', 'body') if k in m]:
                    one, two = (x[part][:3, :3] / np.linalg.norm(x[part][:3, :3], axis=0) for x in (m, last[1]))
                    d = math.degrees(math.acos(np.clip((np.trace(one.T @ two) - 1) / 2, -1, 1))) * steps / FRAMES[name]
                    if d > fastest[0]:
                        fastest = (d, part, t)
            last = now, m
        low = min(lowest.items(), key=lambda kv: kv[1][0])
        say(low[1][0] > -0.03, f'{name}: lowest point {low[0]} {low[1][0] * 100:.1f} cm at {low[1][1]:.2f} s; fastest turn {fastest[0]:.0f} deg/frame ({fastest[1]} at {fastest[2]:.2f})'
            + (f'; feet on the floor slide {np.mean(slips):.2f} m/s on average, {max(slips):.2f} at worst, of {STRIDE[name] / seconds:.1f} m/s' if slips else ''))
    print('CHECK', 'ALL GOOD' if good else 'SOMETHING FAILED')


# ---------------------------------------------------------------- build
def drop_resting(path):
    """Takes out the tracks of parts that stay in their resting pose for a whole clip."""
    data = open(path, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    glb, rest = Glb(path), {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}
    gone = 0
    for clip in glb.doc['animations']:
        kept = []
        for c in clip['channels']:
            node, way = glb.nodes[c['target']['node']], c['target']['path']
            values, still = glb.read(clip['samplers'][c['sampler']]['output']), np.array(node.get(way, rest[way]))
            off = np.abs(values - still).max()
            if way == 'rotation':
                off = min(off, np.abs(values + still).max())
            if off > 2e-4:
                kept.append(c)
        gone += len(clip['channels']) - len(kept)
        clip['samplers'] = [clip['samplers'][c['sampler']] for c in kept]
        clip['channels'] = [{**c, 'sampler': i} for i, c in enumerate(kept)]
    text = json.dumps(glb.doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 20 + len(text) + len(data) - 20 - size) + struct.pack('<I4s', len(text), b'JSON') + text + data[20 + size:])
    print(f'DROPPED {gone} tracks of resting parts')


def shorten(path):
    """Writes the numbers of the description with six digits instead of seventeen."""
    data = open(path, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + size])
    for a in doc['accessors']:
        for key in ('min', 'max'):
            if key in a:
                a[key] = [round(x, 6) for x in a[key]]
        if a.get('byteOffset') == 0:
            del a['byteOffset']
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, len(text) + len(data) - size) + struct.pack('<I4s', len(text), b'JSON') + text + data[20 + size:])
    print(f'SHORTENED to {os.path.getsize(path) // 1024} KB')


def build():
    import runpy

    plain = hotel_kit._render
    hotel_kit.PREVIEWS, hotel_kit.KEEP_STILL = PICTURES, True
    hotel_kit._render = lambda name, views, size: plain('explorer-views', views, 360)
    runpy.run_path(os.path.join(HERE, 'explorer.py'), run_name='__main__')
    slimmed(os.path.join(hotel_kit.MODELS, 'explorer.glb'))


def slimmed(path):
    """The last steps, on the exported file. `-- slim` does only these, when a slow computer was stopped before them."""
    from drape import drape
    from slim_glb import slim
    if any('targets' in p for m in Glb(path).doc['meshes'] for p in m['primitives']):
        check(path)                                   # slim and draped already
        return
    drop_resting(path)
    fine, trembling = (0.0034, 0.0018), (0.0026, 0.0013)
    slim(path, turn_limit=0.0074, move_limit=0.0040, small_colors=True, slack={'lantern': 2.2, 'skirt': 3.0, 'body': 2.5, 'head': 1.3},
         limits={'walk': fine, 'run': fine, 'sneak': fine, 'idle': fine, 'crouch': fine, 'downed': fine, 'scared': trembling, 'hide_shiver': trembling})
    shorten(path)
    drape(path, report=True)                          # the coat gives way where a leg would come through it
    check(path)


if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if words and words[0] == 'look':
        bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'scenes', 'explorer.blend'))
        names = words[1].split(',') if len(words) > 1 and words[1] != 'all' else list(FRAMES)
        look(names, count=int(words[2]) if len(words) > 2 and words[2].isdigit() else 10)
    elif words and words[0] == 'slim':
        slimmed(os.path.join(hotel_kit.MODELS, 'explorer.glb'))
    elif words and words[0] == 'check':
        check(words[1] if len(words) > 1 else os.path.join(hotel_kit.MODELS, 'explorer.glb'))
    else:
        build()
