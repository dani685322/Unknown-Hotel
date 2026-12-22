"""The morning after: the hotel's front, its drive and the open gate at sunrise. Its pieces, plan and checks. Run with

    blender --background --factory-startup --threads 4 --python blender/dawn_room.py

Same conventions as library.py, courtyard.py and glasshouse_room.py, whose helpers are reused: pieces at the origin (metres,
Z up, front toward -Y = +Z in the game); the plan is in game coordinates with d = -z = distance from the front door.
The hotel is modelled as the visitor on the drive sees it (x to the right, front toward -Y) and placed turned by 180 degrees,
so its x is the game's -x. The first sun is painted: gold above `sunline`, blue below it. Sky, far town, window panes and
puddles are unlit vertex colours (`glow-sky`). PLAN_ONLY=1 stops after the checks of the plan.
"""
import json
import math
import os
import random
import shutil
import struct
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import courtyard as cy
import glasshouse_room as gh
from hall_kit import case
from glasshouse_room import *
from library import Piece, Within, arch, keyhole, rect  # the glasshouse has an arch of its own

W, L, H = lib.W, lib.L, lib.H = 44.0, 52.0, 46.0
STEP = lib.STEP = .25
PI = math.pi
DRAFT = os.path.join(tempfile.gettempdir(), 'dawn-draft')
BRICK, LIME, SLATE, GRANITE = rgb('#85594a'), rgb('#b5aa97'), rgb('#525c74'), rgb('#8b8c8c')
FE, BRASS, PLANK, CLOTH = rgb('#2e3338'), rgb('#b88a3e'), rgb('#4a3123'), rgb('#cfc6b4')
LAWN, HEDGE, DEAD, BARK = rgb('#6f7f56'), rgb('#4d6e3e'), rgb('#8a5426'), rgb('#564a40')
GRAVEL, ENAMEL, INK, ROSE = rgb('#8f8678'), rgb('#25463c'), rgb('#07070a'), rgb('#a8504c')
cy.HEDGE, cy.LIME, cy.FE, cy.BARK, cy.DEAD = HEDGE, LIME, FE, BARK, DEAD
SUN = Vector((-.30, 1.0, .14)).normalized()    # what the painted sunlight comes from, in room axes (x, d, up)
LAMP = Vector((-.07, 1.0, .085)).normalized()  # what the game's own sun should come from: under the disc, so that the wet gravel shines there
DISC = Vector((-2.2, 82.4, 6.3))             # the sun one sees
EYE = Vector((0, 24, 1.7))
DOME = (0.0, 26.0, 50.0, 58.0, 44.0)         # middle x, middle d, half axes in x, d and up
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (v - a) / (b - a))))


# ---------------------------------------------------------------- light and colour of the morning
def stops(table, v):
    for (a, ca), (b, cb) in zip(table, table[1:]):
        if v <= b: t = max(0, (v - a) / (b - a)); return ca * (1 - t) + cb * t
    return table[-1][1]


TOWARD = [(a, rgb(c)) for a, c in ((-10, '#f4bc72'), (0, '#f6be74'), (3, '#f7b068'), (7, '#f29868'), (13, '#e08478'), (22, '#b67694'), (33, '#8069a6'), (48, '#4c5b9e'), (66, '#2e4488'), (90, '#1c2e68'))]
AWAY = [(a, rgb(c)) for a, c in ((-10, '#4a5684'), (0, '#5a6592'), (5, '#7f78a6'), (11, '#a083ac'), (19, '#8079ae'), (33, '#4f5fa4'), (55, '#2f458e'), (90, '#1c2f70'))]
_az = Vector((DISC.x - EYE.x, DISC.y - EYE.y)).normalized()
_disc = (DISC - EYE).normalized()


def cloud(v):
    """How thick the cloud is in a direction, 0 to 1, and how much its underside is lit."""
    k = 1 / (max(0, v.z) + .13); x, y = v.x * k, v.y * k
    x, y = x + .35 * y, y - .10 * x
    f = lambda u, w: noise.fractal(Vector((u * .17 + 3.1, w * .80 + 1.7 + .35 * noise.noise(Vector((u * .4, w * .4, 9))), .4)), 1.1, 2.0, 2.6) + .35 * noise.noise(Vector((u * .09, w * .25, 5)))
    a, b = f(x, y), f(x, y + .20)
    return smooth(-.06, .34, a) * smooth(.03, .09, v.z) * (1 - .6 * smooth(.75, 1, v.z)), min(1, max(0, .42 + (a - b) * 2.6))


def sky_at(v, clouds=True):
    """The colour of the sky in a direction (room axes)."""
    v = Vector(v).normalized(); e = math.degrees(math.asin(max(-1, min(1, v.z)))); flat = Vector((v.x, v.y))
    side = flat.normalized().dot(_az) if flat.length > 1e-5 else 0
    w = ((1 + side) / 2) ** 1.7; c = stops(TOWARD, e) * w + stops(AWAY, e) * (1 - w); far = math.degrees(v.angle(_disc))
    if clouds:
        t, up = cloud(v); near = math.exp(-(far / 40) ** 2); high = smooth(25, 60, e)
        bright = rgb('#ffc88a') * near + rgb('#eba49c') * (1 - near) * (.35 + .65 * w) + rgb('#9f86b4') * (1 - near) * .65 * (1 - w)
        dark = rgb('#96607e') * near + rgb('#54568e') * (1 - near)
        bright = bright * (1 - .35 * high) + rgb('#a87ea6') * .35 * high
        c = c * (1 - .82 * t) + (dark * (1 - up) + bright * up) * .82 * t
    return c + np.array([1, .52, .17]) * (.34 * math.exp(-(far / 5.5) ** 2) + .24 * math.exp(-(far / 16) ** 2))


def sunline(x): return 8.6 + .9 * noise.noise(Vector((x * .13, 4.2, 0))) + .55 * noise.noise(Vector((x * .55, 1.2, 0)))


def light(obj, m=Matrix(), facing=True, gold=1.0, blot=.22, glows=(), shade=1.0):
    """Paints the hour into a piece that will stand at `m` (room axes): blue shade below, the first sun above."""
    mesh = obj.data; n = len(mesh.vertices); col = np.empty(n * 4); layer = mesh.color_attributes['Col'].data; layer.foreach_get('color', col); col = col.reshape(-1, 4)
    shiny = [x.name.startswith('glow') for x in mesh.materials]; skip = np.zeros(n, bool); turn = m.to_3x3()
    for f in mesh.polygons:
        if shiny[f.material_index]:
            for v in f.vertices: skip[v] = True
    for i, v in enumerate(mesh.vertices):
        if skip[i]: continue
        q, u = m @ v.co, turn @ v.normal
        mottle = 1 + blot * noise.noise(q * .8 + Vector((5, 2, 9))) + blot * .7 * noise.noise(q * 3.3) - (.42 * max(0, noise.noise(Vector((q.x * 2.3, q.y * 2.3, q.z * .16)))) if blot > .2 else 0)
        h = q.z - sunline(q.x) - .9 * noise.noise(Vector((q.x * .9, 0, q.z * .9))); s = smooth(-1.3, 1.5, h) * gold
        f = max(0, u.dot(SUN)) if facing else .45; e = smooth(0, .7, u.dot(LAMP)) if facing else .4
        cool = (np.array([.92, .96, 1.06]) * (1 - e) + np.array([.31, .45, .76]) * e) * shade
        c = col[i, :3] * mottle * (cool * (1 - s) + s * (np.array([.62, .55, .56]) + np.array([1.28, .95, .50]) * f ** .8))
        for x, d, z, power, reach in glows:
            way_ = Vector((x, d, z)) - q; c = c + col[i, :3] * np.array([1.5, .85, .38]) * power * max(.12, u.dot(way_.normalized())) * max(0, 1 - way_.length / reach) ** 2
        col[i, :3] = np.clip(c, 0, 1)
    layer.foreach_set('color', col.ravel()); return obj


TURN = Matrix.Rotation(PI, 4, 'Z')


class Dawn(Bit):
    def __init__(self, name, mat='stone'):
        super().__init__(name, mat); self.fixed = []

    def finish(self, m=Matrix(), reach=.5, floor=.28, lamps=(), dirt=.35, near=.22, **how):
        return share(light(self.build(reach, floor, lamps), m, **how), dirt, .72, near)

    def rigid(self, x, z): return Rigid(self, x, z)

    def settle(self):
        """Bends everything a little, as an old house does; what was made `rigid` moves in one piece."""
        still = np.zeros(len(self.points), bool)
        for a, b, dx, dz in self.fixed:
            for i in range(a, b): self.points[i] += Vector((dx, 0, dz)); still[i] = True
        for i, q in enumerate(self.points):
            if not still[i]: dx, dz = crook(q.x, q.z); self.points[i] = q + Vector((dx, 0, dz))


class Rigid:
    def __init__(self, p, x, z): self.p, self.at = p, crook(x, z)
    def __enter__(self): self.first = len(self.p.points)
    def __exit__(self, *_): self.p.fixed.append((self.first, len(self.p.points), *self.at))


def crook(x, z):
    t = smooth(7, 17, z)
    return t * (.12 * math.sin(.35 * x + .6) + .028 * (z - 7) * math.sin(.19 * x + 1.3)), t * (.27 * math.sin(.33 * x + 2.0) + .08 * math.sin(.95 * x))


def fill(a, b, step, extra=()):
    """Numbers from a to b, with those of `extra` that lie between them, never further apart than `step`."""
    keys = sorted({a, b, *(e for e in extra if a + .01 < e < b - .01)}); out = [keys[0]]
    for u, v in zip(keys, keys[1:]): n = math.ceil((v - u) / step - 1e-6); out += [u + (v - u) * k / n for k in range(1, n + 1)]
    return out


def field(p, x0, x1, z0, z1, out, tone, holes=(), step=1.2):
    """A piece of upright wall with shared corners and rectangular openings (x0, x1, z0, z1), in wall coordinates."""
    xs = fill(x0, x1, step, [h[k] for h in holes for k in (0, 1)]); zs = fill(z0, z1, step, [h[k] for h in holes for k in (2, 3)]); at = {}
    def spot(i, j):
        if (i, j) not in at: at[i, j] = p.add([(xs[i], zs[j], out)], [tone])
        return at[i, j]
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            x, z = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not any(a < x < b and c < z < d for a, b, c, d in holes): p.tie([spot(i, j), spot(i + 1, j), spot(i + 1, j + 1), spot(i, j + 1)])


# ---------------------------------------------------------------- the front of the hotel, as seen from the drive
# (from, to, how far it stands out, height of the cornice)
BLOCKS = [(-22, -17.2, .55, 17.0), (-17.2, -5.6, 0, 17.0), (-5.6, 5.6, .5, 17.0), (5.6, 14.2, 0, 17.0), (18.2, 22, 0, 14.0)]
FLOORS = {0: (1.15, 1.3, 1.9), 1: (4.2, 1.4, 2.2), 2: (8.0, 1.3, 1.9), 3: (11.35, 1.3, 1.9), 4: (14.55, 1.1, 1.5)}  # sill, width, height
AXES = [(-19.6, .55, 4), (-15.2, 0, 4), (-7.7, 0, 4), (0, .5, 4), (3.7, .5, 4), (-3.7, .5, 4), (6.65, 0, 4), (12.5, 0, 4), (20.2, 0, 3)]
BOWS = (-11.45, 9.6)  # the bay windows, from the ground to the second floor
FRIEND = (-3.7, .5, 4.2, 2.0, 2.2)  # x, out, sill, width, height
CURTAIN = (-15.2, 2)  # the open window with the curtain
LIT = {(-7.7, 3), (12.5, 2), (3.7, 2), (-19.6, 1), (20.2, 1), (0, 4), (6.65, 1)}
TOWER = (16.2, .85, 2.55)  # x, middle behind the wall, radius
LEAN = Matrix.Translation((TOWER[0], TOWER[1], 6)) @ Matrix.Rotation(math.radians(2.2), 4, 'Y') @ Matrix.Translation((0, 0, -6))
VIEW = Vector((0, -30, 1.7))


def openings():
    for x, out, top in AXES:
        for f in range(top + 1):
            sill, w, h = FLOORS[f]
            if f == 0 and abs(x) < 1: continue  # the front door
            if f == 1 and abs(x) in (3.7,): w = 2.0
            yield x, out, f, sill, w, h
    for x in BOWS:
        for f in (3, 4): yield x, 0, f, *FLOORS[f]


def outline(x0, x1):
    """The line of the front, with its corners, for mouldings."""
    pts = []
    for a, b, out, _ in BLOCKS:
        if a >= x1 or b <= x0: continue
        run = fill(max(a, x0), min(b, x1), 2.0); pts += [(x, -out) for x in run]
    a, b = pts[0], pts[-1]
    return [(a[0], .4), *pts, (b[0], .4)] if x0 > -30 else pts


def reflected(p, q, seed, dim=.62, tilt=0):
    """What a pane at q (in the hotel's own axes) shows of the sky behind the visitor."""
    r = random.Random(seed); d = Vector(q) - VIEW
    v = Vector((-d.x * .8 + r.uniform(-2, 2), 32, max(.6, d.z * .62 + tilt + r.uniform(-1.4, 1.4))))
    return sky_at(v) * dim


def panes(p, x, z, w, h, cols, rows, out, seed, kind='sky', tall=0):
    """Glass, one quad for each pane, each a little out of true. `kind`: sky, lit, dark."""
    old, p.mat = p.mat, 'glow-sky'; r = random.Random(seed); k = r.random(); tilt = r.uniform(-4, 9); whole = 1.05 if k > .90 else r.uniform(.24, .52)  # now and then one that catches the sun
    if k > .90: tilt = -6
    for i in range(cols):
        for j in range(rows):
            a, b, c, d = x - w / 2 + w * i / cols, x - w / 2 + w * (i + 1) / cols, z + h * j / rows, z + h * (j + 1) / rows; spots = [(a, c, out), (b, c, out), (b, d, out), (a, d, out)]
            if kind == 'lit':
                tones = [np.array([1.0, .50, .15]) * (1.0 - .45 * abs(u - x) / (w / 2) - .40 * (s - z) / h) for u, s, _ in spots]
            elif kind == 'dark': tones = [np.array([.012, .014, .026]) * (1 + (s - z) / h) for u, s, _ in spots]
            else:
                k = r.random(); dim = whole * (.10 if k < .10 else 1.5 if k > .92 else r.uniform(.75, 1.15)); jig = r.randrange(9999); low = smooth(8.6, 6.4, z)  # the garden, still dark, in the lower windows
                tones = [reflected(p, p.at @ Vector(s), jig, dim, tilt) * (1 - .86 * low) + low * np.array([.030, .042, .085]) * (.6 + 1.6 * (s[1] - z) / h) * min(1.3, dim * 2.2) for s in spots]
            p.face(spots, [np.clip(t, 0, 1) for t in tones], False)
    if kind == 'lit':  # curtains, half drawn
        for s in (-1, 1):
            q = [(x + s * w / 2, z, out + .012), (x + s * w * .27, z, out + .012), (x + s * w * .22, z + h * .45, out + .012), (x + s * w * .06, z + h, out + .012), (x + s * w / 2, z + h, out + .012)]
            p.face(q if s < 0 else q[::-1], [np.array(c) for c in ((.20, .035, .03), (.36, .08, .04), (.42, .10, .05), (.16, .03, .03), (.10, .02, .02))][::1 if s < 0 else -1], False)
    p.mat = old


