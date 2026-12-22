"""Animations for the hotel's creatures. `animate(name)` runs just before a model is exported.

Every clip is an NLA track, one after another on the timeline: open blender/scenes/<name>.blend and press Space.
Angles are in degrees. The models face -Y, so for a limb that hangs down, a NEGATIVE x swings it forward;
for anything that stands up from its hinge (spine, head), a POSITIVE x leans it forward.
"""
import math

import bpy
from mathutils import Vector

FPS = 30
TAU = math.tau
sin, cos = math.sin, math.cos


def _nodes():
    return {o.name: o for o in bpy.data.objects if o.type == 'EMPTY'}


def _world(node):
    at = Vector(node.location)
    while node.parent:
        node = node.parent
        at += Vector(node.location)
    return at


def _wrap(name, at, children, parent=None):
    """Adds a node above existing ones without moving them, so the whole body can lean and bob as one."""
    node = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(node)
    places = [(child, _world(child)) for child in children]
    node.location = Vector(at) - (_world(parent) if parent else Vector())
    node.parent = parent
    for child, spot in places:
        child.parent = node
        child.location = spot - Vector(at)
    return node


def _biped(waist=0.0):
    """root > pelvis > (legs, spine > (body, head, arms)). The spine bends `waist` metres above the hips."""
    n = _nodes()
    hips = (_world(n['leftLeg']) + _world(n['rightLeg'])) / 2
    hips.x = 0
    root = _wrap('root', (0, 0, 0), [n[k] for k in ('body', 'head', 'leftArm', 'rightArm', 'leftLeg', 'rightLeg') if n[k].parent is None or n[k].parent.name == 'body'])
    pelvis = _wrap('pelvis', hips, [n['leftLeg'], n['rightLeg']], root)
    spine = _wrap('spine', hips + Vector((0, 0, waist)), [n['body']], pelvis)
    for k in ('head', 'leftArm', 'rightArm'):
        spot = _world(n[k])
        n[k].parent = spine
        n[k].location = spot - _world(spine)


class Stage:
    """Lays clips end to end on the timeline."""

    def __init__(self):
        self.nodes = _nodes()
        # Outside its clips Blender resets an animated location to zero, so the resting place goes into the delta.
        for node in self.nodes.values():
            node.delta_location = node.location
            node.location = (0, 0, 0)
        self.frame = 1
        scene = bpy.context.scene
        scene.render.fps = FPS
        scene.frame_start = 1

    def clip(self, name, poses):
        """`poses` is [(seconds, {node: {'r': (x, y, z), 'l': (x, y, z), 's': (x, y, z)}})]. Missing parts are at rest."""
        used = {k for _, pose in poses for k in pose if k in self.nodes}
        length = poses[-1][0]
        for key in used:
            node = self.nodes[key]
            data = node.animation_data_create()
            data.action = bpy.data.actions.new(f'{name}.{key}')
            for seconds, pose in poses:
                part = pose.get(key, {})
                node.rotation_euler = [math.radians(a) for a in part.get('r', (0, 0, 0))]
                node.location = part.get('l', (0, 0, 0))
                node.scale = part.get('s', (1, 1, 1))
                for channel in ('rotation_euler', 'location', 'scale'):
                    node.keyframe_insert(channel, frame=self.frame + seconds * FPS)
            action, slot = data.action, data.action_slot
            track = data.nla_tracks.new()
            track.name = name
            strip = track.strips.new(name, int(self.frame), action)
            if slot:
                strip.action_slot = slot
            strip.extrapolation = 'NOTHING'
            data.action = None
            node.rotation_euler, node.location, node.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        scene = bpy.context.scene
        scene.timeline_markers.new(name, frame=int(self.frame))
        scene.frame_end = int(self.frame + length * FPS)
        self.frame = scene.frame_end + 10

    def loop(self, name, seconds, pose, keys=16):
        """A clip that repeats without a seam. `pose(a)` gets an angle from 0 to a full turn."""
        self.clip(name, [(seconds * i / keys, pose(TAU * i / keys)) for i in range(keys + 1)])


