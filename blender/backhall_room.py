"""The Back Hall, where the race of the Back Stairs begins, and the parts it shares with the Time Office. Run with

    blender --background --factory-startup --threads 2 --python blender/backhall_room.py

Writes src/assets/rooms/backhall.glb, backhall-layout.json and scenes/backhall.blend. PLAN_ONLY=1 checks the plan alone.
Same conventions as service_kit.py, whose tiles and helpers are used: GAME axes, x right, y up, z out of the wall. Pieces of the
whole room stand in the room's own frame: d metres behind the entrance is z = -d.

Everything here pulls to the exit: the tiles of the floor shrink and close in, the iron ribs follow each other faster and faster,
the aprons hang in a draught, and over the door twenty-four bells tremble without a sound. The Time Office (timeoffice_room.py)
is built from the same functions the other way round: there the floor opens.
"""
import json
import math
import os
import shutil
import struct
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import service_kit as sk
from service_kit import *

ROOMS = lib.ROOMS
DRAFT = os.path.join(tempfile.gettempdir(), 'back-stairs-draft')
BAIZE, SLATE, LIME, ENAMEL_ = rgb('#1f5238'), rgb('#39403a'), rgb('#9c9271'), rgb('#cfc4a0')
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


# ================================================================ parts for both rooms
def floor_quad(p, x0, x1, d0, d1, y, tone, ao=False): p.face([(x0, y, -d0), (x1, y, -d0), (x1, y, -d1), (x0, y, -d1)], tone, ao)


LETTERS = {
    'A': [[(0, 0), (.43, 1)], [(.43, 1), (.86, 0)], [(.17, .32), (.69, .32)]], 'B': [[(.55, .53), (.84, .38), (.84, .15), (.62, 0), (.08, 0), (.08, 1), (.55, 1), (.76, .87), (.76, .66), (.55, .53), (.08, .53)]],
    'C': [[(.84, .78), (.62, 1), (.28, 1), (.05, .75), (.05, .25), (.28, 0), (.62, 0), (.84, .22)]], 'E': [[(.78, 1), (.08, 1), (.08, 0), (.80, 0)], [(.08, .52), (.62, .52)]],
    'G': [[(.84, .78), (.62, 1), (.28, 1), (.05, .75), (.05, .25), (.28, 0), (.62, 0), (.82, .20), (.82, .46), (.50, .46)]], 'H': [[(.08, 0), (.08, 1)], [(.80, 0), (.80, 1)], [(.08, .52), (.80, .52)]],
    'I': [[(.08, 0), (.08, 1)]], 'K': [[(.08, 0), (.08, 1)], [(.82, 1), (.10, .40)], [(.32, .58), (.86, 0)]], 'N': [[(.08, 0), (.08, 1)], [(.08, 1), (.80, 0)], [(.80, 0), (.80, 1)]],
    'O': [[(.28, 0), (.62, 0), (.85, .25), (.85, .75), (.62, 1), (.28, 1), (.05, .75), (.05, .25), (.28, 0)]], 'Q': [[(.28, 0), (.62, 0), (.85, .25), (.85, .75), (.62, 1), (.28, 1), (.05, .75), (.05, .25), (.28, 0)], [(.48, .30), (.92, -.10)]],
    'R': [[(.08, 0), (.08, 1), (.58, 1), (.80, .85), (.80, .62), (.58, .48), (.08, .48)], [(.44, .48), (.84, 0)]], 'T': [[(0, 1), (.86, 1)], [(.43, 1), (.43, 0)]], 'U': [[(.08, 1), (.08, .24), (.30, 0), (.58, 0), (.80, .24), (.80, 1)]],
    'W': [[(0, 1), (.24, 0)], [(.24, 0), (.50, .80)], [(.50, .80), (.76, 0)], [(.76, 0), (1.0, 1)]], 'Y': [[(0, 1), (.43, .48)], [(.86, 1), (.43, .48)], [(.43, .48), (.43, 0)]], '.': [[(.02, .08), (.18, .08)]]}


def words(p, text, x, y, z, h, tone, bold=.17):
    """Painted capitals, centred on x, y."""
    s, gap = h * .74, .26; wide = lambda c: {' ': .42, 'I': .16, '.': .18, 'W': 1.0}.get(c, .86)
    x -= s * (sum(wide(c) + gap for c in text) - gap) / 2; t = h * bold / 2
    def grow(q, r):   # upright strokes reach as far as the round ones
        a, b = q[0] - r[0], q[1] - r[1]; return (q[0] + a / abs(b) * t, q[1] + math.copysign(t, b)) if abs(abs(q[1] - y) - h / 2) < 1e-6 and abs(b) > 2.8 * abs(a) else q
    for c in text:
        for line in LETTERS.get(c, ()):
            shut = line[0] == line[-1]; q = [(x + u * s, y - h / 2 + v * h) for u, v in (line[:-1] if shut else line)]
            if not shut: q = [grow(q[0], q[1])] + q[1:-1] + [grow(q[-1], q[-2])]
            p.sweep(q, [(t, z), (-t, z)], tone, shut)
        x += s * (wide(c) + gap)


def tilework(p, a, b, rows, neat=False):
    """Cream tiles from a to b over a black-green foot, a band of bottle-green ones and the rounded cap. Returns the height of its top."""
    Z, w, h, y0 = .026, .25, .125, .165; top = y0 + rows * h
    quad(p, a, b, 0, top + .283, .006, GROUT)
    n = max(1, round((b - a) / .5))
    for k in range(n):
        u, v = a + (b - a) * k / n + .002, a + (b - a) * (k + 1) / n - .002; p.mat = 'brass'
        p.run([(.046, 0), (.046, .118, .9), (.038, .140, 1.7), (.020, .156, 1.3)], u, v, DEEP * rng.uniform(.85, 1.15))
        p.run([(.026, top + .152, .7), (.044, top + .168, .8), (.052, top + .205, 1.1), (.044, top + .240, 1.6), (.0, top + .285, 1.4)], u, v, DEEP * rng.uniform(1.0, 1.35))
    m = math.ceil((b - a) / w) + 1
    for j in range(rows):
        for i in range(-1, m):
            u, v = max(a, a + (i + .5 * (j % 2)) * w), min(b, a + (i + 1 + .5 * (j % 2)) * w); y = y0 + j * h; x = (u + v) / 2
            if v - u < .03: continue
            tone = blend(TILE, OLD, (.10 if neat else .30) + (.4 if neat else .9) * fuzz(x * 1.3, y * 1.6, 2)) * rng.uniform(.92, 1.05) * (1 - .3 * max(0, .5 - y))
            if not neat and rng.random() < .06: tone = OLD * rng.uniform(.6, .95)
            sk.glazed(p, u + .003, v - .003, y + .003, y + h - .003, Z, tone, .0 if neat or v - u < .12 else .05)
    p.mat = 'brass'; quad(p, a, b, top + .004, top + .022, Z + .003, DEEP * 1.3); m = max(1, round((b - a) / .25)); w = (b - a) / m
    for i in range(m):
        u = a + i * w; t = GREEN * rng.uniform(.75, 1.15); p.face([(u + .003, top + .028, Z), (u + w - .003, top + .028, Z), (u + w - .003, top + .148, Z), (u + .003, top + .148, Z)], [t * .8, t * .9, t * 1.25, t * 1.1])
        x, y = u + w / 2, top + .088; p.face([(x - .055, y, Z + .002), (x, y - .032, Z + .002), (x + .055, y, Z + .002), (x, y + .032, Z + .002)], TILE * rng.uniform(.65, .85), False)
    p.mat = 'walnut'; return top + .285


def plaster(p, a, b, y0, y1, H, neat=False, soot=0.0):
    """Limewash, darker toward the ceiling, with the thin green line every servants' passage has."""
    nx, ny = max(1, round((b - a) / .8)), max(1, round((y1 - y0) / .6))
    def tone(u, v):
        x, y = a + (b - a) * u, y0 + (y1 - y0) * v; damp = fuzz(x * .5, y * .7, 5)
        return LIME * (1 - soot * min(1, max(0, (y - 2.2) / 1.2))) * (.98 - (.12 if neat else .52) * (y / H) ** 2.4) * (1 + (.12 if neat else .30) * damp)
    sheet(p, a, b, y0, y1, .004, nx, ny, tone)