FRAME = [(.17, 0, .8), (.17, .06, 1.0), (.05, .09, 1.35), (0, .03, 1.1), (0, -.17, .45)]


def surround(p, x, z, w, h, out, head='hood', cols=2, rows=3, tone=LIME, bars=True):
    """Architrave, sill, head and glazing bars of a window whose opening starts at (x, z), in wall coordinates."""
    with p.moved((x, z, out)):
        p.sweep(rect(w, h, 0, h / 2), FRAME, tone)
        p.box((w + .56, .13, .25), (0, -.09, .11), tone * 1.1, 'D')
        for s in (-1, 1): p.box((.15, .20, .14), (s * (w / 2 + .05), -.25, .07), tone * .8, 'DB')
        if head == 'gable':
            p.box((w + .44, .17, .12), (0, h + .24, .06), tone * .9, 'DB'); p.plate([(-w / 2 - .34, h + .32), (w / 2 + .34, h + .32), (0, h + .82)], .20, tone * 1.05); p.face([(-w / 2 - .02, h + .39, .205), (w / 2 + .02, h + .39, .205), (0, h + .69, .205)], tone * .5, False)
        elif head == 'hood':
            p.box((w + .5, .15, .22), (0, h + .27, .11), tone * 1.05, 'D'); p.plate([(-.12, h + .02), (.12, h + .02), (.18, h + .42), (-.18, h + .42)], .27, tone * 1.1)
        elif head == 'arch':
            top = [((w / 2 + .22) * math.cos(a), h + .04 + .42 * math.sin(a)) for a in (math.radians(k) for k in range(0, 181, 30))]; p.plate(top, .13, tone); p.plate([(-.1, h), (.1, h), (.14, h + .52), (-.14, h + .52)], .2, tone * 1.15)
        if bars:
            for k in range(1, cols): p.box((.07, h, .05), (-w / 2 + w * k / cols, h / 2, -.115), tone * .85, 'DFB')
            for k in range(1, rows): p.box((w, .055, .04), (0, h * k / rows, -.115), tone * .85, 'DLR')


def sash(name, f, head):
    """The stonework of one kind of window; its panes belong to the front."""
    sill, w, h = FLOORS[f]; p = Dawn(name); z = sill if f != 2 else 9.8
    with p.wall(): surround(p, 0, 0, w, h, 0, head)
    return p.finish(TURN @ Matrix.Translation((3, 0, z)), reach=.35, floor=.35, gold=1 if f != 1 else 0)


def slates(p, x0, x1, z0, z1, out, run, back, left, right, seed, step=.62):
    """A mansard: concave slopes of slate to the front and, where it is free, to the sides. `run` = how far it leans back."""
    r = random.Random(seed); rows = round((z1 - z0) / .5); c = lambda v: 1 - (1 - v) ** 1.9; lean = lambda j: run * c(j / rows); z = lambda j: z0 + (z1 - z0) * j / rows
    def tone(i, j, n):
        t = SLATE * r.uniform(.66, 1.18)
        if j in (3, 4, 5) and (i + abs(j - 4)) % 4 == 0 and rows > 6: t = rgb('#767080') * r.uniform(.9, 1.1)
        if r.random() < .03: t = t * .45
        return t
    def skin(corner, n):
        for j in range(rows):
            for i in range(n):
                t = tone(i + (j % 2) * 0, j, n); q = [corner(i / n, j), corner((i + 1) / n, j), corner((i + 1) / n, j + 1), corner(i / n, j + 1)]
                p.face(q, [t * 1.12, t * 1.12, t * .72, t * .72])
    def front(u, j): a, b = x0 + (lean(j) if left else 0), x1 - (lean(j) if right else 0); return a + (b - a) * u, z(j), out - lean(j)
    skin(front, max(3, round((x1 - x0) / step)))
    if left: skin(lambda u, j: (x0 + lean(j), z(j), out - back + (back - lean(j)) * u), 4)
    if right: skin(lambda u, j: (x1 - lean(j), z(j), out - lean(j) - (back - lean(j)) * u), 4)
    # Ridge and iron cresting.
    a, b, o = x0 + (run if left else 0), x1 - (run if right else 0), out - run
    for u, v in zip(*(lambda k: (k, k[1:]))(fill(a, b, 2.0))): p.box((v - u, .16, .22), ((u + v) / 2, z1 + .04, o - .02), GRANITE * .8, 'DLR')
    n = max(2, round((b - a) / .52))
    for k in range(n):
        x = a + (k + .5) * (b - a) / n
        for q in ([(x - .11, z1 + .12, o), (x + .11, z1 + .12, o), (x + .035, z1 + .34, o), (x + .10, z1 + .46, o), (x, z1 + .74, o), (x - .10, z1 + .46, o), (x - .035, z1 + .34, o)],): p.face(q, [FE * s for s in (1, 1, 1.2, 1.4, 1.9, 1.4, 1.2)], False)


def dormer(p, x, z, out, seed, kind='sky', w=1.0, h=1.5):
    with p.rigid(x, z + 1):
        p.box((w + .5, h + .5, 1.5), (x, z + h / 2 + .1, out - .75), LIME * .8, 'DTF')
        p.face([(x - w / 2 - .25, z - .15, out), (x + w / 2 + .25, z - .15, out), (x + w / 2 + .25, z, out), (x - w / 2 - .25, z, out)], LIME * .8)
        for s in (-1, 1): q = [(x + s * (w / 2 + .25), z, out), (x + s * w / 2, z, out), (x + s * w / 2, z + h, out), (x + s * (w / 2 + .25), z + h, out)]; p.face(q if s < 0 else q[::-1], LIME * .95)
        p.face([(x - w / 2 - .25, z + h, out), (x + w / 2 + .25, z + h, out), (x + w / 2 + .25, z + h + .35, out), (x - w / 2 - .25, z + h + .35, out)], LIME * .9)
        with p.moved((x, z, out)):
            p.sweep(rect(w, h, 0, h / 2), [(.11, 0), (.11, .06, 1.1), (0, .05, 1.3), (0, -.12, .5)], LIME); p.box((w + .4, .1, .16), (0, -.05, .08), LIME * 1.1, 'D')
            p.box((.06, h, .04), (0, h / 2, -.07), LIME * .85, 'DFB'); p.box((w, .05, .04), (0, h * .52, -.07), LIME * .85, 'DLR')
            p.plate([(-w / 2 - .42, h + .30), (w / 2 + .42, h + .30), (w / 2 + .30, h + .52), (0, h + 1.0), (-w / 2 - .30, h + .52)], .16, LIME * 1.05); p.face([(-w / 2 - .1, h + .40, .165), (w / 2 + .1, h + .40, .165), (0, h + .78, .165)], LIME * .55, False)
        for s in (-1, 1):  # its own little roof
            q = [(x + s * (w / 2 + .42), z + h + .40, out + .1), (x, z + h + 1.0, out + .1), (x, z + h + 1.0, out - 1.6), (x + s * (w / 2 + .42), z + h + .40, out - 1.6)]; p.face(q if s > 0 else q[::-1], SLATE * .9)
        panes(p, x, z, w, h, 2, 2, out - .10, seed, kind)


def stack(p, x, out, z0, z1, wide, tilt, pots):
    """A tall chimney, no longer quite upright."""
    with p.rigid(x, z0 + 1), p.moved((x, -out, z0), (0, tilt, 0)):
        t = z1 - z0
        p.sweep(rect(wide, .9), [(0, 0), (0, t * .33), (0, t * .62), (.06, t * .64, 1.2), (.06, t * .69, 1.3), (0, t * .71), (0, t - .42), (.09, t - .34, 1.2), (.14, t - .22, 1.3), (.14, t - .08, 1.4), (-.05, t, 1.2)], BRICK * .62, cap=.5)
        for k in range(pots):
            with p.moved((-wide / 2 + wide * (k + .5) / pots, 0, t - .02)): p.turn([(.13, 0), (.12, .10), (.10, .52), (.14, .56, 1.3), (.14, .64, 1.3), (.07, .62, .2)], rgb('#a5694c'), 6)


def rook(p, at, s=1.0, turn=0, wings=False):
    """A black bird, sitting or gliding, facing -Y."""
    with p.moved(at, (0, 0, turn)):
        ink = rgb('#14151c')
        a = p.add([(0, -.24 * s, .23 * s), (.07 * s, -.08 * s, .17 * s), (0, -.05 * s, .28 * s), (-.07 * s, -.08 * s, .17 * s), (0, -.02 * s, .05 * s), (0, .30 * s, .06 * s), (0, -.33 * s, .21 * s)], [ink * k for k in (1.3, 1, 1.8, 1, .7, 1.4, 2)], False)
        for f in ((0, 1, 2), (0, 2, 3), (0, 4, 1), (0, 3, 4), (1, 5, 2), (2, 5, 3), (1, 4, 5), (3, 5, 4), (6, 1, 0), (6, 0, 3)): p.tie([a + i for i in f], False)
        if wings:
            for w in (-1, 1):
                q = [(0, -.10 * s, .20 * s), (w * .34 * s, -.20 * s, .30 * s), (w * .78 * s, -.02 * s, .27 * s), (w * .60 * s, .10 * s, .26 * s), (w * .30 * s, .10 * s, .24 * s), (0, .10 * s, .18 * s)]
                p.face(q if w > 0 else q[::-1], ink * 1.3, False); p.face(q[::-1] if w > 0 else q, ink * .9, False)


def tower(p):
    """The round tower at the corner, leaning away from the house."""
    x0, y0, R = TOWER; n = 16; lean = Within(p, LEAN)
    with p.rigid(x0, 12), lean, p.moved((0, 0, 0), (0, 0, 360 / n / 2)):
        p.turn([(R + .16, 0), (R + .16, .45), (R + .04, .55, 1.3), (R, .6), (R, 1.9), (R, 3.4), (R + .13, 3.5, 1.2), (R + .13, 3.72, 1.3), (R + .02, 3.8, 1.2)], LIME * .62, n)
        prof = [(R, 3.8), (R, 5.3), (R, 6.8), (R, 7.3), (R, 8.6), (R, 9.8), (R, 10.8), (R, 12), (R, 13.2), (R, 14.1), (R, 15.4), (R, 16.4)]; p.turn(prof, BRICK, n)
        for z in (7.2, 10.75, 14.05): p.turn([(R, z, .7), (R + .11, z + .06, 1.1), (R + .11, z + .22, 1.3), (R, z + .28, 1.2)], LIME, n)
        p.turn([(R, 16.4, .6), (R + .12, 16.6, 1), (R + .16, 16.95, .8), (R + .34, 17.2, 1.2), (R + .34, 17.42, 1.4), (R + .12, 17.5, 1.2), (R + .12, 18.6, 1), (R + .12, 19.8, 1), (R + .12, 20.5, 1), (R + .30, 20.62, .8), (R + .52, 20.9, 1.2), (R + .52, 21.05, 1.4)], LIME * .95, n)
        r = random.Random(5); cone_ = [(R + .60, 21.0), (R + .28, 21.45), (R - .10, 22.1), (R - .52, 22.9), (R - .95, 23.8), (R - 1.32, 24.75), (R - 1.65, 25.75), (R - 1.93, 26.8), (R - 2.17, 27.9), (R - 2.38, 29.0), (R - 2.5, 29.7)]
        spot = lambda q, k, z: (q * math.cos(k / n * math.tau), q * math.sin(k / n * math.tau), z)
        for j, ((a, z), (b, y)) in enumerate(zip(cone_, cone_[1:])):
            for k in range(n):
                t = (rgb('#767080') if j in (3, 6) and k % 2 else SLATE) * r.uniform(.68, 1.15); p.face([spot(a, k, z), spot(a, k + 1, z), spot(b, k + 1, y), spot(b, k, y)], [t * 1.12, t * 1.12, t * .72, t * .72])
        with p.moved((0, 0, 29.6)): p.turn([(.07, 0), (.20, .12, 1.3), (.20, .22, 1.4), (.06, .34), (.04, .42)], BRASS, 7)
    with p.rigid(x0, 12), lean:
        flat = R * math.cos(PI / n)
        for f, z, w, h, turns in ((0, 1.15, .86, 1.9, (-45, 0, 45)), (1, 4.3, .86, 2.1, (-45, 0, 45)), (2, 8.1, .86, 1.8, (-45, 0, 45)), (3, 11.45, .86, 1.8, (-45, 0, 45)), (4, 14.6, .80, 1.35, (-45, 0, 45))):
            for t in turns:
                with p.moved(rot=(0, 0, t)), p.wall((0, -flat - .10, 0)):
                    p.sweep(rect(w, h, 0, z + h / 2), [(.13, -.12, .7), (.13, .02, 1.1), (0, .02, 1.3), (0, -.06, .5)], LIME); p.box((w + .4, .11, .2), (0, z - .06, 0), LIME * 1.1, 'D')
                    p.box((.05, h, .03), (0, z + h / 2, -.02), LIME * .8, 'DFB'); p.box((w, .05, .03), (0, z + h * .55, -.02), LIME * .8, 'DLR'); panes(p, 0, z, w, h, 2, 2, -.05, int(f * 10 + t + 700), 'lit' if (f, t) == (2, 45) else 'sky')
        flat = (R + .12) * math.cos(PI / n)
        for t in (-90, -45, 0, 45, 90):  # the lookout: five tall windows under the roof
            with p.moved(rot=(0, 0, t)), p.wall((0, -flat - .16, 0)):
                w, h, z = .80, 2.2, 17.85; shape_ = arch(w, h, 0, z, 8)
                p.sweep(shape_, [(.12, -.17, .7), (.12, .03, 1.1), (0, .03, 1.35), (0, -.12, .45)], LIME); p.box((w + .36, .12, .24), (0, z - .06, -.02), LIME * 1.1, 'D')
                old, p.mat = p.mat, 'glow-sky'; glow = lambda a, b: (np.array([.36, .25, .34]) if t == 0 else reflected(p, p.at @ Vector((a, b, 0)), 40 + t, .5)) * (1.25 - .45 * (b - z) / h) * (1 - .5 * abs(a) / w)
                p.face([(a, b, -.115) for a, b in shape_], [np.clip(glow(a, b), 0, 1) for a, b in shape_], False); p.mat = old
                p.box((.04, h - .05, .03), (0, z + h / 2, .0), LIME * .7, 'DFB')
                for k in (.36, .72): p.box((w, .04, .03), (0, z + h * k, .0), LIME * .7, 'DLR')