def _legs(a, swing, bend, base=0.0, crouch=0.0):
    """Both legs of a walk or run. The knee folds while its leg travels forward and straightens to land."""
    def leg(angle):
        fold = max(0.0, cos(angle + 0.35)) ** 1.4
        return -base - swing * sin(angle), crouch + 8 + bend * fold
    left, right = leg(a), leg(a + math.pi)
    return {'leftLeg': {'r': (left[0], 0, 0)}, 'leftShin': {'r': (left[1], 0, 0)},
            'rightLeg': {'r': (right[0], 0, 0)}, 'rightShin': {'r': (right[1], 0, 0)}}


# ---------------------------------------------------------------- the keyhole runner (Seek)
def seek(s):
    def run(a):
        w = sin(a)
        return {
            **_legs(a, 58, 98, base=14, crouch=6),
            'pelvis': {'l': (0, 0, -0.07 - 0.07 * cos(2 * a)), 'r': (0, 0, 9 * w)},
            'spine': {'r': (36 + 5 * cos(2 * a), 5 * w, -19 * w)},
            'head': {'r': (-24 - 5 * cos(2 * a + 0.6), 9 * sin(a + 0.5), 12 * w)},
            'leftArm': {'r': (-40 + 66 * w, 17, 0)}, 'leftForearm': {'r': (-48 - 26 * w, 0, 0)},
            'rightArm': {'r': (-40 - 66 * w, -17, 0)}, 'rightForearm': {'r': (-48 + 26 * w, 0, 0)},
        }
    s.loop('run', 0.5, run)

    def reach(a):
        w = sin(a)
        return {
            **run(a), 'spine': {'r': (46 + 5 * cos(2 * a), 4 * w, -11 * w)}, 'head': {'r': (-40 - 6 * cos(2 * a + 0.6), 13 * sin(a + 0.5), 9 * w)},
            'leftArm': {'r': (-126 + 17 * w, 9, 0)}, 'leftForearm': {'r': (-20 - 20 * w, 0, 0)},
            'rightArm': {'r': (-126 - 17 * w, -9, 0)}, 'rightForearm': {'r': (-20 + 20 * w, 0, 0)},
        }
    s.loop('reach', 0.5, reach)

    crouched = {
        'pelvis': {'l': (0, 0.1, -0.5)}, 'spine': {'r': (62, 0, 0)},
        'leftLeg': {'r': (-78, 8, 0)}, 'leftShin': {'r': (112, 0, 0)}, 'rightLeg': {'r': (-62, -10, 0)}, 'rightShin': {'r': (104, 0, 0)},
        'leftArm': {'r': (-66, 26, 0)}, 'leftForearm': {'r': (-14, 0, 0)}, 'rightArm': {'r': (-60, -24, 0)}, 'rightForearm': {'r': (-20, 0, 0)},
    }

    def with_(**more):
        return {**crouched, **more}
    s.clip('rise', [
        (0.00, with_(root={'s': (1.9, 1.9, 0.015)}, head={'r': (70, 0, 0)})),
        (0.35, with_(root={'s': (1.6, 1.8, 0.03)}, head={'r': (70, 0, 0)})),
        # One hand comes up out of the puddle, feels for the floor and pulls.
        (0.70, with_(root={'s': (1.35, 1.3, 0.22)}, head={'r': (62, 0, 0)}, rightArm={'r': (-168, -14, 0)}, rightForearm={'r': (-8, 0, 0)})),
        (0.95, with_(root={'s': (1.2, 1.2, 0.42)}, head={'r': (56, 12, 0)}, rightArm={'r': (-84, -20, 0)}, rightForearm={'r': (-4, 0, 0)}, leftArm={'r': (-150, 18, 0)})),
        (1.25, with_(root={'s': (1.08, 1.08, 0.74)}, head={'r': (48, -8, 0)}, leftArm={'r': (-70, 24, 0)})),
        (1.55, with_(head={'r': (40, 0, 0)})),
        # Perfectly still. Then the head snaps up and finds you.
        (1.95, with_(head={'r': (40, 0, 0)})),
        (2.03, with_(head={'r': (-52, 16, 10)})),
        (2.25, with_(head={'r': (-50, 20, 12)}, pelvis={'l': (0, 0.2, -0.62)})),
        (2.40, run(0.0)),
    ])
    s.clip('grab', [
        (0.00, run(1.2)),
        (0.12, {'spine': {'r': (-14, 0, 0)}, 'head': {'r': (-22, 0, 0)}, 'leftArm': {'r': (-128, 46, 0)}, 'rightArm': {'r': (-140, -40, 0)}, 'leftForearm': {'r': (-46, 0, 0)}, 'rightForearm': {'r': (-38, 0, 0)}}),
        (0.26, {'spine': {'r': (30, 0, 0)}, 'head': {'r': (-24, 10, 0)}, 'leftArm': {'r': (-104, 14, 0)}, 'rightArm': {'r': (-112, -12, 0)}, 'leftForearm': {'r': (-16, 0, 0)}, 'rightForearm': {'r': (-12, 0, 0)}}),
        (0.40, {'spine': {'r': (34, 0, 6)}, 'head': {'r': (-30, -22, 0)}, 'leftArm': {'r': (-96, 6, 0)}, 'rightArm': {'r': (-106, -6, 0)}, 'leftForearm': {'r': (-58, 0, 0)}, 'rightForearm': {'r': (-50, 0, 0)}}),
        (0.90, {'spine': {'r': (40, 0, -4)}, 'head': {'r': (-34, 26, 0)}, 'leftArm': {'r': (-92, 2, 0)}, 'rightArm': {'r': (-100, -2, 0)}, 'leftForearm': {'r': (-74, 0, 0)}, 'rightForearm': {'r': (-68, 0, 0)}}),
    ])


    # The crucifix: it is thrown back, fights for its footing and is dragged down into its own puddle.
    s.clip('banish', [
        (0.00, run(0.6)),
        (0.12, {'spine': {'r': (-24, 0, 14)}, 'head': {'r': (-34, 18, 0)}, 'leftArm': {'r': (-96, -30, 0)}, 'rightArm': {'r': (-60, 34, 0)}, 'leftForearm': {'r': (-70, 0, 0)}, 'rightForearm': {'r': (-84, 0, 0)}, 'leftLeg': {'r': (-30, 0, 0)}, 'leftShin': {'r': (50, 0, 0)}}),
        (0.30, {'spine': {'r': (-30, 0, -16)}, 'head': {'r': (-40, -26, 0)}, 'leftArm': {'r': (-150, 20, 0)}, 'rightArm': {'r': (-140, -24, 0)}, 'leftForearm': {'r': (-50, 0, 0)}, 'rightForearm': {'r': (-40, 0, 0)}}),
        (0.48, with_(root={'s': (1.05, 1.05, 0.86)}, head={'r': (-30, 24, 0)}, leftArm={'r': (-150, 24, 0)})),
        (0.66, with_(root={'s': (1.15, 1.15, 0.6)}, head={'r': (-10, -20, 0)}, rightArm={'r': (-160, -20, 0)}, leftArm={'r': (-120, 30, 0)})),
        (0.84, with_(root={'s': (1.35, 1.3, 0.3)}, head={'r': (40, 14, 0)}, rightArm={'r': (-172, -10, 0)}, rightForearm={'r': (-6, 0, 0)})),
        (1.02, with_(root={'s': (1.6, 1.6, 0.08)}, head={'r': (66, 0, 0)}, rightArm={'r': (-160, -10, 0)})),
        (1.20, with_(root={'s': (0.3, 0.3, 0.01)}, head={'r': (70, 0, 0)})),
    ])