def wall_bay(name, w, H, rows, neat=False):
    p = Kit(name, 3); top = tilework(p, -w / 2, w / 2, rows, neat); plaster(p, -w / 2, w / 2, top, H, H, neat)
    quad(p, -w / 2, w / 2, top + .42, top + .45, .006, GREEN * .9, False)
    if not neat:
        for x, low, wide in ((-.9, 2.5, .02), (.62, 3.0, .014), (.70, 2.7, .010)): streak(p, x, H - .02, low, wide, rgb('#54472a'), .006)
    return p.done(.30, .32, dirt=.35 if neat else .7)


def end_wall(p, W, H, rows, spans, neat=False, soot=0.0):
    """What stands at both sides of a door and over it. The opening is 2.4 x 3.5 m."""
    for a, b in spans:
        top = tilework(p, a, b, rows, neat); plaster(p, a, b, top, H, H, neat, soot); quad(p, a, b, top + .42, top + .45, .006, GREEN * .9, False)
    plaster(p, -1.2, 1.2, 3.5, H, H, neat, soot)


def pier(name, high):
    """A pier of green tiles that takes the foot of a rib."""
    p = Kit(name, 4); w, d = .34, .125; n = round(high / .22); h = high / n
    p.wrap([(0, 0), (0, high)], w - .01, d - .006, GROUT)
    for j in range(n):
        for i in (-1, 0): sk.glazed(p, i * w / 2 + .003, (i + 1) * w / 2 - .003, j * h + .003, (j + 1) * h - .003, d, (GREEN if j else DEEP * 1.4) * rng.uniform(.75, 1.1), .06)
        p.mat = 'brass'
        for s in (-1, 1): q = [(s * w / 2, j * h + .003, 0), (s * w / 2, j * h + .003, d - .003), (s * w / 2, (j + 1) * h - .003, d - .003), (s * w / 2, (j + 1) * h - .003, 0)]; p.face(q[::-s], GREEN * rng.uniform(.6, .9))
        p.mat = 'walnut'
    p.wrap([(-.01, high - .09), (.02, high - .07, .8), (.03, high - .02, 1.4), (.03, high, 1.2)], w, d, STEEL, top=1)
    return p.done(.30, .30)


def tile_floor(name, W, L, lane, lines, seed=5, moon=None, scuffs=0):
    """The way from door to door in cream tiles, `lane` = half its width at the entrance and at the exit, slate at both sides."""
    p = Kit(name, seed); half = lambda d: lane[0] + (lane[1] - lane[0]) * d / L; band, m, k = .15, 6, 6
    floor_quad(p, -W / 2, W / 2, 0, L, .001, BLACK * .6)
    def shade(x, d):
        near = min(W / 2 - abs(x), d, L - d); t = .50 + .50 * min(1, max(0, near) / 1.1)
        return t * (1 + .30 * fuzz(x * .6, d * .6, 4))
    def tile(q, tone, y=.004): p.face([(x, y, -d) for x, d in q], [tone * shade(x, d) if moon is None else tone * shade(x, d) + (tone + .13) * moon(x, d) for x, d in q], False)
    for r, (d0, d1) in enumerate(zip(lines, lines[1:])):
        a, b, g = d0 + .004, d1 - .004, .004
        for c in range(m):
            X = lambda q, d: half(d) * (2 * q / m - 1); worn = 1 - .22 * abs(2 * (c + .5) / m - 1)
            t = (TILE * .74 if (r + c) % 2 else blend(OLD, SLATE, .42) * .62) * worn * rng.uniform(.84, 1.06); tile([(X(c, a) + g, a), (X(c + 1, a) - g, a), (X(c + 1, b) - g, b), (X(c, b) + g, b)], t)
        for s in (-1, 1):
            p.mat = 'brass'; q = [(s * half(a) + s * g, a), (s * (half(a) + band), a), (s * (half(b) + band), b), (s * half(b) + s * g, b)]; tile(q[::s] if s > 0 else [q[1], q[0], q[3], q[2]], GREEN * rng.uniform(.85, 1.2)); p.mat = 'walnut'
            X = lambda q, d: half(d) + band + (W / 2 - half(d) - band) * q / k
            for c in range(k):
                q = [(s * X(c, a) + s * g, a), (s * X(c + 1, a) - s * g, a), (s * X(c + 1, b) - s * g, b), (s * X(c, b) + s * g, b)]; tile(q if s > 0 else [q[1], q[0], q[3], q[2]], SLATE * rng.uniform(.62, 1.35))
    for k in range(scuffs):   # soles, always in the same direction, closer together where everybody has to slow down for the door
        d = L * (.06 + .90 * rng.random() ** .7); x = rng.gauss(0, .42) * half(d); long, w = rng.uniform(.25, .85), rng.uniform(.006, .017); lean = -x * .10 * long; p.face([(x - w, .0060, -d), (x + w, .0060, -d), (x + lean + w * .3, .0060, -min(L - .1, d + long)), (x + lean - w * .3, .0060, -min(L - .1, d + long))], blend(OLD, BLACK, .5) * rng.uniform(.30, .55), False)
    return p.done(.1, 1, dirt=.45)


def pendant(p, long, globe=False):
    """A lamp on its flex, under an enamelled shade or in an opal globe; it hangs down from the origin."""
    p.mat = 'brass'; p.pipe([(0, 0, 0), (0, -long * .5, 0), (0, -long, 0)], .011, IRON * 1.6, 4)
    with p.stand(0, -long, 0):
        p.turn([(.066, -.13, .8), (.050, -.10, .9), (.050, -.03, 1.1), (.022, .02, 1.4)], GOLD, 10)
        if globe:
            p.turn([(.070, -.150, 1.5), (.085, -.135, 1.1), (.060, -.12, 1.4)], GOLD, 12); p.mat = 'glow-lamp'; p.turn([(.165 * math.sin(k * PI / 8), -.29 - .165 * math.cos(k * PI / 8)) for k in range(8)], PAGE, 16); p.mat = 'walnut'; return
        p.turn([(.335, -.372, .9), (.345, -.355, 1.8), (.305, -.27, 1.1), (.18, -.165, 1.0), (.062, -.125, 1.3)], GREEN * 1.35, 18)
        p.turn([(.062, -.135, 1.3), (.18, -.178, 1.5), (.300, -.280, 1.5), (.332, -.372, 1.2)], ENAMEL_ * 1.3, 18)
        p.mat = 'glow-lamp'; p.turn([(0, -.385), (.045, -.362), (.064, -.31), (.050, -.24), (.030, -.17)], PAGE, 10)
    p.mat = 'walnut'


def call_bell(p, s=1.0, out=.025):
    """A servants' bell on its spring. Origin where the spring is fixed; it hangs 0.12 + 0.15 s metres down and `out` before it."""
    q = [((.014 + .0085 * t) * math.cos(t * 2.1 + 1.6), (.014 + .0085 * t) * math.sin(t * 2.1 + 1.6), .012 * t) for t in (0, .75, 1.5, 2.25, 3.0, 3.75)]
    p.pipe(q + [(.022, -.050, .05 + out * .45), (0, -.075, out), (0, -.122, out)], .0085, GOLD * 1.1, 4)
    with p.moved((0, -.115 - .115 * s, out)), p.moved(rot=UP):
        p.turn([(.088 * s, 0, 1.8), (.064 * s, .032 * s, .95), (.052 * s, .080 * s, 1.1), (.032 * s, .108 * s, 1.5), (0, .118 * s, 1.4)], GOLD * 1.05, 10); p.turn([(0, .074 * s, .2), (.085 * s, 0, .45)], GOLD, 10)
        p.turn([(0, -.030 * s, 1.5), (.018 * s, -.012 * s, 1.1), (.005, .03 * s, .5)], IRON * 2, 5)