SHADE = LEAN @ Matrix.Translation((0, -(TOWER[2] + .12) * math.cos(PI / 16) - .10, 17.87))  # where the last guest stands: between the pane and the bars


def door(p):
    """The front door: a stone frame, two leaves standing open, and nothing to be seen inside."""
    out = .5; w, h = 2.6, 3.05
    with p.wall((0, -out, 0)):
        p.sweep([(w / 2, 0), (w / 2, h), (-w / 2, h), (-w / 2, 0)][::1], [(.34, 0, .8), (.34, .10, 1.0), (.10, .16, 1.35), (0, .10, 1.1), (0, -.35, .4)], LIME, False)
        p.plate([(-.17, h - .05), (.17, h - .05), (.26, h + .46), (-.26, h + .46)], .26, LIME * 1.1)
        dark, soot = np.array([.010, .009, .012]), np.array([.002, .002, .003]); old = p.mat
        for q in ([(-w / 2, 0, -.35), (w / 2, 0, -.35), (w / 2, .01, -2.4), (-w / 2, .01, -2.4)], [(w / 2, 0, -.35), (w / 2, h, -.35), (w / 2, h, -2.4), (w / 2, 0, -2.4)], [(-w / 2, h, -.35), (-w / 2, 0, -.35), (-w / 2, 0, -2.4), (-w / 2, h, -2.4)], [(w / 2, h, -.35), (-w / 2, h, -.35), (-w / 2, h, -2.4), (w / 2, h, -2.4)]): p.face(q, [dark * 4, dark * 4, soot, soot] if q[1][1] == 0 else [dark * 3, dark * 3, soot, soot], False)
        p.face([(-w / 2, 0, -2.4), (w / 2, 0, -2.4), (w / 2, h, -2.4), (-w / 2, h, -2.4)], soot, False)
        for s in (-1, 1):  # the leaves, folded inward
            with p.moved((s * w / 2 * .985, 0, -.36), (0, s * 12, 0)):
                f = lambda u, v, o: (-s * o, v, u)  # u into the house, o out of the leaf
                def panel(u0, u1, v0, v1, o, tone): q = [f(u0, v0, o), f(u1, v0, o), f(u1, v1, o), f(u0, v1, o)]; p.face(q if s > 0 else q[::-1], tone)
                panel(-1.2, 0, .02, h - .04, .06, PLANK * 1.1); q = [f(0, .02, 0), f(0, .02, .06), f(0, h - .04, .06), f(0, h - .04, 0)]; p.face(q if s < 0 else q[::-1], PLANK * 1.5)
                for v0, v1 in ((.20, 1.0), (1.15, 2.8)): panel(-1.02, -.18, v0, v1, .066, PLANK * .55 if v0 > 1 else PLANK * 1.5)
                panel(-1.02, -.18, .06, .16, .070, BRASS); panel(-1.12, -1.06, 1.05, 1.5, .072, BRASS * 1.3)
        for s in (-1, 1):  # columns
            with p.moved((s * 2.05, 0, .30), (-90, 0, 0)):
                p.sweep(rect(.52, .52), [(0, 0), (0, .30), (-.05, .36, 1.3)], LIME, cap=1.1); p.turn([(.20, .36), (.21, .44, 1.3), (.165, .50), (.165, 1.6), (.14, 2.85), (.18, 2.92, 1.3), (.15, 2.98), (.23, 3.12, 1.3)], LIME, 12, flute=.06); p.sweep(rect(.50, .50), [(0, 3.10, .7), (0, 3.26, 1.2), (-.02, 3.30, 1.4)], LIME, cap=1.2)
        p.box((5.0, .32, .62), (0, 3.46, .31), LIME * .95, 'D')
        for s in (-1, 1):  # house lanterns
            old = p.mat; p.mat = 'stone'; p.pipe(curve([(s * 2.75, 2.2, 0), (s * 2.75, 2.15, .18), (s * 2.75, 2.32, .28)], 2), .025, FE, 4); p.mat = old


def sign(p):
    """The board over the entrance. The letters are gone: only their pale shadows and the holes of their screws are left."""
    z0, z1, w = 6.98, 7.98, 7.8; r = random.Random(3)
    with p.rigid(0, 7.5), p.wall((0, -.5, 0)):
        p.sweep(rect(w, z1 - z0, 0, (z0 + z1) / 2), [(0, 0), (0, .20), (-.05, .26, 1.4), (-.10, .24, 1.2), (-.13, .15, .6)], BRASS * .75)
        field(p, -w / 2 + .12, w / 2 - .12, z0 + .12, z1 - .12, .15, ENAMEL)
        x = -w / 2 + .62
        for k in range(11):
            if k in (4, 7): x += .26  # between the words
            a, b = r.uniform(.34, .44), r.uniform(.50, .56); t = ENAMEL * 1.0 + CLOTH * r.uniform(.05, .10)
            if k != 5: p.face([(x - a / 2, 7.48 - b / 2, .154), (x + a / 2, 7.48 - b / 2, .154), (x + a / 2 * .9, 7.48 + b / 2, .154), (x - a / 2 * .9, 7.48 + b / 2, .154)], [t * .7, t * .8, t * 1.15, t * 1.1], False)
            for s in (-.17, .17): p.face([(x - .018, 7.48 + s - .018, .157), (x + .018, 7.48 + s - .018, .157), (x + .018, 7.48 + s + .018, .157), (x - .018, 7.48 + s + .018, .157)], INK, False)
            x += .60
        for i, y in enumerate((z0 + .02, z1 - .02)):
            for k in range(17):
                x = -w / 2 + .15 + k * (w - .3) / 16; dead = (i, k) in ((1, 3), (1, 4), (0, 9), (1, 13))
                with p.moved((x, y, .235)):
                    old = p.mat
                    if not dead: p.mat = 'glow-sky'
                    c = rgb('#30343a') if dead else np.array([1.0, .66, .28]); p.turn([(.040, .0, .6), (.072, .055, 1.0), (.050, .105, 1.0), (0, .12, 1.0)], c, 5); p.mat = old


def ivy(p, holes):
    """Old ivy round the left wing and the foot of the tower."""
    r = random.Random(31)
    def climb(x, z, top, out, side=0):
        a, pts = 0, []
        while z < top:
            a = a * .8 + r.uniform(-.4, .4); x += math.sin(a) * .22; z += .24; pts.append((x, -out(x) - .03, z))
            for _ in range(3):
                u, v = x + r.gauss(0, .24), z + r.uniform(-.2, .2)
                if any(abs(u - hx) < w / 2 + .12 and hz - .1 < v < hz + h + .1 for hx, _, f, hz, w, h in holes): continue
                p.leaf((u, -out(u) - r.uniform(.05, .20), v), (r.uniform(-.5, .5), -1, r.uniform(-.1, .8)), r.uniform(.12, .20), HEDGE * r.uniform(.5, 1.5) if r.random() < .85 else DEAD * .7, r.uniform(0, 6.3))
            if side < 1 and r.random() < .22: climb(x, z, min(top, z + r.uniform(.8, 2.2)), out, side + 1)
    for x, top in ((-16.7, 9.4), (-16.2, 6.6), (-13.75, 7.4)): climb(x, 0, top, lambda x: .10)
    for x, top in ((5.85, 6.4), (13.35, 8.2)): climb(x, 0, top, lambda x: .10)