# ---------------------------------------------------------------- the gramophone butler (Figure)
def figure(s):
    def prowl(a, lean=28, reach=40, swing=34, drop=0.10):
        w = sin(a)
        return {
            **_legs(a, swing, 44, base=24, crouch=26),
            # The weight rolls from one long arm to the other, like something that learned to walk by watching apes.
            'pelvis': {'l': (0.09 * w, 0, -drop - 0.05 * cos(2 * a)), 'r': (0, 7 * w, 8 * w)},
            'spine': {'r': (lean + 4 * cos(2 * a), -9 * w, -15 * w)},
            'head': {'r': (-lean * 0.75 + 5 * cos(2 * a + 0.8), 10 * sin(a + 0.7), 16 * sin(a + 0.4))},
            'leftArm': {'r': (-lean - 6 + reach * w, 11, 0)}, 'leftForearm': {'r': (-20 - 15 * sin(a + 0.6), 0, 0)},
            'rightArm': {'r': (-lean - 6 - reach * w, -11, 0)}, 'rightForearm': {'r': (-20 + 15 * sin(a + 0.6), 0, 0)},
        }
    s.loop('prowl', 1.0, prowl)
    s.loop('charge', 0.62, lambda a: prowl(a, lean=44, reach=54, swing=46, drop=0.16))

    stand = {
        **_legs(math.pi / 2, 7, 0, base=16, crouch=16), 'pelvis': {'l': (0, 0, -0.07)}, 'spine': {'r': (22, 0, 0)},
        'leftArm': {'r': (-26, 9, 0)}, 'rightArm': {'r': (-26, -9, 0)}, 'leftForearm': {'r': (-14, 0, 0)}, 'rightForearm': {'r': (-14, 0, 0)},
    }

    def hear(head, spine=(22, 0, 0), **more):
        return {**stand, 'head': {'r': head}, 'spine': {'r': spine}, **more}
    s.clip('listen', [
        (0.00, prowl(0.0)),
        (0.35, hear((-16, 0, 0))),
        (0.75, hear((-12, 24, -46), (22, 0, -12))),
        (1.30, hear((-14, 28, -52), (22, 0, -13))),
        (1.42, hear((-12, -14, 30), (24, 0, 8))),  # a sound: the horn whips round
        (1.95, hear((-6, -20, 38), (28, 0, 12), rightArm={'r': (-70, -16, 0)}, rightForearm={'r': (-62, 0, 0)})),
        (2.40, prowl(0.0)),
    ])
    s.clip('grab', [
        (0.00, hear((-20, 0, 0))),
        (0.14, hear((-38, 0, 0), (-8, 0, 0), leftArm={'r': (-132, 52, 0)}, rightArm={'r': (-126, -56, 0)}, leftForearm={'r': (-40, 0, 0)}, rightForearm={'r': (-44, 0, 0)})),
        (0.28, hear((-12, 0, 0), (34, 0, 0), leftArm={'r': (-100, 16, 0)}, rightArm={'r': (-96, -18, 0)}, leftForearm={'r': (-22, 0, 0)}, rightForearm={'r': (-26, 0, 0)})),
        (0.42, hear((-20, 16, 0), (38, 0, 8), leftArm={'r': (-92, 4, 0)}, rightArm={'r': (-90, -4, 0)}, leftForearm={'r': (-70, 0, 0)}, rightForearm={'r': (-66, 0, 0)})),
        (0.56, hear((-14, -18, 0), (40, 0, -8), leftArm={'r': (-90, 2, 0)}, rightArm={'r': (-88, -2, 0)}, leftForearm={'r': (-82, 0, 0)}, rightForearm={'r': (-78, 0, 0)})),
        (0.90, hear((-20, 20, 0), (42, 0, 6), leftArm={'r': (-88, 0, 0)}, rightArm={'r': (-86, 0, 0)}, leftForearm={'r': (-88, 0, 0)}, rightForearm={'r': (-84, 0, 0)})),
    ])


    # The crucifix does not end it, but it staggers, clutching its horn, before it can listen again.
    def hurt(spine, head, wobble):
        return {
            **stand, 'pelvis': {'l': (0.05 * wobble, 0.12, -0.2), 'r': (0, 4 * wobble, 0)}, 'spine': {'r': spine}, 'head': {'r': head},
            **_legs(math.pi / 2, 12, 0, base=30, crouch=44),
            'leftArm': {'r': (-128, 22 + 4 * wobble, 0)}, 'leftForearm': {'r': (-66, 0, 0)}, 'rightArm': {'r': (-124, -22 + 4 * wobble, 0)}, 'rightForearm': {'r': (-70, 0, 0)},
        }
    s.clip('banish', [
        (0.00, hear((-20, 0, 0))),
        (0.14, hear((-46, 0, 10), (-16, 0, 10), leftArm={'r': (-70, 44, 0)}, rightArm={'r': (-64, -48, 0)})),
        (0.40, hurt((30, 0, 6), (18, 14, 0), 1)), (0.62, hurt((36, 0, -8), (24, -16, 0), -1)), (0.84, hurt((32, 0, 7), (18, 15, 0), 1)),
        (1.06, hurt((38, 0, -6), (26, -12, 0), -1)), (1.30, hurt((40, 0, 3), (28, 8, 0), 0.5)), (1.70, hurt((34, 0, 0), (16, 0, 0), 0)),
        (2.05, hear((-10, 12, -24))), (2.40, prowl(0.0)),
    ])