def dial(p, x, y, z, r, hour, minute, mat='walnut', tone=None):
    """A clock face with strokes for the hours, no figures."""
    p.mat = 'brass'; p.sweep(disc_at(x, y, r * 1.13, 20), [(0, z - .02), (0, z + .016, 1.1), (-.05 * r, z + .034, 1.7), (-.13 * r, z + .010, .8)], GOLD * .9); p.mat = mat; p.face([(a, b, z + .004) for a, b in disc_at(x, y, r * 1.02, 20)], ENAMEL_ * 1.1 if tone is None else tone, False); p.mat = 'walnut'
    def hand(turn, back, long, w, h, t=BLACK):
        s, c = math.sin(turn), math.cos(turn); p.face([(x + s * u + c * v, y + c * u - s * v, h) for u, v in ((-back, w * .7), (long * .7, w), (long, 0), (long * .7, -w), (-back, -w * .7))], t, False)
    for k in range(12):
        s, c = math.sin(k * PI / 6), math.cos(k * PI / 6); w, a = (.036 * r, .74 * r) if k % 3 == 0 else (.018 * r, .82 * r)
        p.face([(x + s * u + c * v, y + c * u - s * v, z + .006) for u, v in ((a, w), (.95 * r, w), (.95 * r, -w), (a, -w))][::1], BLACK, False)
    hand((hour + minute / 60) * PI / 6, .14 * r, .55 * r, .055 * r, z + .009); hand(minute * PI / 30, .18 * r, .84 * r, .036 * r, z + .012); p.stud(x, y, z + .012, .06 * r, GOLD, .7)


def disc_at(x, y, r, n): return [(x + r * math.cos(a), y + r * math.sin(a)) for a in (k / n * math.tau for k in range(n))]


CARD, STAMP = (-.205, 1.52, .245), (.205, 1.515, .255)
def timeclock():
    """The machine both rooms share: x -0.35..0.35, y 0.95..2.25, z 0..0.35. `card` stands in the mouth, `stamp` is the lever."""
    p = Kit('timeclock', 6); t = OAK * 1.35
    p.wrap([(-.13, .95, .5), (-.05, .99, .8), (-.03, 1.03, 1.3), (0, 1.06, 1.1), (.012, 1.075, 1.5), (0, 1.09, .8), (0, 1.47), (.012, 1.485, 1.3), (.020, 1.505, 1.5), (.010, 1.520, 1.4)], .62, .325, t)
    p.face([(-.18, .95, 0), (.18, .95, 0), (.18, .95, .195), (-.18, .95, .195)], t * .4)
    p.face([(-.32, 1.52, .335), (.32, 1.52, .335), (.32, 1.52, .15), (-.32, 1.52, .15)], t * 1.4)
    p.wrap([(0, 1.52), (0, 2.03), (.012, 2.045, .8), (.030, 2.075, 1.4), (.035, 2.10, 1.5), (.010, 2.115, 1.2)], .60, .185, t)
    arc = [(.345 * math.cos(a), 2.112 + .138 * math.sin(a)) for a in (k / 10 * PI for k in range(11))]   # rounded head
    p.sweep(arc + [(-.345, 2.10), (.345, 2.10)], [(0, 0), (0, .205), (-.014, .220, 1.6), (-.030, .212, .8)], t, cap=1.05); hall.shell(p, 0, 2.128, .214, .085, GOLD * .8, 5)
    for s in (-1, 1): p.sweep(rect(.050, .46, s * .262, 1.775), [(0, .185), (-.008, .200, 1.5)], t, cap=1.1)
    dial(p, 0, 1.815, .190, .172, 11, 58, 'glow-dial', PAGE)
    p.sweep(rect(.50, .30, 0, 1.28), [(0, .325), (-.010, .343, 1.6), (-.030, .331, .7)], t, cap=1.05); p.mat = 'brass'
    p.sweep(notched(.24, .20, 0, 1.28, .03), [(0, .331), (-.005, .340, 1.4)], GOLD * .55, cap=.85); p.mat = 'walnut'; hall.keyhole(p, 0, 1.285, .339, .13, GOLD * 1.1)
    p.mat = 'brass'
    with p.stand(CARD[0], 1.52, CARD[2]): p.sweep(rect(.170, .062), [(0, 0), (0, .016, 1.3), (-.008, .021, 1.7), (-.018, .012, .7)], GOLD, cap=.02)   # the mouth
    with p.stand(STAMP[0], 1.52, STAMP[2]): p.sweep(rect(.085, .10), [(0, 0), (-.004, .012, 1.5)], GOLD * .8, cap=.8)
    p.mat = 'walnut'; root = p.done(.22, .32, dirt=.4)
    s = Kit('stamp', 7); s.mat = 'brass'
    with s.moved(rot=SIDE): s.turn([(0, -.030, .8), (.026, -.028), (.026, .028, 1.3), (0, .030, 1.3)], ZINC * 1.1, 10)
    s.pipe([(0, 0, 0), (0, .10, .004), (0, .205, 0)], lambda q: .0125 - .004 * q, GOLD * 1.1, 6)
    with s.stand(0, .19, 0): s.turn([(.010, 0), (.018, .008, 1.4), (.012, .018)], GOLD, 7)
    s.globe(0, .242, 0, .037, RED * 1.5, 10, 6); stamp = s.done(.12, .5, dirt=.2)
    c = Kit('card', 8)
    for turn in (0, 180):
        with c.moved(rot=(0, turn, 0)):
            quad(c, -.066, .066, -.055, .170, .0012, ENAMEL_ * 1.25, False); quad(c, -.060, .060, .132, .160, .0022, GREEN * 1.1, False)
            for k in range(4): quad(c, -.056, .056 - .03 * (k % 2), .112 - k * .024, .117 - k * .024, .0022, BLACK * 4, False)
    return root, [('stamp', stamp, STAMP), ('card', c.done(.05, 1, dirt=0), CARD)]


def cloth_row(p, rows, tone, folds):
    """Hanging cloth: rows of (y, x0, x1, z), folds run down it."""
    n = 11; out = []
    for y, a, b, z, deep in rows: out.append([(a + (b - a) * j / (n - 1), y + .010 * math.sin(j * 2.1), z + deep * (.5 + .5 * math.sin(j * folds + y * 1.1))) for j in range(n)])
    p.grid(out, lambda i, j: tone * (.62 + .62 * (.5 + .5 * math.sin(j * folds + rows[i][0] * 1.1)) + .04 * i))


# ================================================================ the Back Hall
W, L, H = 12.0, 14.0, 4.6
RIBS = [3.40, 6.15, 8.40, 10.20, 11.65, 12.85]
X0, X1, XB, FOOT, RUN, RISE, N = -5.98, -4.74, -4.60, 4.70, .235, .22, 11
TOP = FOOT + N * RUN                      # here the stair goes into its box
LAMP = (0, 4.372, RIBS[1])
HOOKS = [.62 + .58 * i for i in range(10)]
brow = lambda x: 4.452 - .0034 * x ** 4   # the line of the bells


def ceiling():
    """Whitewashed brick between the ribs, and the wires of the bells, which all run the same way."""
    p = Kit('ceiling', 9); lines = [0] + RIBS + [L]; foot, rise = 4.47, .115
    for d0, d1 in zip(lines, lines[1:]):
        c, m = (d1 - d0) / 2, max(3, round((d1 - d0) / .30)); R = (c * c + rise * rise) / (2 * rise); a0 = math.asin(c / R); mid = foot + rise - R
        at = lambda x, a, o=0: (x, mid + (R + o) * math.cos(a), max(-d1, min(-d0, (R + o) * math.sin(a) - (d0 + d1) / 2)))
        for i in range(4): a, b = -a0 + 2 * a0 * i / 4, -a0 + 2 * a0 * (i + 1) / 4; p.face([at(-W / 2, a, .012), at(W / 2, a, .012), at(W / 2, b, .012), at(-W / 2, b, .012)], MORTAR * 1.2, False)
        for i in range(m):
            a, b = -a0 + 2 * a0 * (i + .03) / m, -a0 + 2 * a0 * (i + .97) / m; n = 10
            for k in range(n + i % 2):
                u, v = max(-W / 2, -W / 2 + (k - .5 * (i % 2)) * W / n) + .012, min(W / 2, -W / 2 + (k + 1 - .5 * (i % 2)) * W / n) - .012
                bare = fuzz((u + v) * .3, d0 + i * .5, 12) > .36; t = rng.uniform(.80, 1.06); edge = lambda x: .62 + .38 * min(1, (W / 2 - abs(x)) / 2.2)
                p.face([at(u, a), at(v, a), at(v, b), at(u, b)], [(BRICK * .62 if bare else blend(WHITE, rgb('#5d5136'), .30 + 1.3 * fuzz(x * .4, y * .5 + d0, 6)) * .62) * t * edge(x) for x, y in ((u, a), (v, a), (v, b), (u, b))], False)
    for k in range(12):
        x = -3.95 + 7.9 * k / 11; far = x * 1.38; y = lambda q: min(4.352, brow(q) + .05)
        p.pipe([(far, 4.34, -.03), (far * .97, 4.352, -.5), (x * 1.12, 4.352, -9.5), (x, y(x), -13.44)], .009, IRON * 2.4, 3)
    for d in (3.40, 8.40, 11.65):
        for k in range(12): x = -3.95 + 7.9 * k / 11; q = x * (1.38 - .26 * min(1, d / 9.5)) if d < 9.5 else x * (1.12 - .12 * (d - 9.5) / 3.94); p.block(.05, .03, .07, q, 4.362, -d, IRON * 1.6, 'T')
    return p.done(.3, .5, dirt=.5)