def front():
    p = Dawn('front'); r = random.Random(9); holes = list(openings())
    fx, fout, fz, fw, fh = FRIEND
    for a, b, out, top in BLOCKS:
        own = [(x - w / 2, x + w / 2, z, z + h) for x, o, f, z, w, h in holes if a < x < b]
        if a == -5.6: own.append((-1.3, 1.3, 0, 3.05))
        with p.wall():
            field(p, a, b, 3.75, top, out, BRICK, own, .85); field(p, a, b, 0, 3.75, out - .02, LIME * .42, own, 2.0)
            # Dressed stone on the ground floor.
            for j in range(6):
                z = .50 + j * .54; x = a + .02 - (.55 if j % 2 else 0)
                while x < b - .05:
                    u, v = max(x, a + .02), min(x + 1.12, b - .02); x += 1.14
                    if v - u > .12 and not any(u < h1 + .15 and v > h0 - .15 and z < h3 + .1 and z + .5 > h2 - .1 for h0, h1, h2, h3 in own): p.face([(u + .02, z + .02, out), (v - .02, z + .02, out), (v - .02, z + .52, out), (u + .02, z + .52, out)], LIME * r.uniform(.60, .82))
            for w, (x, s) in ((.5, (a, 1)), (.5, (b, -1))):  # quoins
                if not out and x != 22: continue
                for k in range(round((top - 4) / .56)): t = w if k % 2 else .32; p.box((t, .50, .12), (x + s * (t / 2 - .05), 4.25 + k * .56, out), LIME * r.uniform(.8, 1.05), 'DFB')
            for z in (5.3, 6.35, 8.55, 9.4, 11.9, 12.75, 14.95, 15.75):  # courses of darker brick
                if z > top - .8: continue
                for u, v in zip(*(lambda k: (k, k[1:]))(fill(a + .3, b - .3, 2.6, [q for h in own for q in (h[0] - .2, h[1] + .2)]))):
                    if not any(h[0] - .15 < (u + v) / 2 < h[1] + .15 and h[2] - .3 < z < h[3] + .5 for h in own): p.face([(u, z, out + .010), (v, z, out + .010), (v, z + .13, out + .010), (u, z + .13, out + .010)], BRICK * .66, False)
            for _ in range(int((b - a) * 4.0)):  # loose and newer bricks
                x, z = r.uniform(a + .6, b - .9), r.uniform(4.2, top - .6)
                if any(h0 - .75 < x < h1 + .5 and h2 - .5 < z < h3 + .9 for h0, h1, h2, h3 in own): continue
                for u in range(r.randint(1, 3)): p.face([(x + u * .17 - .16, z + u * .12 - .05, out + .012), (x + u * .17 + .16, z + u * .12 - .05, out + .012), (x + u * .17 + .16, z + u * .12 + .05, out + .012), (x + u * .17 - .16, z + u * .12 + .05, out + .012)], BRICK * r.choice((.62, .72, 1.3, 1.45)) * r.uniform(.9, 1.1), False)
    # The steps in the front, where one part stands out beyond the next.
    for x, o0, o1, s in ((-17.2, 0, .55, 1), (-5.6, 0, .5, -1), (5.6, 0, .5, 1)):
        zs = fill(0, 17.0, 1.2)
        for u, v in zip(zs, zs[1:]): q = [(x, -o1, u), (x, -o0, u), (x, -o0, v), (x, -o1, v)]; p.face(q if s > 0 else q[::-1], BRICK if u > 3.7 else LIME * .6)
    for x0, x1, crown in ((-22, 14.2, 17.0), (18.2, 22, 14.0)):
        line = outline(x0, x1)
        for part in ([outline(-22, -1.64), outline(1.64, 14.2)] if x0 < 0 else [line]): p.sweep(part, [(.14, 0, .7), (.14, .40), (.05, .50, 1.3), (0, .52, 1.2)], GRANITE, False)  # not across the door
        p.sweep(line, [(0, 3.62, .6), (.10, 3.68, .9), (.10, 3.84, 1.1), (.18, 3.88, 1.3), (.18, 3.97, 1.4), (0, 4.02, 1.4)], LIME, False)
        for z in (7.25, 10.75, 14.0):
            if z < crown - .5: p.sweep(line, [(0, z, .6), (.10, z + .05, .9), (.10, z + .20, 1.2), (0, z + .26, 1.4)], LIME, False)
        p.sweep(line, [(0, crown - .62, .6), (.06, crown - .56, 1.1), (.06, crown - .18, .85), (.26, crown - .10, .7), (.30, crown + .14, 1.2), (.46, crown + .30, 1.4), (.46, crown + .42, 1.5), (-.25, crown + .52, 1.2)], LIME, False)
        for (a, y0), (b, y1) in zip(line, line[1:]):
            if y0 != y1: continue
            n = max(1, round((b - a) / .95))
            for k in range(n): p.box((.18, .24, .34), (a + (k + .5) * (b - a) / n, y0 - .17, crown - .32), LIME * .95, 'BT')
    # Windows: panes here, stonework as copies; the ground floor is dressed on the spot.
    for i, (x, out, f, z, w, h) in enumerate(holes):
        if (x, f) == (fx, 1): continue
        with p.rigid(x, z + h / 2), p.wall():
            kind = 'lit' if (x, f) in LIT else 'dark' if (x, f) == CURTAIN else 'sky'
            panes(p, x, z, w, h, 2, 3, out - .15, 100 + i, kind)
            if f == 0 or w == 2.0: surround(p, x, z, w, h, out, 'hood', 2, 3)
    # The friend's window: a real little room behind it, papered and lamplit.
    with p.wall():
        surround(p, fx, fz, fw, fh, fout, 'hood', bars=False)
        x0, x1, z0, z1, b0, b1 = fx - 1.45, fx + 1.45, fz - .25, fz + fh + .35, fout - .17, fout - 1.35
        old, p.mat = p.mat, 'glow-sky'; warm = lambda x, z, k=1.0: np.clip(np.array([1.0, .52, .17]) * k * (1.12 - .36 * math.hypot(x - fx - .62, (z - fz - 1.35))), 0, 1)
        nx, nz = 13, 5
        for i in range(nx):
            for j in range(nz):
                a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz; k = (.92 if i % 2 else .66) * (.55 if j < 1 else 1)
                p.face([(a, c, b1), (b, c, b1), (b, d, b1), (a, d, b1)], [warm(u, v, k) for u, v in ((a, c), (b, c), (b, d), (a, d))], False)
        for q, k in (([(x0, z0, b0), (x0, z0, b1), (x0, z1, b1), (x0, z1, b0)], .5), ([(x1, z0, b1), (x1, z0, b0), (x1, z1, b0), (x1, z1, b1)], .62), ([(x0, z1, b1), (x1, z1, b1), (x1, z1, b0), (x0, z1, b0)], .8), ([(x0, z0, b0), (x1, z0, b0), (x1, z0, b1), (x0, z0, b1)], .35)): p.face(q, [warm(u, v, k) for u, v, _ in q], False)
        for x, z, w, h, t in ((fx - .62, fz + 1.35, .46, .60, (.10, .035, .012)), (fx - .62, fz + 1.35, .36, .50, (.42, .24, .11)), (fx - .62, fz + 1.35, .20, .30, (.20, .10, .05)), (fx + .62, fz + 1.12, .035, .50, (.16, .08, .03))): b1 += .01; p.face([(x - w / 2, z - h / 2, b1), (x + w / 2, z - h / 2, b1), (x + w / 2, z + h / 2, b1), (x - w / 2, z + h / 2, b1)], np.array(t), False)
        p.face([(fx + .44, fz + 1.32, b1 + .02), (fx + .80, fz + 1.32, b1 + .02), (fx + .72, fz + 1.62, b1 + .02), (fx + .52, fz + 1.62, b1 + .02)], [np.array([1, .86, .50]), np.array([1, .86, .50]), np.array([1, .62, .22]), np.array([1, .62, .22])], False)
        p.mat = old
        for s in (-1, 1):  # both casements swung out, and curtains tied back
            hinge = fx + s * fw / 2; tip = hinge + s * .30
            q = [(hinge, fz + .03, fout + .06), (tip, fz + .03, fout + .92), (tip, fz + fh - .03, fout + .92), (hinge, fz + fh - .03, fout + .06)]
            for a, b, c, d in ((0, 1, 0, .05), (0, 1, .95, 1), (0, .10, .05, .95), (.90, 1, .05, .95), (.1, .9, .34, .37), (.1, .9, .65, .68)):
                spot = lambda u, v: Vector(q[0]).lerp(Vector(q[1]), u).lerp(Vector(q[3]).lerp(Vector(q[2]), u), v); g = [spot(a, c), spot(b, c), spot(b, d), spot(a, d)]
                p.face(g if s < 0 else g[::-1], LIME * 1.1, False); p.face(g[::-1] if s < 0 else g, LIME * .8, False)
            rows = []
            for v, near, far, dip in ((fz + fh + .1, .62, 1.20, .05), (fz + 1.45, .80, 1.20, .05), (fz + .85, .93, 1.18, .03), (fz - .1, .84, 1.22, .05)): rows.append(p.add([(fx + s * (near + (far - near) * k / 6), v, b0 - .10 - dip * (k % 2)) for k in range(7)], [ROSE * (1.1 if k % 2 == 0 else .55) for k in range(7)], False))
            for a, b in zip(rows, rows[1:]):
                for k in range(6): g = (b + k, b + k + 1, a + k + 1, a + k); p.tie(g if s > 0 else g[::-1])
    door(p); sign(p); ivy(p, holes)
    # Roofs.
    with p.wall():
        slates(p, -17.2, -5.6, 17.45, 21.6, -.05, 1.7, 3.5, False, False, 1); slates(p, 5.6, 14.9, 17.45, 21.6, -.05, 1.7, 3.5, False, False, 2)
        slates(p, -22, -17.2, 17.45, 24.4, .45, 1.75, 4.4, True, True, 3); slates(p, -5.6, 5.6, 17.45, 23.9, .40, 1.9, 4.6, True, True, 4); slates(p, 17.6, 22, 14.45, 18.3, -.05, 1.5, 3.4, False, True, 5)
        for x, z, out, kind in ((-19.6, 18.3, .30, 'sky'), (-15.2, 18.1, -.25, 'sky'), (-11.45, 18.1, -.25, 'lit'), (-7.7, 18.1, -.25, 'sky'), (7.3, 18.1, -.25, 'sky'), (10.9, 18.1, -.25, 'sky'), (-4.35, 18.2, .25, 'sky'), (4.35, 18.2, .25, 'sky'), (20.2, 15.0, -.25, 'sky')): dormer(p, x, z, out, int(x * 7 + 400), kind)
        # The gable over the entrance, with the clock. It goes again.
        half = [(2.75, 17.4), (2.75, 18.5), (2.35, 18.75), (2.1, 19.3), (2.0, 20.3), (1.55, 20.75), (1.05, 21.0), (.85, 21.7), (.45, 22.15), (0, 22.3)]
        with p.rigid(0, 19), p.moved((0, 0, .12)):
            shape_ = half + [(-x, z) for x, z in half[-2::-1]]; p.plate(shape_, .42, LIME * .85)
            p.sweep(shape_, [(.02, .38, .8), (.12, .42, 1.0), (.12, .56, 1.3), (-.06, .60, 1.4), (-.10, .43, .7)], LIME)
            field(p, -1.7, 1.7, 17.65, 18.2, .43, BRICK)
            with p.moved((0, 19.55, .42)):
                c = [(1.02 * math.cos(a), 1.02 * math.sin(a)) for a in (k / 24 * math.tau for k in range(24))]; p.sweep(c, [(.16, 0), (.16, .10, 1.2), (.05, .18, 1.5), (0, .12, 1.0), (-.02, .05, .6)], BRASS); first = p.add([(a * .99, b * .99, .06) for a, b in c] + [(0, 0, .06)], [CLOTH * .95] * 24 + [CLOTH * 1.1], False)
                for k in range(24): p.tie((first + k, first + (k + 1) % 24, first + 24))
                for k in range(12): a = k * PI / 6; s, t = math.sin(a), math.cos(a); e = .05 if k % 3 == 0 else .028; p.face([(s * .74 + t * e, t * .74 - s * e, .068), (s * .92 + t * e, t * .92 - s * e, .068), (s * .92 - t * e, t * .92 + s * e, .068), (s * .74 - t * e, t * .74 + s * e, .068)], INK, False)
                for a, reach, e in ((math.radians(192), .50, .055), (math.radians(144), .80, .038)): s, t = math.sin(a), math.cos(a); p.face([(t * e, -s * e, .075), (s * reach, t * reach, .075), (-t * e, s * e, .075), (-s * .14, -t * .14, .075)], INK, False)
            with p.moved((0, 0, .44)): keyhole(p, 0, 21.35, 1.7)
        for s in (-1, 1):
            with p.rigid(0, 19), p.moved((s * 2.5, 18.78, .33), (-90, 0, 0)): p.turn([(.16, 0), (.10, .08, 1.2), (.22, .34, 1.1), (.24, .46, 1.3), (.10, .56), (.12, .62, 1.3), (0, .82, 1.4)], LIME, 8)
    for x, out, z0, z1, wide, tilt, pots in ((-20.6, -2.6, 22, 27.2, 1.5, -2.2, 3), (-14.0, -2.3, 20, 25.2, 1.9, 1.6, 4), (-9.0, -2.3, 20, 24.6, 1.4, -1.5, 3), (-4.9, -2.9, 22, 27.0, 1.5, -1.3, 3), (5.0, -2.9, 22, 26.4, 1.5, 2.6, 3), (9.2, -2.3, 20, 25.4, 1.9, -2.0, 4), (21.0, -2.2, 17, 21.2, 1.3, 3.0, 2)): stack(p, x, out, z0, z1, wide, tilt, pots)
    tower(p)
    for x, z, o, t in ((-13.0, 22.33, -1.75, 20), (-12.4, 22.33, -1.75, -35), (-10.4, 22.33, -1.75, 60), (6.9, 22.33, -1.75, -20), (11.9, 22.33, -1.75, 70)):
        with p.rigid(x, z): rook(p, (x, -o, z), 1.15, t)
    p.settle()
    return p.finish(TURN, reach=.8, floor=.30, near=.16, glows=[(-3.7 * -1, 1.2, 5.2, .55, 3.0), (0, 2.6, 2.7, .7, 5.0)])


def bow():
    """A canted bay from the ground to the second floor. Origin on the wall, at the ground."""
    p = Dawn('bow'); plan_ = [(-1.95, 0), (-1.2, -1.1), (1.2, -1.1), (1.95, 0)]; top = 9.95
    for k, ((a, b), (c, d)) in enumerate(zip(plan_, plan_[1:])):
        mx, my, long = (a + c) / 2, (b + d) / 2, math.hypot(c - a, d - b); turn = math.degrees(math.atan2(d - b, c - a))
        with p.wall((mx, my, 0), turn):
            w = 1.55 if k == 1 else .78; wins = [(1.15, 1.95), (4.45, 2.0), (7.95, 1.75)]
            field(p, -long / 2, long / 2, 0, top, 0, LIME * .85, [(-w / 2, w / 2, z, z + h) for z, h in wins], 1.6)
            for i, (z, h) in enumerate(wins):
                p.sweep(rect(w, h, 0, z + h / 2), [(.09, 0), (.09, .05, 1.1), (0, .04, 1.3), (0, -.12, .5)], LIME); n = 3 if k == 1 else 1
                for j in range(1, n): p.box((.07, h, .06), (-w / 2 + w * j / n, z + h / 2, -.08), LIME * .9, 'DFB')
                p.box((w, .06, .05), (0, z + h * .66, -.08), LIME * .9, 'DLR'); panes(p, 0, z, w, h, n, 2, -.11, 50 + k * 7 + i, 'lit' if (k, i) == (1, 0) else 'sky')
                p.sweep(rect(w + .02, .52, 0, z - .52), [(0, 0), (-.04, .035, 1.3), (-.09, .0, .8)], LIME * .95, cap=1.05)
    line = [(-1.95, .3), *plan_, (1.95, .3)]
    for z in (3.55, 7.0): p.sweep(line, [(0, z, .6), (.10, z + .06, 1.0), (.10, z + .24, 1.2), (.15, z + .28, 1.4), (.15, z + .36, 1.4), (0, z + .40, 1.3)], LIME, False)
    p.sweep(line, [(0, top - .25, .6), (.08, top - .2, 1.0), (.08, top, .9), (.24, top + .10, 1.2), (.28, top + .24, 1.4), (.28, top + .30, 1.4), (0, top + .34, 1.2)], LIME, False)
    p.sweep(plan_, [(.05, top + .33, 1.0), (-.25, top + .75, .9), (-.95, top + 1.05, .8)], rgb('#6d7f80'), False)
    p.sweep(line, [(.14, 0, .7), (.14, .40), (.05, .50, 1.3), (0, .52, 1.2)], GRANITE, False)
    return p.finish(TURN @ Matrix.Translation((0, 0, 0)), reach=.5, floor=.32)


def canopy():
    """Iron and glass over the entrance, hung from two rods. Origin at the door, at the ground."""
    p = Dawn('canopy', 'iron'); n = 9; zw, zf = 3.98, 3.42
    back = [(-2.9 + 5.8 * k / n, -.5, zw) for k in range(n + 1)]
    edge = [(-3.15 + 6.3 * k / n, -.5 - 2.55 * math.sin(PI * (.16 + .68 * k / n)) ** .7, zf) for k in range(n + 1)]
    mid = [tuple(Vector(a).lerp(Vector(b), .55) + Vector((0, 0, .07))) for a, b in zip(back, edge)]
    for a, m, b in zip(back, mid, edge): p.pipe([a, m, b], .026, FE * 1.3, 4)
    for line, t in ((back, .035), (mid, .018), (edge, .045)): p.pipe(line, t, FE * 1.4, 4)
    for a, b in zip(edge, edge[1:]):  # a fringe of iron leaves
        a, b = Vector(a), Vector(b)
        for u in range(3):
            q = [a.lerp(b, u / 3) - Vector((0, 0, .03)), a.lerp(b, (u + .5) / 3) - Vector((0, 0, .24)), a.lerp(b, (u + 1) / 3) - Vector((0, 0, .03))]; p.face(q, FE * 1.5, False); p.face(q[::-1], FE, False)
    for s in (-1, 1):
        p.pipe([(s * 1.95, -.5, 6.0), (s * 1.75, -2.75, 3.5)], .02, FE * 1.4, 4)
        p.pipe(curve([(s * 2.7, -.5, 2.75), (s * 2.7, -.9, 3.0), (s * 2.7, -1.35, 3.62)], 3), .03, FE * 1.3, 4)
    with p.wall((0, -3.02, 0)): keyhole(p, 0, 3.58, 1.25)
    p.pipe([(0, -.5, 3.86), (0, -2.5, 3.52)], .035, FE, 4)
    p.mat = 'glass'
    r = random.Random(4)
    for i in range(n):
        for a, b in ((back, mid), (mid, edge)):
            t = rgb('#b9c4d8') * r.uniform(.6, 1.1); q = [b[i], b[i + 1], a[i + 1], a[i]]; p.face(q, t, False); p.face(q[::-1], t * .8, False)
    return p.finish(TURN, floor=.5, gold=0)


# ---------------------------------------------------------------- the drive and the garden (room axes)
def half(d):
    """Half the width of the way at a distance from the door."""
    if d < 4.75: return 5.5
    return 2.6 + 4.0 * (.5 + .5 * math.cos(PI * min(1, abs(d - 24) / 11)))


ISLE = 3.0
PUDDLES = ((.9, 8.2, .75), (-1.3, 12.0, .55), (-4.4, 21.4, .85), (4.7, 25.6, .7), (1.3, 32.6, .6), (-.8, 36.2, 1.0), (1.4, 41.0, .7), (-1.2, 44.6, .5), (-3.6, 28.6, .5), (.8, 54.0, .9), (-.9, 60.0, .8), (3.9, 18.6, .45))
LAMPS = [(s * x, d) for s in (-1, 1) for x, d in ((3.95, 8.6), (6.6, 17.6), (6.6, 30.4), (3.95, 41.0))]
GLOWS = [(x, d, 3.0, .55, 4.2) for x, d in LAMPS] + [(0, 2.6, 2.7, .7, 5.0)]
def lane(d): return -.0011 * max(0, d - 50) ** 2.2