# ---------------------------------------------------------------- the flying masks (Rush and Ambush)
def _mask(s, spin, chatter, shake):
    s.loop('fly', 2.0, lambda a: {
        'root': {'l': (0.05 * sin(3 * a), 0, 0.06 * sin(5 * a)), 'r': (4 * sin(4 * a), shake * sin(5 * a), shake * 0.8 * sin(3 * a))},
        'jaw': {'r': (15 + 12 * sin(chatter * a) + 5 * sin(3 * a), 0, 2.5 * sin(7 * a))},
        'shards': {'r': (0, math.degrees(a) * spin, 0)},
    }, keys=60)

    def scream(jaw, tilt, turn, roll, push=0.0):
        return {'root': {'r': (tilt, roll, turn), 'l': (0, -push, 0)}, 'jaw': {'r': (jaw, 0, 0)}, 'shards': {'r': (0, roll * 4, 0), 's': (1 + push, 1, 1 + push)}}
    s.clip('scream', [
        (0.00, scream(4, 16, 0, 0)), (0.10, scream(2, 20, 0, -8)), (0.22, scream(34, -14, 0, 6, 0.3)),
        (0.30, scream(38, -10, 9, -7, 0.3)), (0.38, scream(33, -12, -9, 8, 0.34)), (0.46, scream(39, -9, 8, -8, 0.34)),
        (0.56, scream(35, -12, -7, 7, 0.38)), (0.68, scream(40, -8, 6, -6, 0.4)), (0.90, scream(30, -10, 0, 4, 0.4)),
    ])


    def crush(size, jaw, turn, roll, flare):
        return {'root': {'r': (-10, roll, turn), 's': (size, size, size)}, 'jaw': {'r': (jaw, 0, 0)}, 'shards': {'r': (0, spin * flare * 260, 0), 's': (1 + flare * 0.5, 1, 1 + flare * 0.5)}}
    s.clip('banish', [
        (0.00, crush(1, 14, 0, 0, 0)), (0.10, crush(1.18, 40, 10, -12, 0.3)), (0.20, crush(1.1, 36, -14, 14, 0.5)), (0.30, crush(1.22, 42, 14, -16, 0.7)),
        (0.40, crush(1.12, 38, -12, 18, 0.9)), (0.52, crush(1.26, 44, 8, -10, 1.2)), (0.66, crush(0.9, 40, 0, 60, 1.5)),
        (0.80, crush(0.45, 30, 0, 190, 1.8)), (0.92, crush(0.12, 20, 0, 330, 2.0)), (1.00, crush(0.01, 10, 0, 380, 2.0)),
    ])