def rib():
    """Riveted iron, flat over the way, coming down to the piers at both walls. Origin on the floor in its middle."""
    p = Kit('rib', 10); half = [0, 1.4, 2.8, 4.0, 4.6, 5.1, 5.55, 5.985]; xs = [-x for x in half[:0:-1]] + half; low = lambda x: 4.40 - 1.13 * (max(0, abs(x) - 4.0) / 1.985) ** 2; t = STEEL * .95
    def tone(x, y): return blend(t, RUST, .15 + 1.2 * fuzz(x * .7, y * 2, 4))
    for a, b in zip(xs, xs[1:]):
        for s in (-1, 1):
            q = [(a, low(a), s * .045), (b, low(b), s * .045), (b, 4.598, s * .045), (a, 4.598, s * .045)]; p.face(q[::s], [tone(x, y) * (1.1 if y < 4.5 else .6) for x, y, _ in q[::s]])
            q = [(a, low(a) - .028, s * .12), (b, low(b) - .028, s * .12), (b, low(b) + .004, s * .12), (a, low(a) + .004, s * .12)]; p.face(q[::s], t * 1.7)
        p.face([(a, low(a) - .028, -.12), (b, low(b) - .028, -.12), (b, low(b) - .028, .12), (a, low(a) - .028, .12)], [tone(a, 1) * .9, tone(b, 1) * .9, tone(b, 2), tone(a, 2)])
    for k in range(17):
        x = -5.6 + k * .7
        for s in (-1, 1): bolt(p, (x, low(x) + .075, s * .045), (0, 0, 0) if s > 0 else BACK, .020, t * 1.5); bolt(p, (x + .2, low(x + .2) - .028, s * .085), DOWN, .017, t * 1.2)
    return p.done(.30, .34, dirt=.8)


def baize(p, x0, x1, y0, y1):
    """The green baize of the guests' side, nailed on in lozenges, rubbed bare where hands push."""
    p.sweep(rect(x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2), [(0, 0), (0, .070, 1.0), (-.018, .085, 1.6), (-.060, .078, 1.2), (-.070, .030, .6)], OAK * 1.2)
    a, b, c, d = x0 + .06, x1 - .06, y0 + .06, y1 - .06; nx, ny = 6, round((d - c) / ((b - a) / 6) / 1.35 / 2) * 2; at = lambda i, j: (a + (b - a) * i / nx, c + (d - c) * j / ny)
    def tone(j, i): x, y = at(i, j); rub = math.exp(-((y - 1.35) / .33) ** 2 - ((abs(x) - 1.85) / .35) ** 2); return blend(BAIZE, rgb('#8a8a5a'), .75 * rub) * (1.45 if (i + j) % 2 else .55)
    first = p.add([(*at(i, j), .034 + (.045 if (i + j) % 2 else 0)) for j in range(ny + 1) for i in range(nx + 1)], [tone(j, i) for j in range(ny + 1) for i in range(nx + 1)])
    for j in range(ny):   # every cell is folded from button to button
        for i in range(nx): k = first + j * (nx + 1) + i; r, u, v = k + 1, k + nx + 2, k + nx + 1; [p.tie(q, False) for q in (((k, r, u), (k, u, v)) if (i + j) % 2 == 0 else ((k, r, v), (r, u, v)))]
    p.mat = 'brass'
    for j in range(1, ny):
        for i in range(1, nx):
            if (i + j) % 2 == 0: p.stud(*at(i, j), .036, .020, GOLD * 1.1, .8)
    p.mat = 'walnut'


def entry_wall():
    p = Kit('entry_wall', 11); end_wall(p, W, H, 10, [(-6, -3.06), (3.06, 6)])
    for s in (-1, 1):
        a, b = sorted((s * 1.2, s * 3.06)); quad(p, a, b, 0, H, .004, LIME * .5); a, b = sorted((s * 1.64, s * 3.04)); baize(p, a, b, .16, 3.42)
        p.run([(.05, 0), (.05, .13, .9), (.03, .16, 1.5)], a, b, DEEP * 1.1)
    return p.done(.30, .30, dirt=.7)


def notice(p, x, y):
    """The first of the house's two notices."""
    w, h = 2.32, 1.50
    p.sweep(rect(w, h, x, y), [(.05, .02), (.05, .060, 1.0), (.030, .080, 1.6), (0, .060, .8)], OAK * 1.2); p.mat = 'brass'; quad(p, x - w / 2, x + w / 2, y - h / 2, y + h / 2, .060, ENAMEL_ * 1.12)
    for o, t in ((.045, GREEN * .9), (.075, None)):
        if t is not None: p.sweep(rect(w - 2 * o, h - 2 * o, x, y), [(0, .062), (-.018, .062)], t)
    p.mat = 'walnut'
    for k, (line, t) in enumerate((('BE QUICK.', DEEP * .6), ('BE QUIET.', DEEP * .6), ('BE GONE.', RED * 1.25))): words(p, line, x, y + .435 - k * .435, .064, .295, t, .19)
    p.mat = 'brass'
    for a in (-1, 1):
        for b in (-1, 1): p.stud(x + a * (w / 2 - .035), y + b * (h / 2 - .035), .061, .016, GOLD, .7)
    p.mat = 'walnut'


def card_rack(p, x, y, cols=5, rows=5):
    """Time cards, each with its number. One is not there."""
    w, h, t = cols * .215 + .10, rows * .235 + .12, OAK * 1.2; n = 0
    p.sweep(rect(w, h, x, y), [(0, 0), (0, .060), (-.012, .074, 1.6), (-.034, .066, .8), (-.034, .030, .6)], t, cap=.45)
    for j in range(rows):
        for i in range(cols):
            cx, cy = x + (i - (cols - 1) / 2) * .215, y + ((rows - 1) / 2 - j) * .235 - .015; n += 1
            if n != 14:
                with p.moved((cx, cy + .045 + .014 * ((i * 7 + j * 3) % 3), .043), (0, 0, (-2, 1.5, 0, 2.5)[(i + 2 * j) % 4])):
                    quad(p, -.080, .080, -.10, .092, 0, ENAMEL_ * rng.uniform(1.0, 1.25), False); quad(p, -.074, .074, .066, .084, .0015, GREEN * 1.1, False); number(p, f'{n:02d}', 0, .026, .0015, .046, BLACK)
            p.run([(.030, cy - .075), (.066, cy - .072, 1.0), (.070, cy - .004, 1.3), (.064, cy + .004, 1.8), (.046, cy, .6)], cx - .104, cx + .104, t * 1.15)


def exit_wall():
    p = Kit('exit_wall', 12); end_wall(p, W, H, 10, [(XB, -1.2), (1.2, 6)], soot=.55); notice(p, -3.12, 2.02)
    with p.moved((0, 0, .030)): card_rack(p, 4.72, 1.72)   # in front of the rounded cap of the tiles
    return p.done(.28, .32, dirt=.55)