def ground():
    p = Dawn('ground')
    xs = [-49, -44, -38, -32, -26.5, -22, -19.5, -17, -14.5, -12.3, -10.5, -9] + [-7.8 + .78 * k for k in range(21)] + [9, 10.5, 12.3, 14.5, 17, 19.5, 22, 26.5, 32, 38, 44, 49]
    ds = [-31, -24, -17, -10, -4, 0] + [.95 * k for k in range(1, 56)] + [53.6, 55.4, 57.4, 59.6, 62, 65, 68.5, 72, 76, 80, 83.5]
    cx, cd, rx, ry, _ = DOME; ids, wet = {}, {}
    def spot(i, j, mat):
        if (i, j, mat) in ids: return ids[i, j, mat]
        x, d = xs[i], ds[j]; q = Vector((x, d, 0)); g = .5 + .5 * noise.fractal(q * .4, 1, 2, 4); fine = noise.noise(q * 2.3)
        if mat == 'wet':
            z = .010 + .010 * noise.noise(q * 1.7); t = GRAVEL * (.72 + .5 * g + .22 * fine); c = lane(d) if d > 50 else 0
            rut = min(abs(abs(x - c) - 1.0), 9) if not 14 < d < 34 else abs(math.hypot(x, d - 24) - 5.0)
            t = t * (.60 + .40 * min(1, rut / .6)); t = t * (1 - .30 * smooth(.62, .9, g))
            near = min(half(d) - abs(x), math.hypot(x, d - 24) - ISLE) if d < 47 else 1
            t = t * (.52 + .48 * min(1, max(0, near + .1) / .8))
        else:
            z = -.01 if d < 52 else -.03; t = LAWN * (.74 + .36 * g + .16 * fine) + rgb('#8a93a0') * .07 * smooth(.45, .85, g)
            if noise.noise(q * .7 + Vector((9, 3, 0))) > .28: t = t * .86 + DEAD * .08
            far = smooth(54, 78, d) if d > 40 else smooth(24, 44, abs(x)); t = t * (1 - .5 * far) + rgb('#a08aa0') * .45 * far
        ids[i, j, mat] = p.add([(x, d, z)], [np.clip(t, 0, 1)], False); return ids[i, j, mat]
    for i in range(len(xs) - 1):
        for j in range(len(ds) - 1):
            if any(((x - cx) / rx) ** 2 + ((d - cd) / ry) ** 2 > 1.0 for x in xs[i:i + 2] for d in ds[j:j + 2]): continue
            x, d = (xs[i] + xs[i + 1]) / 2, (ds[j] + ds[j + 1]) / 2
            on = 4.2 < d < 47.8 and abs(x) < half(d) + .5 or 47 < d < 76 and abs(x - lane(d)) < 2.7 or 49.5 < d < 53.5 and abs(x) < 30
            wet[i, j] = on
    for (i, j), on in wet.items():
        for p.mat in (['wet'] if on else []) + (['stone'] if not all(wet.get((i + a, j + b), False) for a in (-1, 0, 1) for b in (-1, 0, 1)) else []): p.tie([spot(*c, p.mat) for c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    r = random.Random(12)
    # The terrace: worn flags, flush with the drive but for a lip of two centimetres.
    p.mat = 'wet'; d = .30
    while d < 4.7:
        deep = min(r.uniform(.62, .80), 4.75 - d); deep = 4.75 - d if 4.75 - d - deep < .3 else deep; x = -5.95
        while x < 5.9:
            wide = min(r.uniform(.7, 1.25), 5.95 - x); wide = 5.95 - x if 5.95 - x - wide < .35 else wide
            t = LIME * r.uniform(.50, .78) * (1 if r.random() > .15 else .7); z = r.uniform(.021, .026); shade = .55 + .45 * smooth(.3, 1.6, d)
            p.face([(x + .012, d + .012, z), (x + wide - .012, d + .012, z), (x + wide - .012, d + deep - .012, z), (x + .012, d + deep - .012, z)], [t * shade * r.uniform(.85, 1.15) for _ in range(4)], False); x += wide
        d += deep
    p.mat = 'stone'; p.face([(-5.95, .3, .008), (5.95, .3, .008), (5.95, 4.76, .008), (-5.95, 4.76, .008)], INK * 3, False); p.face([(5.95, 4.76, .024), (-5.95, 4.76, .024), (-5.95, 4.77, 0), (5.95, 4.77, 0)][::-1], LIME * .5, False)
    # Balustrades round the terrace.
    def rail(a, b):
        a, b = Vector(a), Vector(b); long = (b - a).length; n = round(long / .34); side = (b - a).normalized(); turn = math.degrees(math.atan2(side.y, side.x))
        with p.moved((*((a + b) / 2), 0), (0, 0, turn)):
            for z, h, w in ((.09, .18, .34), (.92, .14, .36)): p.box((long, w, h), (0, 0, z), LIME * .8, 'DLR')
            for k in range(n):
                with p.moved((-long / 2 + (k + .5) * long / n, 0, .18)): p.turn([(.07, 0), (.05, .08, 1.2), (.105, .26, 1.0), (.045, .50, .9), (.075, .67, 1.2)], LIME * .85, 6)
    for s in (-1, 1): rail((s * 5.85, .75), (s * 5.85, 4.45)); rail((s * 3.25, 4.75), (s * 5.55, 4.75))
    for x, d in [(s * x, d) for s in (-1, 1) for x, d in ((5.85, 4.75), (2.98, 4.75))]:
        with p.moved((x, d, 0)):
            p.sweep(rect(.50, .50), [(.05, 0), (.05, .16, 1.2), (0, .2), (0, .95), (.07, 1.02, 1.3), (.07, 1.12, 1.4), (-.06, 1.16, 1.3)], LIME * .85, cap=1.0)
            with p.moved((0, 0, 1.15)): p.turn([(.12, 0), (.06, .06), (.20, .20, 1.1), (.23, .34, 1.2), (.17, .42), (.06, .50, 1.3), (.08, .56), (0, .66)], LIME * .9, 8)
    # Puddles: the sky lies in them.
    p.mat = 'glow-sky'
    for x, d, s in PUDDLES:
        if d > 50: x += lane(d)
        n = 24; edge = [(s * r.uniform(.80, 1.12) * math.cos(a) * .70, s * r.uniform(.86, 1.10) * math.sin(a) * 1.55) for a in (k / n * math.tau for k in range(n))]
        def shine(a, b, k):  # gold where one looks along it, rose and violet nearer by
            u = b / s; t = math.exp(-((a / s + .10 + .22 * math.sin(u * 2.3 + x)) / .26) ** 2) * (.72 + .28 * math.sin(u * 5 + d)); t = min(1, max(0, t + .25 * noise.noise(Vector((x + a * 2.6, d + b * 2.2, 3))))); return (rgb('#6a6ca0') * (1 - t) + rgb('#f7bd86') * t) * k + np.array([.050, .052, .075]) * (1 - k)
        rows = [p.add([(x + a * f, d + b * f, .0262 + .0002 * i) for a, b in edge], [shine(a * f, b * f, k) for a, b in edge], False) for i, (f, k) in enumerate(((1.0, .02), (.86, .30), (.58, .56), (.28, .66)))]; c = p.add([(x, d, .027)], [shine(0, 0, .75)], False)
        for i in range(n):
            j = (i + 1) % n; p.tie((rows[3] + i, rows[3] + j, c))
            for u, v in zip(rows, rows[1:]): p.tie((u + i, u + j, v + j, v + i))
    return p.finish(reach=.4, floor=.4, dirt=0, near=.10, glows=GLOWS + [(3.7, 1.6, 4.5, .5, 5.5)], blot=.10)


def isle():
    """The round bed in the middle: a dry fountain among the first flowers, and the first bird."""
    p = Dawn('isle'); r = random.Random(6); ring_ = lambda q, n: [(q * math.cos(a), q * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
    p.sweep(ring_(2.82, 28), [(.16, 0, .7), (.16, .20, 1.0), (.10, .27, 1.3), (-.12, .27, 1.3), (-.15, .18, .6)], LIME * .8)
    rows = [p.add([(q * math.cos(a), q * math.sin(a), z + .03 * noise.noise(Vector((q * math.cos(a) * 2, q * math.sin(a) * 2, 0)))) for a in (k / 28 * math.tau for k in range(28))], [t * r.uniform(.8, 1.2) for _ in range(28)]) for q, z, t in ((2.70, .17, rgb('#33261d')), (2.35, .29, rgb('#566a3a')), (1.85, .35, rgb('#5f7a42')), (1.2, .38, rgb('#4a4a30')))]
    for a, b in zip(rows, rows[1:]):
        for i in range(28): j = (i + 1) % 28; p.tie((a + i, a + j, b + j, b + i))
    with p.moved((0, 0, .30)):
        p.sweep(ring_(1.18, 16), [(.10, 0, .7), (.10, .10, 1.1), (0, .16), (0, .32), (.10, .38, 1.2), (.10, .46, 1.4), (-.14, .46, 1.3), (-.17, .30, .5)], LIME * .85, cap=.35)
        p.turn([(.36, .30, .6), (.30, .42), (.15, .50, 1.2), (.12, .62), (.19, .70, 1.2), (.13, .75), (.30, .82, .7), (.62, .91, .9), (.76, 1.02, 1.2), (.78, 1.08, 1.4), (.68, 1.07, 1.2), (.30, .97, .5), (.09, .98, .7), (.08, 1.06), (.14, 1.12, 1.3), (.11, 1.20), (0, 1.29, 1.4)], LIME * .85, 16)
    for k in range(112):  # low box, then flowers that have just opened
        a = k * 2.39996; q = r.uniform(1.42, 2.62); x, y = q * math.cos(a), q * math.sin(a); z = float(np.interp(q, (1.2, 1.85, 2.35, 2.7), (.39, .36, .30, .18)))
        for _ in range(2): p.leaf((x + r.uniform(-.09, .09), y + r.uniform(-.09, .09), z + r.uniform(.02, .10)), (r.uniform(-.6, .6), r.uniform(-.6, .6), 1), r.uniform(.07, .13), rgb('#6a8a52') * r.uniform(.6, 1.2), r.uniform(0, 6.3))
        if k % 3 < 2:
            h, s, t = z + r.uniform(.10, .22), r.uniform(.045, .075), (rgb('#efe6da') if k % 5 else rgb('#e8b0a8')) * r.uniform(.85, 1.1); n = Vector((r.uniform(-.25, .25), r.uniform(-.25, .25), 1)).normalized(); u = n.orthogonal().normalized(); w = n.cross(u)
            c = p.add([Vector((x, y, h))], [BRASS * 1.2], False); rim = p.add([Vector((x, y, h)) + (u * math.cos(b) + w * math.sin(b)) * s + n * s * .22 for i, b in ((i, i / 6 * math.tau) for i in range(6))], [t] * 6, False)
            for i in range(6): p.tie((c, rim + i, rim + (i + 1) % 6), False)
            p.face([(x - .008, y, z), (x + .008, y, z), (x, y, h)], rgb('#6a8a52') * .7, False); p.face([(x + .008, y, z), (x - .008, y, z), (x, y, h)], rgb('#6a8a52') * .7, False)
    with p.moved((-.35, .62, 1.375), (0, 0, 25)):  # a robin on the rim, singing at the sun
        brown, red = rgb('#5f5240'), rgb('#c2552a'); a = p.add([(0, .075, .115), (.035, .02, .07), (0, .03, .145), (-.035, .02, .07), (0, 0, .02), (0, -.12, .055), (0, .105, .125), (0, .06, .06)], [red, red, brown, red, rgb('#cfc0a8'), brown, BRASS * .5, red], False)
        for f in ((0, 2, 1), (0, 3, 2), (0, 1, 7), (0, 7, 3), (7, 1, 4), (7, 4, 3), (1, 2, 5), (2, 3, 5), (1, 5, 4), (3, 4, 5), (6, 2, 0)): p.tie([a + i for i in f], False)
    return p.finish(Matrix.Translation((0, 24, 0)), reach=.4, floor=.3, dirt=.3)


def leafy(p, spots, n, size, r, tone=1.0):
    for _ in range(n):
        q, out = r.choice(spots); out = Vector(out).normalized()
        p.leaf(Vector(q) + Vector([r.uniform(-.06, .06) for _ in range(3)]) + out * .01, out + Vector((r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, .6))), r.uniform(*size), HEDGE * r.uniform(.8, 1.7) * tone, r.uniform(0, 6.3))


def plinth(p, w=.78):
    p.sweep(rect(w, w), [(.04, 0), (.04, .08, 1.2), (0, .12), (0, .34), (.05, .38, 1.3), (.05, .46, 1.4), (-.04, .47)], LIME * .8, cap=.4)


def topiary_cone():
    r, p = random.Random(8), Dawn('topiary_cone'); plinth(p); n, rows, spots = 13, [], []
    for z, q in ((.44, .30), (.56, .44), (.80, .43), (1.10, .34), (1.42, .24), (1.66, .15), (1.72, .13), (1.80, .24), (1.98, .30), (2.16, .24), (2.28, .10), (2.31, .01)):
        ring_ = [(q * f * math.cos(a), q * f * math.sin(a), z) for a, f in ((k / n * math.tau, r.uniform(.93, 1.07)) for k in range(n))]; rows.append(p.add(ring_, [HEDGE * r.uniform(.6, 1.4) for _ in ring_])); spots += [(c, (c[0], c[1], .08)) for c in ring_]
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i))
    leafy(p, spots, 100, (.05, .09), r); return p.finish(floor=.3, dirt=0)


def clipped(name, parts, faces, leaves, seed, voxel=.035):
    """A figure cut out of box: sculpted, then covered with leaves."""
    r, p = random.Random(seed), Dawn(name); plinth(p, .86)
    body = fuse(parts, name + '_body', voxel, 2, faces); spots = [(v.co.copy(), v.normal.copy()) for v in body.data.vertices if v.co.z > .5]
    p.take(body, lambda c: HEDGE * (1.0 + .5 * noise.noise(c * 6) + .35 * noise.noise(c * 17))); leafy(p, spots, leaves, (.035, .06), r); return p


def topiary_bird():
    m = lib.MATS['stone']
    parts = [ball('b', m, (0, .02, 1.05), (.30, .46, .33), 3, (-18, 0, 0)), ball('c', m, (0, -.24, 1.18), (.22, .24, .26), 3), tube('n', m, curve([(0, -.30, 1.2), (0, -.44, 1.5), (0, -.36, 1.78), (0, -.46, 1.92)], 5), lambda t: .14 - .055 * t, 9), ball('h', m, (0, -.50, 1.95), (.09, .15, .09), 2, (12, 0, 0)), ball('s', m, (0, 0, .62), (.20, .20, .26), 2)]
    for k in range(5): a = math.radians(-44 + 22 * k); parts.append(tube('t', m, [(0, .30, 1.1), (.42 * math.sin(a), .62, 1.1 + .50 * math.cos(a)), (.80 * math.sin(a), .72, 1.1 + .95 * math.cos(a))], lambda t: .08 + .05 * t, 8))
    return clipped('topiary_bird', parts, 700, 90, 4).finish(floor=.3, dirt=0)


def topiary_man():
    """Somebody has clipped this one from life. It holds the shears itself."""
    m = lib.MATS['stone']
    parts = [ball('foot', m, (0, 0, .60), (.30, .26, .24), 3), ball('legs', m, (0, .01, .98), (.235, .20, .50), 3), ball('hips', m, (0, .02, 1.28), (.225, .165, .20), 3), ball('chest', m, (0, .0, 1.62), (.235, .155, .30), 3), ball('shoulders', m, (0, .02, 1.80), (.325, .125, .105), 3, (0, 5, 0)),
             tube('neck', m, [(0, .01, 1.82), (.015, -.01, 1.96), (.03, -.03, 2.06)], .068, 9), ball('head', m, (.045, -.045, 2.17), (.105, .125, .150), 3, (14, 17, 0)), ball('chin', m, (.045, -.10, 2.09), (.055, .06, .055), 2), ball('nose', m, (.038, -.175, 2.165), (.020, .034, .034), 2),
             tube('arm1', m, curve([(-.29, .02, 1.80), (-.385, .02, 1.52), (-.37, -.10, 1.28), (-.24, -.27, 1.20)], 5), lambda t: .082 - .030 * t, 8), tube('arm2', m, curve([(.29, .02, 1.78), (.40, .03, 1.50), (.43, .0, 1.22), (.42, -.05, 1.02)], 5), lambda t: .080 - .032 * t, 8), ball('hand1', m, (-.21, -.31, 1.19), (.05, .055, .045), 2), ball('hand2', m, (.42, -.06, .97), (.040, .032, .065), 2)]
    for k in range(4): parts.append(tube('f', m, [(.42, -.03 - .022 * k, .93), (.418, -.035 - .024 * k, .80 + .012 * abs(k - 1.5))], .0165, 6))
    p = clipped('topiary_man', parts, 1500, 90, 9, .024)
    for s in (-1, 1):  # the shears
        p.pipe([(-.21, -.33, 1.19), (-.13 + s * .045, -.40, 1.12), (-.10, -.44, 1.07)], .013, PLANK * 1.6, 4); q = [(-.10, -.445, 1.075), (-.065 + s * .03, -.52, .98), (-.02 + s * .045, -.60, .86), (-.045 + s * .010, -.53, .95)]; p.face(q, GRANITE * 1.6, False); p.face(q[::-1], GRANITE * 1.2, False)
    return p.finish(floor=.32, dirt=0)


def trolley():
    """The porter's birdcage trolley, and one case that nobody came back for."""
    p = Dawn('trolley', 'iron'); w, d, z = 1.15, .62, .27
    p.sweep(rect(w, d), [(0, z - .03, .6), (.03, z, 1.2), (.03, z + .05, 1.4), (-.02, z + .07, 1.5)], BRASS, cap=False); p.face([(-w / 2 + .02, -d / 2 + .02, z + .068), (w / 2 - .02, -d / 2 + .02, z + .068), (w / 2 - .02, d / 2 - .02, z + .068), (-w / 2 + .02, d / 2 - .02, z + .068)], rgb('#6b1a22')); p.box((w, d, .02), (0, 0, z - .03), PLANK, 'T')
    for x in (-1, 1):
        for y in (-1, 1):
            c = Vector((x * (w / 2 - .04), y * (d / 2 - .04), 0)); p.pipe(curve([c + Vector((0, 0, z + .05)), c + Vector((0, 0, 1.25)), Vector((c.x * .82, c.y * .82, 1.62)), Vector((0, 0, 1.86))], 4), .017, BRASS * 1.1, 5)
            p.pipe([c + Vector((0, 0, z - .03)), c + Vector((0, 0, .14))], .02, FE, 4)
            with p.moved((c.x - .02, c.y, .075), (0, 90, 0)): p.turn([(0, 0), (.072, 0, .6), (.072, .04, .8), (0, .04)], FE * 1.3, 9)
    hoop = [Vector((x * (w / 2 - .04), y * (d / 2 - .04), 1.18)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    p.pipe(hoop[:2], .013, BRASS, 4); p.pipe(hoop[2:4], .013, BRASS, 4)
    with p.moved((0, 0, 1.84)): p.turn([(.03, 0), (.06, .05, 1.4), (.03, .10), (.045, .15, 1.3), (0, .22, 1.5)], BRASS * 1.2, 7)
    with p.moved((-.10, .0, z + .07), (0, 0, 9)): case(p, .74, .22, .46, rgb('#6d4128'))
    p.mats = ['iron'] * len(p.mats)
    return p.finish(Matrix.Translation((3.5, 1.6, 0)), reach=.3, floor=.35, dirt=.2, glows=[(0, 2.6, 2.7, .5, 5)])


def gatepost():
    p = Dawn('gatepost'); r = random.Random(3)
    p.sweep(rect(.80, .80), [(.10, 0), (.10, .30, 1.1), (.02, .38, 1.3), (0, .40)], LIME * .8)
    for k in range(6): z = .40 + k * .43; p.sweep(rect(.80, .80), [(-.035, z, .5), (0, z + .035, 1.2), (0, z + .40, 1.0), (-.035, z + .43, .6)], LIME * r.uniform(.72, .90))
    p.sweep(rect(.80, .80), [(-.02, 2.96, .7), (.04, 3.02, 1.0), (.14, 3.12, 1.2), (.16, 3.26, 1.4), (.02, 3.34, 1.3), (-.12, 3.42, 1.2)], LIME * .9, cap=1.0)
    for a in (0, 180):
        with p.moved(rot=(0, 0, a)), p.wall((0, -.40, 0)): keyhole(p, 0, 2.15, 1.25, False)
    old = p.mat; lantern(p, 0, 0, 3.42, 1.45); p.mats = ['stone' if m == 'iron' else m for m in p.mats]
    return p.finish(Matrix.Translation((2.9, 48, 0)), reach=.4, lamps=[((0, -.5, 3.6), WARM, .5, 1.2)], dirt=.4)


def gate_leaf(name, s):
    """One iron leaf, hinged at the origin, reaching toward +x (left) or -x (right). Closed, the two make one keyhole."""
    p = Dawn(name, 'iron'); w = 2.44; X = lambda x: s * x
    top = lambda x: 2.45 + .62 * (x / w) ** 1.6
    def bar(pts, t, tone=1.0, n=4): p.pipe([(X(x), y, z) for x, y, z in pts], t, FE * 1.5 * tone, n)
    bar([(.05, 0, .06), (.05, 0, 2.62)], .042, 1.0, 6); bar([(w - .03, 0, .08), (w - .03, 0, 3.2)], .030, 1.0, 5)
    for z in (.16, .95): bar([(.05, 0, z), (w - .03, 0, z)], .024)
    bar([(.05 + (w - .08) * k / 8, 0, top(w * k / 8) - .22) for k in range(9)], .024)
    for k in range(1, 14):
        x = .05 + k * (w - .08) / 14; z1 = top(x) + (.06 if k % 2 else -.06)
        e = (w - .035 - x) / .46; e = .50 * math.sqrt(1 - e * e) if e < 1 else 0
        for a, b in ([(.16, 1.61 - e), (1.61 + e, z1)] if e else [(.16, z1)]): bar([(x, 0, a), (x, 0, b)], .0125, 1.0, 3)
        for q in ([(x - .035, z1), (x + .035, z1), (x, z1 + .17)],):
            f = [(X(a), 0, b) for a, b in q]; p.face(f, BRASS * .8, False); p.face(f[::-1], BRASS * .8, False)
        if k % 2: c = [(x + .06 * math.cos(a), 0, .56 + .30 * math.sin(a)) for a in (j / 8 * math.tau for j in range(9))]; bar(c, .009, 1.3, 3)
    p_ = [(w - .035 - .46 * math.sin(a), 0, 1.61 + .50 * math.cos(a)) for a in (k / 10 * PI for k in range(11))]; bar(p_, .026, 1.0, 5)
    key = [(0, .30), (.13, .27), (.21, .15), (.21, .03), (.13, -.08), (.09, -.12), (.17, -.40), (0, -.40)]; f = [(X(w - .035 - a), 1.63 + b) for a, b in key]
    for o in (-.016, .016): g = [(a, o, b) for a, b in f]; g = g if (o < 0) == (s > 0) else g[::-1]; p.face(g, BRASS * 1.1, False)
    bar([(w - .035 - a, 0, 1.63 + b) for a, b in key], .014, 2.2, 3)
    for x, z, q, t in ((.55, 2.05, .20, 1), (1.15, 2.10, .22, -1)): bar([(x + t * q * k / 14 * math.cos(k * .62), 0, z + q * k / 14 * math.sin(k * .62)) for k in range(3, 15)], .011, 1.3, 3)
    for z in (.42, 2.2): p.box((.10, .10, .12), (0, 0, z), FE * 1.2)
    return p.finish(Matrix.Translation((0, 48, 0)), reach=.2, floor=.5, dirt=.3)


def fence():
    """Four metres of railing on a low wall."""
    p = Dawn('fence'); p.sweep([(-2.02, -.17), (2.02, -.17), (2.02, .17), (-2.02, .17)], [(.03, -.05, .7), (.03, .10, 1), (0, .14, 1.2), (0, .46), (.05, .50, 1.3), (.05, .58, 1.4), (-.05, .61, 1.3)], LIME * .72, cap=1.1)
    for z in (.78, 1.86): p.pipe([(-2, 0, z), (2, 0, z)], .020, FE * 1.4, 4)
    for k in range(17):
        x = -2 + k * .25; t = .030 if k == 0 else .012; z = 2.22 if k == 0 else 2.02 + .05 * (k % 2); p.pipe([(x, 0, .60), (x, 0, z)], t, FE * 1.4, 4 if k == 0 else 3)
        for q in ([(x - .035, 0, z), (x + .035, 0, z), (x, 0, z + .16)],): p.face(q, BRASS * .7, False); p.face(q[::-1], BRASS * .7, False)
    return p.finish(Matrix.Translation((8, 48, 0)), reach=.3, floor=.4, dirt=.3)


def pebbles():
    """Three metres of gravel: flat flecks, and a few stones that catch the light."""
    r, p = random.Random(2), Dawn('pebbles', 'wet'); out = lambda: (r.uniform(0, 6.3), 1.75 * math.sqrt(r.random()))
    for _ in range(175):
        a, q = out(); s = r.uniform(.018, .052); x, y, b = q * math.cos(a), q * math.sin(a), r.uniform(0, 1.6); t = GRAVEL * r.choice((.38, .5, .62, 1.3, 1.5, 1.75)) * r.uniform(.9, 1.1)
        p.face([(x + s * math.cos(b + k * PI / 2) * (1 if k % 2 else .7), y + s * math.sin(b + k * PI / 2) * (1 if k % 2 else .7), .0232 + .002 * r.random()) for k in range(4)], t, False)
    for _ in range(26):
        a, q = out(); s = r.uniform(.022, .044); x, y, b = q * math.cos(a), q * math.sin(a), r.uniform(0, 1.6); t = GRAVEL * r.uniform(.7, 1.5)
        c = p.add([(x + s * math.cos(b + k * PI / 2), y + s * math.sin(b + k * PI / 2), .014) for k in range(4)] + [(x, y, .018 + s * .32)], [t * .6] * 4 + [t * 1.2], False)
        for k in range(4): p.tie((c + k, c + (k + 1) % 4, c + 4))
    return p.finish(dirt=0, blot=0)


def grass():
    """A handful of long wet grass."""
    r, p = random.Random(6), Dawn('tuft')
    for k in range(17):
        a, q, h, o = k * 2.4, .75 * math.sqrt(r.random()) if k > 6 else .10 * r.random(), r.uniform(.07, .17) if k > 6 else r.uniform(.16, .30), r.uniform(-.10, .10); x, y, c, s = q * math.cos(a), q * math.sin(a), math.cos(a * 1.7), math.sin(a * 1.7); t = LAWN * r.uniform(.7, 1.25) if r.random() < .85 else DEAD * .6
        b = [(x - .020 * c, y - .020 * s, -.01), (x + .020 * c, y + .020 * s, -.01), (x + o, y + r.uniform(-.1, .1), h)]; p.face(b, [t * .6, t * .6, t * 1.5], False); p.face(b[::-1], [t * 1.5, t * .6, t * .6], False)
    return p.finish(dirt=0, blot=0)


def last_guest():
    """The shape in the topmost window: far too thin, its head to one side."""
    p = Dawn('shape'); ink = np.array([.006, .005, .009])
    body = [(-.20, 0), (.18, 0), (.165, .55), (.12, .95), (.17, 1.22), (.185, 1.42), (.13, 1.50), (.045, 1.53), (.05, 1.66), (.115, 1.72), (.135, 1.84), (.10, 1.955), (.02, 1.985), (-.055, 1.93), (-.075, 1.80), (-.03, 1.69), (-.035, 1.54), (-.15, 1.48), (-.20, 1.38), (-.17, 1.16), (-.13, .92), (-.19, .5)]
    with p.wall():
        for tri in ((0, 1, 2, 21), (21, 2, 3, 20), (20, 3, 4, 19), (19, 4, 5, 18), (18, 5, 6, 17), (17, 6, 7, 16), (16, 7, 8, 15), (15, 8, 9, 14), (14, 9, 10, 13), (13, 10, 11, 12)): p.face([(*body[i], .02) for i in tri], ink, False)
        p.pipe([(-.17, 1.40, .02), (-.27, 1.15, .03), (-.24, 1.45, .045), (-.255, 1.62, .05)], .022, ink, 3)  # a hand, raised to the glass
        for k in range(4): p.pipe([(-.255, 1.60, .05), (-.31 + k * .032, 1.74 + .018 * (1.5 - abs(k - 1.5)), .055)], .008, ink, 3)
    return p.build(.1, .9)


# ---------------------------------------------------------------- what moves
def vane():
    """The hotel's key, turning in the wind. Origin on the tip of the tower."""
    p = Dawn('vane_mesh', 'iron'); p.pipe([(0, 0, 0), (0, 0, .95)], .022, FE * 1.5, 5)
    with p.moved((0, 0, .95)): p.turn([(.03, 0), (.07, .05, 1.4), (.03, .11), (0, .20, 1.4)], BRASS, 6)
    z = .62; p.pipe([(-.62, 0, z), (.52, 0, z)], .026, BRASS * 1.2, 5); p.pipe([(-.80 + .19 * math.cos(a), 0, z + .19 * math.sin(a)) for a in (k / 10 * math.tau for k in range(11))], .030, BRASS * 1.2, 5)
    for x, h in ((.44, .24), (.30, .17)): p.box((.08, .03, h), (x, 0, z - h / 2), BRASS * 1.1)
    p.face([(.50, -.012, z - .09), (.72, -.012, z), (.50, -.012, z + .09)], BRASS * 1.3, False); p.face([(.50, .012, z - .09), (.72, .012, z), (.50, .012, z + .09)][::-1], BRASS * 1.3, False)
    return p.finish(TURN @ Matrix.Translation((16, 0, 30)), dirt=0, facing=False, gold=1.4)


def hung_lantern():
    p = Dawn('lantern_mesh', 'iron'); p.pipe([(0, 0, 0), (0, 0, -.30)], .012, FE * 1.4, 4); p.pipe([(.05 * math.cos(a), 0, -.34 + .05 * math.sin(a)) for a in (k / 6 * math.tau for k in range(7))], .010, FE * 1.4, 3); lantern(p, 0, 0, -1.02, 1.02)
    return p.finish(dirt=0)


def curtain():
    """A pale curtain that the draught carries out of an open window. Origin at the window's head."""
    p = Dawn('curtain_mesh'); n, m, w = 8, 9, 1.12; rows = []
    for j in range(m + 1):
        t = j / m; z = -2.05 * t + .16 * t * t; out = .05 + .95 * smooth(.25, 1, t) * (1 - .18 * t) + .06 * math.sin(t * 9)
        rows.append(p.add([(-w / 2 * (1 - .10 * t) + w * (1 - .22 * t) * i / n + .24 * t * t, -(out + .055 * math.sin(i * 2.1 + t * 3) * (.4 + t)), z) for i in range(n + 1)], [CLOTH * (1.05 if i % 2 else .74) * (1 - .1 * t) for i in range(n + 1)], False))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((b + i, b + i + 1, a + i + 1, a + i))
    first = len(p.points); p.points += [q + Vector((0, .008, 0)) for q in p.points]; p.tones += [t * .8 for t in p.tones]; p.open += p.open; old = list(p.faces)
    for f in old: p.tie([first + i for i in f[::-1]])
    return p.finish(TURN @ Matrix.Translation((-15, 0, 10)), dirt=0, blot=.05, near=.4)


def rooks():
    """A few rooks, circling the tower. Origin at the middle of the ring; they fly the way the ring turns."""
    p = Dawn('rooks_mesh'); r = random.Random(1)
    for k in range(9): a = k / 9 * math.tau + r.uniform(-.3, .3); q = r.uniform(5.0, 8.5); rook(p, (q * math.cos(a), q * math.sin(a), r.uniform(-1.6, 2.2)), r.uniform(.62, .80), math.degrees(a) + 180, True)
    return p.finish(TURN @ Matrix.Translation((16, 0, 25)), dirt=0, gold=.3)


# ---------------------------------------------------------------- the sky and what stands under it
def sky():
    p = Dawn('sky', 'glow-sky'); cx, cd, rx, ry, rz = DOME
    az = [0]
    while az[-1] < 180: az.append(min(180, az[-1] + (1.45 if az[-1] < 38 else 2.4 if az[-1] < 72 else 4.0)))
    az = [-a for a in az[:0:-1]] + az[:-1]; tall = [-3, 0, 1.2, 2.4, 3.6, 4.8, 6, 7.2, 8.4, 9.7, 11, 12.4, 13.9, 15.4, 17, 18.7, 20.5, 22.4, 24.5, 26.8, 29.3, 32, 35.3, 39, 43.5, 48.5, 54, 60, 67, 75, 83]; rows = []
    def on(a, e): a, e = math.radians(a), math.radians(e); return Vector((cx + rx * math.sin(a) * math.cos(e), cd + ry * math.cos(a) * math.cos(e), rz * math.sin(e)))
    for e in tall: q = [on(a, e) for a in az]; rows.append(p.add(q, [np.clip(sky_at(v - EYE), 0, 1) for v in q], False))
    n = len(az); top = p.add([(cx, cd, rz)], [np.clip(sky_at((0, .01, 1)), 0, 1)], False)
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))
    for i in range(n): p.tie((rows[-1] + i, rows[-1] + (i + 1) % n, top))
    # The sun itself.
    p.mat = 'glow-sun'; look = (EYE - DISC).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    with Within(p, Matrix.Translation(DISC) @ look):
        rim = p.add([(2.15 * math.cos(a), 2.15 * math.sin(a), 0) for a in (k / 32 * math.tau for k in range(32))], [np.array([1, .90, .56])] * 32, False); c = p.add([(0, 0, 0)], [np.array([1, 1, .90])], False)
        for i in range(32): p.tie((rim + i, rim + (i + 1) % 32, c))
    p.mat = 'glow-sky'
    # Woods all round, in two veils of mist; lower where the sun comes up.
    for f, high, seed, deep, n in ((.925, 7.4, 1, .30, 380), (.80, 5.6, 7, .62, 500)):
        rows, q0 = [], random.Random(seed); around = PI * (rx + ry) * f; wood = []; at = 0
        while at < around:  # one tree after the other, each of a few round masses of twigs
            w, h = q0.uniform(1.9, 3.6), q0.uniform(.62, 1.10) * high
            for _ in range(4): e = q0.uniform(.38, .62) * w; wood.append((at + q0.uniform(-.6, .6) * w, e, h * q0.uniform(.80, 1.0) - e))
            at += w * q0.uniform(.8, 1.5)
        def pt(k, z): a = k / n * math.tau; return Vector((cx + rx * f * math.sin(a), cd + ry * f * math.cos(a), z))
        tops = []
        for k in range(n):
            a = abs((k / n * 360 + 180) % 360 - 180); m = .30 + .70 * smooth(22, 62, a) if f > .9 else .16 + .84 * smooth(30, 66, a); u = k / n * around
            crown = max([high * .42] + [h + math.sqrt(e * e - (u - c) ** 2) for c, e, h in wood if abs(u - c) < e]); tops.append(max(.5, m * (crown + .22 * noise.noise(Vector((u * 2.3, seed, 0))))))
        def tone(k, h):
            q = pt(k, 1.0); base = sky_at(q + Vector((0, 0, 1.0)) - EYE, False); dark = base * np.array([.20, .21, .30]) + np.array([.010, .016, .030]); t = deep + (1 - deep) * .0; mist = base * .80
            return np.clip(mist * (1 - h * (.45 + .5 * t)) + dark * h * (.45 + .5 * t), 0, 1)
        for z, h in ((-.8, 0), (1, 1)): rows.append(p.add([pt(k, tops[k] * z if z > 0 else z) for k in range(n)], [tone(k, h) for k in range(n)], False))
        for a, b in zip(rows, rows[1:]):
            for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))
    # The town beyond the fields: roofs, chimneys and a spire against the light.
    r = random.Random(14)
    def cut(pts, d, k):
        base = sky_at(Vector((sum(q[0] for q in pts) / len(pts), d, 3.0)) - EYE, False); hi = max(q[1] for q in pts)
        c = [np.clip(base * (np.array([.62, .55, .58]) * (1 - min(1, max(0, z) / 5)) * k + np.array([.25, .20, .30]) * min(1, max(0, z) / 5)), 0, 1) for _, z in pts]; q = [(x, d, z) for x, z in pts]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); p.face(q if area > 0 else q[::-1], c[::1 if area > 0 else -1], False)
    for d, k, spread, size in ((79.2, 1.25, 30, 1.0), (75.5, .9, 27, .9)):
        x = -spread
        while x < spread:
            w, h, g = r.uniform(2.2, 4.6) * size, r.uniform(2.0, 3.8) * size, r.uniform(.9, 2.0)
            low = .72 if abs(x + w / 2 - DISC.x * .92) < 4.2 else 1.0; h *= low; lim = math.sqrt(max(0, 1 - (max(abs(x), abs(x + w)) / rx) ** 2)) * ry * .93 + cd
            if d < lim:
                if r.random() < .5: cut([(x, -1), (x + w, -1), (x + w, h), (x + w * .5, h + g), (x, h)], d, k)
                else: cut([(x, -1), (x + w, -1), (x + w, h), (x + w * .86, h + g), (x + w * .14, h + g), (x, h)], d, k)
                for _ in range(r.randint(1, 2)): c = x + w * r.uniform(.25, .75); cut([(c - .17, h), (c + .17, h), (c + .17, h + g + .7), (c - .17, h + g + .7)], d - .02, k)
            x += w * r.uniform(.82, 1.25)
    cut([(6.2, -1), (12.2, -1), (12.2, 3.6), (11.6, 5.2), (8.4, 5.2), (8.4, 7.6), (7.95, 7.8), (7.35, 13.6), (6.75, 7.8), (6.3, 7.6), (6.2, 3.6)], 77.4, 1.05)
    return Piece.build(p, .1)