def rush(s):
    _mask(s, 1, 12, 5)


def ambush(s):
    _mask(s, -1, 17, 9)


# ---------------------------------------------------------------- the whispering knot (Screech)
def screech(s):
    def limbs(size, a, flare=0.0):
        def sway(i):
            i = max(1, i)  # 0 and 1 are the two strands of the stalk and must stay together
            return {'r': (size * sin(a + i * 1.7) - flare, size * 0.8 * sin(2 * a + i * 2.4), size * 0.9 * cos(a + i))}
        return {f'tendril_{i}': sway(i) for i in range(8)}
    s.loop('whisper', 2.4, lambda a: {
        **limbs(13, a), 'root': {'l': (0, 0, 0.04 * sin(a)), 'r': (0, 9 * sin(a + 0.6), 0)},
        'head': {'r': (3 * sin(2 * a), 0, 7 * sin(a))}, 'jaw': {'r': (7 + 5 * sin(3 * a) + 3 * sin(5 * a), 0, 0)},
    }, keys=24)

    def bite(jaw, flare, tilt, roll, push):
        return {**limbs(16, flare * 0.2, flare), 'root': {'r': (tilt, roll, 0), 'l': (0, -push, 0)}, 'jaw': {'r': (jaw, 0, 0)}}
    s.clip('bite', [
        (0.00, bite(4, 0, 12, 0, 0)), (0.12, bite(46, 34, -20, -12, 0.05)), (0.24, bite(50, 44, -14, 10, 0.18)),
        (0.31, bite(0, 20, 8, 6, 0.24)), (0.42, bite(44, 40, -12, -14, 0.2)), (0.50, bite(0, 18, 8, -8, 0.26)),
        (0.62, bite(48, 42, -14, 12, 0.24)), (0.70, bite(2, 18, 6, 8, 0.28)), (0.90, bite(30, 30, -6, 0, 0.26)),
    ])


    def shy(size, up, tilt, roll, flare, jaw):
        return {**limbs(10, flare * 0.3, flare), 'root': {'r': (tilt, roll, 0), 'l': (0, 0.25 * up, up), 's': (size, size, size)}, 'jaw': {'r': (jaw, 0, 0)}}
    s.clip('flee', [
        (0.00, shy(1, 0, 0, 0, 0, 7)), (0.08, shy(1.12, 0, -26, 0, 50, 34)), (0.20, shy(1.02, 0.03, -30, 9, 40, 26)),
        (0.30, shy(0.92, -0.08, 10, -10, -40, 2)), (0.42, shy(0.7, 0.45, 26, 60, -70, 0)), (0.55, shy(0.05, 1.3, 40, 170, -80, 0)),
    ])