def bells():
    """Twenty-four call bells over the exit. The board is the root; the bells hang in `ring`, which trembles."""
    p = Kit('bells', 13); n = 24; X = 4.18; xs = [-X + 2 * X * k / n for k in range(n + 1)]; Z, h = .46, .095; t = OAK * 1.15
    for a, b in zip(xs, xs[1:]):
        ya, yb = brow(a), brow(b)
        la, lb = (4.112 - .216 * max(0, abs(x) - 1.90) ** 2 - y for x, y in ((a, ya), (b, yb)))   # painted board behind the bells, clear of the door
        p.face([(a, ya + la, Z - .02), (b, yb + lb, Z - .02), (b, yb - h, Z - .02), (a, ya - h, Z - .02)], [DEEP * 1.1, DEEP * 1.1, DEEP * 1.9, DEEP * 1.9]); p.face([(a, ya + la, 0), (b, yb + lb, 0), (b, yb + lb, Z), (a, ya + la, Z)], t * .4)
        p.face([(a, ya + la, Z), (b, yb + lb, Z), (b, yb + lb + .030, Z), (a, ya + la + .030, Z)], t * 1.5)
        for (z0, o0), (z1, o1), s in (((Z - .02, -h), (Z, -h), .5), ((Z, -h), (Z + .022, -h + .02), 1.5), ((Z + .022, -h + .02), (Z + .010, -h + .05), .8), ((Z + .010, -h + .05), (Z + .010, h - .04), 1.0), ((Z + .010, h - .04), (Z + .030, h - .01), 1.5), ((Z + .030, h - .01), (Z, h + .012), 1.3), ((Z, h + .012), (0, h + .012), .7)):
            p.face([(a, ya + o0, z0), (b, yb + o0, z0), (b, yb + o1, z1), (a, ya + o1, z1)], t * s)
    for s in (-1, 1): y = brow(X); q = [(s * X, 2.989, 0), (s * X, 2.989, Z + .01), (s * X, y + h, Z + .01), (s * X, y + h, 0)]; p.face(q[::-s], t * .9)
    for k in (1, 7, 17, 23):   # iron brackets below the ends, clear of the door
        if abs(xs[k]) > 2.2: y = 4.112 - .216 * (abs(xs[k]) - 1.90) ** 2; p.pipe([(xs[k], y - .36, .02), (xs[k], y - .30, .10), (xs[k], y - .03, .40), (xs[k], y, .44)], .016, IRON * 1.7, 4)
    mids = [(a + b) / 2 for a, b in zip(xs, xs[1:])]; p.mat = 'brass'
    p.pipe([(x, brow(x) + .012, Z + .028) for x in xs], .013, GOLD * .8, 5)   # the rail that hides where the springs begin
    p.mat = 'walnut'; root = p.done(.25, .36, dirt=.5)
    at = (0, 4.40 - 6, Z); q = Kit('bells_ring', 14); q.mat = 'brass'
    for k, x in enumerate(mids):
        s = 1.50 + .42 * (abs(x) / X) ** 2; lean = (13, -9, 16, -14, 7, -17, 11, -6)[k % 8]
        with q.moved((x, brow(x) + .012 - at[1], .040), (0, 0, lean if abs(x) > 1.9 else lean * .6)): call_bell(q, s, .20)
    return root, [('ring', q.done(.12, .42, dirt=.25), at)]


def lamp():
    p = Kit('lamp', 15); p.mat = 'brass'
    with p.stand(0, 0, 0): p.turn([(.030, -.035, .8), (.075, -.018, 1.3), (.085, 0, 1.0)], IRON * 1.8, 10)
    root = p.done(.1, .5, dirt=.2); q = Kit('lamp_sway', 16); pendant(q, 1.0)
    return root, [('sway', q.done(.2, .5, [((0, -1.32, 0), WARM, .8, .5)], dirt=.2), (0, -.02, 0))]


def stair():
    """Steep, worn, and shut with a chain. After eleven steps it goes into a boarded box and into the dark."""
    p = Kit('stair', 17); oak = OAK * 1.15; w = X1 - X0
    for k in range(N + 5):
        d, y, t = FOOT + k * RUN, k * RISE, max(.02, 1 - max(0, k - N + 1.5) * .26)
        parts = [(0, .24), (.24, .5), (.5, .76), (.76, 1)]; worn = lambda q: 1.0 + .75 * math.exp(-((q - .5) / .22) ** 2)
        for a, b in parts:
            u, v = X0 + a * w, X0 + b * w; p.face([(u, y, -d), (v, y, -d), (v, y + RISE, -d), (u, y + RISE, -d)], [oak * .45 * t, oak * .45 * t, oak * .8 * t, oak * .8 * t])
            p.face([(u, y + RISE, -d + .03), (v, y + RISE, -d + .03), (v, y + RISE, -d - RUN), (u, y + RISE, -d - RUN)], [oak * worn(a) * t * 1.15, oak * worn(b) * t * 1.15, oak * worn(b) * t * .6, oak * worn(a) * t * .6])
        p.face([(X0, y + RISE - .035, -d + .03), (X1, y + RISE - .035, -d + .03), (X1, y + RISE, -d + .03), (X0, y + RISE, -d + .03)], oak * 1.6 * t)
        if k < N:
            z0, z1 = -d - RUN, -d; p.face([(X1, 0, z1), (X1, 0, z0), (X1, y + RISE, z0), (X1, y + RISE, z1)], [GREEN * (.40 if k % 2 else .48)] * 2 + [GREEN * (.80 if k % 2 else .95)] * 2)
            p.face([(X1, y + RISE - .035, z1 + .03), (X1, y + RISE - .035, z1), (X1, y + RISE, z1), (X1, y + RISE, z1 + .03)], oak)
    slope = lambda d: (d - FOOT) / RUN * RISE
    q = [(X1 + .022, max(0, slope(d) - o), -d) for d, o in ((FOOT + .02, .10), (TOP, .10), (TOP, -.14), (FOOT + .02, -.14))]; p.face(q, oak * 1.25)   # the string
    p.face([(X1, slope(FOOT) + .15, -FOOT - .02), (X1 + .022, slope(FOOT) + .15, -FOOT - .02), (X1 + .022, slope(TOP) + .15, -TOP), (X1, slope(TOP) + .15, -TOP)], oak * 1.6)
    # inside of the box: black
    ink = BLACK * .35; far = TOP + 5 * RUN
    p.face([(X0, 2.0, -TOP), (X0, 2.0, -far), (X0, H, -far), (X0, H, -TOP)], [oak * .30, ink, ink, oak * .22], False)
    p.face([(X1, 2.0, -far), (X1, 2.0, -TOP), (X1, H, -TOP), (X1, H, -far)], ink, False); p.face([(X0, 2.0, -far), (X1, 2.0, -far), (X1, H, -far), (X0, H, -far)], ink * .5, False); p.face([(X0, 4.32, -far), (X1, 4.32, -far), (X1, 4.32, -TOP), (X0, 4.32, -TOP)], ink, False)
    # its front: jambs and lintel round the hole
    with p.moved((0, 0, -TOP)):
        quad(p, X1 - .02, XB, 0, H, .004, GREEN * .75); quad(p, -6, XB, 4.26, H, .004, GREEN * .8)
        y0 = N * RISE; p.sweep([(X1 - .03, y0 - .1), (X1 - .03, 4.24), (X0 + .115, 4.24), (X0 + .115, y0 - .1)], [(.11, 0), (.11, .045, 1.0), (.09, .062, 1.6), (.02, .040, 1.0), (0, .030, 1.3), (0, -.10, .4)], oak * 1.1, False)
    # its long side: boards, a rail with hooks
    with p.moved((XB, 0, -TOP), (0, 90, 0)):
        long, m = L - TOP, 32; quad(p, 0, long, 0, H, .001, BLACK * .8, False)
        for k in range(m):
            a, b = long * k / m + .004, long * (k + 1) / m - .004; f = rng.uniform(.82, 1.12)
            for y0, y1, t in ((.16, 1.86, GREEN * .85), (2.12, H, LIME * .92)): p.face([(a, y0, .012), (b, y0, .012), (b, y1, .012), (a, y1, .012)], [t * f * s for s in ((.62, .62, 1.08, 1.08) if y0 < 1 else (1.0, 1.0, .62, .62))])
        p.run([(.05, 0), (.05, .12, .9), (.035, .15, 1.5), (.012, .165, 1.3)], 0, long, DEEP * 1.1, 'L')
        p.run([(.012, 1.85), (.045, 1.865, .8), (.052, 1.90, 1.2), (.052, 2.07, 1.0), (.045, 2.11, 1.6), (.012, 2.13, 1.4)], 0, long, oak * 1.2, 'L'); p.mat = 'brass'
        for u in HOOKS:
            p.stud(u, 2.02, .052, .022, GOLD * .8, .5); p.pipe([(u, 2.02, .055), (u, 1.995, .115), (u, 2.02, .150), (u, 2.055, .152)], .0095, GOLD, 4)
        p.mat = 'walnut'
    with p.moved((-6, 0, -RIBS[1]), (0, 90, 0)): p.wrap([(-.10, 2.80, .5), (-.02, 3.02, .9), (0, 3.12, 1.2), (.02, 3.14, 1.5), (.02, 3.24, 1.1)], .34, .13, STEEL, top=1)   # the shoe of the rib that has no pier here
    # rail on the open side, the post, the chain and the second notice
    p.mat = 'brass'; x = X1 - .045; iron = IRON * 1.9
    for k in range(1, N, 2): d = FOOT + (k + .5) * RUN; y = (k + 1) * RISE; p.pipe([(x, y, -d), (x, slope(d) + 1.0, -d)], .014, iron, 4)
    p.pipe([(x, .98, -FOOT + .02), (x, slope(FOOT + .3) + 1.0, -FOOT - .3), (x, slope(TOP - .1) + 1.0, -TOP + .1), (x, slope(TOP + .4) + 1.0, -TOP - .4)], .026, GOLD * .75, 6)
    with p.stand(x, 0, -FOOT + .02): p.turn([(.050, 0, .7), (.050, .06, 1.3), (.030, .09), (.028, .94, 1.1), (.050, .97, 1.5), (.062, 1.04, 1.2), (.040, 1.10, 1.5), (0, 1.12, 1.5)], iron, 8)
    a, b = (X0 + .02, .92, -FOOT + .05), (x, .92, -FOOT + .05); m = 22
    p.pipe([(a[0] + (b[0] - a[0]) * k / m, .92 - .60 * (k / m) * (1 - k / m), a[2] + .01) for k in range(m + 1)], lambda q: .017 if round(q * m) % 2 else .007, ZINC * .8, 4)
    cx = (a[0] + b[0]) / 2
    for s in (-1, 1): p.pipe([(cx + s * .24, .795, a[2] + .01), (cx + s * .24, .70, a[2] + .02)], .006, ZINC, 3)
    p.mat = 'walnut'
    with p.moved((cx, .555, a[2] + .02), (0, 0, -2)):
        p.sweep(rect(.70, .32), [(0, -.010), (0, .010, 1.0), (-.008, .016, 1.6), (-.022, .012, .8)], RED * 1.0, cap=False); quad(p, -.33, .33, -.14, .14, .013, ENAMEL_ * 1.1, False)
        words(p, 'NO THROUGH', 0, .062, .0145, .082, BLACK, .19); words(p, 'WAY', 0, -.064, .0145, .082, BLACK, .19)
        p.face([(.35, -.16, -.010), (-.35, -.16, -.010), (-.35, .16, -.010), (.35, .16, -.010)], OAK * .5)
    return p.done(.40, .30, dirt=.6)