# ---------------------------------------------------------------- the plan
def plan():
    placed, moving, solid = [], [], []
    def put(piece, x, d, turn=0, y=0.0, extra=None, exact=None):
        spot = {'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn) if exact is None else exact, 5)}; (moving if extra else placed).append({**spot, **(extra or {})})
    def wall_(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    for name in ('front', 'canopy'): put(name, 0, 0, 180)
    for name in ('ground', 'sky'): put(name, 0, 0)
    for x, out, f, z, w, h in openings():
        if f == 0 or w == 2.0: continue
        dx, dz = crook(x, z + h / 2); put('sash_a' if f == 1 else 'sash_c' if f == 4 else 'sash_b', -(x + dx), out, 180, z + dz)
    for x in BOWS: put('bow', -x, 0, 180)
    for x, out, y in ((-15.2, 0, 3.24), (-7.7, 0, 3.24), (0, .5, 6.60), (-19.6, .55, 6.60)): dx, dz = crook(x, y + 5); put('balcony', -(x + dx), out - .30, 180, y + dz)
    # Low hedges along both sides of the way.
    for s in (-1, 1):
        d = 5.15
        run = [d]
        while d < 45.2:
            for _ in range(200):  # one hedge further along the edge
                d += .0145
                if math.hypot(d - run[-1], half(d) - half(run[-1])) >= 2.88: break
            run.append(d)
        for a, b in zip(run, run[1:]):
            if b > 45.9: continue
            x0, x1 = half(a), half(b); t = Vector((x1 - x0, b - a)).normalized(); m = Vector(((x0 + x1) / 2, (a + b) / 2)) + Vector((t.y, -t.x)) * .50; put('hedge', s * m.x, m.y, math.degrees(math.atan2(t.y, s * t.x)))
    put('isle', 0, 24)
    for x, d in LAMPS: put('lamp', x, d)
    for s in (-1, 1): put('gatepost', s * 2.93, 48)
    gate = {'leftX': -2.5, 'rightX': 2.5, 'z': -47.95, 'openRotLeft': round(-math.radians(99), 5), 'openRotRight': round(math.radians(99), 5)}
    put('gate_leaf_left', gate['leftX'], -gate['z'], exact=gate['openRotLeft']); put('gate_leaf_right', gate['rightX'], -gate['z'], exact=gate['openRotRight'])
    for s in (-1, 1):
        for k in range(5): put('fence', s * (5.4 + 4.04 * k), 48)
        for k in range(11): put('fence', s * 21.6, 45.8 - 4.04 * k, 90)
    for s in (-1, 1): put('topiary_cone', s * 4.75, 1.25)
    put('trolley', 3.45, 1.75, 24)  # beside the door, under the friend's window
    for x, d in ((-9.4, 12.6), (9.4, 12.6), (-7.4, 38.6), (13.0, 25.0)): put('topiary_cone', x, d)
    put('topiary_bird', -10.2, 22.0, 60); put('topiary_man', 8.6, 34.6, -68)
    put('bench', -8.3, 26.6, 90)
    for piece, x, d, t in (('tree_a', -14.5, 13.5, 40), ('tree_b', 16.5, 12.0, 200), ('tree_a', 15.0, 31.5, 140), ('tree_b', -15.5, 33.0, 60), ('tree_a', -11.5, 43.4, 250), ('tree_b', 12.0, 43.0, 10), ('tree_b', -6.6, 55.8, 90), ('tree_a', 6.4, 56.5, 300), ('tree_a', -8.0, 63.0, 20), ('tree_b', 5.8, 65.0, 170), ('tree_b', -16.0, 60.0, 220)): put(piece, x, d, t)
    r = random.Random(33); n = 0
    while n < 104:
        x, d = r.uniform(-19, 19), r.uniform(3, 47); e = abs(x) - half(d) - .95
        if 0 < e < (1.0 if n % 3 else 9) and (d > 6 or abs(x) > 6.8): put('tuft', x, d, r.randrange(0, 360, 15)); n += 1
    for x, d in ((-.9, 6.5), (1.0, 8.6), (-.8, 11.2), (.9, 13.6), (-2.2, 16.0), (1.9, 17.2), (-4.7, 19.6), (4.7, 21.0), (-4.8, 23.8), (4.8, 25.2), (-4.4, 27.8), (4.0, 29.0), (-1.6, 30.8), (1.0, 33.6), (-.9, 36.0), (.9, 38.8), (-.6, 42.0), (.4, 45.4)): put('pebbles', x, d, r.randrange(360))
    for x, d in ((3.1, 6.9), (-4.8, 25.5), (5.1, 21.2)): put('leaves', x, d, r.randrange(360))
    # What moves.
    rock = lambda node, axis, speed, swing=None: {'node': node, 'axis': axis, 'speed': speed, **({'swing': swing} if swing else {})}
    tip = LEAN @ Vector((0, 0, 30.0)); dx, dz = crook(TOWER[0], 12); put('vane', -(tip.x + dx), -tip.y, 160, tip.z + dz, rock('vane_pin', 'y', .45, .7))
    put('rooks', -13.5, 1.0, 0, 27.0, rock('rooks_ring', 'y', .16)); put('lantern_loose', 0, 2.45, 0, 3.50, rock('lantern_hook', 'x', 1.4, .10))
    x, f = CURTAIN; z, w, h = FLOORS[f]; dx, dz = crook(x, z + h / 2); put('curtain', -(x + dx), -.02, 180, z + dz + h - .04, rock('curtain_rod', 'x', .95, .13))
    # Colliders: straight boxes from the edge of the way to the railings, in strips that follow the bend.
    wall_(-22, 22, 0, .62); tz = 4.75
    for s in (-1, 1): wall_(s * 2.05 - .30, s * 2.05 + .30, .62, 1.10); wall_(min(s * 2.66, s * 5.5), max(s * 2.66, s * 5.5), 4.44, tz)  # columns, and the balustrade to both sides of the drive
    for s in (-1, 1):
        side = lambda a, b, d0, d1: wall_(min(s * a, s * b), max(s * a, s * b), d0, d1)
        side(5.5, 22, .62, tz)
        cuts = [tz, 13.0, 14.6, 15.6, 16.4, 17.1, 17.8, 18.5, 19.2, 20.1, 21.3, 22.7, 25.3, 26.7, 27.9, 28.8, 29.5, 30.2, 30.9, 31.6, 32.4, 33.4, 35.0, 45.3]
        for a, b in zip(cuts, cuts[1:]): side((half(a) + half(b)) / 2 - (.10 if a > 13 and b < 35.5 else 0), 22, a, b)
        side(2.45, 22, 45.3, 48.45); side(3.4, 22, 48.45, 51.5)
    wall_(-22, 22, 51.5, 52)
    for (x, d, w, e) in ((-4.75, 1.25, .46, .46), (4.75, 1.25, .46, .46), (3.45, 1.75, .70, .52)): wall_(x - w, x + w, max(.62, d - e), d + e)
    q = [0, .9, 1.6, 2.2, 2.7, ISLE]  # the round bed
    for a, b in zip(q, q[1:]):
        u = math.sqrt(max(0, 3.02 ** 2 - (a + .25 * (b - a)) ** 2))
        if a == 0: wall_(-u, u, 24 - b, 24 + b)
        else: wall_(-u, u, 24 - b, 24 - a); wall_(-u, u, 24 + a, 24 + b)
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in ((0, 2.45, 2.75, '#ffb45e', .9, 9), (3.7, 1.5, 5.4, '#ffb060', .9, 8), (-3.95, 8.6, 3.05, '#ffb45e', .55, 8), (3.95, 8.6, 3.05, '#ffb45e', .55, 8), (-6.6, 30.4, 3.05, '#ffb45e', .55, 8), (6.6, 30.4, 3.05, '#ffb45e', .55, 8), (-2.93, 47.6, 3.8, '#ffb45e', .6, 8), (2.93, 47.6, 3.8, '#ffb45e', .6, 8))]
    fx, fo, fz, fw, fh = FRIEND; g = SHADE.to_translation(); dx, dz = crook(TOWER[0], 12)
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': [], 'dressers': [], 'lights': lights,
              'window': {'x': -fx, 'y': fz, 'z': -fo, 'width': fw, 'height': fh, 'rotY': round(PI, 5), 'depth': 1.18, 'floorY': round(fz - .25, 3)}, 'shape': {'x': round(-(g.x + dx), 3), 'y': round(g.z + dz, 3), 'z': round(g.y, 3), 'rotY': round(PI, 5)}, 'gate': gate,
              'sun': {'x': round(LAMP.x, 4), 'y': round(LAMP.z, 4), 'z': round(-LAMP.y, 4), 'color': '#ffcb98', 'intensity': 1.45, 'sky': '#9db0e2', 'ground': '#5c566c', 'ambient': .95}, 'sunDisc': {'x': round(DISC.x, 3), 'y': round(DISC.z, 3), 'z': round(-DISC.y, 3)}}
    return layout