# ---------------------------------------------------------------- the chandelier of eyes
def eyes(s):
    # The game turns the eyeballs themselves, so that they follow the player.
    s.loop('hang', 5.0, lambda a: {'root': {'r': (2.4 * sin(2 * a + 1), 4.5 * sin(a), 5 * sin(a + 2)), 'l': (0, 0, 0.03 * sin(2 * a))}}, keys=20)


    def hung(up, roll, tilt, turn=0.0, size=(1, 1, 1)):
        return {'root': {'l': (0, 0, up), 'r': (tilt, roll, turn), 's': size}}
    # It comes down on its chain, jerks to a stop and swings itself quiet.
    s.clip('descend', [
        (0.00, hung(2.6, 0, 0, -70, (0.7, 0.7, 0.7))), (0.45, hung(0.5, 3, 4, -20)), (0.58, hung(-0.24, -4, -6, 0)), (0.74, hung(0.1, 9, 5, 6)),
        (0.95, hung(-0.05, -9, -3, -4)), (1.20, hung(0.03, 7, 2, 3)), (1.50, hung(0, -4, -1, -1)), (1.80, hung(0, 0, 2.4 * sin(1), 5 * sin(2))),
    ])
    # The chain snaps.
    s.clip('banish', [
        (0.00, hung(0, 0, 0)), (0.08, hung(0.05, 14, -8, 12)), (0.18, hung(-0.04, -16, 9, -14)), (0.28, hung(0.05, 17, -9, 15)), (0.38, hung(-0.03, -14, 8, -10)),
        (0.48, hung(0, 10, 0, 8)), (0.74, hung(-1.15, 22, 14, 16)), (0.80, hung(-1.2, 30, 18, 20, (1.12, 1.12, 0.6))), (0.90, hung(-1.02, 34, 16, 24, (0.9, 0.9, 0.9))),
        (1.10, hung(-1.25, 48, 20, 30, (0.02, 0.02, 0.02))),
    ])