def apron(name, tone, trim, seed, draught=.30):
    """On its hook; the hem is drawn toward the exit, as if somebody had just run past. Origin on the floor, back at the rail."""
    p = Kit(name, seed); drift = lambda y: draught * (max(0, 2.0 - y) / 1.3) ** 1.7
    rows = [(y + .02, drift(y) - w, drift(y) + w * 1.05, .062 + .05 * (2 - y) / 1.3, deep) for y, w, deep in ((.70, .31, .085), (.95, .31, .075), (1.20, .285, .06), (1.40, .235, .045), (1.47, .165, .030), (1.70, .130, .020), (1.84, .105, .012))]
    cloth_row(p, rows, tone, 1.55); a, b = rows[-1][1:3]; p.pipe([(a + .012, 1.85, .075), (-.04, 1.98, .105), (0, 2.030, .125), (.04, 1.98, .105), (b - .012, 1.85, .075)], .010, trim, 4)
    y = 1.43; q = drift(y); p.pipe([(q - .24, y, .10), (q - .08, y - .015, .118), (q + .08, y - .012, .118), (q + .25, y, .10)], .014, trim, 4)
    for s, long in ((-1, .55), (1, .70)): x = q + s * .23; p.pipe([(x, y, .10), (x + .17 * draught, y - long * .5, .13), (x + .17 * draught + draught * long, y - long, .15)], lambda t: .012 - .004 * t, trim, 3)
    u = drift(1.14); p.face([(u - .13, 1.02, .172), (u + .15, 1.02, .172), (u + .14, 1.22, .155), (u - .13, 1.22, .155)], [tone * .8, tone * .8, tone * 1.25, tone * 1.25], False)
    return p.done(.20, .42, dirt=.5)