# ---------------------------------------------------------------- checks
def check_plan(layout):
    boxes = layout['colliders']; room = lib.grid(boxes); free = room >= .4; seen = flood(free, lib.cell(0, -1.5)); reached = lambda x, z, m=seen: bool(m[lib.cell(x, z)])
    xs, ds = np.arange(-W / 2, W / 2 + .01, STEP), np.arange(0, L + .01, STEP); X, D = xs[:, None], ds[None, :]; report = {'start clear by (m)': round(float(clearance(0, -1.5, boxes)), 2), 'way out reached (z = -47 to -49)': [reached(0, -47), reached(0, -48), reached(0, -49)]}
    for name, keep in (('left', X < 0), ('right', X > 0)):
        m = flood((room >= 1.2 - .06) & ~(~keep & (abs(D - 24) < 2.9)), lib.cell(0, -8)); report[f'{name} of the bed, 2.4 m wide'] = bool(m[lib.cell(0, -40)]); must(report[f'{name} of the bed, 2.4 m wide'], 'narrow ' + name)
    t = np.linspace(0, 1, 60); widths = []
    for a in np.linspace(0, math.tau, 72, endpoint=False):
        q = np.arange(2.0, 9, .02); line = clearance(q * math.sin(a), -(24 + q * math.cos(a)), boxes) > 0; run = np.flatnonzero(line)
        if len(run): widths.append(((run.max() - run.min()) * .02, round(math.degrees(a))))
    report['narrowest way beside the bed (m)'] = round(min(w for w, a in widths if 60 <= a % 180 <= 120), 2)
    over = lambda a, b, m=.001: min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > m and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > m
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b)]; report['colliders'] = len(boxes); report['footprints overlapping'] = len(clash); report['free but unreached cells'] = int((free & ~seen).sum()); report['walkable m2'] = round(float(seen.sum()) * STEP ** 2)
    where = np.argwhere(seen); report['walkable x'] = [float(xs[where[:, 0].min()]), float(xs[where[:, 0].max()])]; report['walkable z'] = [-float(ds[where[:, 1].max()]), -float(ds[where[:, 1].min()])]
    must(all(report['way out reached (z = -47 to -49)']) and not clash and report['start clear by (m)'] > .4, 'plan'); print('CHECK plan', json.dumps(report))
    for c in clash[:6]: print('CLASH', c)
    return seen