# ---------------------------------------------------------------- the other players
def explorer(s):
    def lamp(arm, sway=0.0):
        """The lantern arm, with the lantern hanging straight down whatever the arm and back do."""
        return lambda lean: {'rightArm': {'r': (arm, -5, 0)}, 'lantern': {'r': (-arm - lean + sway, 5, 0)}}
    s.loop('idle', 3.2, lambda a: {
        'spine': {'r': (1.2 * sin(a), 0, 2 * sin(a))}, 'head': {'r': (1.5 * sin(a + 1), 2.5 * sin(a), 7 * sin(a + 0.4))},
        'leftArm': {'r': (3 * sin(a), 5, 0)}, **lamp(-22 + 1.5 * sin(a), 3 * sin(a + 1))(0), 'pelvis': {'l': (0, 0, -0.008 * (1 + sin(2 * a)))},
    })

    def go(swing, lean, bob, arm):
        def pose(a):
            w = sin(a)
            return {
                'leftLeg': {'r': (-swing * w, 0, 0)}, 'rightLeg': {'r': (swing * w, 0, 0)},
                'pelvis': {'l': (0, 0, -bob * cos(2 * a)), 'r': (0, 3 * w, 6 * w)}, 'spine': {'r': (lean, -4 * w, -10 * w)},
                'head': {'r': (-lean * 0.8 + 2 * cos(2 * a), 3 * w, 6 * w)}, 'leftArm': {'r': (arm * w - lean, 9, 0)},
                **lamp(-34 - 9 * w, 9 * sin(a + 0.8))(lean),
            }
        return pose
    s.loop('walk', 0.62, go(30, 5, 0.022, 30))
    s.loop('run', 0.46, go(46, 13, 0.045, 52))
    s.loop('sneak', 0.9, lambda a: {
        **go(24, 30, 0.012, 14)(a), 'pelvis': {'l': (0, 0.05, -0.05), 'r': (0, 5 * sin(a), 5 * sin(a))},
    })


    # Waiting: low and still in the library, or pressed small while something is coming down the hall.
    s.loop('crouch', 2.6, lambda a: {
        'pelvis': {'l': (0, 0.05, -0.05 - 0.006 * sin(2 * a))}, 'spine': {'r': (27 + 1.5 * sin(2 * a), 0, 3 * sin(a))}, 'head': {'r': (-23, 3 * sin(a), 20 * sin(a + 0.4))},
        'leftLeg': {'r': (-12, 0, 0)}, 'rightLeg': {'r': (9, 0, 0)}, 'leftArm': {'r': (-38 + 2 * sin(a), 7, 0)}, **lamp(-44, 3 * sin(a + 1))(27),
    })

    def fright(a):
        shiver = 1.3 * sin(9 * a)
        return {
            'pelvis': {'l': (0, 0.03, -0.03), 'r': (0, shiver * 0.5, 0)}, 'spine': {'r': (15 + shiver, 0, 13 * sin(a))},
            'head': {'r': (-6, 0, 34 * max(-0.8, min(0.8, 1.5 * sin(a + 0.4))))}, 'leftLeg': {'r': (-7, 3, 0)}, 'rightLeg': {'r': (6, -3, 0)},
            'leftArm': {'r': (-98 + shiver, 24, 0)}, **lamp(-74 + 2 * sin(a), 6 * sin(3 * a))(15),
        }
    s.loop('scared', 1.9, fright, keys=38)

    # Reaching for a door, a key or a book.
    s.clip('use', [
        (0.00, {**lamp(-22)(0)}),
        (0.16, {'leftArm': {'r': (-92, 6, 0)}, 'spine': {'r': (9, 0, 14)}, 'head': {'r': (4, 0, -10)}, 'leftLeg': {'r': (-14, 0, 0)}, 'rightLeg': {'r': (10, 0, 0)}, **lamp(-18)(9)}),
        (0.32, {'leftArm': {'r': (-104, 2, 0)}, 'spine': {'r': (15, 0, 20)}, 'head': {'r': (2, 0, -16)}, 'leftLeg': {'r': (-17, 0, 0)}, 'rightLeg': {'r': (12, 0, 0)}, **lamp(-14)(15)}),
        (0.60, {**lamp(-22)(0)}),
    ])

    def hello(tip, roll=0.0):
        return {'leftArm': {'r': (-172, -tip, 0)}, 'spine': {'r': (-3, -4, 5)}, 'head': {'r': (-6, 7 + roll, 0)}, **lamp(-24, roll)(-3)}
    s.clip('wave', [
        (0.00, {**lamp(-22)(0)}), (0.22, hello(12)), (0.38, hello(44, 3)), (0.54, hello(10, -2)), (0.70, hello(46, 3)), (0.86, hello(10, -2)), (1.02, hello(42, 2)),
        (1.35, {**lamp(-22)(0)}),
    ])

    # Down: knocked back, knees gone, face first onto the carpet. The game keeps the last picture until they get up.
    s.clip('fall', [
        (0.00, {**lamp(-22)(0)}),
        (0.12, {'spine': {'r': (-20, 0, 8)}, 'head': {'r': (-24, 0, 0)}, 'leftArm': {'r': (-70, 46, 0)}, 'rightArm': {'r': (-64, -40, 0)}, 'lantern': {'r': (70, 40, 0)}, 'leftLeg': {'r': (-16, 0, 0)}}),
        (0.38, {'root': {'r': (14, 0, 0)}, 'pelvis': {'l': (0, 0.06, -0.12)}, 'spine': {'r': (26, 6, 10)}, 'head': {'r': (24, 0, 0)}, 'leftArm': {'r': (-20, 14, 0)}, 'rightArm': {'r': (-30, -20, 0)}, 'lantern': {'r': (-20, 0, 0)}, 'leftLeg': {'r': (22, 0, 0)}, 'rightLeg': {'r': (30, 0, 0)}}),
        (0.70, {'root': {'r': (80, 0, 6), 'l': (0, 0, 0.17)}, 'spine': {'r': (8, 0, 0)}, 'head': {'r': (-14, 16, 0)}, 'leftArm': {'r': (-128, -18, 0)}, 'rightArm': {'r': (-104, 30, 0)}, 'lantern': {'r': (10, 0, 0)}, 'leftLeg': {'r': (6, 7, 0)}, 'rightLeg': {'r': (-4, -5, 0)}}),
        (0.80, {'root': {'r': (84, 0, 7), 'l': (0, 0, 0.21)}, 'spine': {'r': (-3, 0, 0)}, 'head': {'r': (-10, 30, 0)}, 'leftArm': {'r': (-138, -24, 0)}, 'rightArm': {'r': (-112, 36, 0)}, 'lantern': {'r': (12, 0, 0)}, 'leftLeg': {'r': (3, 9, 0)}, 'rightLeg': {'r': (-6, -8, 0)}}),
        (1.00, {'root': {'r': (88, 0, 7), 'l': (0, 0, 0.18)}, 'spine': {'r': (2, 0, 0)}, 'head': {'r': (-4, 44, 0)}, 'leftArm': {'r': (-142, -26, 0)}, 'rightArm': {'r': (-116, 38, 0)}, 'lantern': {'r': (14, 0, 0)}, 'leftLeg': {'r': (0, 9, 0)}, 'rightLeg': {'r': (-2, -8, 0)}}),
    ])


CREATURES = {
    'latchkey': (seek, 'biped'), 'figure': (figure, 'biped'), 'explorer': (explorer, 'biped'),
    'rosace': (rush, 'float'), 'girandole': (ambush, 'float'), 'latchling': (screech, 'float'), 'eyes': (eyes, 'float'),
}


def animate(name):
    """Returns the names of the clips it made, or an empty list for a model without animations."""
    if name not in CREATURES:
        return []
    moves, kind = CREATURES[name]
    if kind == 'biped':
        _biped()
    else:
        nodes = _nodes()
        _wrap('root', (0, 0, 0), [o for o in nodes.values() if o.parent is None])
    stage = Stage()
    moves(stage)
    return [marker.name for marker in bpy.context.scene.timeline_markers]