def lay(name, parts):
    """Joins finished pieces, each at its place, into one: [(object, x, z, turn)]."""
    for o, x, z, turn in parts: o.data.transform(Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')); o.data.update()
    return join([q[0] for q in parts], name)


def boots(p, x, z, turn, tone, long=.27):
    """One pair, heels to the wall."""
    for s in (-1, 1):
        with p.stand(x + s * .075, 0, z, (0, turn + s * 4, 0)):
            p.sweep([(-.045, .11), (-.038, -.02), (-.048, -.10), (-.025, -long + .09), (.025, -long + .09), (.048, -.10), (.038, -.02), (.045, .11)], [(0, 0, .5), (.004, .025, .8), (0, .055, 1.1), (-.012, .080, 1.5)], tone, cap=1.2)
            p.turn([(.050, .05), (.044, .13, 1.1), (.052, .27, 1.2), (.056, .285, 1.7), (.046, .285, .8), (.040, .16, .2)], tone, 8)


def boot_shelf(turns, stacks):
    """Five pairs of boots under a shelf with folded linen, 1.46 m wide. Origin at the wall."""
    q = Kit('boots_', 18); q.mat = 'brass'
    for k in range(5): boots(q, -.56 + k * .28, .14, turns[k], (rgb('#2a1c14'), rgb('#3c2618'), rgb('#1c1a1a'))[k % 3] * rng.uniform(1.2, 1.7))
    q.mat = 'walnut'; q.block(1.46, .035, .36, 0, .465, .20, OAK * 1.2, 'B')
    for x in (-.71, .71): q.block(.035, .45, .34, x, .225, .20, OAK * 1.1, 'BTD')
    with q.stand(0, 0, .20):
        for x, n in zip((-.44, 0, .44), stacks): folded(q, x, 0, .484, .36, .28, n, int(x * 50) + 60, SHEET * .95)
    return q


def things():
    """Along the right wall: supper that nobody took out of the lift, crates, and boots with their toes to the way."""
    q = boot_shelf((-6, 4, 0, -14, 5), (4, 3, 5))
    v = Kit('shelves', 30); r = random.Random(4)
    for x, w in ((7.52, 1.5), (4.535, 1.2), (0, 1.35), (-1.62, 1.0)):   # over head height: cans, basins, lanterns that are not lit
        v.block(w, .035, .26, x, 2.30, .13, OAK * 1.25, 'B')
        for s in (-1, 1): u = x + s * (w / 2 - .12); v.pipe([(u, 2.06, .012), (u, 2.10, .05), (u, 2.24, .19), (u, 2.283, .20)], .012, IRON * 1.8, 4)
        n = int(w / .29)
        for k in range(n):
            u, kind = x + (k + .5 - n / 2) * (w - .1) / n, r.choice((0, 1, 1, 2)); v.mat = 'brass'
            with v.stand(u, 2.318, .135):
                if kind == 0: v.turn([(.075, 0, .7), (.110, .11, 1.0), (.122, .115, 1.7), (.112, .115, 1.2), (.070, .02, .4)], ENAMEL_, 10)
                elif kind == 1:
                    v.turn([(.082, 0, .7), (.086, .012, 1.3), (.074, .16, 1.0), (.052, .225, 1.1), (.060, .255, 1.6), (.050, .250, .5)], (ZINC, COPPER * 1.2)[k % 2], 9); v.pipe([(.075, 0, .20), (.125, 0, .19), (.120, 0, .09), (.082, 0, .05)], .008, ZINC, 4)
                else:
                    v.turn([(.062, 0, .8), (.066, .04, 1.3), (.030, .055, 1.1)], IRON * 2, 8); v.turn([(.040, .055, .8), (.054, .10, 1.2), (.036, .165, 1.4)], rgb('#33403a') * 1.4, 8); v.turn([(.052, .165, 1.2), (.030, .20, 1.4), (.018, .225, 1.5), (0, .23, 1.3)], IRON * 2, 8); v.pipe([(-.062, 0, .05), (-.075, 0, .16), (0, 0, .29), (.075, 0, .16), (.062, 0, .05)], .005, ZINC, 3)
            v.mat = 'walnut'
    return lay('things', [(v.done(.25, .32), 5.985, -9.31, -90), (sk.dumbwaiter(), 5.97, -7.28, -90), (sk.crates(), 5.80, -10.94, -90), (q.done(.25, .32), 5.95, -9.31, -90), (sk.trunk_stack(), -5.93, -1.75, 90), (sk.mop(), 5.93, -1.85, -90)])


def plan():
    placed, moving, solid = [], [], []
    def put(piece, x, d, turn=0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    put('floor', 0, 0); put('ceiling', 0, 0); put('entry_wall', 0, 0, 180); put('exit_wall', 0, L); put('stair', 0, 0); put('things', 0, 0)
    for k in range(4): put('bay', 6, 1.75 + 3.5 * k, -90)
    for k in range(3): put('bay', -6, 1.75 + 3.5 * k, 90)
    for d in RIBS: put('rib', 0, d); put('pier', 6, d, -90)
    put('pier', -6, RIBS[0], 90)
    for i, u in enumerate(HOOKS):
        if i != 6: put('apron_b' if i in (2, 5, 9) else 'apron_a', XB + .012, TOP + u, 90)
    put('bells', 0, L, 0, 0, {'node': 'ring', 'axis': 'z', 'speed': 15.0, 'swing': .006}); put('lamp', 0, LAMP[2], 0, LAMP[1], {'node': 'sway', 'axis': 'x', 'speed': 1.7, 'swing': .17})
    T = .06; block(-6, -6 + T, 0, FOOT - .10); block(6 - T, 6, 0, L); block(-6 + T, -5.24, .72, 2.72); block(5.28, 6 - T, 1.20, 2.62); block(-6 + T, -1.5, 0, T); block(1.5, 6 - T, 0, T); block(-4.40, -1.5, L - T, L); block(1.5, 6 - T, L - T, L)
    block(-6, -4.68, FOOT - .10, TOP); block(-6, -4.40, TOP, L)
    block(6 - T - .22, 6 - T, RIBS[1] + .40, RIBS[2] - .35); block(5.50, 6 - T, 8.53, 10.08); block(5.05, 6 - T, 10.12, 11.76)
    block(2.84, 3.56, L - .40, L - T);
    dressers = [{'x': 5.36, 'z': -4.775, 'rotY': -1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (0, LAMP[2], 2.72, '#ffb860', 1.5, 13), (0, 11.2, 3.3, '#ffc27a', 1.25, 8), (3.5, 12.6, 2.6, '#ffc27a', .85, 6.5), (-3.0, 11.9, 2.6, '#ffb866', .6, 6), (0, 1.9, 2.9, '#b9c08a', .42, 7), (-4.2, 4.0, 2.2, '#ffb45c', .45, 5))]
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': [], 'dressers': dressers, 'lights': lights, 'timeclock': {'x': 3.2, 'z': -13.97, 'rotY': 0.0}}
    return layout


# ================================================================ checks and files, for both rooms
def spin(s): return Matrix.Translation((s['x'], -s['z'], s.get('y', 0))) @ Matrix.Rotation(s['rotY'], 4, 'Z')
def over(a, b, slack=0.0): return min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > slack and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > slack


def check_plan(layout):
    s = layout['size']; w, l = lib.W, lib.L = s['width'], s['length']; lib.STEP = .25; boxes = layout['colliders'] + [lib.box_of(q, 1.10, .525) for q in layout['dressers']]
    room = lib.grid(boxes); seen = lib.flood(room >= .4, lib.cell(0, -1)); wide = lib.flood(room >= .99, lib.cell(0, -1.25))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    t = layout['timeclock']; fronts = [(q['x'] + math.sin(q['rotY']) * 1.2, q['z'] + math.cos(q['rotY']) * 1.2) for q in layout['dressers']]
    report = {'exit reached': reached(0, -l + 1), 'on a way 2.2 m wide': bool(wide[lib.cell(0, -l + 1.25)]), 'dressers reached': [reached(*f) for f in fronts], 'time clock reached': reached(t['x'], t['z'] + .95), 'walkable m2': round(float(seen.sum()) * .0625, 1), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    report['colliders in the door zones'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.061}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -l + .061, 'maxZ': -l + 4})]
    rows = [(max([b['maxX'] for b in boxes if b['maxX'] < 0 and b['minZ'] < -d < b['maxZ']], default=-w / 2), min([b['minX'] for b in boxes if b['minX'] > 0 and b['minZ'] < -d < b['maxZ']], default=w / 2)) for d in np.arange(.5, l - .5, .1)]
    report['straight way, narrowest (m)'] = round(min(b - a for a, b in rows), 2); report['free at both sides of x = 0 (m)'] = (round(min(-a for a, _ in rows), 2), round(min(b for _, b in rows), 2))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .005)]; report['colliders'], report['overlapping'] = len(layout['colliders']), len(clash)
    front = [sum(over(b, lib.box_of({'x': q['x'] + math.sin(q['rotY']) * 1.175, 'z': q['z'] + math.cos(q['rotY']) * 1.175, 'rotY': q['rotY']}, 1.1, .64)) for b in boxes) for q in layout['dressers']]; report['colliders before the dressers'] = front
    print('CHECK plan', json.dumps(report)); [print('CLASH', c) for c in clash[:6]]
    must(report['exit reached'] and report['on a way 2.2 m wide'] and all(report['dressers reached']) and report['time clock reached'], 'something cannot be reached'); must(not any(report['colliders in the door zones']) and not clash and not any(front), 'colliders')
    must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4, 'counts')


def check_file(path_, layout, child):
    raw = open(path_, 'rb').read(); head = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]]); nodes = head['nodes']; top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}
    need = {s['piece'] for s in layout['placements'] + layout['moving']} | {'timeclock'}; bent = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix'))] + [nodes[i]['name'] for i in head['scenes'][0]['nodes'] if 'translation' in nodes[i]]
    kids = {n['name']: [(nodes[c]['name'], [round(v, 3) for v in nodes[c].get('translation', (0, 0, 0))]) for c in n['children']] for n in nodes if n.get('children') and n['name'] in top}
    names = lambda piece: [k for k, _ in kids.get(piece, [])]
    must(top == need, f'names {top ^ need}'); must(not bent, f'turned {bent}'); must(all(s['node'] in names(s['piece']) for s in layout['moving']) and set(names('timeclock')) == {'stamp', 'card'}, 'children')
    must(not head.get('images') and not head.get('animations') and b'Users' not in raw, 'something in the file that does not belong there')
    print('CHECK file:', len(top), 'pieces, names match', top == need, '| turned or scaled', bent or 'none', '| children', kids, '| materials', [m['name'] for m in head['materials']], '| folder names', b'Users' in raw)
    lo, hi = np.full(3, 9.0), np.full(3, -9.0)
    for n in nodes:
        if n['name'] in ('timeclock', 'stamp', 'card'):
            for q in head['meshes'][n['mesh']]['primitives']: a = head['accessors'][q['attributes']['POSITION']]; at = np.array(n.get('translation', (0, 0, 0))); lo, hi = np.minimum(lo, at + a['min']), np.maximum(hi, at + a['max'])
    print('CHECK timeclock: x %.3f..%.3f, y %.3f..%.3f, z %.3f..%.3f' % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])); must(lo[0] > -.3505 and hi[0] < .3505 and lo[1] > .9495 and hi[1] < 2.2505 and lo[2] > -.001 and hi[2] < .3505, 'timeclock too big')