def check_world(layout, by_name, parts, seen):
    pts, tris, owner, count, reach_in = [], [], [], 0, {}; boxes = layout['colliders']; far = 0.0
    spots = np.argwhere(seen); walk_ = np.stack([spots[:, 0] * STEP - W / 2, spots[:, 1] * STEP], 1)
    def take(name, mesh, m):
        nonlocal count, far
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ np.array(m)[:3, :3].T + np.array(m)[:3, 3]
        if name == 'sky': far = max(float(np.sqrt(((q[None, :, :2] - walk_[::9, None, :]) ** 2).sum(2) + (q[None, :, 2] - 1.7) ** 2).max()), far)
        elif name != 'leaves':  # they lie on the ground
            low = (q[:, 2] > .035) & (q[:, 2] < 2.3) & (q[:, 1] < 49)
            if low.any():
                c = clearance(q[low, 0], -q[low, 1], boxes); k = int(np.argmax(c))
                if c[k] > .10: reach_in.setdefault(name, []).append((round(float(c[k]), 2), q[low][k].round(2).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); pts.append(q); tris.append(t.reshape(-1, 3) + count); owner.extend([name] * (len(t) // 3)); count += len(q)
    for s in layout['placements']: take(s['piece'], by_name[s['piece']].data, spin(s))
    for s in layout['moving']:
        if s['piece'] == 'rooks': continue
        turn = Matrix.Rotation(s['swing'], 4, {'x': 'X', 'y': 'Z', 'z': 'Y'}[s['axis']])
        for m in (Matrix(), turn, turn.inverted()): take(s['piece'], parts[s['piece']].data, spin(s) @ m)
    print('CHECK standing in the way (m from the nearest collider, 0.035 to 2.3 m up):', {k: max(v) for k, v in reach_in.items()} or 'nothing'); must(not {k: v for k, v in reach_in.items() if max(v)[0] > .2}, 'something stands in the way')
    g = by_name['ground'].data; print('CHECK highest ground on the way:', round(max(v.co.z for v in g.vertices if 1 < v.co.y < 47.5 and abs(v.co.x) < half(v.co.y) - .1 and (v.co.y > 5 or abs(v.co.x) < 5.4) and v.co.z < .07), 4), '| farthest point of the sky from a walker:', round(far, 1), 'm'); must(far < 94, 'the sky is beyond the camera')
    pts, tris = np.concatenate(pts), np.concatenate(tris); owner = np.array(owner); tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k = 5000; golden = PI * (3 - math.sqrt(5)); leaks, wrong, total = [], {}, 0
    for at in ((0, 1.5, 1.7), (-4.8, 3.6, 1.7), (0, 10, 1.7), (-5.8, 24, 1.7), (5.8, 24, 1.7), (0, 36, 1.7), (0, 47.5, 1.7), (1.5, 50.8, 1.7)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; q = math.sqrt(1 - z * z); d = Vector((q * math.cos(a), q * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d); total += 1
            if hit is None: leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0 and owner[index] in ('sky', 'ground', 'front', 'bow'): wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (*at, *hit)])
    must(not leaks, f'{len(leaks)} holes in the sky'); print('CHECK holes in the sky:', len(leaks), 'of', total, leaks[:4], '| backs of faces seen:', {k: (len(v), v[0], v[len(v) // 2]) for k, v in wrong.items()} or 'none')
    def view(name, goal, spread, at, own=()):
        n = 0; look = Vector(goal) - Vector(at); u = look.cross(Vector((0, 0, 1))).normalized()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                e = Vector(goal) + u * a * spread[0] + Vector((0, 0, b * spread[1])); hit, _, index, far_ = tree.ray_cast(Vector(at), (e - Vector(at)).normalized()); n += hit is None or far_ > (e - Vector(at)).length - .35 or owner[index] in own
        return round(100 * n / 9)
    s, w, sun = layout['shape'], layout['window'], layout['sunDisc']
    for name, goal, spread in (('the shape', (s['x'], -s['z'], s['y'] + 1.2), (.12, .6)), ('the friend\'s window', (w['x'], -w['z'], w['y'] + w['height'] / 2), (.8, .9)), ('the sun', (sun['x'], -sun['z'] - .3, sun['y']), (1.3, 1.3))): print(f'CHECK {name} seen (% clear) from d =', {d: view(name, goal, spread, (x, d, 1.7)) for d, x in ((1.5, 0), (4, 0), (8, 0), (14, 0), (20, 4.6), (20, -4.6), (28, 4.6), (28, -4.6), (34, 0), (40, 0), (47, 0))})


def small_normals(path_):
    """Stores the normals in one byte each (KHR_mesh_quantization, which three.js r128 reads): a quarter less to download."""
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); data, views = raw[28 + size:], head['bufferViews']
    blocks = [data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in views]
    for i in {q['attributes']['NORMAL'] for m in head['meshes'] for q in m['primitives']}:
        a = head['accessors'][i]; assert a['componentType'] == 5126 and a['type'] == 'VEC3' and not a.get('byteOffset')
        n = np.frombuffer(blocks[a['bufferView']], '<f4').reshape(-1, 3); four = np.zeros((len(n), 4), 'i1'); four[:, :3] = np.round(np.clip(n, -1, 1) * 127); blocks[a['bufferView']] = four.tobytes()
        a['componentType'], a['normalized'] = 5120, True; a.pop('min', None); a.pop('max', None); views[a['bufferView']]['byteStride'] = 4
    out = b''
    for v, b in zip(views, blocks): v['byteOffset'], v['byteLength'] = len(out), len(b); out += b + b'\0' * (-len(b) % 4)
    head['buffers'][0]['byteLength'] = len(out)
    for key in ('extensionsUsed', 'extensionsRequired'): head[key] = sorted(set(head.get(key, [])) | {'KHR_mesh_quantization'})
    body = json.dumps(head, separators=(',', ':')).encode(); body += b' ' * (-len(body) % 4)
    open(path_, 'wb').write(raw[:8] + struct.pack('<II', 28 + len(body) + len(out), len(body)) + raw[16:20] + body + struct.pack('<I', len(out)) + raw[24 + size:28 + size] + out)


def main():
    start(12); layout = plan(); seen = check_plan(layout)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    lib.MATS = {'stone': material('stone', white, .86), 'wet': material('wet', white, .52), 'iron': material('iron', white, .42, .30), 'glass': material('glass', white, .12), 'glow-lamp': material('glow-lamp', '#ffd08a', .5, emit='#ffc06a'),
                'glow-sky': material('glow-sky', white, 1, emit='#0c1220'), 'glow-sun': material('glow-sun', white, 1, emit='#0c1220')}
    glass = lib.MATS['glass']; glass.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .32; glass.surface_render_method = 'BLENDED'
    def dressed(obj, name=None, **how):
        obj.name = name or obj.name; return light(obj, how.pop('m', Matrix.Translation((0, 24, 0))), **how)
    pieces = [front(), sash('sash_a', 1, 'gable'), sash('sash_b', 2, 'hood'), sash('sash_c', 4, 'arch'), bow(), dressed(cy.balcony(), m=TURN @ Matrix.Translation((0, 0, 4.4))), canopy(), ground(), sky(), dressed(cy.hedge('hedge', 3.0, .84, .86, 1), blot=.15), isle(),
              dressed(cy.lamp(), blot=.1), gatepost(), gate_leaf('gate_leaf_left', 1), gate_leaf('gate_leaf_right', -1), fence(), topiary_cone(), topiary_bird(), topiary_man(), trolley(), dressed(cy.bench()), dressed(cy.tree('tree_a', 11, 8.6, .16), facing=False), dressed(cy.tree('tree_b', 27, 7.6, -.2), facing=False),
              grass(), dressed(cy.litter()), pebbles(), last_guest()]
    parts = {'vane': vane(), 'lantern_loose': hung_lantern(), 'curtain': curtain(), 'rooks': rooks()}
    for name, node in (('vane', 'vane_pin'), ('lantern_loose', 'lantern_hook'), ('curtain', 'curtain_rod'), ('rooks', 'rooks_ring')):
        root, hinge = bpy.data.objects.new(name, None), bpy.data.objects.new(node, None)
        for o in (root, hinge): bpy.context.scene.collection.objects.link(o)
        hinge.parent = root; parts[name].parent = hinge; pieces.append(root)
    keep = set(pieces) | set(parts.values()) | {o.parent for o in parts.values()}
    for obj in list(bpy.data.objects):
        if obj not in keep: bpy.data.objects.remove(obj)
    bpy.context.view_layer.update(); os.makedirs(DRAFT, exist_ok=True); out = os.path.join(DRAFT, 'dawn.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    pack(out); cy.unlit(out, 'glow-sky'); cy.unlit(out, 'glow-sun'); small_normals(out)
    whole = {**layout, 'placements': layout['placements'] + [{'piece': 'shape', **layout['shape']}]}; by_name = {o.name: o for o in pieces}; used = [s['piece'] for s in whole['placements'] + layout['moving']]; total = calls = 0
    for obj in pieces:
        mesh = parts[obj.name].data if obj.name in parts else obj.data; t = sum(len(f.vertices) - 2 for f in mesh.polygons); n = used.count(obj.name); mats = [m.name for m in mesh.materials]; total += n * t; calls += len(mats)
        print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(mesh.vertices)} corners, {"+".join(mats)}')
    size = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {size:.3f} MB, {len(pieces)} pieces')
    must(total <= 120000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(size < 1.5, f'{size:.2f} MB')
    gh.check_file(out, whole); check_world(layout, by_name, parts, seen); print('SPOTS', {k: layout[k] for k in ('window', 'shape', 'gate', 'sun', 'sunDisc')})
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed')
    with open(os.path.join(DRAFT, 'dawn-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    if not BAD:
        for name in ('dawn.glb', 'dawn-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    # The whole place, to open in Blender.
    every = whole['placements'] + layout['moving']; keep = set()
    for i, s in enumerate(every):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", (parts.get(s['piece']) or by_name[s['piece']]).data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj); keep.add(obj.name)
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    bpy.context.scene['layout'] = json.dumps(layout); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'dawn.blend'), compress=True)


if __name__ == '__main__':
    main()