def check_world(layout, by_name, child, eyes):
    s = layout['size']; W, L, H = s['width'], s['length'], s['height']; pts, tris, owner, outside, count = [], [], [], {}, 0; spots = layout['placements'] + layout['moving'] + [{'piece': 'timeclock', **layout['timeclock']}]
    items = [(q['piece'], by_name[q['piece']].data, spin(q)) for q in spots] + [(q['piece'] + '/' + node, part.data, spin(q) @ Matrix.Translation((at[0], -at[2], at[1]))) for q in spots for node, part, at in child.get(q['piece'], [])]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if name not in ('day', 'porch') and (low[0] < -W / 2 - .001 or high[0] > W / 2 + .001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001): outside[name] = (low.round(3).tolist(), high.round(3).tolist())
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner); print('CHECK outside the room:', outside or 'none'); must(not outside, f'out of bounds {list(outside)}')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    top = min(4.1, H - .02); zones = {}
    for name, a, b, near in (('entrance', .09, 4, (.09, .47)), ('exit', L - 4, L - .09, (L - .47, L - .09))): zones[f'{name}, 3.6 x 4 m'] = within(-1.79, 1.79, a, b, .035, min(top, H - .05)); zones[f'{name} casing'] = within(-1.59, 1.59, *near, .035, top)
    zones['way from door to door, 2.4 m wide and high'] = within(-1.2, 1.2, .06, L - .06, .035, 2.4)
    for i, q in enumerate(layout['dressers']): b = lib.box_of(q, 1.1, .525); zones[f'dresser {i + 1}'] = within(b['minX'] + .01, b['maxX'] - .01, -b['maxZ'] + .01, -b['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    # what stands below head height must be inside a collider
    boxes = layout['colliders'] + [{'minX': -9, 'maxX': -W / 2 + .13, 'minZ': -L, 'maxZ': 0}, {'minX': W / 2 - .15, 'maxX': 9, 'minZ': -L, 'maxZ': 0}]; mids = corner.mean(1); low = (lo[:, 2] < 1.9) & (hi[:, 2] > .06) & (mids[:, 1] > .13) & (mids[:, 1] < L - .13); free = np.ones(len(mids), bool)
    for b in boxes: free &= ~((mids[:, 0] > b['minX'] - .06) & (mids[:, 0] < b['maxX'] + .06) & (-mids[:, 1] > b['minZ'] - .06) & (-mids[:, 1] < b['maxZ'] + .06))
    print('CHECK things a player could walk through:', sorted(set(owner[low & free].tolist())) or 'none')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); n, golden, leaks, total = 5000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in eyes:
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):
                hit, normal, index, _d = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0
                    if not (abs(x + d.x * q) <= 1.22 and 1.7 + d.z * q <= 3.52): leaks.append([round(v, 2) for v in (x, y, *d)])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:5]); must(not leaks, f'{len(leaks)} holes')


def check_moving(layout, by_name, child):
    """Everything the game moves, over its whole way: what it meets, and how low it comes."""
    spots = layout['placements'] + layout['moving'] + [{'piece': 'timeclock', **layout['timeclock']}]; trees = {}
    def tree_of(mesh, m): return BVHTree.FromPolygons([m @ v.co for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons])
    for i, s in enumerate(spots): trees[f"{s['piece']}.{i}"] = tree_of(by_name[s['piece']].data, spin(s))
    for s in layout['moving'] + [{'piece': 'timeclock', **layout['timeclock']}]:
        for node, part, at in child[s['piece']]:
            base = spin(s) @ Matrix.Translation((at[0], -at[2], at[1])); lo, hi, met = np.full(3, 99.0), np.full(3, -99.0), set()
            if node == 'card': ways = [Matrix.Translation((0, 0, -.12 * k / 4)) for k in range(5)]
            elif node == 'stamp': ways = [Matrix.Rotation(.9 * k / 6, 4, 'X') for k in range(7)]
            else: ways = [{'x': Matrix.Rotation(a, 4, 'X'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'y': Matrix.Rotation(a, 4, 'Z')}[s['axis']] for a in np.linspace(-s['swing'], s['swing'], 5)]
            for k, w in enumerate(ways):
                q = np.array([base @ w @ v.co for v in part.data.vertices]); lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0)); own = tree_of(part.data, base @ w); met |= {n.split('.')[0] for n, t in trees.items() if own.overlap(t)}
            print(f"CHECK moves {s['piece']}/{node}: x {lo[0]:.2f}..{hi[0]:.2f}, y {lo[2]:.2f}..{hi[2]:.2f}, z {-hi[1]:.2f}..{-lo[1]:.2f}, touches", met or 'nothing')


def materials():
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-dial': material('glow-dial', '#c9a468', .5, emit='#a8823f'),
                'glow-dawn': material('glow-dawn', '#7d8a95', .5, emit='#73808c'), 'glow-day': material('glow-day', '#f2ead8', .5, emit='#f2ead8')}


def make_room(name, layout, build, eyes):
    """Plan, pieces, file, checks, scene. `build` returns the plain pieces and {piece: (object, children)}."""
    BAD.clear(); check_plan(layout)
    if os.environ.get('PLAN_ONLY'): return
    materials(); pieces, moving = build(); clock, kids = timeclock(); moving['timeclock'] = (clock, kids); child = {k: v[1] for k, v in moving.items()}; pieces += [v[0] for v in moving.values()]
    for root, (obj, parts) in moving.items():
        for node, part, at in parts:
            place_ = (at[0], -at[2], at[1])
            if root == 'timeclock': part.parent, part.location = obj, place_; continue
            e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = obj, place_; part.parent = e
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}; os.makedirs(DRAFT, exist_ok=True); out = os.path.join(DRAFT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']] + ['timeclock']; total = calls = 0
    for o in pieces:
        parts = [o] + [q for _, q, _ in child.get(o.name, [])]; t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 60000, f'{total} triangles'); must(calls <= 30, f'{calls} draw calls'); must(mb < 1.0, f'{mb:.2f} MB'); check_file(out, layout, child); check_world(layout, by_name, child, eyes); check_moving(layout, by_name, child)
    print('RESULT', name, 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD or os.environ.get('ANYWAY'):
        with open(os.path.join(DRAFT, name + '-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for q in (name + '.glb', name + '-layout.json'): shutil.copyfile(os.path.join(DRAFT, q), os.path.join(ROOMS, q))
    for i, s in enumerate(layout['placements'] + layout['moving'] + [{'piece': 'timeclock', **layout['timeclock']}]):   # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        for node, part, at in child.get(s['piece'], []): q = bpy.data.objects.new(f'{node}-part.{i:03d}', part.data); q.matrix_world = spin(s) @ Matrix.Translation((at[0], -at[2], at[1])); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    for screen in bpy.data.screens:   # Blender notes the user's own folder in its file windows; it has no business in a scene file
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params: space.params.directory = b'x' * 700; space.params.directory = b'//'
    if os.environ.get('LOOK'):   # what a scene file says about the computer it was made on
        plain_ = os.path.join(DRAFT, name + '-plain.blend'); bpy.ops.wm.save_as_mainfile(filepath=plain_, compress=False, copy=True); raw = open(plain_, 'rb').read(); print('CHECK file .blend:', [(a.type, [(q.type, bool(getattr(q, 'params', None))) for q in a.spaces if q.type == 'FILE_BROWSER']) for s in bpy.data.screens for a in s.areas if any(q.type == 'FILE_BROWSER' for q in a.spaces)], 'folder names at', [raw[max(0, i - 12):i + 60] for i in range(len(raw)) if raw.startswith(b'Users', i)][:4])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', name + '.blend'), compress=True)


def build():
    lines, d, step = [0], 0, .86   # the rows of the floor grow shorter all the way
    while d < L - .3: d += step; lines.append(d); step = max(.30, step * .955)
    lines = [q * L / lines[-1] for q in lines]
    return [tile_floor('floor', W, L, (2.45, 1.30), lines, scuffs=90), ceiling(), wall_bay('bay', 3.5, H, 10), entry_wall(), exit_wall(), rib(), pier('pier', 3.24), stair(), things(),
            apron('apron_a', rgb('#b5ae98'), rgb('#8f886f'), 19), apron('apron_b', rgb('#2f5a44'), rgb('#8f886f'), 20)], {'bells': bells(), 'lamp': lamp()}


def main():
    start(3); make_room('backhall', plan(), build, [(0, 1), (0, 4), (0, 7), (0, 10.5), (0, 13), (4.8, 1), (-4.8, 1), (-3.9, 6), (-3.8, 12.6), (4.8, 13), (4.7, 7), (2.5, 9)])


if __name__ == '__main__':
    main()
